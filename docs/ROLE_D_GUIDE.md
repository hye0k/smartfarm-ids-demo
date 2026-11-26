# 역할 D — HIDS 외부 모델 개발

모델은 자유 선택이다. 제공 RF/XGBoost/PyTorch MLP는 실행 가능한 예제이며 특정 알고리즘 배정이 아니다. D는 CIC SAR18 source train으로 학습하고 같은 원본의 model_validation으로 모델·설정·점수 변환을 선택한다. 같은 IDS의 두 담당자가 협의해 단일 모델 또는 내부 앙상블을 하나로 고정한다. 서로 다른 IDS의 입력 피처를 같게 만들지는 않는다.

## 시작 순서

1. 자료실의 external_v4_hids_development.zip을 받는다. 새 폴더에 풀고 docs/FEATURE_COMPATIBILITY.md를 읽는다.
2. 코랩이면 cross_dataset/notebooks/IDS_start.ipynb를 열어 ROLE='D', ALGORITHM을 직접 선택한다. 먼저 SMOKE_CHECK=True로 연결·저장·복원을 확인한다. 이 점수는 최종 성능이 아니다.
3. 데이터 검사가 통과하면 False로 바꾸고 새 실행 폴더로 본학습한다. 결측 대체·스케일링은 train에서만 학습한다.
4. 모델 선택은 source model_validation만 사용한다. 정상/공격 Macro-F1, 공격 Recall, FAR, 혼동행렬·표본 수·실패 사례를 기록한다. FAR은 실제 정상 중 오탐 비율이다.
5. 상대 담당자와 IDS 내부 방식을 고정하고 전처리·점수 변환·모델·설정·출처 파일을 함께 인계한다. 이후 X를 보고 개별 모델을 다시 고르지 않는다.

```powershell
python -m cross_dataset.check_ready --data data/external_x_v4 --source-only --modality hids --out runs/D-data-check.json
python -m cross_dataset.train --data data/external_x_v4/source_hids --role D --model mlp --out runs/D-first --smoke
```

위 mlp는 예시이며 rf/xgb로 바꿀 수 있다. 다른 모델을 구현해도 같은 입력 의미와 공통 출력 Contract·출처 기록을 지키면 된다.

## 전달물과 이후 일

실행 폴더 전체(pipeline.joblib, training_config.json, result.json, system_provenance.json), 실행 명령·환경, 선택 이유, 피처 정합과 한계, 오류/누락 사례를 전달한다. 공격 점수는 클수록 공격이며 제공 이진 예제는 공격 유형을 출력하지 않는다. 유형이 필요하면 외부 라벨로 학습 가능한 별도 출력만 추가한다.

통합 담당 B/D는 두 IDS의 고정 출처를 검사하고 X fusion_validation 입력만 모델에 넣어 점수를 만든 뒤 별도 truth로 가중치·기준을 선택한다. 최종 시험까지 모델/점수 변환을 고정한다. A/C는 데이터·단독 오류·희귀 유형 검수와 결과 해석을 함께 맡는다. 웹은 실제 저장된 결과를 읽는 데모이며 자동 차단은 하지 않는다.

## 반드시 설명할 한계

HIDS 외부 개발 자료는 CIC-YNU-IoTMal 2026 x86 SAR이며, X와 비교 가능한 자원 지표 18개로 가공했다. source train 37,472행, model_validation 8,621행을 제공한다. 동일 프로그램 Hash는 분할을 넘지 않는다. 단, 수집 환경·공격 정답의 의미·표준편차 계산 방식이 완전히 같다는 보장은 없다. 이 한계를 명시한 비교용 입력이며, 실제 X 탐지 성능은 모델 고정 후 평가해야 한다.
