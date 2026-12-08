# `backend/` 폴더 안내

입출력 계약 검사와 독립 실행기의 병렬 호출·오류 격리를 구현합니다. 가중 결합 관련 파일은 이전 연구용으로 남아 있습니다.

## 읽는 순서

1. [parallel_observation.py](parallel_observation.py)부터 확인합니다.
2. [contract_runtime.py](contract_runtime.py)에서 세부 내용을 확인합니다.
3. [handoff_acceptance.py](handoff_acceptance.py)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [__init__.py](__init__.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [contract_runtime.py](contract_runtime.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [data_integrity.py](data_integrity.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [ensemble_outputs.py](ensemble_outputs.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [fusion_evaluation.py](fusion_evaluation.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [fusion_selection.py](fusion_selection.py) | 모델·기준 선택 시점과 고정 기록 |
| [handoff_acceptance.py](handoff_acceptance.py) | 팀 인계 파일·실행 결과·정책의 계약 적합성 검사 |
| [output_fusion.py](output_fusion.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [parallel_observation.py](parallel_observation.py) | 검토한 실행 명령을 병렬 호출하고 개별 오류·결과 보존 |
| [weighted_fusion.py](weighted_fusion.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
