# 모델 결과 실행·검증

이 폴더는 **모델 실행·계약 검사·오류 격리 코드를 담은 폴더**입니다.

**요약:** 각 모델의 결과와 오류를 독립적으로 보존합니다. 이전 가중 결합 코드는 연구용으로 구분합니다.

검토한 명령으로 독립 모델을 병렬 호출하고, 각자의 결과와 오류를 보존합니다. 현재 웹의 브라우저 추론과는 별도 실행 경로입니다.

## 읽는 순서

parallel_observation.py → contract_runtime.py → handoff_acceptance.py

[상세 설명](../docs/INTEGRATION_GUIDE.md) · [프로젝트 소개](../../README.md)
