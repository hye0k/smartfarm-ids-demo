# `reports/hids/20261208_independent/` 폴더 안내

최종 E1/E2 독립 모델의 검증 비교·선택 잠금·시험·체크섬 자료입니다. README → final_test → 각 채널 policy/split_audit 순서로 읽습니다.

## 읽는 순서

1. [final_test.json](final_test.json)부터 확인합니다.
2. [selection_lock.json](selection_lock.json)에서 세부 내용을 확인합니다.
3. [validation_results.json](validation_results.json)에서 세부 내용을 확인합니다.
4. [E1](E1/README.md)에서 세부 내용을 확인합니다.
5. [E2](E2/README.md)에서 세부 내용을 확인합니다.
6. 현재 모델·성능은 [최종 제출 기획](../../../docs/SUBMISSION.md)과 [성능표](../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [README.md](README.md) | 기존 상세 설명. 작성 당시 버전과 이 폴더 안내를 함께 확인 |
| [final_test.json](final_test.json) | E1/E2 선택 후 고정 시험의 수치·혼동행렬·한계 |
| [heldout_metrics.png](heldout_metrics.png) | 그림·화면·도표. 해당 시점/평가 범위와 함께 확인 |
| [plan.json](plan.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [selection_lock.json](selection_lock.json) | 검증에서 고정한 모델·표현·경보 기준의 기록 |
| [team_supplied_smoke.json](team_supplied_smoke.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [three_family_protocol.json](three_family_protocol.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [validation_results.json](validation_results.json) | 검증 구간의 모델 비교 또는 준비 검사 기록 |
| [verification.json](verification.json) | 동작·무결성·준비 상태 등의 확인 기록 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [E1/](E1/README.md) | E1 호스트 입력 정책·기준·분할 감사와 별도 원본 예제 라벨입니다. 현재 가상 로그의 정답은 아닙니다. |
| [E2/](E2/README.md) | E2 설비 입력 정책·기준·분할 감사와 별도 원본 예제 라벨입니다. 앞30관측 문맥 준비와 과거값 규칙을 확인합니다. |

[상위 폴더](../README.md) · [전체 폴더 색인](../../../docs/FOLDER_INDEX.md)
