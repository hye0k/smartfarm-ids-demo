# E2 설비 HIDS — 논문에서 무엇을 바꿨나

이 문서는 데모에 연결한 독립 LightGBM 설비 관측 경로다. 팀원이 전달한 HistGradientBoosting 원본과 구분하며, 담당 인원을 재배정하지 않는다.

## 원본과 우리 입력

Smart-Farm-IDS CSV는16개 컬럼이다. Timestamp와 정답 Class를 모델 입력에서 제외하고 센서11개·구동기3개를 원본 관측으로 사용한다. 원본 측정값을 모델 예측에 맞춰 수정하지 않았다.

| 종류 | 원본 컬럼 |
| --- | --- |
| 센서11개 | WaterLevel, WaterTemperature, Ec, Tds, LightIntensity, Humidity, Temperature, HeatIndex, AirQuality, SoilHumidity1, SoilHumidity2 |
| 구동기3개 | WaterPumpToTank, WaterPumpFromTank, Light |
| 제외2개 | Timestamp: 시각 자체를 탐지 피처로 넣지 않음. Class: 정답이며 입력에서 제외 |

## 원 논문과 다른 점

| 항목 | Smart-Farm-IDS 원 논문 | 우리 최종 설비 모델 |
| --- | --- | --- |
| 중심 질문 | 중요한 피처를 어떻게 선택해 ANN의 탐지 성능·계산 비용을 개선할까 | 센서·구동기가 최근에 어떻게 변했는지로 정상/공격을 구분할 수 있을까 |
| 입력 구성 | CS·MI·MAD를 결합하는 피처 선택 방법, 비교에서20개 중5개를 선택 | 센서 변화량·최근 기준과의 차이·구동기 상태 및 변경 횟수로 재구성 |
| 모델 | Shallow ANN·Deep ANN 비교 | RF·XGBoost·LightGBM 비교 후 LightGBM 선택 |
| 시제품에서의 사용 | 논문의 이상 탐지·계산 비용 평가 | 개별 로그·점수·경보를 NIDS/호스트 결과와 함께 조회하고 보고서로 출력 |

논문의20개 피처와 우리 원본14개 컬럼은 전처리 단계가 다른 숫자다. 20→14로 단순 축소했다거나 동일 입력에서 알고리즘만 비교했다고 설명하지 않는다. 논문보다 탐지 성능·속도가 개선됐다는 비교도 입증하지 않았다.

## 최근 변화를 입력으로 만드는 방법

| 사용하는 정보 | 계산 방식 | 의미 |
| --- | --- | --- |
| 센서 변화량33개 | 센서11개 × 1·5·30개 관측 전과의 차이 | 값이 최근 얼마나 변했는가 |
| 센서 기준 대비 차이11개 | 현재 값 − 직전30개 관측 중앙값 | 최근 평소 수준에서 얼마나 벗어났는가 |
| 구동기 변경 횟수3개 | 최근30번 전이에서 상태가 바뀐 횟수 | 펌프·조명이 얼마나 자주 전환됐는가 |
| 구동기 현재 상태3개 | 현재 펌프2개·조명 상태 | 현재 작동 상태가 무엇인가 |

총50개의 변환 컬럼을 만들고 구동기 범주를 원핫 인코딩하여 최종53개의 숫자를 넣는다. 센서 절대값은 최종 dynamic 표현에 직접 넣지 않고 변화량·기준과의 차이로 바꾼다. 구동기 현재 상태는 유지한다. 원본 필수값은 계산을 위해 여전히 모두 필요하다.

예를 들어 수위20이라는 값만 보는 대신, 최근 수위가 얼마나 달라졌고 펌프 상태가 몇 번 바뀌었는지를 입력으로 만든 것이다. 이것이 값이 변한 이유나 공격 원인을 설명한다는 뜻은 아니다.

## 평가·출력·한계

- 원본 Timestamp에서 역행·도약2건을 확인했다. 시각을 복원했다고 가정하지 않고 원본 파일 순서를 유지했다. 창의1·5·30은 확인된 초 단위가 아니라 관측 개수다.
- 파일 순서로 학습/검증/시험을 나누고 경계60개 관측을 제외했다. 미래 관측을 사용하지 않았다.
- 검증에서 정상 오경보율5% 이하 조건의 Macro-F1로 LightGBM과 기준을 선택했다. 고정 시험34,500건: 정확도88.89%, 정밀도91.64%, 공격 재현율7.21%.
- 모두 정상으로 예측해도 정확도88.11%인 시험 구간이다. 공격 누락이 많아 현재 모델이 현장 운영에 충분하다고 주장하지 않는다.
- 정답은 Normal/Attack뿐이다. **고장 라벨은 없고 정상/고장/공격 원인을 구분하지 않는다.** 고장 코드를 입력으로 추가한 모델도 아니다.
- 같은 장치·수집열의 연속31개 관측이 있어야 계산한다. 앞30개나 필수 입력 오류는 점수null·보류다. 다른 장치 이력을 섞거나 누락을 임의0으로 채우지 않는다.

## 입력·코드·결과 위치

- 웹 입력: 관측 JSON의 `equipment` 객체에 원본14개 필드를 전달한다. 입력 순서를 수집 순서로 간주하며 파일별 문맥을 다시 시작한다.
- [학습·설명 노트북](../../research/hids_independent/E2_final.ipynb)
- [입력 정책·모델 체크섬](../../reports/hids/20261208_independent/E2/policy.json)
- [변화량 계산 코드](../../research/hids_independent/experiment.py)
- [최종 결과·한계](../../reports/hids/20261208_independent/README.md)

원 연구: Kadir Ileri (2025), [A hybrid feature selection method for anomaly detection using shallow and deep ANN classifiers in smart farming](https://journals.sagepub.com/doi/10.1177/18761364251359885). [저자 데이터 저장소](https://github.com/kadirileri/Smart-Farm-IDS), CC BY4.0.

## 저장 전처리와 모델 설정

학습 구간에서 수치 중앙값 대체·표준화, 범주 최빈값 대체·원핫 인코딩을 맞추고 검증·시험에는 저장한 변환을 적용합니다. 웹은 필수 원본 값이 없으면 보류하므로 결측 대체 기능을 입력 생성 허가로 쓰지 않습니다. LightGBM 설정은300 trees, num_leaves15, max_depth6, min_child_samples40, learning_rate0.05, reg_lambda10, class_weight=balanced, random_state42입니다. [최종 학습 코드](../../research/hids_independent/final_three_models.py).

[전체 성능·혼동행렬](../RESULTS.md) · [원본과 논문 출처](../REFERENCES.md) · [웹 실행](../RECORD_ANALYSIS_APP.md).
