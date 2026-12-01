# 스마트팜 병렬 통합 관측 웹

`demo/dist`는 큰 스마트팜 구성도를 중심으로 제공한다. 장치 클릭 → 관련 시나리오 선택 → 관측 지점 강조 → 하단 NIDS/HIDS 관측 범위·한계 확인 순서로 사용한다. 21개 시나리오·67개 장치 조합을 제공한다.

시나리오는 TCP/UDP/ICMP/HTTP/MQTT 집중, 서비스 방해, 탐색, 인증 시도, 의심 원격 연결, 악성코드 관련 통신, 웹 입력 공격, 위조 신호·명령, 고장·수집 오류 등을 구분한다. 가상 시나리오에는 임의 탐지 점수를 만들지 않는다. NF 학습 범주와 관측 가능성, 실제 장치별 검증을 구분한다. HIDS 모델·피처·자료는 변경하지 않고 실제 모델 검증 대기로 표시한다.

`parallel-observation-v1` 실제/저장 보고서를 불러오면 하단에 원본 개별 점수·판정·유형·출처·대상·시간·상태를 표시한다. 한쪽 관측 없음·분석 실패 시 다른 결과는 유지한다. 점수 가중합·OR 최종 판정·실제 감염 장비 자동 지정을 하지 않는다.

현재 진입점은 `index.html`, `device-app.js`, `device-scenarios.js`, `device-demo.css`다. 시나리오 설명 JSON은 `device-scenario-demo-v1`이며 `demo_only=true`, `model_execution=false`로 저장한다. 이 파일은 모델 추론 결과가 아니며 병렬 모델 보고서와 구분한다. 두 종류 모두 화면에서 다시 불러올 수 있다.

`python -m joint_ids.serve --result runs/observation.json --port 8765`는 저장된 결과의 로컬 뷰어다. 실제 병렬 실행은 먼저 `python -m backend.parallel_observation --config run.json --out runs/observation.json`으로 수행한다. 배포 웹은 결과 JSON 불러오기를 사용한다.

`npm test --prefix frontend/demo`로 시나리오·개별 판정·오류 격리·가중 결과 거부를 확인한다. 실제 모델 연결과 가상 예시 검사는 구분한다.
