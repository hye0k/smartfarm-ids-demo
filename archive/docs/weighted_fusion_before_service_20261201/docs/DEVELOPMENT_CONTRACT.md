# 개발 Contract — 독립 IDS 인계와 가중 통합

기준: `team-ids-v7` / 공통 출력 `output-fusion-v1` / 개정 `2026-11-27-r2`.

각 팀은 원하는 모델을 만들되 **다른 사람이 실행하고 같은 사건의 점수를 비교할 수 있게 전달**한다. 역할 배정은 유지한다. HIDS에 CIC·18개 피처·특정 프레임워크·모델 저장 형식을 강제하지 않는다.

## 1. 모델팀이 전달할 것

| 제출물 | 작성할 내용 |
|---|---|
| 고정 모델과 전처리 | 실제 추론 파일 또는 버전이 고정된 서비스, 필요한 실행 코드·설정 |
| 입력 설명 | 이름·순서·자료형·단위·방향·대상 장비·관측 구간·필수 항목·누락 처리 |
| 설치·실행 설명 | 런타임·패키지 버전과 설치 방법, 입력·출력 경로를 받는 추론 명령 하나 |
| 점수 설명 | 0~1에서 클수록 공격 의심인 점수의 계산법과 정상 클래스 매핑 |
| 단독 판정 정책 | 개별 검증에서 확정한 기준값과 근거. 통합 담당이0.5로 추정하지 않음 |
| 근거·버전 | 학습·검증 자료와 분할 근거, 모델·전처리·코드·설정의 해시와 재현 환경 |
| 인계 예제 | 정상 입력과 실패 입력, 두 번 실행한 공통 출력, 기대하는 상태 |

`COMMON/contracts/templates/ids_handoff.template.json`을 복사해 작성한다. 입력 설명과 모델 형식은 자유다. 빈칸·null은 미완료 표시로 검사에 통과하지 않는다. 모델·전처리뿐 아니라 실행 코드·입력 설명·의존성·단독 정책 파일도 해시 목록에 포함한다. 서비스라면 불변 릴리스ID와 모델·코드 버전 근거를 전달한다.

추론 명령 예시는 `YOUR_RUNTIME predict_entrypoint --input {input} --output {output}`이다. 특정 런타임이나 공통 입력 형식을 강제하지 않는다. 추론 명령이 학습이나 기준 재선택을 실행해서는 안 된다.

## 2. 공통 출력 — 기존 형식 유지

`COMMON/contracts/ids_output.schema.json`을 따른다. 배치에는 `contract_version`, `evaluation_id`, `split`, `modality`, `system_sha256`, `records`가 있다.

```json
{
 "contract_version":"output-fusion-v1",
 "evaluation_id":"demo:handoff",
 "split":"demo",
 "modality":"hids",
 "system_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
 "records":[{"event_id":"case:1","observation_id":"host:1","status":"ok","attack_score":0.82,"attack_type":null}]
}
```

점수와 해시는 모양을 설명하는 예시다. 실제 실행에서는 실제 시스템 지문을 넣는다.

| 항목 | 규칙 |
|---|---|
| event_id | 같은 사건은 양쪽에서 같은ID. 배치 내 중복 금지, 순서 대신ID로 연결 |
| observation_id | 해당 네트워크·호스트 관측ID. 원본 연결표와 일치 |
| status | ok / unavailable / invalid_input / error |
| attack_score | 유효할 때만0~1 연속 점수. NaN·무한대 금지. 단독 기준으로0/1화하지 않음 |
| attack_type | 지원하고 검증한 경우만 제공. 이진 모델·고장 유형·미지원은null |

실패한 행도 삭제하지 않는다. `ok` 이외에는 점수와 유형이null이다. 필수값 누락·잘못된 입력은`invalid_input`, 관측 자체가 없으면`unavailable`, 추론 실패는`error`다. 고장 점수를 공격 점수로 바꾸지 않는다. 점수가 실제 사고 확률로 보정됐다고 가정하지 않는다. 내부 보정은 개별 검증 단계에서 마친다.

