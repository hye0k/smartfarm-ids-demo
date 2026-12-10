"""E2_mitm_hybrid.ipynb 생성기: E2f 합성 MITM 변조를 HYBRID에 넣어 보기. 사용법: python build_notebook_e2_mitm_hybrid.py"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent
MODULES = ["e2_anomaly.py", "e2_mitm_hybrid.py"]
cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(keepends=True)})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": s.strip("\n").splitlines(keepends=True)})


md(r"""
# E2 HYBRID — 합성 MITM 센서 변조를 잡는가

**합성 실험입니다. 실제 MITM 탐지율이 아닙니다.** 데이터에 MITM 라벨이 없어서, MITM이 장치와 서버 사이에서 센서 값을 바꾸는 상황을 시험 구간의 정상 부분에 직접 넣습니다.

- **질문:** 네트워크 IDS·호스트 IDS가 잘 못 잡는 MITM이 센서 값을 바꾸면, 설비 IDS **HYBRID**(E2-SUP 또는 REL-adaptive)가 잡는가?
- **변조 조건:** 12/09 E2f 실험(`gw_sensor_chain/results/2026-12-09_e2f_mitm_tamper.md`)과 같은 20개 조건.
- **가정:** MITM은 센서 값만 바꿉니다. 장치가 계산해 보내는 값(열지수)과 구동기 상태는 그대로입니다. **열지수를 장치가 직접 계산하는지는 확인하지 못했습니다(한계).**

| 탐지기 | 내용 |
|---|---|
| E2-SUP | 레포 E2 지도학습 재현 (기준 0.8647) |
| REL-adaptive | 정상 관계 점수, 직전 1시간 기준 (기준 = 검증 정상 99% 분위) |
| **HYBRID (주)** | E2-SUP 또는 REL-adaptive — E2_anomaly.ipynb와 똑같은 모델·기준 |
| FREEZE | 값 고정 규칙 (E2f D3와 같은 규칙, 학습·검증 정상으로 감시 센서와 길이 L 결정) |
| HYBRID+FREEZE | HYBRID 또는 FREEZE (보조) |
| REL-PR / HYBRID-PR | **사후 변형.** 관계마다 따로 기준값 (아래 설명) |

### 사후 변형 REL-PR / HYBRID-PR (로컬 스모크 테스트 뒤 추가)
로컬 스모크 테스트에서 HYBRID가 온도 0.5℃ 변조를 못 잡았습니다. 원인은 기준값입니다.
- HYBRID의 관계 기준값 424.6은 관계 5개 중 최댓값의 검증 정상 99% 분위입니다.
- 그런데 검증 구간에서 **TDS-EC 관계가 크게 밀려서** 이 값이 생겼습니다. 다른 관계의 검증 정상 99%는 1.2~6.4입니다.
- 그래서 HYBRID의 관계 점수는 관계가 평소의 수백 배 깨져야 울립니다. 열지수 25→31, TDS 324→883 같은 큰 변조만 잡힙니다.

REL-PR은 **관계마다 따로** 기준값을 둡니다. 관계 k의 기준은 검증 정상 점수의 (1 − 1%/5) 분위입니다. HYBRID-PR = E2-SUP 또는 REL-PR입니다.
**본 판단은 원래 HYBRID로 합니다.** REL-PR/HYBRID-PR은 스모크 테스트 결과를 본 뒤 만든 변형이라 별도로 표시하고, 실제 시험 공격에서의 재현율·오경보율도 함께 보고합니다.

## 미리 정한 규칙 (결과를 보고 바꾸지 않음)
1. **모델·기준값:** E2_anomaly.ipynb와 같은 분할·학습·기준. 재현 확인(기준값, 시험 재현율 0.5194)이 맞지 않으면 멈춥니다.
2. **변조 위치:** 시험 구간(행 138,300~172,799)에서 시드 801·802·803마다 최대 20곳, 길이 600초.
   - [시작−300초, 끝+300초]와 재전송 원본(1시간 전 600초)이 모두 정상인 곳만 고릅니다. 시작점 간격은 900초 이상입니다.
   - E2f와 분할이 달라서 위치는 E2f와 다릅니다.
