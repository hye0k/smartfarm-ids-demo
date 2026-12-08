# 무건경민 모델 묶음: 호스트 IDS + 설비 IDS (2026-12-08)

이 폴더는 **팀원이 전달한 HIDS 원본 연구·모델을 보존하는 폴더**입니다.

**요약:** 당시 입력·환경·평가 방법을 확인합니다. 현재 웹의 독립 LightGBM과 구분합니다.

게이트웨이→설비 연결 분석 실험에서 고른 **최종 모델 2개**입니다. 두 모델 모두 Google Colab에서 전체 데이터로 학습했습니다.

| 파일 | 내용 |
|---|---|
| `host_ids.joblib` (1.2 MB) | 호스트 IDS: 오토인코더 + 랜덤포레스트 섞기(ens_mean). 게이트웨이 프로세스 기록으로 침입 의심 판정 |
| `farm_ids.joblib` (0.2 MB) | 설비 IDS: 그래디언트 부스팅(HistGradientBoosting). 센서·구동기 값으로 공격 의심 판정 |
| `model_card.json` | 구성, 임계값, 피처 목록, 교차 검증 성능, 학습 환경 |
| `predict.py` | 바로 돌려 보는 예측 스크립트 |
| `src/` | 모델 클래스와 피처 코드. joblib을 불러올 때 필요합니다 |
| `requirements.txt` | 학습 때와 같은 라이브러리 버전. **scikit-learn은 꼭 1.6.1**이어야 joblib이 열립니다 |

## 실행
```powershell
python -m pip install -r requirements.txt
python predict.py host Train_Test_Linux_process.csv
python predict.py farm Smart-Farm-IDS.csv
```
- 결과는 `<입력이름>_host_pred.csv` 또는 `_farm_pred.csv`로 저장됩니다. 행마다 `score`(클수록 공격 의심)와 `alert`(1 = 공격 의심)가 들어 있습니다.
- 파이썬에서 직접 쓰려면 아래처럼 합니다.
  ```python
  import sys, joblib; sys.path.insert(0, "src")
  host = joblib.load("host_ids.joblib")
  alert = host.predict(df)
  ```

## 입력 형식
- **호스트 IDS:** TON_IoT Linux process 형식 표입니다. 피처 22개를 씁니다.
  - 숫자 열: TRUN, TSLPI, TSLPU, NICE, PRI, CPUNR, EXC, CPU
  - 범주 열(원-핫): POLI, Status, State
  - CMD·PID 같은 식별자와 라벨 열은 있어도 쓰지 않습니다.
  - 필요한 열이 없으면 오류를 냅니다. 빈 열을 0으로 채워 넣지 않습니다.
- **설비 IDS:** Smart-Farm-IDS 형식이고, **1초 간격으로 시간 순서대로 이어진 표**여야 합니다.
  - 센서 11개: WaterLevel, WaterTemperature, Ec, Tds, LightIntensity, Humidity, Temperature, HeatIndex, AirQuality, SoilHumidity1, SoilHumidity2
  - 구동기 3개: WaterPumpToTank, WaterPumpFromTank, Light
  - 이동창 피처(10초·60초·5분)를 쓰므로 표 앞쪽 몇 분은 예열 구간입니다.

## 성능 (교차 검증, 저장 모델 자체가 아니라 같은 구성의 평가 결과)
| | 평가 방식 | 재현율 | 실제 오경보 | 공격 1% 가정 정밀도 | 비고 |
|---|---|---|---|---|---|
| 호스트 IDS | 같은 프로그램(CMD)을 학습·시험에 나누지 않는 5겹 × 시드 6개 | 0.35~0.47 | 4~9% | 0.53~0.72 | 처음 보는 공격 유형 재현율 0.36 |
| 설비 IDS | 과거로만 학습하는 Forward 블록 7번 × 시드 3~6개 | 약 0.45 | 시간당 13~23건 | — | ROC 0.70~0.72, 10초+ 공격 구간 60% 탐지 |

- **임계값:**
  - 호스트 IDS: 검증 데이터에서 "공격이 1%라고 가정했을 때 F1이 가장 높은 값"(0.9147)
  - 설비 IDS: 검증 구간(마지막 6시간) F1 최대(0.5095)
  - 두 임계값 모두 시험 데이터를 보지 않고 정했습니다.
- 숫자가 범위로 적힌 이유는 시드에 따라 결과가 흔들리기 때문입니다.

## 꼭 알아야 할 한계
1. **팀 웹 데모의 HIDS 규약(X-IIoTID 30피처, 19개 클래스)과는 데이터가 다릅니다.** 이 모델은 TON_IoT 프로세스 기록용 이진 모델(정상/공격)입니다. 웹 데모에 연결하려면 별도 어댑터가 필요합니다.
2. **호스트 데이터는 라벨 겹침이 큽니다.** 정상 행의 71%가 공격으로 표시된 행과 피처까지 똑같습니다. 그래서 성능에 구조적인 상한이 있습니다.
3. **새 프로그램을 설치한 환경**에서는 호스트 IDS 오경보가 늘어납니다. 재학습하거나 허용 목록에 등록해야 합니다.
4. **설비 IDS는 시간대가 바뀌면 흔들립니다.** 7개 시간대 중 1~2개에서 ROC가 0.6 아래로 떨어졌습니다.
5. 저장 모델은 전체 데이터로 학습했기 때문에 따로 시험하지 않았습니다. 성능 근거는 위 교차 검증 값입니다.
6. 이 결과는 결과를 본 뒤 개선한 것(사후)입니다. 다만 어떤 구성을 고를지는 실행 전에 규칙으로 정해 두었고, 새 시드로 확인했습니다.

데이터 출처: TON_IoT(UNSW Canberra), Smart-Farm-IDS(Ileri et al., 2025). 원본 데이터는 이 저장소에 넣지 않았습니다.
