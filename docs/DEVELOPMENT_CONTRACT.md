# 개발 Contract — v5

## 1. 목표·데이터

하나의 사례 묶음(네트워크 관측+호스트 관측)을 각각 NIDS/HIDS에 넣고 두 공격 점수의 가중합으로 최종 결과 하나를 만든다. 원시 패킷 하나에서 CPU 값을 만들어내는 방식이 아니다. X 배포 행의 연결 관계를 사용하며 원본 로그 정합을 독립 검증한 것은 아니다.

실험 버전은 external-train-x-eval-v5다. NIDS는 ToN-IoT Zeek, HIDS는 CIC SAR 외부 train/model_validation으로만 개발한다. X는 공동 fusion_validation/test 전용이다. X로 개별 모델·전처리·점수 보정기를 학습하거나 모델·피처·내부 앙상블을 선택하지 않는다.

## 2. 입력·모델 선택

NIDS 입력 묶음은 ton-x-zeek13-v1(13개), 제공 HIDS는 cic-x-sar18-v1(18개)다. 모델·라이브러리는 자유다. RF/XGBoost/PyTorch MLP는 예제이며 강제 배정이 아니다. 각 IDS 내부 방식을 해당 외부 model_validation으로 정해 하나로 고정한다.

NIDS 최종 모델은 인코딩 전 의미 있는 입력 10개 이상을 사용한다. 서비스 제외12 비교는 허용하고 5개 비교 모델은 최종 결합에 넣지 않는다. 선택한 실제 입력 목록을 model_input_features에 기록한다. 원핫 열 수로 10개 조건을 채우지 않는다. 없는 피처를 0으로 채워 맞추지 않는다.

필수 네트워크 관측 부족·불가능한 패킷/IP 바이트 관계는 invalid_input이다. 해당 사례를 출력에서 삭제하지 않는다. 유효 지속시간 0은 유지하되 전송률만 결측이다. 선택적 결측 대체·로그 변환·스케일링·인코딩은 외부 train에만 fit한다. 센서 참값·고장 코드·정답·기존 IDS 경고·사례 ID는 모델 입력이 아니다.

## 3. 두 IDS가 반환할 형식

output-fusion-v1을 유지한다. 배치는 contract_version, evaluation_id, split, modality, system_sha256, records를 갖는다. 각 records는 event_id, observation_id, status, attack_score, attack_type이다. 정확한 형식은 contracts/ids_output.schema.json을 따른다.

- 같은 X 사례는 같은 event_id를 사용한다. NIDS 관측은 xn:, HIDS 관측은 xh:로 구분한다.
- status는 ok / unavailable / invalid_input / error다. ok의 attack_score는 0~1 유한 실수이며 클수록 공격 의심이다. 예제는 1-P(Normal)이다.
- ok가 아니면 점수와 유형은 null이다. 실패를 정상/0으로 바꾸지 않는다.
- attack_type은 선택 항목이고 제공 이진 예제는 null이다. 가중합으로 새로운 유형이나 고장을 추론하지 않는다.
- evaluation_id는 새 X manifest 해시의 external-x:...다. 이전 배포 결과와 섞지 않는다.

## 4. 출처·버전 고정

별도 system_provenance.json에 실험 버전·modality·학습/전처리/개별 선택 원본·입력 프로필·실제 입력 목록·매핑 지문·모델/설정 지문·technical_check_only를 기록한다. target_used_for_model_fit와 target_used_for_model_selection은 false다. system_sha256은 이 출처 파일의 해시다. 실제 모델·전처리·점수 변환이 바뀌면 지문도 갱신한다.

feature_alignment_status=approved_with_exporter_caveat는 공개한 도구·집계 차이를 전제로 한 비교 실험 승인이다. 완전한 계측 동등성 인증은 아니다. 다른 HIDS 내부 모델은 같은 출력·출처 약속과 검토된 입력 정합을 충족하는 어댑터를 제출한다. 내부 저장 형식은 자유다.

cross_dataset.fusion이 출처·매핑·지문과 NIDS 최소 입력 수를 검사한다. 기술 점검 모델, 이전 NF5 최종 모델, X로 개별 학습·선택한 선언은 거부한다. 이 기록 검사는 거짓 학습 이력을 자동 인증하지 않는다.

## 5. 최종 가중 판단

S=wN×scoreN+(1-wN)×scoreH, S>=임계값이면 공격 의심이다. 두 IDS가 다르게 판단해도 별도 OR 최종 판정을 만들지 않는다. 한쪽 입력 부재·실패·짝 불일치는 판단 보류다. 현재는 비중이 0인 쪽도 유효 관측을 요구한다.

X fusion_validation에서 NIDS 비중 0/.25/.5/.75/1 × 기준 .3/.5/.7의 15후보를 비교한다. Macro-F1 최대→FAR 최소→공격 Recall 최대→비중 .5 근접→기준 .5 근접 순서로 선택한다. test는 모델·점수 변환·정책을 모두 고정한 뒤 한 번 평가한다. 시험 결과를 보고 선택을 바꾸지 않는다.

단독 NIDS/HIDS·고정 평균·OR 참고·선택한 가중합을 같은 시험 사례에서 비교한다. 전체 사례의 처리율·보류율과 두 IDS가 모두 유효한 동일 사례의 지표를 함께 제시한다. 결합이 항상 낫다고 가정하지 않으며 비중 0/1도 결과로 보고한다. 점수는 실제 사고 확률이 아니고, X에서 정책을 조정하므로 완전한 무조정 외부 평가는 아니다.

## 6. 실행·인계

각 파트는 실행기·모델·전처리·설정·원본/분할/입력 매핑·외부 검증 결과·출처 파일을 인계한다. 제공 한 사례 실행기는 cross_dataset.event이며 joblib 예제 모델을 지원한다. 다른 형식은 같은 뜻의 어댑터를 만든다. 모델 파일은 팀이 만든 신뢰할 수 있는 파일만 읽는다.

HIDS 입력과 학습 표는 이전 SAR18과 같다. 기존 모델 재사용은 이전 학습 출처·파일 지문·실제 입력을 검수한 뒤 새 버전 출처 파일·X 출력을 만들어야 한다. 이전 가중 정책·NIDS5 모델은 재사용하지 않는다. 최종 산출물은 정책·시험 결과·단독 비교표·보류/오류 사례·웹 보고서다. 고장 원인 판별·실제 공격 실행·자동 차단은 이번 산출물이 아니다.
