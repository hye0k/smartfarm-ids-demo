# `reports/B_multiclass16_20261129/` 폴더 안내

B 다중분류16차 연구의 설정·정책·기존 NF/Farm 결과입니다. 당시 모델과 평가 기준에만 해당합니다.

## 읽는 순서

1. [FINAL_MODEL_LOCK.json](FINAL_MODEL_LOCK.json)부터 확인합니다.
2. [class_mapping.json](class_mapping.json)에서 세부 내용을 확인합니다.
3. [farm_report.json](farm_report.json)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../docs/SUBMISSION.md)과 [성능표](../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [FINAL_MODEL_LOCK.json](FINAL_MODEL_LOCK.json) | 모델·기준 선택 시점과 고정 기록 |
| [class_mapping.json](class_mapping.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [farm_report.json](farm_report.json) | Farm 외부 평가 보고. 대상 모델·기준·시나리오 라벨 범위 확인 |
| [individual_decision_policy.json](individual_decision_policy.json) | 입력/점수/경보 기준 정책. 임의로 수정하지 않음 |
| [result.json](result.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [results.png](results.png) | 그림·화면·도표. 해당 시점/평가 범위와 함께 확인 |
| [system_provenance.json](system_provenance.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [training_config.json](training_config.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../../docs/FOLDER_INDEX.md)
