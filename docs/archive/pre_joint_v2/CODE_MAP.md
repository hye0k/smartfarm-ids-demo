# 전체 코드 지도 — 어디에 무엇이 있나?

2026-11-25 단독 MLP 2차 개선 완료. 현재 개발 후보는 **b-nids-torch-20261125-14**다. 같은 validation에서 이진 Macro-F1 **91.56%**, 정상 FAR **19.12%**, 공격 Recall **99.12%**, 정확한 유형 Accuracy **78.26%**다. 07~18의 추가 12회(설정 비교 10회+초기값 확인 2회)를 수행했다. test/Farm은 사용하지 않았다.

선택 설정: 은닉층 128/64, adamw, lr 0.001, batch 512, 클래스 weight power 0.0, weight decay 0.0001, Dropout 0.0, BatchNorm False, label smoothing 0.0, 최대 100 epoch/patience 12.

[2차 전체 결과](B_PYTORCH_PHASE2_RESULTS.md) · [방법 공부](B_PYTORCH_PHASE2_STUDY.md) · [사전 계획](B_PYTORCH_PHASE2_PLAN.md). 기존01~06과 후보05는 1차 기록으로 보존한다. 17/18은 선택에서 제외한 seed 확인이다. 아래의 1차 실험 설명은 과거 기록이며 현재 후보는 위와 같다.

같은 설정의 세 seed Macro-F1 평균은 **89.50%**, 범위는 **88.12–91.56%**다. 최고값이 다른 초기값에서 유지되지 않아 안정적 개선이 입증됐다고 하지 않는다. 현재 후보는 개발 선택 기록이며 운영 모델 확정이 아니다.


정리일 2026-11-25. 프로젝트 폴더는 smartfarm-ids-demo다. 현재 B 소스는 model/b-nids 브랜치에 있고 main 반영은 PR #1 검토 중이다. 다른 팀원의 작업 브랜치를 임의로 바꾸거나 덮어쓰지 않는다.

**권장 실행 구분:** 개인 모델 학습·validation·그래프는 Colab, 최종 고정 평가/평균은 담당자의 한 환경, 실제 API·웹은 로컬 또는 별도 배포 환경이다. Colab 노트북이 실제 .py 코드를 호출하는 현재 구조를 유지한다. .ipynb만 있어서는 코드·데이터·모델이 자동으로 포함되지 않는다. [Colab 실행 안내](COLAB_GUIDE.md)를 함께 읽는다.

## 1. 폴더부터 보기

```text
smartfarm-ids-demo/
  nids/                 네트워크 공격 모델·입력·결과
    notebooks/          A/B가 Colab에서 여는 실행 노트북
    scripts/            학습·검사·추출·추론 어댑터
    pytorch_mlp.py      B의 전처리·신경망·저장 모델 클래스
    config/             고정 피처 규약
    data/ip13/          준비 데이터, 별도 복원·Git 제외
    runs/               개인 학습 결과, Git 제외
    reports/            데이터 준비 근거·작은 성능 집계
  hids/                 X-IIoTID 호스트 공격 모델
    notebooks/ scripts/ config/ data/ runs/ reports/
  scripts/              복원·파트 평균·모델 잠금·최종 평가
  backend/              결과 계약 검증·결합·데이터 무결성 규칙
  contracts/            입력·출력 JSON 규약과 API 설계서
  frontend/demo/dist/   현재 웹 화면과 허구 예시 엔진
  tests/                Python 검증 코드
  docs/                 기획·실행·공부·결과 해석 문서
```

data/runs는 로컬·팀 공유 공간에 있으며 GitHub에는 포함하지 않는다. 아래 링크의 소스·노트북은 Git에 있고 모델 가중치는 별도로 전달한다.

## 2. Colab에서 처음 여는 파일

| 담당 | 파일 | 역할 |
|---|---|---|
| A NIDS RF/XGBoost | [NIDS_start.ipynb](../nids/notebooks/NIDS_start.ipynb) | Drive·경로·설치·준비 검사 후 일반 NIDS 학습 코드 실행 |
| B NIDS PyTorch MLP | [NIDS_MLP_PyTorch_B.ipynb](../nids/notebooks/NIDS_MLP_PyTorch_B.ipynb) | 개념·설치·MLP 코드 확인·본학습·그래프·복원 검사·개선 기록·공부 가이드 |
| C/D 기본 X-HIDS | [HIDS_start.ipynb](../hids/notebooks/HIDS_start.ipynb) | 호스트 데이터 경로·모델 선택·학습 실행 |

NIDS_start의 mlp 옵션과 HIDS_start의 mlp 옵션은 sklearn MLP다. B는 별도의 PyTorch 노트북/스크립트를 사용한다. HIDS 노트북은 X용이며 VAST용 전처리·4상태 모델링이 준비된 파일은 아니다.

## 3. 실제 모델링 코드

