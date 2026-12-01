# 스마트팜 병렬 통합 관측 웹

`demo/dist`는 `parallel-observation-v1` 보고서를 읽어 NIDS/HIDS별 카드·점수·개별 판정·유형·출처·대상·시간·상태를 표시한다. 각 관측 레코드를 선택하고 전체 보고서를 JSON 또는 인쇄/PDF로 저장할 수 있다.

한쪽 관측 없음·분석 실패 시 다른 결과는 유지한다. 점수 가중합·OR 최종 판정·실제 감염 장비 자동 지정을 하지 않는다. 시나리오 8개는 가상 예시로 표시한다. 브라우저에서는 모델을 실행하지 않는다.

`python -m joint_ids.serve --result runs/observation.json --port 8765`는 저장된 결과의 로컬 뷰어다. 실제 병렬 실행은 먼저 `python -m backend.parallel_observation --config run.json --out runs/observation.json`으로 수행한다. 배포 웹은 결과 JSON 불러오기를 사용한다.

`npm test --prefix frontend/demo`로 시나리오·개별 판정·오류 격리·가중 결과 거부를 확인한다. 실제 모델 연결과 가상 예시 검사는 구분한다.
