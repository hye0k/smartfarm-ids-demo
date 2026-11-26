> 이전 프로토콜 보관 경로입니다. 현재 주 실험은 [joint_ids/README](../joint_ids/README.md)의 공통 v2를 사용합니다. 아래 파일·모델·명령은 새 실험에 섞지 않습니다.

# HIDS 공격 탐지 학습 시작

Colab 실행은 [공통 안내](../docs/COLAB_GUIDE.md)와 notebooks/HIDS_start.ipynb를 사용한다. 실제 학습은 scripts/train_host.py에 있다. [전체 코드 지도](../docs/CODE_MAP.md)에서 모델/검사/어댑터/웹의 역할을 구분한다. 이 노트북은 X용이며 VAST 4상태 학습 파일이 아니다.

현재 프로필은 `hids-x-host30-v1`, X-IIoTID 게이트웨이 호스트 지표 30개입니다. 센서 고장 데이터가 아니며 고장 판정은 항상 null입니다. NIDS의 13개 입력과 억지로 합치지 않습니다.

Python 3.12에서 `pip install -r requirements.txt` 후 실행합니다.

```powershell
python scripts/check_ready.py
python scripts/train_host.py --model rf --run-id hids-c-rf-01
python scripts/train_host.py --model mlp --run-id hids-d-mlp-01
```

RF/MLP는 역할 예시입니다. RF·XGBoost·MLP 중 파트별 다른 두 모델을 먼저 합의하고 각자 하나만 학습합니다. XGBoost 옵션은 `--model xgb`입니다. 기본 학습은 validation만 평가합니다. 시험과 Farm을 함께 열지 않습니다. 최종 시험은 네 모델을 고정한 뒤 공통 평가기로 실행합니다.

| 자료 | 행 수 |
|---|---:|
| 학습 `data/x_train.parquet` | 200,000 |
| 검증 `data/x_validation.parquet` | 39,238 |
| 통합 로직 검수용 예비 자료 `data/x_integration_check.parquet` | 29,762 |
| 시험 `data/x_test.parquet` | 101,967 |

`integration_check`는 기존 파일 이름 val_fusion의 후속 이름입니다. 호스트 단독 검수용이며 새 NIDS 13피처와 짝지어진 관측 자료라는 뜻은 아닙니다. 기존 5피처 NIDS를 X에 넣던 통합 평가는 이번 버전에서 사용하지 않습니다.

학습·검증·시험의 추정 관측 블록은 겹치지 않습니다. 전처리는 train만 학습합니다. 다만 Date/타임스탬프 불일치 48,380행, 시각 결측 격리 451행 등 원본 한계가 있고 이 블록은 실제 공격 실행 회차라고 보장되지 않습니다. 일부 클래스는 train에 3행뿐이며 모든 유형이 시험에 나오지 않습니다.

호스트 입력 반복은 validation 16행, 예비 검수 19행, test 16,158행입니다. 전체와 학습에 없던 입력을 별도로 평가합니다. 반복이 곧 정답 누수의 확정 증거라는 뜻은 아닙니다. 모델링 전 임의 재분할·정답 기반 삭제·희귀 클래스 통합을 하지 마세요.

제출물: 해당 runs 폴더의 `pipeline.joblib`, `manifest.json`, `feature_contract.json`, `validation_predictions.parquet`, `result.json`과 결과 메모. 웹 어댑터는 `scripts/prediction_adapter.py`의 HIDSAdapter입니다. 고장 근거가 없으며 산업용 자료의 성능을 스마트팜 현장 성능으로 설명하지 않습니다.

RF/XGBoost/MLP의 작은 실제 학습(533행)과 보류 자료 170,967행 추론 검사는 통과했습니다. 이것은 최종 본학습·성능 검증 완료가 아닙니다. MLP 3회 반복 기술 검사에는 미수렴 경고가 있습니다.
