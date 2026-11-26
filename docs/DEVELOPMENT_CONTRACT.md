# 개발 Contract — 외부 학습·X 공동 평가 v4

## 1. 실험의 경계

실험 ID는 `external-train-x-eval-v4`다. NIDS와 HIDS는 **서로 다른 외부 데이터셋으로 학습·개별 모델 선택**하고, **X-IIoTID는 두 IDS의 공동 가중치 검증·최종 시험 전용**으로 사용한다. X로 개별 모델, 전처리 통계, 점수 보정기를 학습하거나 모델·피처·내부 앙상블을 선택하지 않는다.

HIDS 외부 개발 자료는 CIC-YNU-IoTMal 2026 x86 SAR이며, X와 비교 가능한 자원 지표 18개로 가공했다. source train 37,472행, model_validation 8,621행을 제공한다. 동일 프로그램 Hash는 분할을 넘지 않는다. 단, 수집 환경·공격 정답의 의미·표준편차 계산 방식이 완전히 같다는 보장은 없다. 이 한계를 명시한 비교용 입력이며, 실제 X 탐지 성능은 모델 고정 후 평가해야 한다.

모델·라이브러리·저장 형식은 자유다. RF/XGBoost/MLP는 제공 예제일 뿐 역할별 강제가 아니다. 각 IDS 내부 단일 모델 선택/앙상블은 외부 원본의 model_validation에서 정해 IDS당 출력 하나를 고정한다.

## 2. 입력 정합 승인

각 파트는 원본 컬럼→공통 의미→단위→관측 대상→집계 구간→결측 처리의 매핑표를 제출한다. 없는 피처를 0으로 만들어 맞추거나 정답을 보고 입력을 구성하지 않는다. NIDS/HIDS의 피처를 서로 같게 만드는 것이 아니라 **각 IDS의 외부 학습 입력과 X 평가 입력을 각각 맞춘다.**

현재 NIDS 프로필은 `nf-x-network5-v1`: ip_protocol, packets_total, packet_imbalance, ip_bytes_total, ip_byte_imbalance. 추출 도구·환경 차이는 남는다. X의 host30은 사용 가능한 목표 관측의 참조 목록이며 HIDS 학습 피처 강제가 아니고 외부 호환성 승인도 아니다.

## 3. 출력 약속은 유지

공통 출력 형식은 `output-fusion-v1`이다. 배치에는 contract_version, evaluation_id, split, modality, system_sha256, records를 넣는다. records는 event_id, observation_id, status, attack_score, attack_type을 담는다. 정확한 JSON Schema는 `contracts/ids_output.schema.json`을 따른다.

- split은 X의 fusion_validation 또는 test다. evaluation_id는 새 X 평가 manifest의 지문으로 만든 `external-x:...`다. 기존 `x-joint:...` 결과는 재사용하지 않는다.
- status는 ok/unavailable/invalid_input/error다. ok의 점수는 0~1 유한 실수이며 클수록 공격 의심이다. 확률 모델은 1-P(Normal)을 사용한다. 점수 변환은 외부 개발 자료로만 고정한다.
- 실패/입력 부재는 점수·유형 모두 null이다. 정상/0으로 바꾸지 않는다.
- 공격 유형은 선택 사항이며 서로 다른 이름 체계를 강제 통일하지 않는다. 제공 v4 이진 기준 모델은 유형을 출력하지 않는다. 최종 가중합으로 새 유형·센서 고장을 추론하지 않는다.
- 같은 X 배포 행의 두 관측과 같은 event_id를 연결한다. 다른 데이터셋 행을 공격 이름으로 짝짓지 않는다.

## 4. 학습 출처 증빙 추가

출력 JSON에 임의 필드를 추가하지 않고 **별도 `system_provenance.json`**을 제출한다. 최소 항목은 protocol_id, modality, training_datasets, preprocessing_fit_datasets, individual_model_selection_datasets, target_used_for_model_fit=false, target_used_for_model_selection=false, feature_profile_id, feature_mapping_sha256, feature_alignment_status, technical_check_only=false, 모델/설정/데이터 버전 근거다.

feature_alignment_status는 매핑 검토를 통과하면 approved_with_exporter_caveat다. pending 상태는 결합 성능 검증을 시작하지 않는다. HIDS 내부 아티팩트 이름은 자유지만 모델·전처리·보정·내부 결합의 전체 지문을 출처 파일에 기록한다. 배치 system_sha256은 이 출처 파일의 SHA-256이다. 모델이 바뀌면 출처 파일·지문도 새로 고정해야 한다.

새 평가 입구는 `cross_dataset.fusion`이다. X 학습/개별 선택 선언, 미승인 매핑, 소규모 점검 모델, 출처 해시 불일치를 거부한다. 이 검사는 정직한 기록과 담당자 검토를 전제로 하며 거짓으로 작성한 학습 이력을 자동 인증하지는 않는다. 일반 `backend.output_fusion`은 저수준 구현이며 새 실험의 출처 검사를 대신하지 않는다.

## 5. X에서 허용하는 선택과 최종 주장

외부에서 각 IDS를 고정한 뒤 X fusion_validation에서 최종 비중·임계값 15후보만 비교한다. NIDS 비중 0/.25/.5/.75/1과 임계값 .3/.5/.7이며 Macro-F1 최대→FAR 최소→공격 Recall 최대→비중 .5 근접→임계값 .5 근접 순서다. test는 모든 설정을 고정한 뒤 평가한다.

최종 점수 S=wN×scoreN+(1-wN)×scoreH이며 S>=임계값이면 공격 의심이다. 한쪽 입력 실패·짝 미확인은 판단 보류다. 비중 0인 쪽도 현재 계약은 유효 관측을 요구한다. OR는 비교 기준이다.

X에서 비중을 선택했으므로 최종 통합은 **목표 환경 검증 자료로 정책을 조정한 외부 학습 모델의 결합 평가**다. 완전한 zero-shot 통합이라고 부르지 않는다. X 시험 점수를 보고 개별 모델이나 비중을 바꾸지 않는다.

## 6. 완료와 인계

NIDS nf-x-network5-v1(5개), HIDS cic-x-sar18-v1(18개)을 제공한다. 매핑 승인은 도구·집계 차이를 공개한 비교 실험을 뜻하며 완전한 계측 동등성 인증은 아니다.

각 파트는 외부 학습 기록·입력 매핑·실행기·모델·전처리·설정·출처 지문을 인계한다. 두 IDS 방식이 고정되면 X 검증으로 정책을 선택하고 별도 시험으로 평가한다. 최종 정책·단독/결합 비교·처리율·보류율·유형별 표본 수를 보관한다.

## 하나의 입력 사례

paired-case-v1은 event_id, evaluation_id, split과 nids/hids 관측 두 개를 담는다. 각 관측은 observation_id, feature_profile_id, features를 갖는다. 정답은 입력 묶음에 넣지 않는다. cross_dataset.event.paired_case는 같은 X event_id의 두 입력만 읽는다. cross_dataset.event.infer는 고정 모델·정책의 지문을 검사하고 점수 두 개와 최종 결과 하나를 반환한다. 하나가 없거나 잘못되면 판단 보류다. 다른 IDS의 피처 수를 강제로 맞추지 않는다.

제공 event 실행기는 joblib 예제 모델용이다. 다른 모델·저장 형식을 선택하면 같은 입력/출력 의미로 어댑터를 구현한다. 모델 파일은 팀이 만든 신뢰할 수 있는 파일만 읽는다.
