# `models/nids/modelA/evaluation/source_test/` 폴더 안내

NF 기존 시험의 유형별 보고서·혼동행렬·평가 메타데이터입니다. 메타데이터에서 대상7,341개 공격과 전체9,286개를 구분합니다.

## 읽는 순서

1. [evaluation_metadata.json](evaluation_metadata.json)부터 확인합니다.
2. [source_test_attack_type_confusion_matrix.csv](source_test_attack_type_confusion_matrix.csv)에서 세부 내용을 확인합니다.
3. [source_test_attack_type_report.csv](source_test_attack_type_report.csv)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../../../../docs/SUBMISSION.md)과 [성능표](../../../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [evaluation_metadata.json](evaluation_metadata.json) | 평가 대상·분할·단계·기준과 저장 수치의 메타데이터 |
| [source_test_attack_type_confusion_matrix.csv](source_test_attack_type_confusion_matrix.csv) | 표 형식 예제·평가 내역. 원본/가상 및 대상 열 확인 |
| [source_test_attack_type_report.csv](source_test_attack_type_report.csv) | 표 형식 예제·평가 내역. 원본/가상 및 대상 열 확인 |
| [source_test_end_to_end_type_recall.csv](source_test_end_to_end_type_recall.csv) | 표 형식 예제·평가 내역. 원본/가상 및 대상 열 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../../../../../docs/FOLDER_INDEX.md)
