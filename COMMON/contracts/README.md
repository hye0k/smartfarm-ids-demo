# 입력과 출력 규칙

이 폴더는 **입력·출력·모델 인계 규칙을 정리한 폴더**입니다.

**요약:** CURRENT_NIDS.json과 개별 출력 규칙을 먼저 봅니다. 이름에 fusion이 남아 있어도 현재 점수를 결합하지 않습니다.

팀이 전달할 입력·출력·정책의 JSON 명세입니다. 같은 피처를 강제하는 대신, 각 모델의 입력 요구와 개별 결과를 명시합니다.

## 읽는 순서

ids_output.schema.json → ids_handoff.schema.json → templates/

[상세 설명](../docs/DEVELOPMENT_CONTRACT.md) · [프로젝트 소개](../../README.md)
