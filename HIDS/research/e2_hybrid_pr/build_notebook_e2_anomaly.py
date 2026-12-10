"""E2_anomaly.ipynb 생성기: E2 설비 IDS를 정상 기반 이상 탐지로 바꾸는 실험. 사용법: python build_notebook_e2_anomaly.py"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
SRC = (HERE / "e2_anomaly.py").read_text(encoding="utf-8")
cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(keepends=True)})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(keepends=True)})


md(r"""
# E2 설비 IDS — 정상 기반 이상 탐지로 바꾸기

**왜:** 지금 E2(레포 `lgbm_dynamic`)는 정답을 보고 배우는 지도학습입니다. 학습 구간의 공격은 펌프 작동으로 드러났지만, 시험 구간의 긴 공격 4개(4,064행)는 펌프를 켜지 않아서 **시험 재현율 7.2%**에 그쳤습니다. 여기서는 **정상 데이터만으로 정상의 모양을 배우고**, 거기서 벗어나는 정도로 경보를 냅니다.

| 탐지기 | 정상에서 무엇을 배우나 | 점수 |
|---|---|---|
| **REL-static** | 센서 관계식 5개 (열지수~온도·습도, TDS~EC, 토양습도1~2, 수온~기온, EC~수위) | 관계식에서 벗어난 정도의 최댓값 |
| **REL-adaptive** | 같은 관계식 + 기준점을 직전 1시간 잔차 중앙값으로 계속 이동 | 운전 상태가 바뀌어도 따라감 |
| **IForest** | E2와 같은 변화량 입력 50개 | Isolation Forest 이상 점수 |
| **AE** | E2와 같은 변화량 입력 50개 | 오토인코더(32-8-32) 복원 오차 |
| E2-SUP (비교) | 정상 + 공격 정답 | 레포 E2 지도학습 재현 |
| HYBRID | E2-SUP 또는 선택된 이상 탐지기 | 둘 중 하나라도 넘으면 경보 |

## 미리 정한 규칙 (시험 결과를 보고 바꾸지 않음)
1. **분할:** 레포 E2와 같음 (파일 순서 60/20/20, 앞 60행과 검증·시험 시작 60행 제외).
2. **학습:** 이상 탐지기는 학습 구간의 **정상 행만** 사용. 정답은 정상 행을 고르는 데와 평가에만 사용.
3. **경보 기준:** 검증 구간 **정상 점수의 99% 분위수** (목표 오경보율 1%). 보조로 0.5%도 보고. 공격 라벨로 기준을 고르지 않음.
4. **탐지기 선택:** 개발 구간(학습+검증) 안의 6시간 블록 전진 검증에서 **TPR@FAR1% 평균**이 가장 높은 이상 탐지기 1개 (동점이면 AP). HYBRID는 이것과 E2-SUP를 묶음.
5. **보고:** 행 단위(재현율, 오경보율, AP, ROC) + 구간 단위(10초 이상 공격 구간 중 잡은 수, 첫 경보까지 초) + 오경보 묶음 수. 시험에서 모든 탐지기를 함께 보고.

## 정직하게 밝혀 둘 점
- 이 실험을 설계하기 전에 시험 구간을 들여다봤습니다. 그때 열지수 관계가 시험의 1,183초 공격에서 깨진다는 것을 봤습니다. 그래서 **이 시험 결과는 "완전히 처음 보는 시험"이 아니라 탐색적 재평가**입니다. 블록 전진 검증 결과를 함께 보는 이유입니다.
- 관계식 5개는 노션 EDA(전체 데이터 상관 분석)에서 골랐습니다.

**런타임:** Colab CPU 약 15~30분 (오토인코더가 가장 오래 걸림).
""")

code(r"""
!pip -q install lightgbm
import os, time, json, warnings, urllib.request
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
URL = "https://raw.githubusercontent.com/kadirileri/Smart-Farm-IDS/main/Smart-Farm-IDS.csv"
CSV = "Smart-Farm-IDS.csv"
if not os.path.exists(CSV):
    urllib.request.urlretrieve(URL, CSV)
""")
code("%%writefile e2_anomaly.py\n" + SRC)
code(r"""
import importlib, e2_anomaly as ea
importlib.reload(ea)
D, y = ea.load(CSV)
N = len(D)
SP = ea.split_indices(N)
tr, va, te = SP["train"], SP["validation"], SP["test"]
for k, v in SP.items():
    print(f"{k:10s} rows {len(v):6d}  attack {y[v].sum():5d} ({y[v].mean():.2%})  rows {v[0]}..{v[-1]}")
