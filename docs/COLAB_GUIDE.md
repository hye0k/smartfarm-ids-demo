# 모델링 시작 — v5

1. DATA_SOURCES.md: 원본·출처→사용 범위→입력 가공→내 ZIP·폴더를 확인한다.
2. A/B는 ToN NIDS 개발 ZIP, C/D는 CIC HIDS 개발 ZIP을 받는다.
3. 공통 코랩 cross_dataset/notebooks/IDS_start.ipynb에서 본인 ROLE과 모델을 지정한다.
4. 데이터 검사와 작은 실행·저장·복원 확인 후 새 실행 폴더로 본학습한다.
5. 같은 IDS의 외부 model_validation에서 방식 하나를 고정하고 출처 파일과 함께 인계한다.
6. B/D가 X 공동 검증→정책 고정→별도 시험→웹 결과 연결을 진행한다.

현재 NIDS 입력은 13개, HIDS는 18개다. 모델은 자유다. X로 개별 모델을 선택하지 않는다. 이전 NF5 배포본을 새 실험에 사용하지 않는다.
