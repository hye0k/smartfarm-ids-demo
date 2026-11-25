# 팀원 모델링 시작 — 2026-11-21.1

2026-11-25 실행 안내 보충: 개인 학습·validation·그래프의 권장 실행 환경은 Colab이며 현재 .ipynb가 .py 공통 코드를 호출하는 구조를 유지합니다. [Colab 준비·실행·결과 저장](COLAB_GUIDE.md)과 [전체 코드 지도](CODE_MAP.md)를 먼저 읽습니다. 아래 명령은 로컬에서도 같은 코드를 실행하는 방법입니다. Colab에서 전체 실행을 검증한 것으로 안내하지 않습니다.

NIDS와 기본 X-HIDS의 공격 탐지 학습을 시작할 수 있습니다. **B의 PyTorch MLP 학습·개선은 완료됐지만 A/C/D의 완료 결과·최종 앙상블·test/Farm·실제 통합은 아직입니다.** [현재 상태·남은 인계](PROJECT_STATUS.md)를 먼저 확인하세요. 원본 자료와 과거 패키지는 보존했고 최신 기준을 분리했습니다.

## 1. 먼저 받을 것

1. 이 GitHub 저장소를 clone/download합니다. 비공개이므로 팀원 계정에 접근 권한이 필요합니다.
2. [팀 노션 자료실](https://app.notion.com/p/41eb67a952c481c1b1e5e2cd37cfa82d)에서 담당 파트 분할 ZIP을 전부 받습니다. 파일당 5MB 제한 때문에 NIDS 3개, HIDS 5개입니다. 아래 방법으로 원본 ZIP을 복원한 뒤 저장소 최상위에 풉니다. nids/ 또는 hids/ 폴더가 합쳐져야 합니다. 원본 SHA256은 `docs/package_inventory.json`, 분할 파일은 `docs/notion_transport_inventory.json`에 있습니다.
3. 데이터는 GitHub에 올리지 않습니다. 원본 IP·PCAP·키·모델 가중치도 올리지 않습니다.
4. Python 3.12에서 각 파트 requirements를 설치합니다. A와 기본 X-HIDS는 `nids/notebooks/NIDS_start.ipynb`, `hids/notebooks/HIDS_start.ipynb`를 사용합니다. B는 최신 브랜치의 `nids/notebooks/NIDS_MLP_PyTorch_B.ipynb`와 PyTorch 설치가 필요합니다. 배포 ZIP의 데이터는 유지하며 최신 코드는 저장소에서 받습니다.

### 노션 분할 ZIP 복원

담당 파트 분할 ZIP을 모두 같은 폴더에 저장하고 파일명을 바꾸지 않습니다. 그중 하나를 같은 폴더에 압축 해제하면 `restore_modeling_packages.py`가 나옵니다. 나머지 분할 ZIP도 같은 폴더에 그대로 둔 채 실행합니다.

```powershell
python restore_modeling_packages.py
```

스크립트는 조각별 SHA256과 완성 ZIP의 SHA256을 검사합니다. 복원된 `smartfarm_nids_modeling_2026-11-21.zip` 또는 `smartfarm_hids_modeling_2026-11-21.zip`을 프로젝트 최상위에 풀면 됩니다. 일부 조각만 받거나 손상된 경우 중단합니다. 분할 전후 데이터·코드·원본 ZIP 체크섬은 같습니다. 이 과정은 네트워크 접근이나 모델 학습을 하지 않습니다.

## 2. 역할과 명령

B는 PyTorch MLP로 확정·개발 완료했습니다. A의 RF와 C/D의 RF·MLP는 아래 명령을 보여주기 위한 예시이며 확정 배정이 아닙니다. C/D 명령은 X-HIDS용이고 VAST에는 사용할 수 없습니다. 개인당 하나, 같은 파트에서 다른 알고리즘 두 개를 유지합니다.

```powershell
python -m pip install -r nids/requirements.txt
python nids/scripts/check_ready.py
python -m pip install -r hids/requirements.txt
python hids/scripts/check_ready.py

python nids/scripts/train_ip13.py --model rf --run-id a-nids-rf-01
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install "matplotlib>=3.9,<4"
python nids/scripts/train_pytorch_mlp.py --run-id b-nids-torch-reproduce-05 --class-weight-power 0 --weight-decay 0.0001 --hidden-dims 128 64 --seed 42
python hids/scripts/train_host.py --model rf --run-id c-hids-rf-01
python hids/scripts/train_host.py --model mlp --run-id d-hids-mlp-01
```

기본 명령은 train만 학습하고 validation만 출력합니다. 개인 재분할·라벨 변경·시험 점수 기반 설정 변경을 하지 마세요. `--smoke`는 실행 점검 전용으로 최종 평가에서 거부됩니다. 실제 본학습에는 붙이지 않습니다.

## 3. 제출할 것

각자의 `runs/실행ID/` 전체에서 pipeline.joblib, manifest.json, feature_contract.json, validation_predictions.parquet, result.json과 결과 메모를 전달합니다. 메모에는 버전·클래스·이진 Macro-F1/FAR·경고·실행시간·한계를 적습니다. 최종 모델 가중치는 팀 공유 공간에 두고 Git에는 manifest와 작은 지표·재현 코드만 올립니다.

## 4. 파트별 50:50 확인

```powershell
python scripts/ensemble_predictions.py --first nids/runs/a-nids-rf-01 --second nids/runs/b-nids-torch-20261124-05 --split validation --out runs/nids-validation
python scripts/ensemble_predictions.py --first hids/runs/c-hids-rf-01 --second hids/runs/d-hids-mlp-01 --split validation --out runs/hids-validation
```

위 B 폴더는 이미 완료된 05의 실제 로컬 실행입니다. 팀원 PC에는 모델 폴더 전체를 별도 전달해야 하며 GitHub 코드만으로 생기지 않습니다. 새 재현 실행을 사용하면 경로를 그 ID로 바꿉니다. A/C/D 경로도 실제 선택 실행으로 바꿉니다.

클래스·namespace·관측 ID·정답·피처 해시가 같은지 검사하고 클래스별 점수를 평균합니다. NIDS 점수와 HIDS 점수를 평균하는 명령이 아닙니다. 현재 자동 집계는 이진 지표입니다. 개별·앙상블의 정확한 유형 Accuracy/Macro-F1·유형별 재현율 비교 표는 별도 작업이며 [통합 추가 체크](PROJECT_STATUS.md)를 따릅니다.

## 5. 네 모델을 고정한 뒤 시험

```powershell
python scripts/freeze_models.py --runs nids/runs/a-nids-rf-01 nids/runs/b-nids-torch-20261124-05 hids/runs/c-hids-rf-01 hids/runs/d-hids-mlp-01 --out runs/experiment_lock.json
python scripts/evaluate_run.py --run nids/runs/a-nids-rf-01 --branch-root nids --split test --lock runs/experiment_lock.json
python scripts/evaluate_run.py --run nids/runs/a-nids-rf-01 --branch-root nids --split farm_external --lock runs/experiment_lock.json
python scripts/evaluate_run.py --run hids/runs/c-hids-rf-01 --branch-root hids --split test --lock runs/experiment_lock.json
```

B와 D의 모델도 같은 방법으로 평가한 뒤 파트 내부 평균을 계산합니다. 저장된 파이프라인을 불러오며 재학습하지 않습니다. 고정 파일·모델·계약 해시를 대조하고 이미 평가된 결과는 덮어쓰지 않습니다. Farm 결과로 가장 잘 나온 모델을 고르거나 가중치를 조정하지 않습니다.

## 6. 데이터와 해석 범위

| 항목 | NIDS | HIDS |
|---|---|---|
| 입력 | 공통 비교 피처 13개 | 호스트 30피처 |
| 학습 | NF 200,000 | X 200,000 |
| 검증 | NF 40,000 | X 39,238 |
| 시험 | NF 39,990 | X 101,967 |
| 외부 평가 | Farm 832,594 | 없음 |
| 유형 | Normal+NF 공격 9종 | Normal+X 공격 18종 |
| 고장 | 지원 안 함 | 지원 안 함 |

NIDS는 최소 길이 이상과 물리적으로 부적합한 바이트 값을 처리하고 전처리 후 겹친 시험 입력 10행을 제외했습니다. 시간 피처를 뺀 11개 조건은 별도 민감도 분석이며 해당 입력 기준 중복을 다시 검사합니다. 원본 nProbe 설정을 몰라 추출기·환경 차이가 섞인 proxy 외부 평가입니다.

HIDS의 블록은 추정 관측 구간이며 실제 독립 공격 회차 보장은 없습니다. host 입력이 train과 겹치는 시험 행 16,158개가 있어 전체와 미관측 입력을 분리합니다. 희귀 공격 일부는 train 3행뿐이고 모든 유형이 시험에 있지는 않습니다.

Farm은 캡처 시나리오 라벨로 개별 플로우의 악성 여부가 모두 확인된 정답이 아닙니다. ARP 시나리오는 제외됐고 정상 캡처는 2개입니다. 10월 FAR와 이진 Macro-F1은 계산하지 않습니다. 공격 유형 이름을 NF와 Farm 사이에 억지로 맞추지 않습니다.

## 7. 웹 연결과 미완료 사항

2026-11-25 [현재 기획](PROJECT_PLAN.md)은 공격 징후 탐지와 확인 지원으로 한정했다. [평가 계획](EVALUATION_PLAN.md)에 따라 모델 성능과 화면의 사실 해석/다음 확인 대상 선택을 분리해 검증한다. 고장 원인·현장 피해 감소·두 계층 결합 효과를 검증한 것으로 쓰지 않는다. 사용자 과제는 validation 예시/명시적 허구로 준비하며 보류 test/Farm을 화면 설계나 모델 선택에 쓰지 않는다.

어댑터는 `nids/scripts/prediction_adapter.py`, `hids/scripts/prediction_adapter.py`입니다. 공통 `contracts/*.schema.json`과 모델 manifest를 따릅니다. 네트워크 관측과 호스트 관측은 다른 입력입니다. 데이터가 없거나 실패하면 null/unavailable이며 Normal로 바꾸지 않습니다.

Farm과 X가 같은 사건의 짝 데이터가 아니므로 지금은 두 실제 결과를 병렬 표시하거나 명시적 가상 시나리오로만 조합합니다. X의 같은 row_id에 NIDS 13피처가 있다고 가정하지 마세요. 현장 통합 탐지 성능·센서 고장 판별·자동 대응 효과는 이번 자료로 검증할 수 없습니다.

모델 네 개 본학습 → 파트 평균 → 규칙 고정·시험 → API/웹 연결 → 보고서 순서입니다. 웹/API는 허구 예시 JSON으로 병행 개발할 수 있지만 mock 배지와 실제 모델 배지를 구분해야 합니다. 모델이 놓친 공격을 시나리오 정답으로 강제 경고하지 않습니다.
