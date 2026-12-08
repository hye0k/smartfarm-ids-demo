# 실행·모델 내보내기

이 폴더는 **실행·모델 내보내기·예제 생성을 위한 도구 폴더**입니다.

**요약:** 목적에 맞는 명령만 실행합니다. 모델을 다시 학습하는 코드와 웹 실행을 구분합니다.

- `python WEB/serve.py --port 8766` (저장소 최상위에서 실행): 최종 웹을 로컬에서 엽니다.
- `export_farm_adapted_nids.py --source <43차 저장 폴더>`: 고정된800trees 모델·선택 기록을 브라우저용으로 내보냅니다. 새 학습은 하지 않습니다.
- `build_demo_logs.py`: 세 상태를 보여주는 가상100건을 작성합니다. Node.js의 balance_demo_logs.mjs를 호출합니다.
- `export_browser_nids.py`, `check_role_a_service.mjs`: 이전 A 원본 비교·재생용입니다. 현재 모델 내보내기와 혼용하지 않습니다.
- `experiment43_farm_transfer.py`:43차 원래 학습 연구 코드입니다. 이미 본 시험으로 추가 튜닝하기 위해 재실행하지 않습니다.

현재 모델·결과는 [NIDS 안내](../../NIDS/docs/MODEL.md), 전체 서비스는 [메인 README](../../README.md)를 따릅니다.
