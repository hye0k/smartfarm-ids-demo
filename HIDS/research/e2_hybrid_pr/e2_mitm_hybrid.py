"""E2 HYBRID에 합성 MITM 센서 변조를 넣어 보는 실험 모듈 (E2f 변조를 HYBRID로 다시 재기).

MITM이 장치와 서버 사이에서 센서 값을 바꾸는 상황을 Smart-Farm-IDS 시험 구간의 정상 부분에 합성해 넣고,
E2_anomaly.ipynb의 HYBRID(= E2-SUP 또는 REL-adaptive)가 잡는지 본다. **합성 실험이다. 실제 MITM 탐지율이 아니다.**

원칙
- 모델·기준값은 E2_anomaly.ipynb와 똑같이 만든다(레포 E2 분할, 학습 정상으로 관계식, 검증으로 기준값).
  변조를 보고 모델이나 기준값을 바꾸지 않는다.
- 변조는 사건 하나씩 따로 넣는다. 사건마다 [시작 - 3,720초, 끝 + 60초] 조각만 잘라 점수를 계산한다.
  REL-adaptive의 1시간 기준이 다른 사건의 변조에 끌려가지 않게 하기 위해서다.
  조각 안에서 변조 시작 시점의 점수는 전체 데이터로 계산한 점수와 같다(필요한 과거 3,600초 + 여유 120초가 들어 있음).
- 우연 탐지 = 같은 조각을 변조 없이 돌렸을 때 경보가 난 비율. 순수 탐지 = 탐지 - 우연 탐지.
"""
import zlib

import numpy as np
import pandas as pd

import e2_anomaly as ea

CFG = dict(ev_len=600, margin=300, lag=3600, ctx=3600 + 120, tail=60, spacing=900, n_ev=20,
           adaptive=3600, far=0.01, flat_cands=(30, 60, 120, 300, 600), burst_gap=60)

# E2f(gw_sensor_chain/src/stage2_sensor/mitm_tamper.py)와 같은 조건
CONDITIONS = (
    [(f"temp_off_{v}", "attack", "offset", {"col": "Temperature", "delta": v}) for v in (0.2, 0.5, 1.0, 2.0)]
    + [(f"tds_off_{v}", "attack", "offset", {"col": "Tds", "delta": v}) for v in (2, 5, 10, 30)]
    + [(f"freeze_{c}", "attack", "freeze", {"col": c}) for c in ("Ec", "Humidity", "Temperature", "WaterLevel")]
    + [(f"replay_{c}", "attack", "replay", {"cols": [c]}) for c in ("Temperature", "Humidity", "Tds")]
    + [("replay_all", "stealth", "replay", {"cols": list(ea.SENSORS)}),
       ("temp_consistent_1.0", "stealth", "consistent", {"delta": 1.0}),
       ("drift_Temperature", "fault", "drift", {"col": "Temperature", "delta": 2.0}),
       ("drift_Ec", "fault", "drift", {"col": "Ec", "delta": 30.0}),
       ("spike_Temperature", "fault", "spike", {"col": "Temperature", "delta": 5.0, "n": 5})])

CONDITION_KO = {
    "temp_off_0.2": "온도 ±0.2℃", "temp_off_0.5": "온도 ±0.5℃", "temp_off_1.0": "온도 ±1.0℃", "temp_off_2.0": "온도 ±2.0℃",
    "tds_off_2": "TDS ±2", "tds_off_5": "TDS ±5", "tds_off_10": "TDS ±10", "tds_off_30": "TDS ±30",
    "freeze_Ec": "값 고정 EC", "freeze_Humidity": "값 고정 습도", "freeze_Temperature": "값 고정 온도",
    "freeze_WaterLevel": "값 고정 수위", "replay_Temperature": "재전송 온도", "replay_Humidity": "재전송 습도",
    "replay_Tds": "재전송 TDS", "replay_all": "전체 재전송(대조군)", "temp_consistent_1.0": "관계 유지 위조 1℃(대조군)",
    "drift_Temperature": "온도 드리프트 2℃(고장)", "drift_Ec": "EC 드리프트 30(고장)", "spike_Temperature": "온도 스파이크 5℃×5초(고장)"}

