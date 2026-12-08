# `contracts/` 폴더 안내

입력·출력·모델 인계·실행 정책의 JSON 명세입니다. 최종 서비스는 개별 결과를 보존하며 fusion 이름이 있는 명세가 모두 현재 실행 범위인 것은 아닙니다.

## 읽는 순서

1. [ids_output.schema.json](ids_output.schema.json)부터 확인합니다.
2. [ids_handoff.schema.json](ids_handoff.schema.json)에서 세부 내용을 확인합니다.
3. [templates](templates/README.md)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [cross_dataset_protocol.json](cross_dataset_protocol.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [fusion.schema.json](fusion.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [fusion_evaluation_spec.schema.json](fusion_evaluation_spec.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [ids_handoff.schema.json](ids_handoff.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [ids_output.schema.json](ids_output.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [model_manifest.schema.json](model_manifest.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [nf32_x_capability.json](nf32_x_capability.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [nf_farm_x_capability.json](nf_farm_x_capability.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [observation.schema.json](observation.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [openapi.json](openapi.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [pairing_spec.schema.json](pairing_spec.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [prediction.schema.json](prediction.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [project_protocol.json](project_protocol.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [release_version.json](release_version.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [report.schema.json](report.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [role_freeze.json](role_freeze.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [shared_case.schema.json](shared_case.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [weighted_demo_report.schema.json](weighted_demo_report.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [weighted_fusion.schema.json](weighted_fusion.schema.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [weighted_fusion_policy.schema.json](weighted_fusion_policy.schema.json) | 입력/점수/경보 기준 정책. 임의로 수정하지 않음 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [team_inputs/](team_inputs/README.md) | 팀에 제공했던 참고 입력 명세입니다. 실제 모델의 필수 입력은 최종 모델별 안내와 저장 정책을 우선합니다. |
| [templates/](templates/README.md) | 실행 설정·인계·검증 문서의 작성 예시입니다. 예시 명령·경로·해시를 실제 전달물로 바꾸기 전에는 운영 설정이 아닙니다. |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
