# `reports/role_b/ensemble_20261130/` 폴더 안내

A/B 앙상블 연구의 선택·평가 기록입니다. 최종 서비스는 결합하지 않습니다. source_test_report의 A_original과 farm_report의 A만 현재 A 결과 근거로 참조합니다.

## 읽는 순서

1. [source_test_report.json](source_test_report.json)부터 확인합니다.
2. [farm_report.json](farm_report.json)에서 세부 내용을 확인합니다.
3. [final_summary.json](final_summary.json)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../../docs/SUBMISSION.md)과 [성능표](../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [HANDOFF_STATUS.json](HANDOFF_STATUS.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [adopted_design.json](adopted_design.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [all_binary_selection_comparison.csv](all_binary_selection_comparison.csv) | 모델·기준 선택 시점과 고정 기록 |
| [external_notebook_verification.json](external_notebook_verification.json) | 동작·무결성·준비 상태 등의 확인 기록 |
| [farm_report.json](farm_report.json) | Farm 외부 평가 보고. 대상 모델·기준·시나리오 라벨 범위 확인 |
| [final_summary.json](final_summary.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [input_adapter_verification.json](input_adapter_verification.json) | 동작·무결성·준비 상태 등의 확인 기록 |
| [oof_plan.json](oof_plan.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [oof_selection_lock.json](oof_selection_lock.json) | 모델·기준 선택 시점과 고정 기록 |
| [oof_summary.json](oof_summary.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [other_metrics.json](other_metrics.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [plan.json](plan.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [runtime_notebook_verification.json](runtime_notebook_verification.json) | 동작·무결성·준비 상태 등의 확인 기록 |
| [runtime_package_manifest.json](runtime_package_manifest.json) | 파일·입력·출처·체크섬 등의 목록 |
| [runtime_package_sha256.json](runtime_package_sha256.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [runtime_report.json](runtime_report.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [selection_lock.json](selection_lock.json) | 검증에서 고정한 모델·표현·경보 기준의 기록 |
| [source_test_report.json](source_test_report.json) | 기존 NF 시험 보고. A/B/선택 결과의 필드명을 구분 |
| [summary.png](summary.png) | 그림·화면·도표. 해당 시점/평가 범위와 함께 확인 |
| [types_plan.json](types_plan.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [types_selection_lock.json](types_selection_lock.json) | 모델·기준 선택 시점과 고정 기록 |
| [types_summary.json](types_summary.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../../../docs/FOLDER_INDEX.md)
