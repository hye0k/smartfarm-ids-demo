# 현재 코드 지도 — 공통 v2

| 파일 | 역할 |
|---|---|
| joint_ids/prepare.py | 같은 원본의 두 입력·연결 그룹·4분할 재구성 |
| joint_ids/check_ready.py | 해시·짝·피처/정답 분리·분할 중복 확인 |
| joint_ids/common.py | 데이터 로더·학습 전처리·지표·출력 양식 |
| joint_ids/train.py | A~D RF/XGB/PyTorch MLP 공통 학습·validation·저장/복원 |
| nids/pytorch_mlp.py | 재사용하는 BasicMLP·CPU 저장 추론 래퍼; 이전 NF 학습 가중치는 재사용하지 않음 |
| joint_ids/freeze.py | 네 모델과 새 데이터 잠금 |
| joint_ids/integrate.py | 파트 평균·가중치 선택/독립 시험·웹 결과 생성 |
| backend/weighted_fusion.py | 가중 판정·불일치·보류 |
| backend/fusion_selection.py / fusion_evaluation.py | 검증 선택 / 고정 시험 분리 |
| joint_ids/serve.py | 웹과 저장 결과 재생 API |
| frontend/demo/dist | 구성도·개별/결합 결과·불러오기·보고서 |
| joint_ids/notebooks | 역할별 실제 Colab 실행 입구 |

옛 nids/scripts/train_pytorch_mlp.py와 hids/scripts/train_host.py는 이전 데이터 실험용으로 보존한다. 새 실행은 joint_ids.train만 사용한다.
