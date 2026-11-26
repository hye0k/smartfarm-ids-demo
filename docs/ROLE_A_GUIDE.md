# 역할 A — NIDS 개발

## 사용할 자료

external_v5_nids_development.zip을 새 폴더에 푼다. 데이터는 data/external_x_v5/source_nids에 있다. ToN Zeek13 원본의 train으로 모델·전처리를 학습하고 model_validation으로 모델·설정·내부 앙상블을 고른다. X는 개별 모델 개발에 쓰지 않는다.

## 순서

1. DATA_SOURCES.md에서 원본→가공→내 폴더를 읽고 FEATURE_COMPATIBILITY.md에서 입력 의미를 확인한다.
2. cross_dataset/notebooks/IDS_start.ipynb에서 ROLE='A', ALGORITHM을 직접 선택한다. 먼저 SMOKE_CHECK=True로 작은 실행·저장·복원을 확인한다.
3. False로 바꾸고 새 실행 폴더로 본학습한다. RF/XGBoost/PyTorch MLP는 예제이며 다른 모델도 자유다.
4. 외부 model_validation의 정상/공격 Macro-F1·공격 Recall·FAR·혼동행렬·실패 사례를 기록한다. FAR은 실제 정상 중 오탐 비율이다. 지원이 없는 유형의 점수를 만들지 않는다.
5. A/B 담당자끼리 최종 IDS 방식 하나를 고정한다. X 점수로 모델을 바꾸지 않는다.

```powershell
python -m cross_dataset.check_ready --data data/external_x_v5 --source-only --modality nids --out runs/A-data-check.json
python -m cross_dataset.train --data data/external_x_v5/source_nids --role A --model mlp --out runs/A-first --smoke
```

위 mlp는 예시이며 rf/xgb로 바꿀 수 있다. 입력 ID는 피처가 아니다. 전처리는 train에만 fit한다. 기술 점검 점수를 최종 성능으로 보고하지 않는다.

## 모델링 이후 제출할 것

실행 폴더 전체(pipeline.joblib, training_config.json, result.json, system_provenance.json), 실행 환경·명령, 선택 이유, 피처 목록·한계, 오탐·누락 사례를 전달한다. 자유 모델은 같은 출력 Contract의 실행 어댑터를 제공한다.

각 IDS는 같은 event_id의 status·attack_score·선택적 attack_type을 출력한다. 제공 예제는 공격 점수 1-P(Normal), 유형 null이다. 오류·입력 부족은 점수 null이며 정상/0으로 만들지 않는다.

B/D가 고정 모델을 같은 X 검증 사례에 실행해 비중·기준을 고르고, 별도 시험을 진행한다. A/C는 오류·입력·유형별 지원 수를 검수한다. 웹은 실제 저장 결과를 보여준다.

## 주의할 점

NIDS 공통 입력은 13개다. 서비스 제외12 비교도 가능하며 최종 모델은 의미 있는 입력 10개 이상을 유지한다. 서비스 편중·결측·학습/검증 입력 반복을 함께 보고한다. X의 필수 시간·카운터가 부족하면 invalid_input을 반환한다. 이전 NF5 모델은 이번 최종 모델로 쓰지 않는다.