| 파일 | 들어 있는 것 | 주로 볼 사람 |
|---|---|---|
| [nids/pytorch_mlp.py](../nids/pytorch_mlp.py) | B의 make_preprocessor, BasicMLP, 저장 파이프라인의 PyTorch 추론 클래스 | B, 모델을 로드하는 D |
| [nids/scripts/train_pytorch_mlp.py](../nids/scripts/train_pytorch_mlp.py) | 데이터 확인·train-only fit·batch 학습·epoch별 validation·조기 종료·최고 모델 저장 | B |
| [nids/scripts/train_ip13.py](../nids/scripts/train_ip13.py) | 공통 NIDS 전처리와 RF/XGBoost/sklearn MLP 학습·validation 출력 | A; B와 전처리 비교 |
| [hids/scripts/train_host.py](../hids/scripts/train_host.py) | X-HIDS 전처리·RF/XGBoost/sklearn MLP 학습·validation 출력 | C/D |
| [nids/config/feature_contract.json](../nids/config/feature_contract.json) | NIDS 13피처·단위/방향·추출기·품질 처리의 잠금 기준 | A/B/D |
| [hids/config/feature_contract.json](../hids/config/feature_contract.json) | X-HIDS 30피처·클래스/분할·고장 미지원 기준 | C/D |

전처리는 별도 셀에서 마음대로 다시 만드는 것이 아니라 해당 학습 코드가 train에서만 fit한다. Colab에서는 실행 장소를 옮길 뿐 피처·분할·판정 규칙을 바꾸지 않는다.

## 4. 검사·예측·최종 평가 코드

| 파일 | 역할 | 실행 시점 |
|---|---|---|
| [nids/scripts/check_ready.py](../nids/scripts/check_ready.py) | 배포 파일·해시·행 수·피처·준비 근거 검사 | 개인 학습 전 |
| [hids/scripts/check_ready.py](../hids/scripts/check_ready.py) | X-HIDS 배포 파일·해시·준비 기준 검사 | C/D 학습 전 |
| [nids/scripts/verify_pytorch_run.py](../nids/scripts/verify_pytorch_run.py) | B 저장 모델 새 프로세스 복원·validation 재현·공통 출력/누락 검사 | B 학습 후·수신 후 |
| [nids/scripts/prediction_adapter.py](../nids/scripts/prediction_adapter.py) | NIDS 원 관측을 전처리/모델에 넣고 공통 Prediction으로 변환 | D API·추론 연결 |
| [hids/scripts/prediction_adapter.py](../hids/scripts/prediction_adapter.py) | HIDS 관측을 공통 Prediction으로 변환 | D API·추론 연결 |
| [scripts/ensemble_predictions.py](../scripts/ensemble_predictions.py) | 같은 IDS·관측·클래스 점수 50:50 평균, 이진 지표 집계 | B NIDS / D HIDS |
| [scripts/freeze_models.py](../scripts/freeze_models.py) | 네 개인 모델·프로필·규칙의 해시 잠금 | 최종 시험 전, 공통 담당 |
| [scripts/evaluate_run.py](../scripts/evaluate_run.py) | 잠근 저장 모델의 test/Farm 평가, 재학습 안 함 | 잠금 후 공통 담당 |
| [scripts/validate_contracts.py](../scripts/validate_contracts.py) | JSON schema·허구 예시·API 설계 내부 참조 점검 | 공통 개발·인계 검수 |

평균 도구의 정확한 유형 지표/유형별 비교 표는 추가 작업이다. 개인 노트북에서 시험/Farm을 열어 좋은 모델·가중치를 고르지 않는다. 준비 검사는 파일 검수를 위해 보류 파일도 읽을 수 있지만 모델 성능 평가/설정 선정과 구분한다.

## 5. 데이터 준비 이력 — 개인이 반복하지 않을 코드

| 파일 | 보존 이유 |
|---|---|
| [scripts/restore_modeling_packages.py](../scripts/restore_modeling_packages.py) | 노션 분할 ZIP을 원본 패키지로 복원·체크섬 확인 |
| [nids/scripts/free_extractor.py](../nids/scripts/free_extractor.py) | NFStream/패킷 기반 공통 proxy 피처 추출 정의 |
| [nids/scripts/export_farm_free.py](../nids/scripts/export_farm_free.py) | 선택한 Farm PCAP 재추출·출처/시나리오 보존 |
| [nids/scripts/lock_profile.py](../nids/scripts/lock_profile.py) | 비교 피처·품질/분할·준비 보고 잠금 |
| [nids/scripts/verify_free_extractor.py](../nids/scripts/verify_free_extractor.py) | 손계산 패킷 fixture와 추출 계산 기술 점검 |
| [nids/scripts/verify_transfer.py](../nids/scripts/verify_transfer.py) | 작은 모델의 전 과정 기술 점검, 최종 연구 성능 아님 |
| [nids/scripts/verify_web_contract.py](../nids/scripts/verify_web_contract.py) | 작은 실제 데이터 예측→공통 JSON 연결 점검, HTTP 서버 구현 아님 |
| [hids/scripts/verify.py](../hids/scripts/verify.py) | X-HIDS 준비 단계의 작은 학습/추론 기술 점검 |