## 3. 같은 사건과 여러 관측을 묶는 규칙

`COMMON/contracts/templates/pairing_spec.template.json`에 다음을 작성하고 실제 원본으로 검수한다. 특정10초 구간이나 특정 HIDS 피처를 강제하는 규칙은 아니다.

| 항목 | 결정할 내용 |
|---|---|
| 사례 단위 | 원본 연결행 하나인지, 장비의 일정 시간 구간 하나인지 |
| 대상 연결 | 장비ID·IP·실행ID를 어떤 원본 근거로 대응시키는지 |
| 시간 규칙 | 시간대·길이·시작점·경계 포함 방식·허용 오차 |
| 정답 의미 | 두 관측에 공통으로 적용할 정상/공격의 의미와 원본 근거 |
| 여러 관측의 집계 | 사례에flow가 여러 개면 고정한 평균·최대·검증된 방식으로 점수 하나 생성. 호스트도 동일 원칙 |
| 분할 그룹 | 같은 장비·실행·호스트 구간을 공유하는 관련 관측의 조정/시험 분리 방법 |
| 실패 처리 | 필수 관측이 없으면 판단 보류. 같은 공격 이름만으로 다른 사건을 연결하지 않음 |

`identity`는 사례당 관측이 이미 하나인 경우다. 집계 방식은 원본 구조와 검증 근거를 보고 통합 비중 선택 전에 고정한다. 최종test를 보고 평균에서최대로 바꾸지 않는다. 연결표에는 원래 관측ID 목록과 구간을 남긴다. 같은 관측이 여러 사례에 재사용되면 해당 사례를 같은 분할 그룹으로 묶는다.

입력 변환은 실제 원본의 값 추출·단위 변환·검증된 계산이다. 없는 필수 피처를0·평균으로 만들지 않는다. 현재X는 NIDS13개 중 필수8개가 부족하므로 통합 검수 미승인을 유지한다.

## 4. 비중 선택 — 재현율을 유지하면서 오탐 줄이기

`S = w × NIDS점수 + (1-w) × HIDS점수`. `S >= t`면공격의심, 그미만이면공격경보없음이다. 한쪽이 실패하면 판단 보류이며 남은 점수를 임의로 재가중하지 않는다. w=0/1 비교도 같은 공통 관측 범위에서 한다.

비중 탐색 전에 `COMMON/contracts/templates/evaluation_spec.template.json`을 작성한다.

- **비교 기준IDS:** 기본 권장은NIDS. 다른 기준을 쓰면 비중 탐색 전에 명시한다.
- **단독 기준:** 각 팀이 개별 검증에서 확정한 값과 근거를 기록한다. B 단독은0.42지만 새 A/B 앙상블은 그 실행기의 기준을 별도로 확정한다.
- **재현율 허용 감소폭:** 기본0.0. 0.01은1%p 허용이라는 뜻이며 변경하면 시험 전에 명시한다. 자동 완화하지 않는다.
- **공통 입력 처리 비율 하한:** 기본1.0. 일부 판단 보류를 허용하려면 탐색 전에 명시하고 전체·클래스별 누락을 보고한다.

모델·전처리·변환기·집계·단독 기준을 고정한 뒤 `fusion_validation`에서 기준IDS의 공격 재현율을 계산한다. 이 값에서 허용 감소폭을 뺀 하한을 지키는 후보 중 **FAR이 가장 낮은 후보**를 선택한다. 동률이면 높은 공격 재현율→높은Macro-F1→0.5에 가까운 비중·기준 순이다. 이 선택이 최종test에서도 재현율 유지를 보장하지는 않는다.

