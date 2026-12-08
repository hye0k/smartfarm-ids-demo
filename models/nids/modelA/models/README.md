# `models/nids/modelA/models/` 폴더 안내

A의 이진·유형 모델 가중치, 설정과 고정 판정 정책입니다. 문서 정리를 이유로 가중치나 경보 기준을 바꾸지 않습니다.

## 읽는 순서

1. [attack_type_model.joblib](attack_type_model.joblib)부터 확인합니다.
2. [attack_type_policy.json](attack_type_policy.json)에서 세부 내용을 확인합니다.
3. [individual_decision_policy.json](individual_decision_policy.json)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../../../docs/SUBMISSION.md)과 [성능표](../../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [attack_type_model.joblib](attack_type_model.joblib) | 저장 모델/전처리. 신뢰하는 전달물만 맞는 환경에서 로드 |
| [attack_type_policy.json](attack_type_policy.json) | 입력/점수/경보 기준 정책. 임의로 수정하지 않음 |
| [individual_decision_policy.json](individual_decision_policy.json) | 입력/점수/경보 기준 정책. 임의로 수정하지 않음 |
| [model_A_final.joblib](model_A_final.joblib) | 저장 모델/전처리. 신뢰하는 전달물만 맞는 환경에서 로드 |
| [training_config.json](training_config.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../../../docs/FOLDER_INDEX.md)
