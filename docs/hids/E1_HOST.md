# E1 호스트 HIDS — 원본에서 무엇을 바꿨나

이 문서는 현재 데모에 연결한 독립 LightGBM의 입력·평가·역할을 설명한다. 팀원이 전달한 AE+RF 원본 모델과 구분하며, 기존 담당자 배정을 바꾸는 문서가 아니다.

## 원본과 우리 입력

ToN-IoT Linux process 원본의 값은 바꾸지 않았다. 확보한 CSV의16개 컬럼에서 식별자2개와 정답2개를 제외하고12개를 사용했다.

| 구분 | 컬럼 | 처리 이유 |
| --- | --- | --- |
| 식별 정보 | PID, CMD | 특정 프로세스 번호·프로그램 이름을 외우는 입력으로 사용하지 않음. CMD는 데이터 분할의 그룹에만 사용 |
| 정답 정보 | label, type | 정상/공격 및 공격 이름이므로 모델 입력에서 제외 |
| 모델 입력12개 | TRUN, TSLPI, TSLPU, POLI, NICE, PRI, RTPR, CPUNR, Status, EXC, State, CPU | 프로세스 활동·실행 우선순위·상태·CPU 등의 내부 관측 |

따라서 중요도 실험으로 최적12개를 골랐다는 뜻이 아니다. **식별자·정답을 제외한 입력 구성**이다. 범주형 POLI·Status·State를 원핫 인코딩하면12개 컬럼은 모델의23개 숫자 입력이 된다. 원본에 없는 피처를 새로 수집한 것은 아니다.

## 기존 연구·팀 구현과 구분

| 비교 대상 | 내용 | 우리 작업 |
| --- | --- | --- |
| ToN-IoT Linux 원 연구 | Linux 디스크·메모리·프로세스 등의 자료 수집과 보안 분석 평가 | 공개 process CSV에 범위를 한정해 별도 학습·검증·시험 |
| 팀 전달 구현 | 정상 기반 Autoencoder와 Random Forest의 점수를 결합한 AE+RF | RF·XGBoost·LightGBM을 비교하고 검증 결과로 LightGBM 선택 |
| 사용 방식 | 각 원 연구/팀의 평가 설정 | 프로세스 관측 → 개별 경보·보류 → 다른 IDS와 나란히 조회 → 보고서·PDF |

원 논문 자체가 AE+RF를 제안했다고 서술하지 않는다. AE+RF는 별도로 전달받은 팀 구현이다. 기존 연구보다 성능이 높거나 이 방식이 최초임을 입증하지 않았다.

## 평가와 현재 역할

- CMD 그룹이 학습·검증·시험에 겹치지 않도록 분리했다. 이 방식은 팀 구현과도 공통이며 독자적인 발명으로 주장하지 않는다.
- 검증에서 정상 오경보율5% 이하 조건의 Macro-F1로 모델·경보 기준을 고정한 뒤 시험했다. 시험 후 추가 조정은 하지 않았다.
- 고정 시험13,412건: 정확도74.92%, 정밀도99.62%, 공격 재현율64.19%.
- 출력은 정상/공격 이진 판정에 사용하는 점수다. 공격 유형은 null이며 로그인 성공·파일 변경·센서 고장 원인을 판별하지 않는다.
- Linux 프로세스 기록을 제공하는 제어기·게이트웨이·서버가 적용 후보이다. 모든 센서가 이 입력을 제공한다고 가정하지 않으며 실제 스마트팜 호스트 성능은 검증 전이다.

CMD를 분리했어도 시험 행의95.44%는 학습에도 동일한 입력 조합이 있었다. 새 장치·프로그램 일반화나 누수 완전 제거를 주장하지 않는다. 확보 CSV는 제3자 미러이며 공식/팀 사용본과 바이트 동일성도 미확인이다.

## 입력·코드·결과 위치

- 웹 입력: 관측 JSON의 `hids` 객체에 위12개 컬럼을 전달한다. 필수 값이 없으면 점수null·보류다.
- [학습·설명 노트북](../../research/hids_independent/E1_final.ipynb)
- [입력 정책·모델 체크섬](../../reports/hids/20261208_independent/E1/policy.json)
- [최종 결과와 한계](../../reports/hids/20261208_independent/README.md)
- [웹 실행 안내](../RECORD_ANALYSIS_APP.md)

원 연구: [Data Analytics-enabled Intrusion Detection: Evaluations of ToN_IoT Linux Datasets](https://arxiv.org/abs/2010.08521). [공식 데이터 설명](https://research.unsw.edu.au/projects/toniot-datasets) · [확보한 공개 미러](https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets).

## 저장 전처리와 모델 설정

학습 구간에서 수치 중앙값 대체·표준화, 범주 최빈값 대체·원핫 인코딩을 맞추고 검증·시험에는 저장한 변환을 적용합니다. 웹은 필수 원본 값이 없으면 보류하므로 결측 대체 기능을 입력 생성 허가로 쓰지 않습니다. LightGBM 설정은300 trees, num_leaves15, max_depth6, min_child_samples40, learning_rate0.05, reg_lambda10, class_weight=balanced, random_state42입니다. [최종 학습 코드](../../research/hids_independent/final_three_models.py).

[전체 성능·혼동행렬](../RESULTS.md) · [원본과 논문 출처](../REFERENCES.md) · [웹 실행](../RECORD_ANALYSIS_APP.md).
