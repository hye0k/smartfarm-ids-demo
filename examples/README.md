# `examples/` 폴더 안내

출력 계약·보고서·정책의 예시 JSON입니다. 형식 시연용 값과 실제 고정 모델의 결과를 구분해야 합니다.

## 읽는 순서

1. [fusion.json](fusion.json)부터 확인합니다.
2. [observation.json](observation.json)에서 세부 내용을 확인합니다.
3. [prediction.json](prediction.json)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [fusion.json](fusion.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [observation.json](observation.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [prediction.json](prediction.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [report.json](report.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [weighted_policy_demo.json](weighted_policy_demo.json) | 입력/점수/경보 기준 정책. 임의로 수정하지 않음 |
| [weighted_predictions_demo.json](weighted_predictions_demo.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [weighted_selection_fixture.json](weighted_selection_fixture.json) | 모델·기준 선택 시점과 고정 기록 |
| [weighted_test_fixture.json](weighted_test_fixture.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
