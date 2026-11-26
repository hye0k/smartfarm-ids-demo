# 공통 개발 계약 — joint-v2

현재 데이터 x-joint-grouped-v2, NIDS joint-x-network26-v2, HIDS joint-x-host30-v2, 공통 라벨 x_iiotid_joint_v2. 클래스로는 manifest의18개 순서를 그대로 사용하고 Normal은0이다. 같은 pair_id의 두 입력을 사용한다. 인덱스·정답·출처/그룹 필드는 모델 입력에서 제외한다.

기존 Prediction/ModelManifest/Report 0.1.0 스키마를 호환 가능한 입출력으로 유지하고, 가중 결과·정책은0.2.0-experimental, 네 모델 잠금·웹 봉투는joint-v2로 구분한다. 프로필·데이터 해시가 다르면 새 실험이며 혼합하지 않는다.

모델 인계는 pipeline.joblib·feature_contract.json·manifest.json·run_meta.json·result.json·model_validation_predictions.parquet 전체다. 같은 IDS의 두 알고리즘은 달라야 하며 같은 입력·클래스·분할을 사용한다. 두 파트 모두 이번 새 분할로 재학습한다. 옛 모델을 새 run_meta로 이름만 바꾸지 않는다.

학습은 train, epoch/모델 선택은 model_validation, 파트 평균 후 두 IDS 비중/기준 선택은 fusion_validation, 마지막 비교는 test다. 네 모델 잠금 전에 fusion_validation/test 예측을 생성하지 않는다. 정책 선택 뒤 모델을 바꾸면 검증·잠금부터 다시 한다. 시험 보고 정책을 바꾸지 않는다.

개별 유형=argmax, 공격 여부=유형!=Normal, attack_score=1-P(Normal). 같은 IDS 클래스 점수는50:50 평균. 최종 S=wN*pN+wH*pH, S>=threshold일 때 공격 의심. 개별 판정·유형과 binary_disagreement를 보존한다. 입력 누락/오류·짝 없음은 보류, 고장 미지원=null, 자동 대응=false.

web_replay.json은 protocol_version=joint-v2, dataset_id, technical_check_only, 데이터/잠금/선택 SHA, policy, events8개와 report를 담는다. 각 event의 result는 OR 참고, weighted_result는 실제 적용 정책이다. 기술 점검은 demo_only/mock, 본실험은 validation_selected_not_tested/model로 구분한다. 후자는 독립 시험을 수행한 결과여도 정책 생성 당시 상태명을 유지하며 evaluation.json으로 시험 수행을 증명한다. 웹의 선택 사례 보고서는 metrics=null, 전체 지표는 evaluation.json이다.

로컬 GET /api/health·/api/replay는 저장 결과 제공이며 실시간 추론/공격 API가 아니다. 웹 JSON 불러오기는 형식/일관성 검사이며 모델/출처 독립 인증 기능이 아니다. [실행 안내](../joint_ids/README.md)를 따른다.
