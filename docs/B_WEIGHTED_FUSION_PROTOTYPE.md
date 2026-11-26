# B의 두 IDS 가중 결합 시제품 — 2026-11-26

사용자가 두 IDS 결과의 가중 결합을 요청하여 만든 선택 실행용 시제품이다. 기존 NF/Farm NIDS·X-HIDS 학습, 같은 IDS 내부50:50, 개인 모델의 argmax 판정과 OR-v1·기존0.1.0 API는 유지한다. 웹에는 별도 가중 결합 시연을 추가했다. 이 기록은 B의 추가 개발이며 팀 공통 정책 적용 완료가 아니다. 노션의 공통 부분은 수정하지 않고 B 개인 검토로 관리한다.

## 추가한 구조

```text
네트워크 입력 → NIDS 내부 두 모델 평균 → pN·원래 유형/판정 ─┐
                                                       ├→ 가중 결합 → 별도 최종 판정
호스트 입력   → HIDS 내부 두 모델 평균 → pH·원래 유형/판정 ─┘
```

결합점수 S=wN·pN+wH·pH, 가중치 합은1이다. p는 기존 attack_score=1-P(Normal)이다. S>=threshold이면 공격 의심이다. 이는 기존 argmax와 다른 **새 최종 판정**이며 원래 두 판정·유형·namespace는 그대로 보존한다. 두 클래스 체계의 공격 이름을 평균하거나 고장 상태를 유추하지 않는다.

현재 점수는 보정된 사고 확률이 아니다. score_transform은 identity_uncalibrated로 명시한다. 가중 평균만으로 확률 보정이 된 것은 아니며, calibration 학습은 아직 구현/수행하지 않았다.

## 실행 규칙

| 조건 | 처리 |
|---|---|
| 같은 사건·두 입력 정상 처리·짝 검토 근거 있음 | 가중 계산 가능. 실험 정책 상태를 표시 |
| 같은 event_id만 있고 짝 검증 없음 | pairing_not_verified로 최종 판정 보류 |
| 가상 조합 | demo_only 정책만 계산; 허구 시연 표시 |
| 무관한 두 기록 | unpaired_records로 계산·공동 판정 보류 |
| 한쪽 없음·실패 | missing_or_failed_branch로 보류,0점 대입/가중치 재분배 없음 |
| 사건/실행ID 불일치 또는 같은 모달리티 중복 | 입력 거부 |
| 선택 정책과 모델ID/해시 불일치 | 판정 보류 |

보류를 정상으로 표시하지 않는다. 사용 가능한 개별 경고는 branch_predictions에 남는다. binary_disagreement는 원래 두 IDS의 공격 여부 불일치다. 최종 가중 판정과 원래 개별 판정이 달라도 값을 덮어쓰지 않는다.

## 가중치·임계값을 고르는 방법

기본 demo 정책은 wN=wH=0.5, threshold=0.5이며 **검증 전 예시값**이다. 실제 최적값이라고 부르지 않는다.

선택 도구는 검토된 paired validation에만 다음15조건을 비교한다.

- wN:0/0.25/0.5/0.75/1, wH=1-wN.
- threshold:0.3/0.5/0.7.
- 기준: 이진 Macro-F1 최대 → FAR 최소 → 공격 Recall 최대 → 동등가중/0.5에 가까운 조건 순.
- 기준선: NIDS·HIDS의 원래 argmax 판정, 두 원래 판정의 OR,50:50·threshold0.5.
- 개별 argmax와 score 임계값은 다른 규칙이므로 wN=1인 실험이 곧 원래 NIDS와 같다고 해석하지 않는다.

한 묶음에 pair_id·두 observation_id·split·정답·두 점수·원래 두 판정이 필요하다. 각 observation_id는 한 번만 들어간다. 여러flow에 같은 host창을 복제해 독립 표본인 것처럼 세지 않으며 필요하면 먼저 같은 사건/창 단위로 집계한다.

출처에는 validation, real_paired 또는 synthetic_fixture, pairing_verified, 실제 시간/대상/창 대응 검토문서 reference를 기록한다. 참이라는 표시만으로 시간 동기화가 자동 증명되는 것은 아니다. 실제 선택에는 두 모델ID와 해시도 필요하며 test행·짝 미검토·중복 관측·한쪽 클래스만 있는 선택 자료는 거부한다.

도구가 고른 결과도 validation_selected_not_tested다. 독립시험·운영 성능·보정된 확률을 입증하지 않는다. synthetic_fixture의 선택 결과는 무조건 demo_only다. 선택 자료로 초기 모델/보정기까지 학습하지 말고 별도 학습·보정 자료와 그룹 분할을 먼저 정해야 한다.

## 원본 점검 결과와 막힌 부분

[기계 판독 점검표](../nids/reports/weighted_fusion_input_feasibility.json)는 확보한 원본 CSV 해시를 provenance와 비교하고 헤더만 분석했다. 모델을 돌리거나 보류 test 점수를 읽지 않았다.

- X 원본68칼럼 안에 HIDS30피처는 모두 있다.
- NIDS13개 중5개는 Protocol·방향별 패킷·IP바이트 칼럼에 조건부 대응 후보가 있다. 정의·방향·결측 검토가 완료됐다는 뜻은 아니다.
- **방향별 DURATION2개, MAX_IP_PKT_LEN, 누적·방향별 TCP_FLAGS3개, TCP window2개는 없다. 총8개가 부족하다.**
- Duration 하나를 두 방향 시간으로 복제하거나 플래그의 일부bool로 전체bitmask를 복원하지 않는다. 부족한8개를0으로 채워 현재 NIDS 모델에 넣지 않는다.
- X 원본은 연구용 미러이며 원저자 배포본 직접 인증 자료가 아니다. Date/Timestamp·호스트 집계 창 대응도 별도 검토가 필요하다.

