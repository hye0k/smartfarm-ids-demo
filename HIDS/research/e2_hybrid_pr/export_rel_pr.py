"""REL-PR(관계별 기준 정상 관계 점수) 파라미터를 JSON으로 내보내고, JSON만으로 점수를 다시 계산하는 코드.

사용법:
    python export_rel_pr.py Smart-Farm-IDS.csv ../../reports/20261210_hybrid_pr/rel_pr_params.json

- 학습: 레포 E2 분할의 학습 구간 정상 행으로 관계식 5개를 맞춘다(e2_anomaly.fit_relations).
- 점수: 관계 잔차 - 직전 3,600행 잔차 중앙값 → MAD로 나눔 → 10행 평균 → 학습 정상 99% 분위(ref)로 나눔.
- 기준: 관계마다 검증 정상 점수의 1 - 1%/5 분위(thr). 관계 하나라도 1을 넘으면 경보.
- HYBRID-PR = 레포 E2(lgbm_dynamic, 기준 0.8646740600386619) 경보 또는 REL-PR 경보.
numpy·pandas만 쓴다.
"""
import json
import sys

import numpy as np
import pandas as pd

import e2_anomaly as ea

ADAPTIVE, SMOOTH, FAR = 3600, 10, 0.01


def export(csv, out):
    D, y = ea.load(csv)
    SP = ea.split_indices(len(D))
    tr, va = SP["train"], SP["validation"]
    tr_n, va_n = tr[y[tr] == 0], va[y[va] == 0]
    rel = ea.fit_relations(D, tr_n)
    S = ea.relation_scores(D, rel, adaptive_window=ADAPTIVE, smooth=SMOOTH)
    ref = np.nanquantile(S.to_numpy()[tr_n], 0.99, axis=0)
    R = S.to_numpy() / ref
    thr = np.nanquantile(R[va_n], 1 - FAR / R.shape[1], axis=0)
    thr_single = float(np.nanquantile(np.nanmax(R, axis=1)[va_n], 1 - FAR))
    params = {
        "name": "REL-PR (per-relation thresholds, post-hoc variant)",
        "adaptive_window_rows": ADAPTIVE, "smooth_rows": SMOOTH, "history_rows_required": ADAPTIVE,
        "far_target": FAR, "split": {k: [int(v[0]), int(v[-1])] for k, v in SP.items()},
        "relations": [
            {"target": tgt, "inputs": m["src"], "kind": m["kind"], "mu": m["mu"].tolist(), "sd": m["sd"].tolist(),
             "w": m["w"].tolist(), "center": m["center"], "scale": m["scale"],
             "ref_q99_train_normal": float(ref[i]), "threshold": float(thr[i])}
            for i, (tgt, m) in enumerate(rel.items())],
        "single_threshold_original_HYBRID": thr_single,
        "hybrid_pr": {"supervised_model": "HIDS/reports/20261208_independent/E2/policy.json (lgbm_dynamic)",
                      "supervised_threshold": 0.8646740600386619,
                      "rule": "alarm if E2 score >= 0.8647 OR any relation score / threshold >= 1"},
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(params, f, ensure_ascii=False, indent=2)
    return D, y, SP, params


def score_from_params(df, params):
    """JSON 파라미터만으로 REL-PR 점수(관계별 score/threshold의 최댓값)를 계산. 1 이상이면 경보."""
    cols = []
    for r in params["relations"]:
        X = df[r["inputs"]].to_numpy(float)
        if r["kind"] == "poly2":
            a, b = X[:, 0], X[:, 1]
            X = np.column_stack([a, b, a * b, a * a, b * b])
        X = np.column_stack([np.ones(len(X)), X])
        Z = (X - np.array(r["mu"])) / np.array(r["sd"])
        res = df[r["target"]].to_numpy(float) - Z @ np.array(r["w"])
        w = params["adaptive_window_rows"]
        center = pd.Series(res).shift(1).rolling(w, min_periods=w // 4).median().fillna(r["center"]).to_numpy()
        z = np.clip(np.abs(res - center) / r["scale"], 0, 1e3)
        z = pd.Series(z).rolling(params["smooth_rows"], min_periods=1).mean().to_numpy()
        cols.append(z / r["ref_q99_train_normal"] / r["threshold"])
    return np.nanmax(np.column_stack(cols), axis=1)


if __name__ == "__main__":
    csv, out = sys.argv[1], sys.argv[2]
    D, y, SP, P = export(csv, out)
    te = SP["test"]
    s = score_from_params(D, P)
    p = s[te] >= 1
    yt = y[te]
    tp, fp = int((p & (yt == 1)).sum()), int((p & (yt == 0)).sum())
    fn, tn = int((~p & (yt == 1)).sum()), int((~p & (yt == 0)).sum())
    print("thresholds:", {r["target"]: round(r["threshold"], 2) for r in P["relations"]})
    print(f"REL-PR test  TP {tp}  FP {fp}  FN {fn}  TN {tn}  recall {tp/(tp+fn):.4f}  FAR {fp/(fp+tn):.4f}")
