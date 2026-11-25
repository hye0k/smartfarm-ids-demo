# 웹 담당 시작점

2026-11-25 화면 개선: 관측 사실/모델 추정/미확인/다음 확인 패널, HIDS 입력 없음과 처리 오류 구분, 재생 중 조건 잠금, 고장 확장 메뉴 비활성화, 보고서 미확인 표시와 learning.html 학습노트를 추가했다. 조건 변경은 새 실행으로 초기화하며 저장된 과거 기록을 재작성하지 않는다. 모두 mock 예시이고 실제 학습 모델/API 연결은 아직이다. [B 공부 가이드](../docs/B_MODELING_STUDY_GUIDE.md)와 같은 학습 설명을 웹/노트북에 제공한다.

2026-11-25 현재 구현 목표는 [공격 징후 탐지·확인 지원 기획](../docs/PROJECT_PLAN.md)과 [평가 계획](../docs/EVALUATION_PLAN.md)을 따른다. 아래 기존 mock 기능 목록은 구현 이력이며 현재 MVP의 고장 진단 성과가 아니다. 고장 기능은 미지원/null·확장 후보로 유지하고 추정 유형·관측 출처·미확인·다음 확인 대상을 구분해 표시해야 한다. 기본 텍스트 목록과 같은 사실을 담는 제안 화면의 과제 평가는 새 작업이며 아직 구현·모집·실행 완료가 아니다. 현재 배포/검수 범위는 최상단 개선 이력과 docs/WEB_UPDATE_20261125.md를 따르며 실제 모델/API 연결과 사용자 효과 평가는 별도다.

빌드 없는 HTML/CSS/JS 데모를 `demo/`에 구현했습니다. 비공개 배포: https://smartfarm-ids-lab-demo.sinhyeog68.chatgpt.site

프로젝트 최상위에서 `python -m http.server 8766 --directory frontend/demo/dist` 실행 후 http://localhost:8766 에서 확인합니다. `node frontend/demo/tests/engine.test.js`로 시나리오·출력 규칙을 검사합니다.

정상/DDoS/Scanning/가정한 고장/공격+고장 시나리오, 재생·일시정지·속도 변경·초기화, 장비 상세, 두 IDS 예시 결과, HIDS 입력 누락, 예시 보고서 이력·JSON 다운로드·인쇄/PDF를 지원합니다. 전체가 mock이며 실제 모델·공개 PCAP 재생 API는 아직 연결하지 않았습니다. 고장은 가정 상태로만 표시하고 모델 fault_detected는 null입니다.

후속 서버는 `contracts/openapi.json`과 공통 Prediction/FusionResult/Report를 따릅니다. `demo/dist/demo-engine.js`의 허구 데이터 공급을 실제 API 응답으로 교체하고 mode·출처 배지를 함께 갱신합니다. 화면을 위해 실제 모델의 누락·오탐을 숨기지 않습니다. 초기 데스크톱 화면·재생 시작은 확인했고, 브라우저 연결 중단으로 보고서·모바일 최종 시각 검수는 미완료입니다. 시나리오 로직·팀 JSON 계약 검사는 통과했습니다.

mock/model 배지를 유지하고 모델이 탐지하지 않은 사건을 시나리오 정답으로 빨갛게 바꾸지 마세요. ready가 아닌 모델 시나리오는 비활성화합니다. 출력 오류·누락은 회색, 공격/고장 경고는 빨강과 설명, 정상 후보는 초록과 제한 설명을 표시합니다. 키보드로 조작하고 색 외에 아이콘·텍스트를 함께 사용합니다.
