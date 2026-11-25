# B의 첫 딥러닝: PyTorch MLP

2026-11-25 단독 MLP 2차 개선 완료. 현재 개발 후보는 **b-nids-torch-20261125-14**다. 같은 validation에서 이진 Macro-F1 **91.56%**, 정상 FAR **19.12%**, 공격 Recall **99.12%**, 정확한 유형 Accuracy **78.26%**다. 07~18의 추가 12회(설정 비교 10회+초기값 확인 2회)를 수행했다. test/Farm은 사용하지 않았다.

선택 설정: 은닉층 128/64, adamw, lr 0.001, batch 512, 클래스 weight power 0.0, weight decay 0.0001, Dropout 0.0, BatchNorm False, label smoothing 0.0, 최대 100 epoch/patience 12.

[2차 전체 결과](B_PYTORCH_PHASE2_RESULTS.md) · [방법 공부](B_PYTORCH_PHASE2_STUDY.md) · [사전 계획](B_PYTORCH_PHASE2_PLAN.md). 기존01~06과 후보05는 1차 기록으로 보존한다. 17/18은 선택에서 제외한 seed 확인이다. 아래의 1차 실험 설명은 과거 기록이며 현재 후보는 위와 같다.

같은 설정의 세 seed Macro-F1 평균은 **89.50%**, 범위는 **88.12–91.56%**다. 최고값이 다른 초기값에서 유지되지 않아 안정적 개선이 입증됐다고 하지 않는다. 현재 후보는 개발 선택 기록이며 운영 모델 확정이 아니다.


실행 환경을 Colab으로 정리할 때는 [Colab 준비 안내](COLAB_GUIDE.md)를 따릅니다. [코드 지도](CODE_MAP.md)에서 .ipynb 실행 입구와 .py 학습 로직·저장 결과의 위치를 구분합니다. 기존 로컬 학습 결과와 Colab 재현 실행은 다른 ID로 보존합니다.

처음 공부한다면 [B 공부 가이드 — 개념·코드·실험·설명 연습](B_MODELING_STUDY_GUIDE.md)을 01~12 순서로 읽는다. 이 문서는 실행 안내이며 공부 가이드는 이해와 질문 대응용이다. 노트북 끝에도 같은 가이드를 넣었고 웹의 B 모델 학습노트에서도 읽을 수 있다.

## 우리가 풀 문제

flow 한 행의 13피처로 Normal 또는 공격 9종을 분류한다. 정답 이름을 0~9 정수로 바꿔 학습한다. Normal은 0으로 고정하고 클래스 순서를 manifest에 저장한다. 가장 높은 점수의 이름이 Normal이면 정상, 아니면 해당 공격으로 판정한다.

MLP는 표의 숫자를 입력받아 여러 층의 곱셈·덧셈·활성화 계산으로 분류하는 신경망이다. 한 행은 하나의 관측이다. 이번 모델은 시계열 순서를 기억하거나 패킷 본문을 읽지 않는다.

## 처음 알아둘 계산

한 Linear 층은 `z = xW + b` 계산이다. W는 입력을 얼마나 반영할지 정하는 가중치, b는 편향이다. ReLU는 음수 계산값을 0으로 바꾼다. 비선형 활성화가 있어 여러 층이 복잡한 조합을 학습할 수 있다. 마지막 Linear는 클래스 10개의 원점수(logit)를 출력한다.

학습할 때 CrossEntropyLoss에 logit과 정답 번호를 직접 넣는다. Softmax를 먼저 적용하지 않는다. 예측할 때만 Softmax로 합이 1인 클래스 점수를 만든다. 이 점수는 보정된 실제 사고 확률이 아니다.

역전파는 loss를 줄이는 방향의 기울기를 계산하고, Adam이 기울기로 가중치를 조금 조정한다. `optimizer.zero_grad()`는 지난 batch의 기울기를 지우고, `loss.backward()`는 이번 기울기를 계산하며, `optimizer.step()`은 가중치를 갱신한다.

## 계획: 작은 모델 한 개부터

