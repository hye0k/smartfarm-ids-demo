# `reports/B_two_stage_20261129/` 폴더 안내

B의 이진→유형 2단계 연구 결과·선택 잠금·안정성 검사입니다. 최종 서비스 A의 결과로 이름만 바꿔 쓰지 않습니다.

## 읽는 순서

1. [FINAL_MODEL_LOCK.json](FINAL_MODEL_LOCK.json)부터 확인합니다.
2. [SELECTION_LOCK.json](SELECTION_LOCK.json)에서 세부 내용을 확인합니다.
3. [class_mapping.json](class_mapping.json)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../docs/SUBMISSION.md)과 [성능표](../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [FINAL_MODEL_LOCK.json](FINAL_MODEL_LOCK.json) | 모델·기준 선택 시점과 고정 기록 |
| [SELECTION_LOCK.json](SELECTION_LOCK.json) | 모델·기준 선택 시점과 고정 기록 |
| [class_mapping.json](class_mapping.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [experiment_comparison.json](experiment_comparison.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [experiment_comparison.png](experiment_comparison.png) | 그림·화면·도표. 해당 시점/평가 범위와 함께 확인 |
| [farm_report.json](farm_report.json) | Farm 외부 평가 보고. 대상 모델·기준·시나리오 라벨 범위 확인 |
| [individual_decision_policy.json](individual_decision_policy.json) | 입력/점수/경보 기준 정책. 임의로 수정하지 않음 |
| [selection_plan.json](selection_plan.json) | 모델·기준 선택 시점과 고정 기록 |
| [source_test_report.json](source_test_report.json) | 기존 NF 시험 보고. A/B/선택 결과의 필드명을 구분 |
| [source_test_results.png](source_test_results.png) | 그림·화면·도표. 해당 시점/평가 범위와 함께 확인 |
| [stability_report.json](stability_report.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [system_provenance.json](system_provenance.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [training_config.json](training_config.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../../docs/FOLDER_INDEX.md)
