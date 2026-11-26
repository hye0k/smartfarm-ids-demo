# 공통 v2 — 네 명 모두 여기서 시작

현재 본실험은 X-IIoTID의 같은 행을 NIDS network26·HIDS host30으로 나누는 결합 IDS다. 기존 NF/Farm·이전 X/VAST 실행 파일은 역사 자료이며 본실험에 혼합하지 않는다. **네 모델 모두 새 공통 분할로 재학습한다.**

## 자료 준비

팀 배포 ZIP 하나를 풀면 smartfarm_joint_v2 안에 joint_ids·backend·contracts·필요 실행 모듈과 data/joint_ids_v2가 있다. 그 폴더를 프로젝트 최상위로 사용한다. 다른 ZIP 조각을 합치는 절차는 새 자료에는 없다.

```powershell
python -m pip install -r joint_ids/requirements.txt
python -m joint_ids.check_ready --data data/joint_ids_v2 --out data-readiness.json
```

실제 데이터/모델 파일은 비공개 공유 자료로 전달하며 GitHub에는 코드·작은 집계만 둔다. 다른 컴퓨터에서는 새로 학습하고 각 실행의 라이브러리 버전을 manifest에 기록한다. 팀원이 보낸 신뢰 가능한 모델 파일만 복원한다.

## 각자 본학습

| 역할 | Colab 입구 | 기본 모델/입력 |
|---|---|---|
| A | joint_ids/notebooks/A_start.ipynb | RF / network26 |
| B | joint_ids/notebooks/B_start.ipynb | PyTorch MLP / network26 |
| C | joint_ids/notebooks/C_start.ipynb | RF / host30 |
| D | joint_ids/notebooks/D_start.ipynb | XGBoost / host30 |

```powershell
python -m joint_ids.train --data data/joint_ids_v2 --role A --out runs/A-final
python -m joint_ids.train --data data/joint_ids_v2 --role B --out runs/B-final
python -m joint_ids.train --data data/joint_ids_v2 --role C --out runs/C-final
python -m joint_ids.train --data data/joint_ids_v2 --role D --out runs/D-final
```

각 명령은 train/model_validation만 읽는다. --model rf/xgb/mlp로 기본안을 바꿀 수 있지만 같은 IDS 안에서 서로 다른 두 알고리즘이어야 한다. --smoke는 기술 확인 전용으로 최종 잠금에서 거부된다. B는 입력을 Tensor로 바꾸고 128→64 은닉층·ReLU·Dropout0.1·Adam·교차엔트로피를 사용한다. 최대40 epoch, model_validation loss가6회 개선되지 않으면 멈춘다. 실제 입력 차원은 학습 인코딩 결과로 정해지며 기존 NF의17차원이 아니다.

각자 결과 폴더 **전체**를 넘긴다: pipeline.joblib, feature_contract.json, manifest.json, run_meta.json, result.json, model_validation_predictions.parquet. 상대방이 새 프로세스에서 복원해 같은 예측을 내는지 확인한다. 모델 비교/설정 선택 근거도 덧붙인다. 출력 폴더를 덮어쓰지 말고 개선 회차마다 새 이름을 사용한다.

## D가 네 모델을 받은 뒤

```powershell
python -m joint_ids.freeze --data data/joint_ids_v2 --a runs/A-final --b runs/B-final --c runs/C-final --d runs/D-final --out models-lock.json
python -m joint_ids.integrate --data data/joint_ids_v2 --lock models-lock.json --stage calibrate --out runs/calibration-final
python -m joint_ids.integrate --data data/joint_ids_v2 --lock models-lock.json --stage test --selection runs/calibration-final/selection.json --out runs/evaluation-final
```

잠금은 모델/전처리/manifest/실행기록·데이터 해시와 같은 파트의 다른 알고리즘·클래스 순서를 검사한다. calibration은 fusion_validation만 사용하며 test 명령은 saved selection과 잠금이 같을 때만 실행한다. test를 보고 모델·임계값을 고르지 않는다. 본학습/개발이 끝나기 전 실행하지 않는다.

calibration 출력: paired_scores.json, selection.json, 각 IDS 평균 예측·개별/평균 유형 지표. test 출력: evaluation.json, paired_scores.json, 각 IDS 예측/지표, web_replay.json. 같은 사건 ID로만 합치며 오류/누락을 정상으로 만들지 않는다. 웹 결과 파일은 정상4/공격4 선택 사례이며 시간순 탐지·현장 지연 측정이 아니다. 전체 성능은 evaluation.json으로 설명한다.

## 웹 연결

웹에서 최종 web_replay.json을 불러오면 가중치·기준 조작을 잠그고 저장된 개별/가중 판정을 그대로 표시한다. 웹은 원본 모델 파일을 실행하거나 파일의 출처를 독립 인증하지 않는다. 로컬 API를 사용하려면 아래 명령 후 표시된 주소를 연다.

```powershell
python -m joint_ids.serve --replay runs/evaluation-final/web_replay.json --port 8765
```

로컬 /api/health와 /api/replay는 같은 출처의 저장 결과 재생 API다. 실제 공격 실행·현장 실시간 수집·자동 차단은 없다. 배포 웹에는 허구 시나리오와 명시적인 실행 점검 예시만 기본 제공한다. 본학습 결과를 만들기 전에 실제 성능이라고 표시하지 않는다.

## 현재 범위

18개 학습 클래스, Normal+13공격의 보류 support. Fake_notification은 제외, BruteForce/RDOS/Scanning_vulnerability/crypto-ransomware는 train-only다. 시각/자원 연결 그룹은 반복 통제 장치이며 완전한 호스트/공격 회차 분리 증명이 아니다. 스마트팜 현장·고장·농가 피해 감소·모든 유형의 안정적 탐지는 미검증이다. 자세한 숫자와 근거는 [전체 기획](../docs/PROJECT_PLAN.md), [데이터 검사](reports/data_readiness.json)를 따른다.
