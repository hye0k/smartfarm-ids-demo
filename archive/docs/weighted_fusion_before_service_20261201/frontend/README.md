# 최종 판단 웹

이 폴더는 **이전 기획과 설명의 스냅샷을 보관하는 폴더**입니다.

**요약:** 과거 의사결정과 변경 이유를 확인합니다. 현재 모델이나 실행 기준으로 사용하지 않습니다.

`demo/dist`는 출력 Contract로 생성한 `result.json`을 읽고 **가중 최종 판정 하나**를 먼저 보여줍니다. 개별 IDS의 유형·점수는 근거입니다. 모델·피처 선택은 각 파트의 책임이며 웹에서 특정 모델을 강제하지 않습니다.

`python -m joint_ids.serve --result runs/result.json --port 8765`로 로컬 결과 API와 웹을 엽니다. 결과 없이 화면만 보려면 --result를 생략합니다. 배포 웹에서는 JSON 파일을 직접 불러옵니다. 저장 결과 재생이며 실시간 추론·공격 실행·자동 대응은 아닙니다.

허구 가중 판단 예시는 모델 성능·실제 선택 정책과 구분합니다. `npm test --prefix frontend/demo`로 점수·판정 불일치와 입력 오류를 검사합니다. 정본 Contract는 `docs/DEVELOPMENT_CONTRACT.md`입니다.
