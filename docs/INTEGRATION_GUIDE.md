## 통합의 입력과 최종 출력

각 파트의 모델을 통합부에 직접 이식하는 것이 아니라 IDS당 공통 출력 한 개를 받는다. 입력은 같은 사례의 NIDS/HIDS 공격 점수0~1과 상태/버전이다. 최종 결과는 가중 점수와 임계값으로 정한 공격 의심/공격 경보 없음/판단 보류 하나다.

공격 유형은 각 IDS의 참고 근거다. 다른 namespace의 유형 문자열을 임의로 합쳐 최종 공격 종류나 고장 원인을 확정하지 않는다.

## 모델 고정부터 최종 시험까지

| 단계 | 통합 담당자가 할 일 | 통과 조건 |
|---|---|---|
| 파트 인계 | NIDS/HIDS 실행기·점수 의미·시스템 명세 받기 | 각 IDS 내부 모델/점수 변환/내부 결합이 고정됨 |
| 입력 대응 | 같은 evaluation_id·split·event_id·관측 ID 검수 | 실제 대응 근거와 전체 사례 coverage 일치 |
| 검증 예측 | fusion_validation 입력을 두 IDS에 실행 | 정답을 추론 입력에서 제외, 누락은 명시 상태 |
| 정책 선택 | 사전 고정15개 후보 비교 | 선택 이유·전체 후보·시스템 해시·validation IDs 저장 |
| 최종 시험 | test 입력을 고정 시스템에 실행하고 정답 비교 | validation/test ID 중복 없고 같은 시스템 해시 |
| 비교·내보내기 | 단독/OR/고정 평균/선택 정책·보류율 비교 | result.json·표본수·한계·선택 사례 보고서 |

짝이 없거나 HIDS가 공동 입력을 처리할 수 없다면 형식 검사까지만 진행하고 실제 결합 성능 검증은 완료로 표시하지 않는다.

## 가중치·임계값은 어떻게 정하나

S=wN×scoreN+(1-wN)×scoreH. S>=threshold이면 공격 의심이다. 현재 후보는 wN=0/.25/.5/.75/1과 threshold=.3/.5/.7의15개다. 검증 Macro-F1 최대 → FAR 최소 → 공격 Recall 최대 → .5/.5에 가까운 순서로 선택한다. 단독/OR 기준은 각 공격 점수0.5, 고정 평균은50:50·임계값0.5다.

허구 수치로 scoreN=.8, scoreH=.2일 때 wN=.75면 S=.65로 공격 의심, wN=.25면 S=.35로 공격 경보 없음이다. 이것은 비중에 따라 **최종 판단 하나가 달라지는 방식**의 설명이며 실제 최적 정책이 아니다. 경계값이 기준과 같으면 공격 의심이다.

한쪽 비중이0 또는1로 선택되면 실질적으로 단독 점수가 선택된 결과다. 이를 두 IDS의 시너지 증거라고 부르지 않는다. 후보가 적다는 한계가 있고, test를 본 뒤 탐색 범위를 늘리지 않는다.

## 출력 파일 만들기 — 제공 예제와 독립 구현

기본 예제로 학습한 경우 통합 담당 단계에서 다음과 같이 각 파트의 고정 모델 출력을 만든다. 별도 구현 HIDS는 같은 출력 Contract를 만드는 자체 생성기를 사용한다.

```powershell
python -m joint_ids.export_outputs --data data/joint_ids_v2 --run runs/NIDS-final --split fusion_validation --out nids-validation.json
python -m joint_ids.export_outputs --data data/joint_ids_v2 --run runs/HIDS-final --split fusion_validation --out hids-validation.json
```

같은 IDS의 두 모델을 평균하기로 개발 검증에서 정했다면 선택적으로 `backend.ensemble_outputs`를 사용한다. 입력의 사건/관측 ID·split·modality가 같아야 한다. 서로 다른 파트 NIDS/HIDS를 이 내부 평균 명령으로 먼저 섞지 않는다.

```powershell
python -m backend.output_fusion select --nids nids-validation.json --hids hids-validation.json --truth data/by_purpose/03_fusion_validation/ground_truth/truth.json --out policy.json
python -m backend.output_fusion test --nids nids-test.json --hids hids-test.json --truth data/by_purpose/04_test/ground_truth/truth.json --policy policy.json --out result.json
```

두 번째 명령 전에 고정 모델로 test 출력 JSON을 별도로 생성한다. 명령에 쓰는 최종 파트 모델 폴더명은 예시이며 실제 인계 경로로 바꾼다. 소규모 기술 점검 모델은 실제 평가 출력 어댑터에서 거부된다.

## 엇갈림·누락·오류의 처리

두 점수가 달라도 가중합으로 최종 판정한다. 한쪽 점수가 없거나 error/invalid_input이면 최종 insufficient_evidence다. 현재 계약은 비중이0인 파트라도 두 관측이 모두 유효해야 점수를 낸다. 한쪽 실패 시 자동으로 다른 비중을1로 바꾸지 않는다.

개별 유효한 공격 근거는 evidence로 보존하지만 최종 판정과 구분한다. 실제 연결이 없는 행을 같은 event_id로 임의 수정해서 통과시키지 않는다. 형식 검사는 모델의 진실성이나 원본 수집 정합을 독립 인증하는 시스템이 아니다.

## 성능을 어떻게 공정하게 비교하나

최종 평가의 기본 단위는 정상/공격 이진 판단이다. Macro-F1은 정상 F1과 공격 F1을 같은 비중으로 평균한다. FAR은 FP/(FP+TN), 공격 Recall은 TP/(TP+FN)이다. 이 수식의 대상은 처리된 사례이며 전체 분모·처리율·보류율도 함께 기록한다.

result.json의 comparison은 각 방법의 처리 가능한 사례 기준이고 comparison_common_coverage는 두 IDS가 모두 유효한 공통 사례 기준이다. 처리율이 다른 방법의 점수만 비교해 우월하다고 하지 않는다. 희귀/미지원 유형은 support와 함께 해석하고 표본0의 성능은 만들지 않는다.

선택 규칙은 현재 일반 Macro-F1 기준이다. 실제 운영 오탐/누락 비용·경보 예산을 검증한 것은 아니다. 가중치 선택의 불확실성이나 반복 seed 안정성은 추가 평가 과제로 남길 수 있다.