DETECTORS = ["E2-SUP", "REL-adaptive", "HYBRID", "FREEZE", "HYBRID+FREEZE", "REL-PR", "HYBRID-PR"]
# REL-PR / HYBRID-PR: 스모크 테스트 뒤 추가한 사후 변형(본 판단은 HYBRID).
#   HYBRID의 관계 기준값 424.6은 검증 구간에서 TDS-EC 관계 하나가 크게 밀린 탓에 정해졌다(다른 관계의 검증 정상 99%는 1.2~6.4).
#   그래서 관계마다 따로 기준값을 둔다: 관계 k의 기준 = 검증 정상 (S_k/ref_k)의 1 - far/관계 수 분위.


# ------------------------------------------------------------------ 모델 (E2_anomaly.ipynb와 같은 방식)
def run_lengths(v):
    v = pd.Series(np.asarray(v))
    g = (v != v.shift()).cumsum()
    return (v.groupby(g).cumcount() + 1).to_numpy()


def max_normal_run(values, normal_mask):
    """정상 행이 이어진 곳에서만, 같은 값이 연속된 최대 길이."""
    s = pd.Series(np.where(normal_mask, values, np.nan))
    g = (s != s.shift()).cumsum()          # NaN != NaN 이라 정상이 아닌 행은 모두 끊긴다
    cnt = s.groupby(g).transform("size")[normal_mask]
    return int(cnt.max()) if len(cnt) else 0


class HybridModel:
    """E2-SUP(지도) + REL-adaptive(정상 관계) = HYBRID, 그리고 보조 규칙 FREEZE(값 고정)."""

    def __init__(self, D, y, SP, fit_sup=None, thr_sup_fn=None, c=CFG):
        fit_sup = fit_sup or ea.fit_supervised
        thr_sup_fn = thr_sup_fn or ea.threshold_macro_f1
        self.c = c
        tr, va = SP["train"], SP["validation"]
        tr_n, va_n = tr[y[tr] == 0], va[y[va] == 0]
        # ① E2-SUP: 레포 E2 지도학습 재현
        X = ea.dynamic_features(D).to_numpy(float)
        self.sup = fit_sup(X[tr], y[tr])
        sup_full = self.sup.predict_proba(X)[:, 1]
        self.thr_sup = float(thr_sup_fn(y[va], sup_full[va], 0.05))
        # ② REL-adaptive: 학습 정상으로 관계식, 학습 정상 99% 분위로 관계별 눈금, 검증 정상 99% 분위로 기준
        self.rel = ea.fit_relations(D, tr_n)
        S = ea.relation_scores(D, self.rel, adaptive_window=c["adaptive"]).to_numpy()
        self.ref = np.nanquantile(S[tr_n], 0.99, axis=0)
        self.ref[~np.isfinite(self.ref) | (self.ref <= 0)] = 1.0
        rel_full = np.nanmax(S / self.ref, axis=1)
        self.thr_rel = ea.threshold_at_far(rel_full[va_n], c["far"])
        R = S / self.ref
        self.thr_k = np.nanquantile(R[va_n], 1 - c["far"] / R.shape[1], axis=0)
        self.thr_k[~np.isfinite(self.thr_k) | (self.thr_k <= 0)] = 1.0
        self.rel_names = [k.replace("rel_", "") for k in ea.relation_scores(D.iloc[:10], self.rel).columns]
        rel_pr_full = np.nanmax(R / self.thr_k, axis=1)
        # ③ FREEZE(보조 규칙, E2f D3와 같은 규칙): 학습 정상에서 600초 동안 값이 그대로인 적이 없는 센서를 감시.
        #    기준 길이 L = 후보 중 검증 정상에서 L초 이상 그대로인 적이 없는 가장 짧은 값.
        trm = np.zeros(len(D), bool); trm[tr_n] = True
        vam = np.zeros(len(D), bool); vam[va_n] = True
        self.flat_cols = [s for s in ea.SENSORS if max_normal_run(D[s].to_numpy(), trm) < 600]
        self.L = next((L for L in c["flat_cands"]
                       if all(max_normal_run(D[s].to_numpy(), vam) < L for s in self.flat_cols)), c["flat_cands"][-1])
        self.full = {"E2-SUP": sup_full / self.thr_sup, "REL-adaptive": rel_full / self.thr_rel, "REL-PR": rel_pr_full}

    def scores(self, x):
        """x: 이어진 행 조각(DataFrame). 탐지기별 '점수 / 기준값' (1 이상이면 경보)."""
        X = ea.dynamic_features(x).to_numpy(float)
        sup = self.sup.predict_proba(X)[:, 1] / self.thr_sup
        S = ea.relation_scores(x, self.rel, adaptive_window=self.c["adaptive"]).to_numpy()
        rel = np.nanmax(S / self.ref, axis=1) / self.thr_rel
        rel_pr = np.nanmax(S / self.ref / self.thr_k, axis=1)
        return {"E2-SUP": sup, "REL-adaptive": rel, "HYBRID": np.maximum(sup, rel),
                "REL-PR": rel_pr, "HYBRID-PR": np.maximum(sup, rel_pr)}

    def freeze(self, x):
        out = np.zeros(len(x), bool)
        for col in self.flat_cols:
            out |= run_lengths(x[col].to_numpy()) >= self.L
        return out

    def alarms(self, x, return_scores=False):
        sc = self.scores(x)
        al = {k: np.nan_to_num(v, nan=0.0) >= 1.0 for k, v in sc.items()}
        al["FREEZE"] = self.freeze(x)
        al["HYBRID+FREEZE"] = al["HYBRID"] | al["FREEZE"]
        return (al, sc) if return_scores else al