assert (len(tr), len(va), len(te)) == (103620, 34500, 34500), "레포 E2 분할과 달라짐"
assert (y[tr].sum(), y[va].sum(), y[te].sum()) == (7903, 4542, 4103), "레포 E2 클래스 수와 달라짐"
DYN = ea.dynamic_features(D)
print("dynamic inputs:", DYN.shape[1])
tr_n = tr[y[tr] == 0]; va_n = va[y[va] == 0]
""")

md("""## 1. 개발 구간 전진 검증 (탐지기 선택용, 시험 구간은 쓰지 않음)
학습+검증 구간을 6시간 블록으로 나누고, 블록 b를 시험할 때 **그 이전 행의 정상만으로** 탐지기를 맞춥니다. 블록마다 그 블록 정상 점수 기준으로 TPR@FAR1%를 잽니다(임계값과 무관한 비교).""")
code(r"""
DEV_END = int(va[-1]) + 1
FOLDS = ea.forward_folds(DEV_END)
def all_scores(fit_idx_normal, ref_idx_normal):
    # fit_idx_normal: 탐지기를 맞출 정상 행 / ref_idx_normal: 관계 점수 눈금을 맞출 정상 행
    out = {}
    rel = ea.fit_relations(D, fit_idx_normal)
    out["REL-static"] = ea.combine_max(ea.relation_scores(D, rel), ref_idx_normal)
    out["REL-adaptive"] = ea.combine_max(ea.relation_scores(D, rel, adaptive_window=3600), ref_idx_normal)
    X = DYN.to_numpy(float)
    ifm = ea.fit_iforest(X[fit_idx_normal]); out["IForest"] = ea.score_iforest(ifm, X)
    ae = ea.Autoencoder().fit(X[fit_idx_normal]); out["AE"] = ae.score(X)
    return out

rows = []
for b, ftr, fte in FOLDS:
    t = time.time()
    fn = ftr[y[ftr] == 0]
    S = all_scores(fn, fn)
    for k, s in S.items():
        yt = y[fte]
        r = {"block": b, "rows": f"{fte[0]}..{fte[-1]}", "attack_rate": yt.mean(), "detector": k,
             "TPR@FAR1%": ea.tpr_at_far(yt, s[fte], 0.01)}
        if 0 < yt.mean() < 1:
            from sklearn.metrics import average_precision_score, roc_auc_score
            r.update(AP=average_precision_score(yt, s[fte]), ROC=roc_auc_score(yt, s[fte]))
            r["AP_lift"] = r["AP"] / yt.mean()
        rows.append(r)
    print(f"block {b} done ({time.time()-t:.0f}s)")
FWD = pd.DataFrame(rows)
print(FWD.pivot_table(index="detector", columns="block", values="TPR@FAR1%").round(3).to_string())
print(FWD.pivot_table(index="detector", columns="block", values="ROC").round(3).to_string())
SEL_TABLE = FWD.groupby("detector")[["TPR@FAR1%", "AP_lift", "ROC"]].mean().sort_values(["TPR@FAR1%", "AP_lift"], ascending=False)
print(SEL_TABLE.round(3).to_string())
SELECTED = SEL_TABLE.index[0]
print("\n선택된 이상 탐지기 (규칙 4):", SELECTED)
""")

md("""## 2. 최종 학습: 학습 구간 정상으로 맞추고, 검증 구간 정상으로 기준을 정함""")
code(r"""
t = time.time()
SC = all_scores(tr_n, tr_n)
X = DYN.to_numpy(float)
sup = ea.fit_supervised(X[tr], y[tr])
SC["E2-SUP"] = sup.predict_proba(X)[:, 1]
print(f"fit+score {time.time()-t:.0f}s")

THR = {}
for k, s in SC.items():
    if k == "E2-SUP":
        THR[k] = ea.threshold_macro_f1(y[va], s[va], 0.05)          # 레포 E2 규칙 그대로
    else:
        THR[k] = ea.threshold_at_far(s[va_n], 0.01)                  # 검증 정상 99% 분위수
THR05 = {k: (ea.threshold_at_far(s[va_n], 0.005) if k != "E2-SUP" else THR[k]) for k, s in SC.items()}
print("기준값:", {k: round(v, 4) for k, v in THR.items()})

# HYBRID: E2-SUP 경보 또는 선택된 이상 탐지기 경보. 두 점수를 각자 기준으로 나눈 뒤 최댓값 → 기준 1.0
def hybrid(thr):
    return np.maximum(SC["E2-SUP"] / THR["E2-SUP"], SC[SELECTED] / thr[SELECTED])
SC["HYBRID"] = hybrid(THR); THR["HYBRID"] = 1.0
SC05 = dict(SC); SC05["HYBRID"] = hybrid(THR05); THR05["HYBRID"] = 1.0
""")

