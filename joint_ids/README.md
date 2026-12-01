# 로컬 관측 보고서 뷰어

현재 사용하는 경로는 `python -m joint_ids.serve --result runs/observation.json --port 8765`다.
`parallel-observation-v1` 저장 보고서를 웹에 제공하며 모델을 실행하지 않는다.
병렬 추론 호출은 먼저 `backend.parallel_observation`으로 수행한다.

이 폴더의 `train`, `prepare`, `profiles`, 예전 X-IIoTID 공통 입력 예제는 이전 연구 참고 코드다. 현재 HIDS의 데이터·피처를 강제하거나 동일 사건 시험을 필수로 요구하는 시작점이 아니다.

[현재 시작 안내](../README.md) · [연결 가이드](../docs/INTEGRATION_GUIDE.md)