| 설정 | 값 | 이유 |
|---|---|---|
| 입력 | 13피처의 train 기준 전처리 뒤 실제 d열 | PROTOCOL 원-핫으로 13노드와 다를 수 있음 |
| 구조 | d → 64 → ReLU → 32 → ReLU → 10 | 기초적인 완전연결망; 복잡한 층 추가 없음 |
| 손실 | train 빈도 기반 가중 CrossEntropyLoss | 다수 클래스만 학습하는 경향을 줄이기 위한 기본 처리 |
| 최적화 | Adam, learning rate 0.001 | 기본적인 출발값이며 최적값이라는 뜻 아님 |
| batch | 512행 | 한 번의 업데이트에 쓰는 묶음 |
| 최대 epoch | 50 | 한 epoch는 train 전체를 한 번 순회 |
| 조기 종료 | 7 epoch 동안 선택 기준 개선 없음 | 과도한 반복을 제한 |
| epoch 선택 | validation 이진 Macro-F1 최대, 동점이면 validation loss 최소 | 프로젝트의 정상/공격 평가에 맞춤 |
| 재현 | seed 42, CPU 기본 | 기록한 환경에서 반복 가능한 출발점 |

전처리는 기존 NIDS와 같은 중앙값 대치·log1p·표준화·프로토콜 원-핫이다. train 200,000행에서만 fit한다. validation 40,000행은 transform·평가만 한다. test/Farm은 이 스크립트에서 열지 않는다. validation은 epoch 선택에 사용하므로 최종 독립 시험 점수라고 부르지 않는다.

## 처음 실행

아래 01 명령은 첫 기준 모델 재현용이다. 완료된 01은 덮어쓰지 않는다. 1차 개선 후보는 **05: 128/64, 비가중 loss, L2 0.0001, seed 42**였다. [개선 계획](B_PYTORCH_IMPROVEMENT.md)과 [회차별 결과·절충](B_PYTORCH_IMPROVEMENT_RESULTS.md)을 함께 읽는다. 현재 노트북 기본값은 위 2차 선택 설정이다.

```powershell
python nids/scripts/train_pytorch_mlp.py --run-id b-nids-torch-reproduce-14 --epochs 100 --patience 12 --learning-rate 0.001 --batch-size 512 --class-weight-power 0.0 --weight-decay 0.0001 --hidden-dims 128 64 --dropout 0.0 --label-smoothing 0.0 --optimizer adamw --seed 42
```

새 실행은 고유 ID를 사용한다. 실행 사이 선택은 이진 Macro-F1, 동점이면 FAR 기준이다. 각 실행의 epoch 선택은 위 표처럼 동점 validation loss 기준이다. 정확한 공격 유형 Accuracy는 04가 91.31%, 05가 77.19%이므로 05가 모든 면에서 우수하다는 뜻은 아니다.

프로젝트 전체와 배포 ZIP의 nids 데이터를 준비한다. 노트북만 내려받으면 모델 코드와 데이터를 찾을 수 없다. 브랜치 `model/b-nids`의 최신 소스가 필요하다.

```powershell
python -m pip install -r nids/requirements.txt
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install "matplotlib>=3.9,<4"
python nids/scripts/check_ready.py
python nids/scripts/train_pytorch_mlp.py --run-id b-nids-torch-20261124-01
```

CPU PyTorch 공식 인덱스를 사용하면 불필요한 CUDA 패키지 설치를 피할 수 있다. Colab도 입문 실험은 CPU로 실행 가능하다. GPU를 쓰려면 해당 환경에서 CUDA를 지원하는 공식 PyTorch를 설치하고 `--device cuda`를 사용한다. 환경에 따른 수치 차이는 기록한다.

같은 RUN_ID가 이미 있으면 덮어쓰지 않는다. 새로 학습할 때 끝 번호를 바꾼다. `--smoke`는 기술 점검용 소량 실행일 뿐이며 본학습에 붙이지 않는다. 기존 `train_ip13.py --model mlp`는 sklearn MLP이므로 이번 PyTorch 실험과 구분한다.

입문 노트북: [NIDS_MLP_PyTorch_B.ipynb](../nids/notebooks/NIDS_MLP_PyTorch_B.ipynb)

