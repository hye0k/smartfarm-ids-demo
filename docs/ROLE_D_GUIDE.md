# 역할 D — HIDS 개발

## 사용할 자료

external_v5_hids_development.zip을 새 폴더에 푼다. 데이터는 data/external_x_v5/source_hids에 있다. CIC SAR18 원본의 train으로 모델·전처리를 학습하고 model_validation으로 모델·설정·내부 앙상블을 고른다. X는 개별 모델 개발에 쓰지 않는다.

## 순서

1. DATA_SOURCES.md에서 원본→가공→내 폴더를 읽고 FEATURE_COMPATIBILITY.md에서 입력 의미를 확인한다.
2. cross_dataset/notebooks/IDS_start.ipynb에서 ROLE='D', ALGORITHM을 직접 선택한다. 먼저 SMOKE_CHECK=True로 작은 실행·저장·복원을 확인한다.
3. False로 바꾸고 새 실행 폴더로 본학습한다. RF/XGBoost/PyTorch MLP는 예제이며 다른 모델도 자유다.
4. 외부 model_validation의 정상/공격 Macro-F1·공격 Recall·FAR·혼동행렬·실패 사례를 기록한다. FAR은 실제 정상 중 오탐 비율이다. 지원이 없는 유형의 점수를 만들지 않는다.
5. C/D 담당자끼리 최종 IDS 방식 하나를 고정한다. X 점수로 모델을 바꾸지 않는다.

```powershell
python -m cross_dataset.check_ready --data data/external_x_v5 --source-only --modality hids --out runs/D-data-check.json
python -m cross_dataset.train --data data/external_x_v5/source_hids --role D --model mlp --out runs/D-first --smoke
```

위 mlp는 예시이며 rf/xgb로 바꿀 수 있다. 입력 ID는 피처가 아니다. 전처리는 train에만 fit한다. 기술 점검 점수를 최종 성능으로 보고하지 않는다.

## 모델링 이후 제출할 것

실행 폴더 전체(pipeline.joblib, training_config.json, result.json, system_provenance.json), 실행 환경·명령, 선택 이유, 피처 목록·한계, 오탐·누락 사례를 전달한다. 자유 모델은 같은 출력 Contract의 실행 어댑터를 제공한다.

각 IDS는 같은 event_id의 status·attack_score·선택적 attack_type을 출력한다. 제공 예제는 공격 점수 1-P(Normal), 유형 null이다. 오류·입력 부족은 점수 null이며 정상/0으로 만들지 않는다.

B/D가 고정 모델을 같은 X 검증 사례에 실행해 비중·기준을 고르고, 별도 시험을 진행한다. A/C는 오류·입력·유형별 지원 수를 검수한다. 웹은 실제 저장 결과를 보여준다.

## 주의할 점

HIDS는 9종 지표의 10초 평균·표준편차 18개다. 입력·학습 표는 이전 SAR18과 같으므로 기존 모델이 있으면 학습 출처·지문을 확인해 재사용 여부를 결정한다. CIC 악성코드 실행과 X 공격 사건의 차이, SAR 집계·장비 차이가 있다. 고장 진단 성능으로 해석하지 않는다.


## 이전 SAR18 모델이 이미 있는 경우

데이터 파일·입력·매핑·모델 지문이 같고 X로 개별 학습하지 않은 완료 모델만 재사용한다. 새 폴더로 출처를 갱신하며 가중치는 바꾸지 않는다. 기술 점검 모델이나 다른 내부 형식은 이 예제에 억지로 맞추지 말고 담당자와 검수한다.

```powershell
python -m cross_dataset.migrate_hids --data data/external_x_v5/source_hids --run runs/old-hids --out runs/reviewed-hids-v5
```