비중 후보는0/0.25/0.5/0.75/1, 최종 기준 후보는0.3/0.5/0.7과 양쪽 단독 기준의 합집합이다. 기준IDS를 그대로 쓰는 후보도 포함한다. 조건을 충족하지 못하면 선택을 중단하고, FAR이 줄지 않으면 ‘개선 없음’으로 기록한다. 단일IDS인w=0/1이 최선이면 두IDS결합의 이점을 입증했다고 말하지 않는다.

최종test에서 단독IDS·동일비중0.5/기준0.5·선택비중·OR참고값을 비교한다. **단독과OR에는 각IDS의 확정 기준을 적용**한다. 공통 유효 사례에서 비교하되 전체 처리 가능 비율과 판단 보류도 보고한다. 시험 자료로 비중을 다시 고르지 않는다.

## 5. 인계 통과 검사

모델팀이 다음 예제를 두 번 실행해 출력을 제출한다. 입력 파일은 각 모델에 맞게 만든다. 정상/공격 표본의 분류 성능과 이 연결 검사는 별개다.

| 예제 | 기대 상태 |
|---|---|
| 정상적으로 읽히는 입력 | ok, 유한한0~1 점수 |
| 필수값 누락 | invalid_input, null |
| 잘못된 단위 | invalid_input, null |
| NaN·무한대 등 비정상 수치 | invalid_input, null |
| 의도한 추론 실패 | error, null |
| 해당IDS의 관측 자체가 없음 | unavailable, null |

```text
python -m team_ids.check_handoff --root DELIVERY --manifest DELIVERY/handoff.json --output output1.json --repeat-output output2.json --expectations contracts/templates/handoff_expectations.json
```

검사기는 제출 파일·해시·공통 출력·누락 없는사건ID·오류상태·반복점수차이1e-6이하를 확인한다. 모델을 실행하거나 패키지를 설치하지는 않는다. 통합 담당은 설명대로 새 환경에서 직접 실행되는지도 확인한다. 제출 출력 검사만으로 모델 성능·선언 진위·실제 두 관측의 호환성을 인증하는 것은 아니다.

## 6. 통합 담당 실행과 변경 규칙

1. 각IDS 개발·인계를 완료한다. 내부 모델 후보와 앙상블은 각팀이 정한다.
2. 임시 점수로ID연결·가중합·판단 보류의 동작을 확인한다. 실제 탐지 성능이라고 부르지 않는다.
3. 실제자료의 사건 연결·입력 변환을 검수하고 고정한다.
4. 새 `COMMON/contracts/templates/adapter_acceptance.template.json`을 작성해 승인받는다. 기존ZIP의 옛 양식은 새 명세로 보완한다. 데이터 파일 자체를 다시 만들 필요는 없다.
5. 조정 자료에서 정책을 선택하고 별도test에서 고정 평가한다.

```text
python -m team_ids.fusion select --nids N_validation.json --hids H_validation.json --truth validation_truth.json --acceptance acceptance.json --out policy.json
python -m team_ids.fusion test --nids N_test.json --hids H_test.json --truth test_truth.json --acceptance acceptance.json --policy policy.json --out test_result.json
```

`acceptance.json`에는 양쪽 변환기 검수 근거·필수 입력 공급표·`pairing_spec`·`evaluation_spec`을 넣는다. 선택·시험에서 같은 버전과 명세를 사용한다. 템플릿의 빈칸과 미승인 상태로는 정책을 선택할 수 없다.

개정 전 Macro-F1 우선으로 만든 정책은 조정 자료에서 새 규칙으로 다시 선택해야 한다. 출력 형식은여전히output-fusion-v1이며 모델·역할을 다시 만들라는 뜻은 아니다. 모델·전처리·점수함수·변환기·집계·단독기준이 바뀌면 새버전으로 인계하고 정책도 다시 검증한다. 이미 본 시험 결과를 보고 개선한 모델은 같은자료를 새독립시험이라고 재사용하지 않는다.