이미 준비한 Parquet를 복원하면 PCAP 추출·프로필 잠금을 개인이 다시 실행할 필요가 없다. 추출기 패키지는 일반 학습용 requirements와 구분한다.

## 6. 백엔드·웹 — 있는 것과 만들 것이 다름

| 파일 | 현재 구현 |
|---|---|
| [backend/contract_runtime.py](../backend/contract_runtime.py) | Prediction 검증, 같은 IDS의 점수 평균 규칙, 출처/누락/고장 상태를 보존한 결과 결합 규칙 |
| [backend/data_integrity.py](../backend/data_integrity.py) | 고정한 준비 manifest의 데이터 파일 해시 검증 |
| [contracts/openapi.json](../contracts/openapi.json) | 앞으로 연결할 HTTP API 설계서; 실행 중인 API 서버가 아님 |
| [contracts/](../contracts/) | Observation·Prediction·Fusion·Report·모델 manifest의 JSON schema, 피처 프로필/시나리오 규약 |
| [frontend/demo/dist/index.html](../frontend/demo/dist/index.html) | 구성도·선택창·IDS 카드·확인 패널·보고서의 화면 틀 |
| [frontend/demo/dist/styles.css](../frontend/demo/dist/styles.css) | 화면 배치·색·글꼴·반응형 스타일 |
| [frontend/demo/dist/app.js](../frontend/demo/dist/app.js) | 버튼·재생·경고·입력 조건·이력·보고서 표시 동작 |
| [frontend/demo/dist/demo-engine.js](../frontend/demo/dist/demo-engine.js) | 고정된 허구 관측/예측 생성·검수용 상태·보고서. 학습 모델이 아님 |
| [frontend/demo/dist/learning.html](../frontend/demo/dist/learning.html) | B 공부 가이드의 정적 웹 페이지 |
| [frontend/demo/tests/engine.test.js](../frontend/demo/tests/engine.test.js) | 예시 경고·누락/오류·고장 미지원·확인 영역 검증 |
| [tests/](../tests/) | Python 계약·평가 데이터 무결성·PyTorch 학습/복원 검증 |

현재 backend에는 FastAPI 앱/HTTP 엔드포인트 서버 구현이 없다. D의 모델 로더·재생 API·실제 모델 연결은 남은 작업이다. 웹이 Colab의 모델 파일을 직접 읽거나 Colab을 상시 API 서버로 쓰는 방식이 아니다.

## 7. 학습 결과와 문서는 어디에?

| 위치 | 내용 |
|---|---|
| nids/data/ip13/ | nf_train·nf_validation·nf_test·farm_external.parquet, 별도 복원 |
| hids/data/ | x_train·x_validation·x_integration_check·x_test.parquet, 별도 복원 |
| nids/runs/실행ID/ | 모델·전처리·manifest·점수·설정·history·그래프·메모 |
| hids/runs/실행ID/ | X-HIDS 모델·전처리·manifest·validation 점수·지표 |
| nids/reports/ | 데이터 준비 근거, B 01~18 집계·선택 기록·그림 |
| [B 공부 가이드](B_MODELING_STUDY_GUIDE.md) | 이해할 개념·코드·실험·예상 질문 12단계 |
| [B 실행 안내](B_PYTORCH_MLP.md) | 설치·명령·결과 파일·저장 모델 복원 |
| [B 개선 결과](B_PYTORCH_IMPROVEMENT_RESULTS.md) | 1차6회 개발 기록; 2차는 B_PYTORCH_PHASE2_RESULTS.md |
| [전체 기획](PROJECT_PLAN.md)·[평가 계획](EVALUATION_PLAN.md) | 목적·범위·역할·앞으로 검증할 것 |

B의 현재 선택 폴더는 nids/runs/b-nids-torch-20261125-14/다. 예전05 폴더도 보존한다. 새로운 Colab 재현은 b-nids-colab-01처럼 새 ID를 쓰고 CPU/GPU·패키지 버전을 기록한다. 기존 실행 폴더를 덮어쓰지 않는다.

## 8. B가 지금 읽고 실행할 최소 순서

1. 공부 가이드 01~06으로 문제·입력·MLP·학습을 이해한다.
2. pytorch_mlp.py의 전처리·BasicMLP를 읽는다.
3. train_pytorch_mlp.py의 batch/epoch·검증·저장 부분을 읽는다.
4. Colab에서 B 노트북을 열고 Drive·설치·데이터 검사 후 새 ID로 실행한다.
5. 혼동행렬·유형 CSV·history와 공부 가이드 07~12를 연결한다.
6. 실행 폴더 전체를 인계하고 A 결과가 오면 같은 NIDS 안에서 평균한다.

현재 Colab에서 전체 설치·학습을 실행해 검증한 것은 아니다. 기존 본학습은 로컬에서 같은 .py 코드로 수행했다. Colab 첫 실행은 환경/설치·준비 검사부터 확인한다.