# ------------------------------------------------------------------ 변조 위치와 변조
def pick_starts(y, lo, hi, seed, c=CFG):
    """시험 구간 [lo, hi)에서 [s-margin, s+ev_len+margin]과 재전송 원본 [s-lag, s-lag+ev_len]이 모두 정상인 시작점."""
    n = len(y)
    cs = np.concatenate([[0], np.cumsum(np.asarray(y).astype(int))])

    def clean(a, b):
        return a >= 0 and b <= n and cs[b] - cs[a] == 0
    cand = [s for s in range(lo + c["margin"], hi - c["ev_len"] - max(c["margin"], c["tail"]))
            if s - c["ctx"] >= 0 and clean(s - c["margin"], s + c["ev_len"] + c["margin"])
            and clean(s - c["lag"], s - c["lag"] + c["ev_len"])]
    rng = np.random.default_rng(seed)
    out = []
    for s in rng.permutation(cand):
        if all(abs(int(s) - t) >= c["spacing"] for t in out):
            out.append(int(s))
        if len(out) == c["n_ev"]:
            break
    return sorted(out)


def _rel_pred(df, m):
    return ((ea._design(df, m["src"], m["kind"]) - m["mu"]) / m["sd"]) @ m["w"]


def inject(D, a, b, s, kind, p, sign, rng, hi_model=None, c=CFG):
    """D의 [a, b) 조각을 복사해, 절대 위치 s부터 ev_len초 동안 변조를 넣는다."""
    x = D.iloc[a:b].copy()
    L = c["ev_len"]
    r0 = s - a
    rows = x.index[r0:r0 + L]
    orig = D.iloc[s:s + L]
    if kind == "offset":
        x.loc[rows, p["col"]] = orig[p["col"]].to_numpy() + sign * p["delta"]
    elif kind == "freeze":
        x.loc[rows, p["col"]] = D[p["col"]].iloc[s]
    elif kind == "replay":
        for col in p["cols"]:
            x.loc[rows, col] = D[col].iloc[s - c["lag"]:s - c["lag"] + L].to_numpy()
    elif kind == "consistent":          # 열지수 관계를 아는 공격자: 온도를 바꾸고 열지수도 학습된 관계대로 같이 바꾼다
        seg2 = orig.copy()
        seg2["Temperature"] = orig["Temperature"] + sign * p["delta"]
        dh = _rel_pred(seg2, hi_model) - _rel_pred(orig, hi_model)
        x.loc[rows, "Temperature"] = seg2["Temperature"].to_numpy()
        x.loc[rows, "HeatIndex"] = orig["HeatIndex"].to_numpy() + dh
    elif kind == "drift":
        x.loc[rows, p["col"]] = orig[p["col"]].to_numpy() + sign * p["delta"] * np.linspace(0, 1, L)
    elif kind == "spike":
        pos = np.sort(rng.choice(L, p["n"], replace=False))
        x.loc[rows[pos], p["col"]] = orig[p["col"]].to_numpy()[pos] + sign * p["delta"]
    else:
        raise ValueError(kind)
    return x