3. **사건 하나씩 따로:** 사건마다 [시작−3,720초, 끝+60초] 조각만 잘라 점수를 계산합니다. 1시간 기준이 다른 사건의 변조에 끌려가지 않게 하기 위해서입니다.
4. **지표:**
   - 탐지: [시작, 끝+60초] 안에 경보가 하나라도 있으면 탐지입니다.
   - 우연 탐지: 같은 조각을 변조 없이 돌렸을 때의 탐지율입니다. **순수 탐지 = 탐지 − 우연 탐지.**
   - 첫 경보까지 걸린 초(중앙값), 변조 600초 중 경보가 켜진 비율(커버리지)도 함께 봅니다.
   - 시간당 오경보: 변조 없는 시험 정상 행 중 실제 공격 ±300초를 뺀 행에서, 60초 안에 이어진 경보를 하나로 묶어 셉니다.
5. **판단 (HYBRID, 시드 평균, E2f와 같은 기준):**
   - 시간당 오경보 ≤ 2일 때만 판단합니다.
   - 순수 탐지 ≥ 0.5이면 "잡을 수 있다"고 씁니다. 대상은 온도 0.5℃, TDS 10, 단일 센서 재전송 3개 평균, 값 고정(EC·습도 평균)입니다.
   - 대조군(전체 재전송)이 0.5 이상이면 "조각 경계만 잡는 것일 수 있다"고 표시합니다.
   - 고장 조건은 보고만 합니다.

## 정직하게 밝혀 둘 점
- HYBRID는 시험 구간을 들여다본 뒤 설계한 모델입니다(E2_anomaly 결과 참고). 다만 이 실험의 변조는 새로 넣는 값이라 그 영향은 작습니다.
- 변조 크기(0.5℃, TDS 10)는 E2f와 맞추려고 그대로 씁니다.

**런타임:** Colab CPU 약 5~15분.
""")

code(r"""
!pip -q install lightgbm
import os, time, json, warnings, urllib.request, importlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 300)
URL = "https://raw.githubusercontent.com/kadirileri/Smart-Farm-IDS/main/Smart-Farm-IDS.csv"
CSV = "Smart-Farm-IDS.csv"
if not os.path.exists(CSV):
    urllib.request.urlretrieve(URL, CSV)
""")

for name in MODULES:
    code(f"%%writefile {name}\n" + (HERE / name).read_text(encoding="utf-8"))

md("## 1. HYBRID 만들기 (E2_anomaly.ipynb와 같은 모델·기준) + 재현 확인")
code(r"""
import e2_anomaly as ea, e2_mitm_hybrid as mh
importlib.reload(ea); importlib.reload(mh)
D, y = ea.load(CSV)
SP = ea.split_indices(len(D))
tr, va, te = SP["train"], SP["validation"], SP["test"]
assert (y[tr].sum(), y[va].sum(), y[te].sum()) == (7903, 4542, 4103), "레포 E2 분할과 달라짐"
t = time.time()
M = mh.HybridModel(D, y, SP)
print(f"학습 {time.time()-t:.0f}초")
print("기준값  E2-SUP", round(M.thr_sup, 6), " REL-adaptive", round(M.thr_rel, 2))
print("FREEZE 감시 센서", M.flat_cols, " 기준 길이 L =", M.L, "초")
print("REL-PR 관계별 기준값:", dict(zip(M.rel_names, np.round(M.thr_k, 2))))

HY = np.maximum(M.full["E2-SUP"], M.full["REL-adaptive"])
HY_PR = np.maximum(M.full["E2-SUP"], M.full["REL-PR"])
chk = pd.DataFrame({k: ea.evaluate(y[te], s[te], 1.0) for k, s in
                    {"E2-SUP": M.full["E2-SUP"], "REL-adaptive": M.full["REL-adaptive"], "HYBRID": HY,
                     "REL-PR (사후)": M.full["REL-PR"], "HYBRID-PR (사후)": HY_PR}.items()}).T
