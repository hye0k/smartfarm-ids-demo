# E2 HYBRID-PR — 설비 HIDS 개선안 (탐색적)

**요약:** 기존 E2(lgbm_dynamic, 지도학습)에 **정상 관계 점수(REL-PR)**를 더한 개선안입니다. 연구 원본은 보존하며 현재 웹 데모는 이 저장 후보를 HYBRID-PR 탐색 시제품으로 실행합니다. 결과와 한계는 [평가 기록](../../reports/20261210_hybrid_pr/README.md)에 있습니다.

## 무엇을 더했나
| 이름 | 내용 |
|---|---|
| E2-SUP | 기존 레포 E2(lgbm_dynamic, 기준 0.8647)를 그대로 재현 |
| REL-PR | 센서 관계식 5개를 **정상 행만으로** 학습하고, 관계가 깨진 정도를 점수로 씀. 관계마다 기준값을 따로 둠 |
| **HYBRID-PR** | E2-SUP 경보 **또는** REL-PR 경보 |

관계식 5개: 열지수~온도·습도(2차식), TDS~EC, 토양습도1~토양습도2, 수온~기온, EC~수위.

REL-PR 점수 계산:
1. 관계식 잔차(실제 값 − 예측 값)
2. 직전 3,600행(1시간) 잔차 중앙값을 뺌 (운전 상태가 바뀌어도 따라가기 위해)
3. 정상 잔차의 MAD로 나누고 10행 평균
4. 학습 정상 99% 분위로 나눈 뒤, 관계마다 검증 정상 점수의 (1 − 1%/5) 분위 기준값으로 나눔
5. 관계 하나라도 1 이상이면 경보

## 파일
| 파일 | 내용 |
|---|---|
| `e2_anomaly.py` | 분할(레포 E2와 동일), dynamic 피처, 관계 점수, 평가 함수 |
| `build_notebook_e2_anomaly.py` → `E2_anomaly.ipynb` | 정상 기반 이상 탐지기 비교, HYBRID 시험 평가 (Colab) |
| `e2_mitm_hybrid.py` | HYBRID / HYBRID-PR 모델과 합성 MITM 변조 실험 코드 |
| `build_notebook_e2_mitm_hybrid.py` → `E2_mitm_hybrid.ipynb` | 합성 MITM 변조 20종 실험 (Colab) |
| `export_rel_pr.py` | REL-PR 파라미터를 JSON으로 내보내고, JSON만으로 점수를 다시 계산 |

## 재현
- Colab: 노트북을 열고 "모두 실행"하면 CSV를 저자 GitHub에서 받습니다. CPU로 충분합니다.
- 파라미터: `python export_rel_pr.py Smart-Farm-IDS.csv ../../reports/20261210_hybrid_pr/rel_pr_params.json`
  - JSON만으로 다시 계산한 시험 결과(TP 1,868 / FP 25 / FN 2,235 / TN 30,372)가 Colab 결과와 같습니다.

## 주의
- **탐색적 결과입니다.** 관계 점수 설계 전에 시험 구간을 들여다봤고, 관계별 기준(PR)은 MITM 스모크 테스트에서 원래 HYBRID의 약점을 본 뒤 추가한 사후 변형입니다. 개발 구간 전진 검증으로 다시 고르지 않았습니다.
- 현재 웹은 `WEB/dist/hids-models/E2-hybrid.json`과 `e2-hybrid-runtime.js`로 연결했습니다. 원 코드의 900개 이전 학습 중심값 대체를 유지하고 직전 최대3600관측·10관측 평활을 계산합니다. 관측 주기를 검증 없이 1시간으로 간주하지 않습니다.

## main 반영 상태

이 폴더는 탐색 연구로 main에 보존합니다. 현재 웹은 기존 E2 LightGBM과 REL-PR을 OR로 결합해 실행하며, NIDS·호스트·설비의 개별 결과를 유지합니다. [저장 파라미터 재생 점검](../../reports/20261210_hybrid_pr/integration_review.json)에서 REL-PR 혼동행렬이 일치했습니다. HYBRID 재학습이나 합성 MITM 전체 재실행은 하지 않았습니다.

재현 명령의 상대 경로는 **이 폴더에서 실행하는 기준**입니다. Python·NumPy·pandas가 필요하고, 지도학습·다른 후보를 다시 학습하는 노트북에는 별도 의존성이 필요합니다. 이미 확인한 시험으로 추가 튜닝하기 위해 실행하지 않습니다.

관측 창은 행 개수입니다. JSON의 문맥 요구 3,600행과 현재 코드의 시작 대체 동작이 달라 서비스 연결 전에 정책을 정해야 합니다. 데이터의 시각 불연속, 사후 설계, 합성 조건과 고장 혼동 한계는 [평가 기록의 main 반영 점검](../../reports/20261210_hybrid_pr/README.md)을 함께 읽습니다.
