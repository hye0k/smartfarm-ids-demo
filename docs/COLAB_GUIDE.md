# Colab 실행 기준과 준비 순서

2026-11-25 권장 운영안: **개인 학습·validation·그래프는 Colab**, 웹/API 서비스는 로컬·별도 배포 환경으로 구분한다. .ipynb는 실행 입구, .py는 공통 모델 코드의 정본, data는 별도 준비 자료, runs는 학습 산출물이다. 이 안내는 Colab 전체 실행 완료 기록이 아니다. [코드 지도](CODE_MAP.md)를 함께 본다.

## 1. 먼저 준비할 폴더

Google Drive의 MyDrive 아래 smartfarm-ids-demo 폴더에 최신 프로젝트 코드 전체와 담당 데이터 패키지를 합친다. 노션 패키지를 먼저 복원·압축 해제한 후 최신 소스를 반영해 ZIP 안의 예전 코드가 최신 노트북을 덮어쓰지 않게 한다. data/runs는 삭제하지 않고 config/reports와 준비 검사도 확인한다. B는 현재 model/b-nids의 PyTorch 코드가 필요하며, main 반영은 PR 검토 전이다. 각자의 Git 작업 브랜치·변경을 덮어쓰지 않는다. 노트북만 업로드하면 .py·데이터가 따라오는 것은 아니다.

```text
MyDrive/smartfarm-ids-demo/
  nids/pytorch_mlp.py
  nids/scripts/...
  nids/config/feature_contract.json
  nids/reports/...
  nids/data/ip13/...
  backend/...             B 학습/복원에서 사용하는 공통 모듈
  contracts/...           공통 출력 검증 규약
  scripts/...             최종 통합/평가 도구
```

HIDS 담당은 같은 프로젝트의 hids 코드·config·reports·data를 준비한다. VAST는 이 X용 노트북 대상이 아니다. 데이터·모델을 Git에 올리거나 노트북 출력에 전체 관측/개인 토큰을 붙이지 않는다. 비공개 GitHub 접근 토큰을 코드에 저장하지 않는다. 소스 ZIP 다운로드와 Drive 업로드는 사용자가 수행한다.

## 2. 담당 노트북 열기

- A: nids/notebooks/NIDS_start.ipynb, MODEL=rf 또는 xgb.
- B: nids/notebooks/NIDS_MLP_PyTorch_B.ipynb, PyTorch 전용.
- C/D 기본 X: hids/notebooks/HIDS_start.ipynb, 합의한 서로 다른 알고리즘.