md("""## 3. 검증 구간 결과 (기준을 정한 구간이라 오경보율은 목표와 거의 같게 나옴)""")
code(r"""
def table(idx, scores, thrs):
    return pd.DataFrame({k: ea.evaluate(y[idx], s[idx], thrs[k]) for k, s in scores.items()}).T
VAL = table(va, SC, THR)
print(VAL[["recall", "FAR", "precision", "AP", "ROC_AUC", "episodes_ge10", "episodes_hit", "delay_median_s", "false_alarm_bursts"]].round(4).to_string())
""")

md("""## 4. 시험 구간 결과 (한 번만 보고, 기준·탐지기를 바꾸지 않음)
레포 E2 저장 결과: 재현율 0.0721, 오경보율 0.00089, AP 0.484, ROC 0.760. `E2-SUP`는 그 재현이라 숫자가 조금 다를 수 있습니다.""")
code(r"""
TEST = table(te, SC, THR)
TEST05 = table(te, SC05, THR05)
cols = ["recall", "FAR", "precision", "AP", "ROC_AUC", "episodes_ge10", "episodes_hit", "delay_median_s", "false_alarm_bursts"]
print("[목표 오경보율 1%]"); print(TEST[cols].round(4).to_string())
print("\n[목표 오경보율 0.5%]"); print(TEST05[cols].round(4).to_string())
print("\n시험 구간 공격 구간별 (10초 이상): 구간 중 경보 비율 %, 첫 경보까지 초")
ET = ea.episode_table(y[te], {k: s[te] for k, s in SC.items()}, THR, offset=int(te[0]))
print(ET.to_string(index=False))
""")

md("""## 5. 민감도: 학습 정상 행을 정답 없이 고르면? (현실 조건)
현장에서는 "학습 기간에 공격이 섞여 있었는지" 모릅니다. 선택된 탐지기를 **학습 구간 전체 행(공격 7.6% 포함)**으로 맞췄을 때 얼마나 나빠지는지 봅니다.""")
code(r"""
if SELECTED.startswith("REL"):
    rel = ea.fit_relations(D, tr)
    s = ea.combine_max(ea.relation_scores(D, rel, adaptive_window=3600 if SELECTED == "REL-adaptive" else None), tr)
elif SELECTED == "IForest":
    s = ea.score_iforest(ea.fit_iforest(X[tr]), X)
else:
    s = ea.Autoencoder().fit(X[tr]).score(X)
thr_c = ea.threshold_at_far(s[va_n], 0.01)
print(pd.DataFrame({f"{SELECTED} (정상만)": ea.evaluate(y[te], SC[SELECTED][te], THR[SELECTED]),
                    f"{SELECTED} (오염 포함)": ea.evaluate(y[te], s[te], thr_c)}).T[cols].round(4).to_string())
""")

md("## 6. 그림: 시험 구간 점수와 공격 구간")
code(r"""
fig, axes = plt.subplots(3, 1, figsize=(15, 7), sharex=True)
xs = np.arange(len(te))
for ax, k in zip(axes, ["E2-SUP", SELECTED, "HYBRID"]):
    s = SC[k][te] / THR[k]
    ax.plot(xs, np.clip(s, 0, 5), lw=0.5); ax.axhline(1, color="r", lw=0.8)
    ax.fill_between(xs, 0, 5, where=y[te] == 1, color="orange", alpha=0.25, step="mid")
    ax.set_ylabel(k + "\n(score/thr)"); ax.set_ylim(0, 5)
axes[-1].set_xlabel("test row (1 row = 1 s), orange = attack label"); plt.tight_layout(); plt.show()
""")

md("## 7. 저장")
code(r"""
FWD.to_csv("e2_anomaly_forward.csv", index=False)
VAL.to_csv("e2_anomaly_validation.csv"); TEST.to_csv("e2_anomaly_test_far1.csv"); TEST05.to_csv("e2_anomaly_test_far05.csv")
ET.to_csv("e2_anomaly_test_episodes.csv", index=False)
json.dump({"selected": SELECTED, "thresholds_far1": THR, "thresholds_far05": THR05, "seed": ea.SEED,
           "split_rows": {k: [int(v[0]), int(v[-1])] for k, v in SP.items()}}, open("e2_anomaly_meta.json", "w"), indent=2)
print("저장 완료. 결과 CSV 5개와 meta json을 내려받아 공유하세요.")
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}, "colab": {"provenance": []}},
      "nbformat": 4, "nbformat_minor": 5}
out = HERE / "E2_anomaly.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", out, len(cells), "cells")
