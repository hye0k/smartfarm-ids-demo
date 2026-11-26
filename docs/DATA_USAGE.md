# 데이터 용도 — 외부 학습·X 공동 평가 v3

모델 자체를 배우고 고르는 일은 외부 원본에서, 두 IDS 비중을 고르는 일과 최종 시험은 X에서 한다. 한 번의 행 무작위 4분할이 아니라 **출처 자체를 분리**한 설계다.

| 구간 | 원본 | 수 | 용도 |
|---|---|---:|---|
| NIDS source train | NF | 38,084 | 모델·전처리·점수 변환 학습 |
| NIDS source model_validation | NF | 9,556 | 개별 모델·피처·설정·내부 결합 선택 |
| HIDS source train/model_validation | 별도 외부 자료 미확정 | 미준비 | X 호환 입력 검수 후 별도 구성 |
| target fusion_validation | X | 18,923짝 | 두 IDS 고정 후 비중·최종 임계값만 선택 |
| target test | X | 3,857짝 | 고정한 전체 시스템 시험 |

`source_nids/`에는 train_inputs/labels.parquet, model_validation_inputs/labels.parquet, manifest.json이 있다. 입력에서 row_id를 빼고 피처5개만 읽는다. target_x의 각 구간에는 inputs/nids.parquet, inputs/hids.parquet, ground_truth/truth.json, output_templates가 있다. pair_id는 연결용이며 모델 입력이 아니다.

기존 X train/model_validation을 이름만 바꿔 외부 학습이라고 부르지 않는다. 원본 X 선택 사례를 목표 평가로 재구성하고 공통5 반복을 다시 통제했다. 바뀐 evaluation_id와 새 출력 템플릿만 사용한다. 이전 X 학습 모델·가중 정책·시험 결과는 호환되지 않는다.

전처리 fit, 개별 모델 선택, 유형 매핑 선택, 개별 점수 보정은 외부 개발 자료만 사용한다. X 검증 점수를 보고 NIDS/HIDS를 튜닝하면 현재 프로토콜 위반이다. X에는 최종 비중·임계값을 맞추므로 통합 결과를 완전 zero-shot이라고 부르지 않는다.

NF 표본은 클래스별 상한과 반복/정답충돌 제외를 거친 고유 패턴 표본이다. X도 대표 선택과 15,066시험 후보의 공통5 반복 제외로 분포가 바뀌었다. 원본 비율·현장 FAR을 그대로 추정하는 자료가 아니다. HIDS 외부 입력 정합은 아직 미승인이다.