Colab의 노트북 업로드로 다운로드한 ipynb를 연다. 비공개 GitHub 파일 링크가 Colab에서 자동 인증/로딩된다고 가정하지 않는다. Colab은 노트북 서비스이고 계산 자원·세션 수명은 제한될 수 있다. [공식 FAQ](https://research.google.com/colaboratory/faq.html)

## 3. Drive 연결과 환경 확인

세 노트북 첫 코드 셀에서 Python 최소 버전을 먼저 확인한다. A/X-HIDS는 Drive 연결이 있고, B도 Colab에서 자동으로 연결하도록 정리했다. B를 로컬에서 실행하면 연결을 건너뛴다. Drive 권한 승인은 사용자가 자신의 계정에서 수행한다. 연결을 따로 확인할 때의 코드는 다음과 같다.

```python
from google.colab import drive
drive.mount('/content/drive')

import sys
print(sys.version)
```

현재 검증 환경은 Python 3.12.14와 저장소의 고정 requirements다. 고정한 NumPy 2.5.5의 최소 Python 조건은 3.12다. Colab 런타임의 실제 Python을 먼저 확인하며 3.12보다 낮으면 설치부터 진행하지 않는다. 지원 버전/라이브러리가 맞지 않으면 오류와 환경을 기록하고 공통 담당과 조정한다. 개인이 임의로 버전을 낮추거나 패키지 호환을 완료한 것으로 안내하지 않는다. 3.12 이외 환경의 재현도 별도 확인한다.

B의 첫 Colab 재현은 기존 CPU 기준을 따른다. CPU용 PyTorch 설치 셀을 제공하므로 GPU 런타임을 선택했다고 자동으로 GPU를 쓰는 것이 아니다. GPU는 지원 PyTorch·device 설정을 별도로 확인하고 다른 실행 ID와 환경을 기록하는 선택 실험이다.

## 4. B 설정과 실행

PROJECT는 **nids 폴더**다. 현재 후보 14 설정을 새 ID로 재현할 때의 값은 다음과 같다.

```python
PROJECT = Path('/content/drive/MyDrive/smartfarm-ids-demo/nids')
RUN_ID = 'b-nids-colab-phase2-01'
CLASS_WEIGHT_POWER = 0.0
WEIGHT_DECAY = 0.0001
HIDDEN_DIMS = (128, 64)
SEED = 42
MAX_EPOCHS = 100
PATIENCE = 12
LEARNING_RATE = 0.001
BATCH_SIZE = 512
DROPOUT = 0.0
BATCH_NORM = False
LABEL_SMOOTHING = 0.0
OPTIMIZER = 'adamw'

```

경로·설정 셀은 위에서부터 실행한다. B 노트북의 기본 ID는 현재 개발 후보이므로 새 재현에는 반드시 새 ID로 바꾼다. 완료된 폴더가 있으면 기존 결과를 읽고 재학습하지 않도록 되어 있다. 미완료 폴더는 덮어쓰지 않는다.

노트북 설치 → check_ready.py → 코드 확인 → 본학습 → 결과·그래프 → 저장 모델 복원 순서다. 본학습에는 --smoke를 붙이지 않는다. check_ready는 파일/해시/행 수 검수이며 보류 파일도 읽을 수 있다. 개인 모델 학습/설정 선택은 train/validation만 사용하고 test/Farm 성능은 평가하지 않는다.

## 5. 코드가 실제 실행되는 방식

```text
B 노트북
  → train_pytorch_mlp.py 실행
      → pytorch_mlp.py의 전처리·신경망 사용
      → train 학습·validation으로 epoch 선택
      → nids/runs/RUN_ID/ 저장
  → 그래프/지표 표시
  → verify_pytorch_run.py로 복원 검사
```

핵심 로직을 .py에 두면 같은 코드로 Colab과 서버에서 실행·복원할 수 있다. 노트북의 외부 스크립트 호출도 실제 학습이다. 공부할 때는 노트북의 소스 확인과 [공부 가이드](B_MODELING_STUDY_GUIDE.md)를 같이 읽는다.

## 6. 저장·중단·인계

현재 권장 경로는 Drive 안이므로 결과도 MyDrive/smartfarm-ids-demo/nids/runs/RUN_ID에 남는다. /content 아래에만 둔 파일은 임시 VM 종료로 없어질 수 있으므로 완료 후 Drive 결과와 파일 목록을 확인한다. [Colab 파일·VM 안내](https://research.google.com/colaboratory/faq.html)

학습 도중 history/config가 생겼다는 것만으로 완료가 아니다. result.json·pipeline.joblib·model.pt·manifest·validation 예측이 생성되고 복원 검사를 통과했는지 확인한다. 현재 코드는 옵티마이저 상태를 복원해 중단한 epoch부터 이어 학습하는 기능이 없다. 중단하면 원인을 확인하고 새 ID로 다시 실행한다. 학습 도중 런타임을 바꾸지 않는다.

실행 폴더 전체를 파트너에게 인계한다. joblib/model.pt 하나만 보내지 말고 전처리·피처 규약·클래스 순서·환경·점수·메모를 함께 준다. 노트북을 공유해도 해당 런타임의 파일/패키지가 자동 공유되지는 않는다. [공유 범위](https://research.google.com/colaboratory/faq.html)

## 7. Colab으로 옮기지 않는 작업

- 웹의 상시 서비스·실제 모델 API: 로컬/별도 서버·Sites 배포에서 진행한다. Colab을 상시 웹 서버로 쓰지 않는다.
- 같은 IDS 평균과 네 모델 고정/독립 평가: 공통 담당이 한 검증 환경에서 수행한다. Colab에서 가능하더라도 각자 임의로 시험하지 않는다.
- 기존 PCAP 추출·분할 생성: 준비한 Parquet를 사용하므로 개인 학습자가 다시 수행하지 않는다.

현재 상태는 **Colab용 실행 노트북과 코드가 있음 / 실제 본학습은 로컬 완료 / Colab 전체 설치·학습 재현은 미확인**이다. 실행 장소를 정했다고 기존 결과가 Colab에서 생성된 것으로 바뀌지는 않는다.

현재 후보 재현용 전체 명령(기존 ID 덮어쓰기 금지):

```powershell
python nids/scripts/train_pytorch_mlp.py --run-id b-nids-torch-reproduce-14 --epochs 100 --patience 12 --learning-rate 0.001 --batch-size 512 --class-weight-power 0.0 --weight-decay 0.0001 --hidden-dims 128 64 --dropout 0.0 --label-smoothing 0.0 --optimizer adamw --seed 42
```

2차 실제 학습도 로컬에서 수행했다. 노트북 코드 문법 검사와 로컬 학습 스크립트 검증은 통과했지만 Colab 설치부터 끝까지 실행한 것으로 표시하지 않는다.
