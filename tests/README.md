# `tests/` 폴더 안내

Python 계약·실행기·데이터 무결성·연구 회귀 검사입니다. 가중 결합 검사는 옛 연구 코드 보존용이며 현재 서비스에 가중 판정을 요구한다는 뜻이 아닙니다.

## 읽는 순서

1. [test_b_input_adapter.py](test_b_input_adapter.py)부터 확인합니다.
2. [test_b_role_policy.py](test_b_role_policy.py)에서 세부 내용을 확인합니다.
3. [test_b_type_ensemble.py](test_b_type_ensemble.py)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [test_b_input_adapter.py](test_b_input_adapter.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_b_role_policy.py](test_b_role_policy.py) | 입력/점수/경보 기준 정책. 임의로 수정하지 않음 |
| [test_b_type_ensemble.py](test_b_type_ensemble.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_contracts.py](test_contracts.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_cross_dataset.py](test_cross_dataset.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_evaluation_integrity.py](test_evaluation_integrity.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_farm_inputs.py](test_farm_inputs.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_fusion_evaluation.py](test_fusion_evaluation.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_handoff_acceptance.py](test_handoff_acceptance.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_handoff_delivery.py](test_handoff_delivery.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_hids_version_reuse.py](test_hids_version_reuse.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_independent_inputs.py](test_independent_inputs.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_joint_protocol.py](test_joint_protocol.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_multiclass_output.py](test_multiclass_output.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_output_fusion.py](test_output_fusion.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_parallel_observation.py](test_parallel_observation.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_pytorch_mlp.py](test_pytorch_mlp.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_role_a_runtime.py](test_role_a_runtime.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_team_contract.py](test_team_contract.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_two_stage_mlp.py](test_two_stage_mlp.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_weighted_fusion.py](test_weighted_fusion.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |
| [test_zeek_candidate.py](test_zeek_candidate.py) | 자동 검사 코드. 성공은 해당 검사 범위에 한정 |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