# ------------------------------------------------------------------ 실행과 평가
def run(D, y, model, lo, hi, seeds=(801, 802, 803), conditions=CONDITIONS, c=CFG, log=print):
    """사건 하나씩 변조해 탐지기별 탐지 여부·지연·변조 구간 중 경보 비율을 잰다."""
    rows, pos = [], []
    for sd in seeds:
        starts = pick_starts(y, lo, hi, sd, c)
        for s in starts:
            pos.append({"seed": sd, "start": s})
        base = {}
        for s in starts:
            a, b = s - c["ctx"], s + c["ev_len"] + c["tail"]
            base[s] = model.alarms(D.iloc[a:b])
        for cname, group, kind, p in conditions:
            rng = np.random.default_rng(sd * 1000 + zlib.crc32(cname.encode()) % 997)
            for s in starts:
                sign = float(rng.choice([-1.0, 1.0]))
                a, b = s - c["ctx"], s + c["ev_len"] + c["tail"]
                x = inject(D, a, b, s, kind, p, sign, rng, model.rel["HeatIndex"], c)
                al = model.alarms(x)
                r0 = s - a
                for k in DETECTORS:
                    win, bwin = al[k][r0:], base[s][k][r0:]
                    i = np.flatnonzero(win)
                    rows.append({"seed": sd, "condition": cname, "group": group, "detector": k, "start": s,
                                 "sign": sign, "hit": bool(len(i)), "chance": bool(bwin.any()),
                                 "delay_s": int(i[0]) if len(i) else np.nan,
                                 "coverage": float(win[:c["ev_len"]].mean()),
                                 "chance_coverage": float(bwin[:c["ev_len"]].mean())})
        log(f"seed {sd}: 변조 위치 {len(starts)}개 끝")
    return pd.DataFrame(rows), pd.DataFrame(pos)


def summarize(ev):
    g = ev.groupby(["condition", "group", "detector"])
    s = pd.DataFrame({"detect": g.hit.mean(), "chance": g.chance.mean(),
                      "delay_med_s": g.delay_s.median(),
                      "coverage": g.coverage.mean(), "chance_cov": g.chance_coverage.mean()})
    s["net"] = s.detect - s.chance
    s["net_cov"] = s.coverage - s.chance_cov
    s = s.reset_index()
    order = {n: i for i, (n, *_) in enumerate(CONDITIONS)}
    s["o"] = s.condition.map(order)
    s["d"] = s.detector.map({k: i for i, k in enumerate(DETECTORS)})
    s = s.sort_values(["o", "d"]).drop(columns=["o", "d"])
    s.insert(1, "조건", s.condition.map(CONDITION_KO))
    return s


def fa_per_hour(alarm, y, lo, hi, c=CFG):
    """시험 구간 정상 행 중 실제 공격 ±margin초를 뺀 행에서, burst_gap초 안에 이어진 경보를 하나로 묶어 시간당 횟수."""
    n = len(y)
    near = np.zeros(n, bool)
    for a, b in ea.episodes(y):
        near[max(a - c["margin"], 0):b + c["margin"]] = True
    clean = np.zeros(n, bool); clean[lo:hi] = True
    clean &= (np.asarray(y) == 0) & ~near
    idx = np.flatnonzero(np.asarray(alarm) & clean)
    bursts = int(len(idx) > 0) + int((np.diff(idx) > c["burst_gap"]).sum()) if len(idx) else 0
    return bursts / max(clean.sum() / 3600, 1e-9), bursts, float(clean.sum() / 3600)


def judge(summary, fa_tab, main="HYBRID", c=CFG):
    """미리 정한 판단: 순수 탐지 ≥ 0.5 이고 시간당 오경보 ≤ 2."""
    S = summary[summary.detector == main].set_index("condition")
    fa = float(fa_tab.set_index("detector").loc[main, "FA_per_h"])
    net = lambda names: float(np.mean([S.loc[n, "net"] for n in names]))
    out = {"detector": main, "FA_per_h": fa, "FA_ok": fa <= 2.0,
           "temp_off_0.5": net(["temp_off_0.5"]), "tds_off_10": net(["tds_off_10"]),
           "replay_single": net(["replay_Temperature", "replay_Humidity", "replay_Tds"]),
           "freeze_Ec_Humidity": net(["freeze_Ec", "freeze_Humidity"]),
           "control_replay_all": net(["replay_all"])}
    for k in ("temp_off_0.5", "tds_off_10", "replay_single", "freeze_Ec_Humidity"):
        out[f"{k}_ok"] = bool(out["FA_ok"] and out[k] >= 0.5)
    out["control_flag"] = out["control_replay_all"] >= 0.5
    return out
