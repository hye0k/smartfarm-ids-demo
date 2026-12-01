# 개발 Contract — 두 IDS의 독립 결과를 제공하는 보안 설계 서비스

서비스 범위: `parallel-observation-system-v1` / 개정: 2026-12-01.
기존 모델 출력 스키마 `output-fusion-v1`은 변경하지 않는다. 이름에 fusion이 있어도 점수 가중 결합은 현재 요구 사항이 아니다. 기존 역할·모델·입력 피처·학습 분할을 유지한다.

## 1. 각 IDS가 전달할 것

| 전달물 | 내용 |
| --- | --- |
| 고정 모델·전처리·추론 코드 | 학습 없이 실행할 수 있는 버전과 파일 해시 |
| 입력 설명 | 이름·순서·자료형·단위·방향·대상·관측 구간·필수값·결측 정책 |
| 실행 방법 | 의존성, 입력/출력 경로를 받는 명령, 새 환경 실행 확인 범위 |
| 개별 판정 정책 | 정상/공격 매핑, 점수 의미, 개별 검증에서 정한 기준과 근거 |
| 개별 평가 | 자료 출처·분할·FAR·재현율·F1·유형별 결과·적용 한계 |
| 예제 출력 | 정상·공격 및 누락·단위 오류·비정상 수치·추론 실패·관측 없음 |

HIDS 내부 모델·데이터·프레임워크는 자유다. 선택한 자료의 실제 호스트 피처와 타깃 의미를 문서화한다. 고장 점수를 공격 점수로 바꾸지 않는다. 지원하지 않는 공격 유형은 null이다.

## 2. 공통 출력 형식 유지

`contracts/ids_output.schema.json`을 따른다. 배치의 `contract_version`, `evaluation_id`, `split`, `modality`, `system_sha256`, `records`와 각 레코드의 `event_id`, `observation_id`, `status`, `attack_score`, `attack_type`을 유지한다.

| 항목 | 서비스 사용 규칙 |
| --- | --- |
| event_id / observation_id | 각 자료 안에서 고유하고 추적 가능하게 기록. 자료명 접두어 사용을 권장. 같은 공격 라벨만으로 동일 사건 ID를 부여하지 않음 |
| modality | nids / hids 출처를 구분 |
| attack_score | ok일 때만 유한한 0~1 점수. 각 IDS의 개별 기준 적용. 모델 사이에서 같은 확률 척도라고 가정하지 않음 |
| attack_type | 해당 모델이 지원·검증한 유형. 미지원·정상·오류에서는 null |
| status | ok / unavailable / invalid_input / error. 실패 행도 보존하고 점수·유형은 null |

개별 기준은 공통 출력 스키마를 임의 확장하지 않고 모델 인계 정책에서 읽는다. 대상 장비·자료·관측 구간은 출처 메타데이터로 연결하며 실제 근거가 없으면 미확인으로 표시한다. 원본에 없는 피처를 0으로 생성하지 않는다.

## 3. 웹과 보고서의 규칙

두 IDS를 별도 카드로 표시하고 각자의 판정·점수·유형·대상·시간·입력 상태를 보여준다. 한쪽의 관측이 없어도 다른 쪽의 정상 실행 결과는 확인할 수 있다. 결과가 다르면 각 관측의 차이로 설명하고, 하나의 최종 정상/악성 판정으로 합치지 않는다.

스마트팜 배치도는 설계 위치다. 실제 연결 근거가 없는 예제 장비를 감염 확정으로 표시하지 않는다. 추가 확인 안내는 운영자 참고이며 자동 차단·해결 보장이 아니다. 데이터 재생·가상 시나리오·실제 추론을 구분한다.

## 4. 검증과 완료 조건

- 각 IDS: 학습·개별 검증·시험 용도를 분리하고 고정된 개별 기준으로 평가한다.
- 변환기: 해당 IDS 입력에 필요한 의미·단위·관측 공급을 확인한다. 두 IDS의 피처를 같게 만들 필요는 없다.
- 서비스: 각 IDS 단독 결과 표시, 한쪽 관측 누락, 오류·미지원 유형, 출처/기준 불일치를 확인한다.
- 실제 모델 출력 연동과 가상 예제 동작 검사는 구분한다. 코드 테스트만으로 배포 연동 완료라고 하지 않는다.

이전 `team_ids.check_handoff`는 여전히 개별 파일·해시·출력 점검에 사용할 수 있다. 양쪽 동일 사건 pairing, fusion_validation, 최종 가중치 선택은 현재 완료 조건에서 제외한다. 기존 가중 통합 코드는 보존하되 현재 서비스의 최종 판단 경로로 사용하지 않는다. NIDS 내부 A80/B20 유형 결합은 유지한다.

## 5. 병렬 실행과 관측 보고서 Contract

- 실행 설정: nids/hids 두 키 아래 각각 command(인자 배열), input, cwd, timeout_seconds, policy를 둔다. 없는 경로는 null이다. 각 명령은 {input}/{output} 인자를 받으며 개별 IDS 출력 스키마를 반환한다.
- policy: threshold, threshold_reference, system_sha256, source, target, window. 시스템 해시는 출력과 같아야 한다. 대상·구간이 없으면 미확인으로 명시한다.
- 보고서: contract_version=parallel-observation-v1, run_id, created_at, execution_mode, demo_only, pairing=not_asserted, channels. 각 channel에 modality, state(completed/unavailable/error), message, policy, 원본 batch, observations를 보존한다.
- observations는 원본 행과 individual_verdict를 포함한다. 정상에서는 attack_type=null이다. 오류 행은 no_judgment이며 점수·유형은 null이다.
- 화면은 각 경로의 개별 기준으로 공격 의심/현재 공격 경보 없음/판단 불가를 표시한다. 최종 공격 여부·통합 점수는 생성하지 않는다.
- parallel_commands는 실제 설정 명령 실행, saved_outputs는 저장 출력 읽기, illustrative는 가상 예시다. 저장 파일 읽기를 실제 모델 동시 실행으로 표시하지 않는다.

병렬 실행기·개별 표시 웹·보고서 경로를 구현했다. 제어된 추론 예제로 동시 실행과 실패 격리를 검증하고, 실제 HIDS 모델을 받은 뒤 실모델 연동을 별도 확인한다.
