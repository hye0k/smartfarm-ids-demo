# B PyTorch MLP 개선 실험 기록

## 실험 전에 정한 범위

기준은 `b-nids-torch-20261124-01`이다. 같은 NF train/validation, 13피처, train-only 전처리, 최고 점수 유형이 Normal인지로 판정하는 규칙을 유지한다. test/Farm은 읽지 않는다. 데이터 재분할·threshold 변경·유형 병합·추가 피처는 사용하지 않는다.

1. 02: 클래스 가중치 제거(power 0), 나머지 동일.
2. 03: 가중치 차이를 제곱근으로 완화(power 0.5), 나머지 동일.
3. 04: 01~03 중 validation 이진 Macro-F1 최고 조건에 weight decay 0.0001만 추가.
4. 05: 01~04 중 최고 조건에서 은닉층만 64/32 → 128/64로 변경.
5. 06: 선택한 설정을 seed 7로 확인. seed 42/7 중 좋은 seed를 골라 제출하지 않음.

01~05의 선택 기준은 validation 이진 Macro-F1 최대, 동점이면 FAR 최소이다. 각 학습 안에서는 기존처럼 validation 이진 Macro-F1·동점 validation loss로 epoch를 선택한다. 다른 seed 확인을 선택 후보에 넣지 않는다. 최대 50 epoch·patience 7·batch 512·learning rate 0.001은 유지한다.

## 설정을 이해하기

`--class-weight-power`는 신경망 가중치 자체가 아니라 loss에 주는 클래스별 중요도다. train 역빈도 가중치를 power만큼 제곱한다. 1은 기존, 0.5는 차이 완화, 0은 모든 클래스 1이다. 희귀 유형을 강조하면 오탐·다른 유형 성능과 절충이 있을 수 있다.

`--weight-decay 0.0001`은 Adam의 약한 L2 패널티다. 파라미터가 지나치게 커지는 것을 억제하는 간단한 조건이며 개선을 보장하지 않는다. `--hidden-dims 128 64`도 같은 두 은닉층 MLP이고 CNN/LSTM 같은 새 모델을 추가하는 것이 아니다.

각 회차의 완료 결과는 노션 B 페이지에 별도 토글로 기록한다. 실행 폴더는 덮어쓰지 않고 모두 보존한다. 집계 파일은 [CSV](../nids/reports/b_pytorch_experiments.csv)와 [JSON](../nids/reports/b_pytorch_experiments.json)에 쌓인다. 완료된 [01~06 결과·선택·한계](B_PYTORCH_IMPROVEMENT_RESULTS.md)와 [개발 선택 기록](../nids/reports/b_pytorch_development_selection.json)을 확인한다. 05의 새 프로세스 복원·40,000행 재현·공통 JSON 12개·필수 입력 누락 거부 검사를 통과했다.

## 해석상 제한

같은 validation으로 여러 조건·epoch를 골랐으므로 validation에 대한 선택 편향이 생긴다. 개선된 검증 점수는 독립 시험 성능이 아니다. 보류 test/Farm은 네 모델과 규칙을 고정한 뒤 평가한다. 동일 사건의 NIDS/HIDS 결합 정확도, 실제 농장 효과, 운영 수준의 오탐률을 입증한 결과로 쓰지 않는다.

유형별 탐지/정확한 유형 재현율·표본 수·정상 오탐을 함께 공개한다. validation에 없는 Backdoor와 극소수 MITM/Ransomware 결과를 강한 일반화 근거로 쓰지 않는다. 좋은 회차만 남기지 않고 채택하지 않은 결과도 기록한다.
