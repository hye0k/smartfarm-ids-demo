# 통합 관측 데모

화면·지원 기능·실행 방법은 [웹 안내](../README.md)에서 관리한다.
현재 브라우저 진입점은 `dist/index.html`과 `dist/device-app.js`다. 장치 클릭형 구성도와 하단 결과를 제공한다.
`npm test --prefix frontend/demo`로 현재 화면의 결과 검사를 실행한다.

기존 `app.js`, `output-result.js`, `scenarios.js`, `parallel-app.js`와 옛 테스트는 이전 시안의 코드이며 현재 index.html이 호출하지 않는다. 연구 기록 보존을 위해 남겨두었다. `parallel-result.js`는 저장 모델 보고서 검증에 계속 사용한다.