## 코드 읽는 순서

1. [pytorch_mlp.py](../nids/pytorch_mlp.py)의 `BasicMLP`: 신경망 정의·forward
2. [train_pytorch_mlp.py](../nids/scripts/train_pytorch_mlp.py)의 데이터·전처리·DataLoader 준비
3. 같은 파일의 epoch/batch 루프: 예측 → loss → 역전파 → Adam 갱신
4. validation 평가·최고 epoch 저장·조기 종료
5. 저장·[verify_pytorch_run.py](../nids/scripts/verify_pytorch_run.py)의 새 프로세스 복원/API 확인

팀 호환용 wrapper는 학습 이론보다 인계에 필요한 부분이다. `pipeline.predict_proba(원래 표)`를 유지해 A의 모델과 동일한 파일 구조로 인계한다. 신경망 학습의 핵심은 BasicMLP와 epoch/batch 루프다.

## 결과 파일 읽기

| 파일 | 용도 |
|---|---|
| history.csv, learning_curves.png | epoch별 학습·검증 변화 |
| result.json | 선택된 epoch·validation 성능·실행 환경/조건 확인 |
| validation_type_recall.csv | 유형을 정확히 맞힌 비율과 악성으로 잡은 비율 구분 |
| validation_confusion_binary.png | 정상 오탐·공격 누락 개수 |
| validation_confusion_types.png | 어떤 공격 유형끼리 혼동하는지 |
| pipeline.joblib | 팀 공통 도구에 넘길 전처리+PyTorch 추론 모델 |
| model.pt | 직접 PyTorch로 복원하는 state_dict·구조·클래스 |
| preprocessor.joblib | 학습된 전처리 객체 |
| manifest.json, feature_contract.json | 클래스 순서·프로필·환경·파일 해시 |
| validation_predictions.parquet | 관측별 예측·클래스 점수; A와 결합할 때 사용 |
| reload_verification.json | 새 프로세스 예측 재현·공통 JSON·누락 입력 거부 점검 |

01·03은 train loss에 클래스 가중치가 있고 validation loss에는 없다. 02·04~06은 둘 다 비가중 loss다. L2는 Adam 갱신에 적용되지만 표시 loss에는 더하지 않는다. train loss는 학습 중, validation loss는 epoch 종료 시점 계산이라는 차이도 있다. 같은 지표인 train/validation 이진 Macro-F1·Accuracy도 같이 본다. 최고 validation epoch가 마지막 epoch와 다르면 최고 가중치를 사용한다.

정확도만 높아도 정상 오탐이 많을 수 있다. 이진 Macro-F1은 정상/공격 F1의 동일 가중 평균이고 FAR는 실제 정상 중 공격으로 오탐한 비율이다. 세부 유형 Macro-F1과는 다르다. 학습 곡선만으로 일반화 성공을 확정하지 않는다.

## 인계·재현

```powershell
python nids/scripts/verify_pytorch_run.py --run nids/runs/b-nids-torch-20261124-01
```

저장된 실행 폴더 전체와 B 결과 메모를 인계한다. 수신자는 `nids/pytorch_mlp.py`가 포함된 최신 저장소와 PyTorch를 설치해야 joblib 안의 사용자 정의 클래스를 불러올 수 있다. model.pt만 사용할 때도 저장한 전처리·구조·클래스 순서를 함께 사용한다. 임의 외부 joblib 가중치를 로드하지 않는다.

Git에는 소스·노트북·작은 집계 보고서만 넣고 모델·대용량 예측은 넣지 않는다. 현재 UI는 예시 데이터이며 이번 모델을 학습했다고 실제 웹/API 연결이 자동 완료되는 것은 아니다. A의 다른 알고리즘 모델이 도착한 뒤 같은 프로필/클래스/관측으로 50:50 평균하고, 네 모델 고정 뒤 test/Farm 평가를 진행한다.

## 공식 학습 자료

- [신경망 구성](https://docs.pytorch.org/tutorials/beginner/basics/buildmodel_tutorial.html)
- [학습 루프](https://docs.pytorch.org/tutorials/beginner/basics/optimization_tutorial.html)
- [CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html)
