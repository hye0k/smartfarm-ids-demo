# `reports/` 폴더 안내

시험 결과·모델 인계·데이터 점검·웹 검수의 근거 자료입니다. 하위 폴더마다 날짜와 대상 모델이 다르므로 서로 섞어 성능을 계산하지 않습니다.

## 읽는 순서

1. [B_depth_20261129](B_depth_20261129/README.md)부터 확인합니다.
2. [B_multiclass16_20261129](B_multiclass16_20261129/README.md)에서 세부 내용을 확인합니다.
3. [B_two_stage_20261129](B_two_stage_20261129/README.md)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [B_depth_20261129/](B_depth_20261129/README.md) | B MLP 은닉층 깊이 비교 연구 결과입니다. B 연구용이며 최종 서비스 모델은 아닙니다. |
| [B_multiclass16_20261129/](B_multiclass16_20261129/README.md) | B 다중분류16차 연구의 설정·정책·기존 NF/Farm 결과입니다. 당시 모델과 평가 기준에만 해당합니다. |
| [B_two_stage_20261129/](B_two_stage_20261129/README.md) | B의 이진→유형 2단계 연구 결과·선택 잠금·안정성 검사입니다. 최종 서비스 A의 결과로 이름만 바꿔 쓰지 않습니다. |
| [direction_split_20261129/](direction_split_20261129/README.md) | NF/Farm 추출기의 방향 결정·플로우 분할 차이에 대한 제어된 검사입니다. 완전 동등성을 입증한 자료는 아닙니다. |
| [hids/](hids/README.md) | 호스트·설비 데이터 조사와 최종 독립 모델 평가를 모읍니다. 현재 결과는20261208_independent에서 읽습니다. |
| [model_delivery/](model_delivery/README.md) | 팀 모델 수령과 실행 일치 점검 기록입니다. 날짜별 보고서는 당시의 연결 상태입니다. |
| [nf_farm_review_20261129/](nf_farm_review_20261129/README.md) | NF/Farm 피처 정합·플래그 변환·분포·외부 평가 점검입니다. 일부 farm_evaluation은 B 기준이므로 A 수치로 혼용하지 않습니다. |
| [pre_hids/](pre_hids/README.md) | HIDS 수령 전 준비 검사 기록입니다. 이후 실제 E1/E2 연결 상태를 나타내지 않습니다. |
| [repository/](repository/README.md) | GitHub 브랜치·원본 전달물 보존 등 저장소 정리 확인 자료입니다. 탐지 성능 보고서가 아닙니다. |
| [role_a/](role_a/README.md) | 역할 A 단독 운영 확인 결과입니다. A의 원본 가중치·정책 유지 여부를 확인합니다. |
| [role_b/](role_b/README.md) | B 실험·앙상블·전이 학습의 연구 기록입니다. 일부 JSON 안의 A 결과만 최종 성능 근거로 별도 인용합니다. |
| [web/](web/README.md) | 웹 화면·보고서·가상 로그 검수 결과입니다. UI 구현 검사와 모델 일반화 성능을 구분합니다. |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
