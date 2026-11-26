# 개발 Contract — output-fusion-v1

## 1. 경계

NIDS와 HIDS는 독립 구현이다. HIDS의 피처 수·데이터셋·모델·언어·전처리·저장 형식을 통합부가 강제하지 않는다. 각 IDS는 실행 가능한 예측 인터페이스 또는 배치 출력 생성기를 제공한다. 역할별 모델 선택은 자유이며 동일 알고리즘 선택도 가능하다. 제공 train.py의 rf/xgb/mlp는 예제 지원 범위다.

통합부에 전달하는 것은 각 IDS의 **최종 출력 한 개**다. 파트 내부 모델 수·선택/앙상블 방식은 모델 선택용 검증에서 정하고 고정한다. NIDS/HIDS 피처 통일이나 공격 유형 명칭 통일은 필수가 아니다. 공동 평가의 사례·대상·관측 단위·정답과 split은 일치해야 한다.

## 2. 배치 JSON

기계 검증 스키마: contracts/ids_output.schema.json. 모든 행은 같은 IDS·평가 체계·split·시스템 버전이다.

```json
{
  "contract_version": "output-fusion-v1",
  "evaluation_id": "공동 평가 명세의 고정 ID",
  "split": "fusion_validation",
  "modality": "hids",
  "system_sha256": "모델·전처리·점수변환·내부결합 설정 묶음의 SHA256",
  "records": [
    {"event_id":"사례 ID","observation_id":"해당 IDS 관측 ID","status":"ok","attack_score":0.8,"attack_type":"선택적 유형"}
  ]
}
```

예시의 해시는 설명용 문자열이다. 실제로는 소문자 16진수 64자여야 한다. records에 정답·고장 코드·실제 온도 등 정답 유래 필드를 넣지 않는다. 검증/시험 전체 사례를 누락 없이 한 번씩 제출한다. 순서는 달라도 ID로 결합한다.

- status: ok / unavailable / invalid_input / error.
- attack_score: ok이면 [0,1]의 유한 실수. 클수록 공격 의심. 분류 확률이면 1-P(Normal). 다른 원점수는 개발 자료만으로 변환기를 맞춘 뒤 고정한다. 이 점수는 현장 사고 확률을 뜻하지 않는다.
- attack_type: 해당 IDS의 유형 또는 null. 서로 다른 이름도 허용한다. 값이 정상이라고 해서 공격 점수를 강제로 0으로 바꾸지 않는다. 최종 이진 판정은 가중 점수로만 정한다.
- 실패/누락이면 attack_score와 attack_type 모두 null. 빈 값이나 미지원은 정상/0으로 바꾸지 않는다.
- system_sha256: 모델뿐 아니라 전처리·점수 변환·내부 앙상블 설정까지 묶은 고정 아티팩트/manifest의 해시다. 검증 이후 하나라도 바꾸면 새 검증이 필요하다.

## 3. 공통 평가 명세와 정답

통합 담당자가 별도 truth JSON을 보유한다: evaluation_id, split, pairing_reference, records[{event_id,y_true,nids_observation_id,hids_observation_id}]. y_true는 정상0/공격1. 출처가 확인된 관측 ID로 두 IDS 출력을 연결한다. 같은 공격 라벨이라는 이유만으로 서로 다른 사건을 짝짓지 않는다. 공통 평가는 학습/개발 자료와 분리하고, 입력 어댑터는 정답 파일을 읽지 않는다.

준비된 X 데이터는 사용 가능한 공통 평가 경로다. HIDS가 다른 데이터/피처를 선택했다면 이 평가 사례를 처리할 입력 근거가 있어야 한다. 불가능하면 내부 학습·출력 형식 검증까지만 가능하고 가중치/결합 성능 검증은 보류한다. CSV 컬럼명을 바꾸는 것만으로 피처 의미가 맞는 것은 아니다.

## 4. 하나의 최종 결과

S = wN × scoreN + (1-wN) × scoreH. S >= threshold이면 attack_suspected, 그 외 no_attack_alarm. 두 입력 중 하나가 실패하거나 실제 연결이 확인되지 않으면 insufficient_evidence다. 한쪽 가중치가0이어도 현재 계약은 두 관측을 요구한다.

최종 결과의 핵심 필드는 event_id·final_label·attack_detected·combined_score·weights·threshold다. evidence는 개별 입력 점수/유형을 감사·설명 용도로만 보존한다. 최종 판정은 하나다. OR는 비교 지표에만 남긴다. 최종 공격 유형이나 고장을 점수 가중합으로 추론하지 않는다.

## 5. 고정과 평가

각 IDS 개발/내부 결합 선택 → 시스템 버전 고정 → fusion_validation으로 15개 정책 후보 비교 → 비중·임계값·시스템 해시 고정 → 별도 test 평가. 후보 wN=0/.25/.5/.75/1, threshold=.3/.5/.7. Macro-F1 최대, FAR 최소, 공격 Recall 최대, .5/.5 근접 순으로 선택한다. 시험 사례와 검증 사례 ID 중복·평가 ID 불일치·모델 해시 변경을 거부한다.

판단 보류는 정상으로 계산하지 않는다. 전체/정상/공격 표본 수, 처리율·보류율, 유효 사례 Macro-F1/FAR/Recall을 함께 보고한다. 처리 대상이 다른 비교는 공통 유효 부분에서도 따로 비교해야 한다. 결합 성능이 나빠도 그대로 보고한다.

## 6. 인계물

각 파트: 출력 생성기/실행 방법, 모델·전처리·점수 의미·해시 명세, model_validation 결과, 공동 검증/시험 JSON. HIDS 내부 전체 코드를 특정 경로로 이식할 의무는 없다. 단, 통합 담당자가 다시 실행할 방법은 제공한다.

통합: policy.json, 별도 test result.json, 단독/비교 지표·보류율·한계, 최종 판정 중심 웹/보고서. 공개 저장소에는 원본 데이터·개인 IP·가중치를 올리지 않는다.