print(chk[["recall", "FAR", "precision", "TP", "FP", "FN", "TN", "episodes_hit"]].round(4).to_string())
assert abs(M.thr_sup - 0.8646740600386619) < 1e-3, "E2-SUP 기준값이 레포와 다름"
assert abs(M.thr_rel - 424.60) / 424.60 < 0.01, "REL-adaptive 기준값이 E2_anomaly와 다름"
assert abs(chk.loc["HYBRID", "recall"] - 0.5194) < 0.003, "HYBRID 시험 재현율이 E2_anomaly와 다름"
print("재현 확인 통과: E2_anomaly.ipynb의 HYBRID와 같은 모델입니다.")
print("(REL-PR/HYBRID-PR 줄은 사후 변형을 실제 시험 공격에 적용한 결과입니다. 오경보율이 HYBRID보다 얼마나 늘었는지 꼭 같이 보세요.)")
""")

md("""## 2. 변조 넣기 → 탐지 (시드 801~803, 사건 하나씩)""")
code(r"""
LO, HI = int(te[0]), int(te[-1]) + 1
t = time.time()
EV, POS = mh.run(D, y, M, LO, HI)
print(f"{time.time()-t:.0f}초,  사건 기록 {len(EV)}행")
print(POS.groupby("seed").size().rename("변조 위치 수").to_string())
""")

md("""## 3. 시간당 오경보 (변조 없는 시험 정상 구간)""")
code(r"""
FULL_AL = {"E2-SUP": M.full["E2-SUP"] >= 1, "REL-adaptive": M.full["REL-adaptive"] >= 1, "HYBRID": HY >= 1}
FULL_AL["FREEZE"] = M.freeze(D)
FULL_AL["HYBRID+FREEZE"] = FULL_AL["HYBRID"] | FULL_AL["FREEZE"]
FULL_AL["REL-PR"] = M.full["REL-PR"] >= 1; FULL_AL["HYBRID-PR"] = HY_PR >= 1
FA = []
for k in mh.DETECTORS:
    r, n, h = mh.fa_per_hour(FULL_AL[k], y, LO, HI)
    FA.append({"detector": k, "FA_per_h": r, "bursts": n, "clean_hours": h})
FA = pd.DataFrame(FA)
print(FA.round(3).to_string(index=False))
""")

md("""## 4. 조건별 결과 (시드 3개 평균)
- `net` = 순수 탐지(탐지 − 우연 탐지), `delay_med_s` = 첫 경보까지 초, `coverage` = 변조 600초 중 경보 비율.
- 마지막 열은 12/09 E2f의 D13(관계 + 값 고정) 순수 탐지입니다. **분할·위치·우연 탐지 기준이 달라서 참고용**입니다.""")
code(r"""
SUM = mh.summarize(EV)
E2F_D13 = {"temp_off_0.2": .717, "temp_off_0.5": .717, "temp_off_1.0": .717, "temp_off_2.0": .717,
           "tds_off_2": 0, "tds_off_5": 0, "tds_off_10": .717, "tds_off_30": .717,
           "freeze_Ec": .717, "freeze_Humidity": .717, "freeze_Temperature": .417, "freeze_WaterLevel": 0,
           "replay_Temperature": .633, "replay_Humidity": .683, "replay_Tds": .217, "replay_all": .117,
           "temp_consistent_1.0": .717, "drift_Temperature": .717, "drift_Ec": 0, "spike_Temperature": 0}
NET = SUM.pivot_table(index=["condition"], columns="detector", values="net")[mh.DETECTORS]
NET = NET.loc[[c for c, *_ in mh.CONDITIONS]]
NET.insert(0, "조건", [mh.CONDITION_KO[c] for c in NET.index])
NET["E2f_D13(참고)"] = [E2F_D13[c] for c in NET.index]
print("[순수 탐지]"); print(NET.round(3).to_string())
H = SUM[SUM.detector == "HYBRID"].set_index("condition")
print("\n[HYBRID 상세]"); print(H[["조건", "group", "detect", "chance", "net", "delay_med_s", "coverage", "net_cov"]].round(3).to_string())
""")

md("## 5. 미리 정한 판단")
code(r"""
J = {k: mh.judge(SUM, FA, main=k) for k in ["HYBRID", "HYBRID+FREEZE", "E2-SUP", "HYBRID-PR"]}
print("HYBRID가 본 판단입니다. HYBRID-PR은 사후 변형이라 참고로만 봅니다.")
print(pd.DataFrame(J).to_string())
""")

