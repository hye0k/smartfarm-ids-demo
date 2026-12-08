"""E2b 설비 IDS 시간대 흔들림 줄이기(사후, 2026-12-08 고정) + 최종 모델(저장·배포용).

- 변형 raw: E2와 같은 피처(시간 변수 제외).
- 변형 nrm: 센서 값 11개와 관계 잔차 z 6개를 "최근 1시간 중앙값과의 차이"로 바꾼다(과거만 사용).
  센서의 원래 수준(시간대마다 달라지는 값)은 입력에서 뺀다. 나머지 피처는 같다.
- 모델: HistGradientBoosting(200회, lr 0.1, 잎 31, balanced). 임계값은 검증(학습 쪽 마지막 6시간) F1 최대.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

import sfids_fe as fe

W_NORM = 3600
VARIANTS = ("raw", "nrm")


def no_time(cols):
    return [c for c in cols if c not in fe.TIME_FEATS]


def assemble(d, rel, lref):
    """fe.build_features와 같은 피처 표(관계 모델·조도 기준은 밖에서 받음)."""
    F = pd.concat([d[fe.BASE + fe.TIME_FEATS].astype(float), fe.temporal_features(d),
                   fe.relation_features(d, rel), fe.operation_features(d, lref)], axis=1)
    return F.replace([np.inf, -np.inf], np.nan)


def normalize(F, w=W_NORM):
    """센서 수준과 관계 잔차 z를 최근 w초 중앙값과의 차이로 바꾼다(현재·과거만)."""
    F = F.copy()
    targets = list(fe.SENSORS) + [c for c in F.columns if c.startswith("rel_") and c.endswith("_z")]
    for c in targets:
        F[f"nrm_{c}"] = F[c] - F[c].rolling(w, min_periods=60).median()
    return F.drop(columns=list(fe.SENSORS))


def features(d, rel, lref, variant):
    F = assemble(d, rel, lref)
    if variant == "nrm":
        F = normalize(F)
    return F[no_time(F.columns)]


def gbdt(seed):
    return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_leaf_nodes=31,
                                          class_weight="balanced", random_state=seed)


def run_forward_variants(d, seeds=(501, 502, 503), n_blocks=8, gap=600, log=print):
    y = d["y"].to_numpy()
    rows = []
    for b, tr, te in fe.block_folds(len(d), n_blocks, gap, "forward"):
        trn = d.iloc[tr]
        trn = trn[trn["y"] == 0]
        rel, lref = fe.fit_relations(trn), fe.fit_operation(trn)
        val = tr[tr >= tr.max() - 6 * 3600]
        fit = tr[tr < val.min() - gap] if len(tr[tr < val.min() - gap]) > 3600 else tr
        for v in VARIANTS:
            X = features(d, rel, lref, v)
            for sd in seeds:
                m = gbdt(sd).fit(X.iloc[fit], y[fit])
                sv, st = m.predict_proba(X.iloc[val])[:, 1], m.predict_proba(X.iloc[te])[:, 1]
                thr = fe.best_threshold(y[val], sv, mode="f1") if y[val].any() else float(np.quantile(sv, 0.99))
                r = fe.evaluate(y[te], st, thr)
                rows.append({"block": b, "variant": v, "seed": sd, "TPR@FPR1%": fe.tpr_at_fpr(y[te], st), **r})
        log(f"block {b} 끝")
    return pd.DataFrame(rows)


def summarize(res):
    g = res.groupby("variant")
    s = pd.DataFrame({"ROC_mean": g.ROC_AUC.mean(), "ROC_worst": g.ROC_AUC.min(), "AP_mean": g.AP.mean(),
                      "TPR1_mean": g["TPR@FPR1%"].mean(), "Precision_mean": g.Precision.mean(),
                      "Recall_mean": g.Recall.mean(), "F1_mean": g.F1.mean(), "FPR_mean": g.FPR.mean(),
                      "ep_long10s": g.ep_detect_long10s.mean(), "FA_per_h": g.false_alarms_per_h.mean(),
                      "blocks_ROC<0.6": g.ROC_AUC.apply(lambda s: int((s < 0.6).sum())), "runs": g.size()})
    return s.reindex(list(VARIANTS)).round(4).reset_index()


def pick_e2b(summary):
    """사전 고정: nrm이 raw보다 ROC 평균 +0.02 이상, 최악 ROC가 0.02 넘게 낮지 않고, F1 평균이 0.01 넘게 낮지 않으면 nrm."""
    s = summary.set_index("variant")
    a, b = s.loc["raw"], s.loc["nrm"]
    chk = {"roc_gain": float(b.ROC_mean - a.ROC_mean), "worst_diff": float(b.ROC_worst - a.ROC_worst),
           "f1_diff": float(b.F1_mean - a.F1_mean)}
    chk["pick"] = "nrm" if (chk["roc_gain"] >= 0.02 and chk["worst_diff"] >= -0.02 and chk["f1_diff"] >= -0.01) else "raw"
    return chk


class FarmIDS:
    """설비 IDS 최종 모델. 입력은 1초 간격으로 시간 순서대로 이어진 Smart-Farm-IDS 형식 표
    (센서 11개 + WaterPumpToTank/WaterPumpFromTank/Light, 숫자 0/1). 이동창 피처 때문에 앞쪽 1시간은 예열 구간이다."""

    def __init__(self, variant="raw", seed=501, gap=600):
        self.variant, self.seed, self.gap = variant, seed, gap

    def fit(self, d):
        y = d["y"].to_numpy()
        idx = np.arange(len(d))
        val = idx[idx >= idx.max() - 6 * 3600]
        fit = idx[idx < val.min() - self.gap]
        trn = d[d["y"] == 0]
        self.rel, self.lref = fe.fit_relations(trn), fe.fit_operation(trn)
        X = features(d, self.rel, self.lref, self.variant)
        self.columns = list(X.columns)
        self.model = gbdt(self.seed).fit(X.iloc[fit], y[fit])
        sv = self.model.predict_proba(X.iloc[val])[:, 1]
        self.threshold = float(fe.best_threshold(y[val], sv, mode="f1"))
        self.val_info = {"n_fit": int(len(fit)), "n_val": int(len(val)), "val_attack_rate": float(y[val].mean())}
        return self

    def score(self, d):
        X = features(d, self.rel, self.lref, self.variant)[self.columns]
        return self.model.predict_proba(X)[:, 1]

    def predict(self, d):
        """1 = 공격 의심, 0 = 정상 (행마다)."""
        return (self.score(d) >= self.threshold).astype(int)