따라서 **현재 두 모델을 그대로 연결한 실제 가중치 검증은 아직 할 수 없다.** 가능한 다음 경로는 ①짝이 있는 PCAP+호스트 로그를 확보해13피처를 재추출하거나 ②X 네트워크 관측만으로 별도 프로필/모델을 개발하고 X-HIDS와 같은 그룹 분할에서 평가하는 것이다. 두 번째는 현재 NF 모델의 외부 검증이 아니라 별도 결합 실험이다. 이번에는 개인 모델을 재학습하거나 팀 분할·데이터를 변경하지 않았다.

## 코드와 재현

| 파일 | 역할 |
|---|---|
| backend/weighted_fusion.py | 가중 계산·사건/입력/정책 확인·불일치 보존·보류 |
| backend/fusion_selection.py | 검토된validation의 제한된 가중치/임계값 비교 |
| scripts/run_weighted_fusion.py | 공통Prediction JSON으로 실행 |
| scripts/select_weighted_policy.py | paired validation JSON 입력 → 선택 기록 |
| backend/fusion_evaluation.py | 선택 기록·모델 잠금을 확인하고 독립 paired test 평가 |
| scripts/evaluate_weighted_policy.py | 고정된 선택 파일을 입력받아 탐색 없이 비교 평가 |
| scripts/audit_weighted_pairing.py | 원본 해시·피처 정합 가능성 점검 |
| contracts/weighted_fusion*.schema.json | 별도0.2.0-experimental 결과·정책 규약 |

기존Prediction0.1.0을 입력으로 받고 별도 실험 결과를 반환한다. 기존report/OpenAPI는 유지하고, 웹은 별도 실험 보고서 봉투로 허구 가중 결과를 표시한다. 실제 서버 API와 학습 모델을 연결하기 전까지 실제 탐지라고 안내하지 않는다.

프로젝트 최상위에서 새 출력 파일명으로 실행한다. 아래는 **허구 입력의 기능 시연**이다.

```powershell
python scripts/run_weighted_fusion.py --predictions examples/weighted_predictions_demo.json --policy examples/weighted_policy_demo.json --linkage scenario_composition --out nids/runs/weighted-demo-new.json
python scripts/select_weighted_policy.py --input examples/weighted_selection_fixture.json --out nids/runs/weighted-selection-new.json
```

출력은 덮어쓰지 않는다. 실제 paired validation 자료가 준비되기 전에는 최적 가중치·실제 탐지율 향상·OR보다 낫다는 결론을 내리지 않는다. OR/가중치 계산의 기능 시험과 실제 탐지 성능 검증을 구분한다.

## 선택 → 고정 → 독립 평가를 구분하기

두 IDS가 완성되면 먼저 각각의 모델을 고정하고, **같은 사건의 네트워크/호스트 관측과 정답이 있는 validation**에서 가중치와 임계값을 선택한다. 현재 선택 도구는 15개 후보에서 이진 Macro-F1 최대 조건을 고른다. F1과 FAR의 동률 처리 규칙도 사전에 고정한다. 최종 test에서 가장 좋아 보이는 값을 고르는 방식은 사용하지 않는다.

예를 들어 NIDS 점수가 0.8, HIDS 점수가 0.2일 때 NIDS 비중이 0.75이면 합산 점수는 0.65다. 기준 0.5라면 경고, 기준 0.7이라면 경보 없음이 된다. 이는 설명용 숫자이며 실제 선택값이 아니다. 개별 NIDS 경고는 최종 판정과 별도로 계속 표시한다.

선택 출력의 `selection_manifest`에는 validation의 pair ID와 두 관측 ID가 들어간다. 평가 도구는 이 ID와 겹치거나 같은 호스트 관측을 여러 번 사용한 test 입력을 거부한다. 모델 ID/해시가 선택 당시와 달라도 거부한다. 다만 ID가 다르다고 동일 호스트·연속 시간창·동일 실행 회차의 누수가 없다는 뜻은 아니다. 해당 분할 검토 문서를 `split_review_reference`로 남겨야 한다. 실제 선택 뒤 모델·전처리·보정 방식을 바꾸면 이전 정책을 그대로 쓰지 않고 검증부터 다시 한다.

고정 정책 평가에서는 NIDS 단독·HIDS 단독·OR·50:50/기준0.5·검증 선택 정책을 **같은 완전한 짝 표본**에서 비교한다. 원래 두 판정이 엇갈린 부분의 결과도 별도 집계한다. 정상 표본이 없으면 FAR은 null이다. 누락/실패/짝 없는 입력은 실행 단계에서 보류하며, 완전한 짝만 받는 이 평가 도구의 성능을 전체 입력 성능으로 해석하지 않는다. 전체 보류율·coverage는 별도 실행 로그 집계가 필요하다.

아래 두 명령은 허구 fixture로 실행 절차만 확인한다. 선택 기록과 평가 입력 파일의 SHA-256을 출력에 남기며 기존 파일을 덮어쓰지 않는다. 선택 파일 자체를 다른 정책으로 수정해서 시험하지 않는다.

```powershell
python scripts/select_weighted_policy.py --input examples/weighted_selection_fixture.json --out selection-fixture.json
python scripts/evaluate_weighted_policy.py --selection selection-fixture.json --input examples/weighted_test_fixture.json --out evaluation-fixture.json
```

합성 fixture의 평가도 `held_out_performance_established=false`로 남는다. 실제 데이터 평가는 `real_paired`, 실제 모델 참조, 짝/그룹 분할 근거와 독립 test가 필요하다. 현재 자료의 짝 문제를 이 코드가 해결한 것은 아니다.