md("""## 6. 그림 ① — 사건 하나 확대: "온도를 0.5℃ 바꾸면 몇 초 만에 울리나"
시드 801의 첫 변조 위치에 온도 0.5℃ 오프셋을 넣은 모습입니다. 발표 슬라이드용입니다.""")
code(r"""
sd = 801; s = int(POS[POS.seed == sd].start.iloc[0]); c = mh.CFG
a, b = s - c["ctx"], s + c["ev_len"] + c["tail"]
rng = np.random.default_rng(sd * 1000 + __import__("zlib").crc32(b"temp_off_0.5") % 997)
sign = float(rng.choice([-1.0, 1.0]))
x = mh.inject(D, a, b, s, "offset", {"col": "Temperature", "delta": 0.5}, sign, rng)
al, sc = M.alarms(x, return_scores=True)
v0 = c["ctx"] - 300; v1 = len(x)
t_axis = np.arange(v0, v1) - c["ctx"]
fig, ax = plt.subplots(5, 1, figsize=(13, 10), sharex=True)
ax[0].plot(t_axis, D.Temperature.iloc[a:b].to_numpy()[v0:v1], lw=1, label="original")
ax[0].plot(t_axis, x.Temperature.to_numpy()[v0:v1], lw=1, label=f"tampered ({sign:+.1f} C)"); ax[0].set_ylabel("Temperature"); ax[0].legend(loc="upper left")
ax[1].plot(t_axis, x.HeatIndex.to_numpy()[v0:v1], lw=1, color="gray"); ax[1].set_ylabel("HeatIndex\n(unchanged)")
for i, k in enumerate(["REL-adaptive", "REL-PR", "E2-SUP"]):
    ax[2 + i].plot(t_axis, np.clip(sc[k][v0:v1], 0, 5), lw=1); ax[2 + i].axhline(1, color="r", lw=0.8)
    ax[2 + i].set_ylabel(k + "\n(score/thr)"); ax[2 + i].set_ylim(0, 5)
for axi in ax:
    axi.axvspan(0, c["ev_len"], color="orange", alpha=0.15)
first = np.flatnonzero(al["HYBRID"][c["ctx"]:])
first_pr = np.flatnonzero(al["HYBRID-PR"][c["ctx"]:])
ttl = f"MITM temperature offset {sign:+.1f} C at t=0 (orange = tampered 600 s)"
ttl += f" | HYBRID first alarm {first[0]} s" if len(first) else " | HYBRID no alarm"
ttl += f" | HYBRID-PR first alarm {first_pr[0]} s" if len(first_pr) else " | HYBRID-PR no alarm"
ax[0].set_title(ttl); ax[-1].set_xlabel("seconds from tamper start"); plt.tight_layout(); plt.show()
""")

md("## 7. 그림 ② — 조건별 순수 탐지 (E2-SUP vs HYBRID vs HYBRID-PR(사후))")
code(r"""
P = NET[["E2-SUP", "HYBRID", "HYBRID-PR"]].copy()
fig, ax = plt.subplots(figsize=(11, 8))
yy = np.arange(len(P)); h = 0.27
for i, (k, hatch) in enumerate([("E2-SUP", "//"), ("HYBRID", ""), ("HYBRID-PR", "..")]):
    ax.barh(yy + (i - 1) * h, P[k].to_numpy(), height=h, label=k, hatch=hatch)
ax.set_yticks(yy); ax.set_yticklabels([c for c, *_ in mh.CONDITIONS]); ax.invert_yaxis()
ax.axvline(0.5, color="r", lw=0.8, ls="--"); ax.set_xlabel("net detection (detect - chance)"); ax.legend()
plt.tight_layout(); plt.show()
""")

md("## 8. 저장")
code(r"""
EV.to_csv("e2_mitm_hybrid_events.csv", index=False); SUM.to_csv("e2_mitm_hybrid_summary.csv", index=False)
FA.to_csv("e2_mitm_hybrid_fa.csv", index=False); POS.to_csv("e2_mitm_hybrid_positions.csv", index=False)
json.dump({"thr_sup": M.thr_sup, "thr_rel": M.thr_rel, "flat_cols": M.flat_cols, "L": M.L, "cfg": mh.CFG,
           "judge": {k: {kk: (bool(vv) if isinstance(vv, (bool, np.bool_)) else (float(vv) if isinstance(vv, (int, float, np.floating)) else vv))
                         for kk, vv in v.items()} for k, v in J.items()}},
          open("e2_mitm_hybrid_meta.json", "w"), indent=2, ensure_ascii=False)
print("저장 완료: CSV 4개 + meta json")
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}, "colab": {"provenance": []}},
      "nbformat": 4, "nbformat_minor": 5}
out = HERE / "E2_mitm_hybrid.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", out, len(cells), "cells")
