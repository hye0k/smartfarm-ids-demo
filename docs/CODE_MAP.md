# 코드 위치

| 위치 | 하는 일 |
|---|---|
| cross_dataset/prepare.py | ToN Zeek 개발 분할·X 공동 검증/시험 생성 |
| cross_dataset/host.py | CIC 1초 SAR를 10초 평균·표준편차 18개로 가공 |
| cross_dataset/check_ready.py | 파일 지문·분할·짝·반복 입력 검사 |
| cross_dataset/notebooks/IDS_start.ipynb | A/B/C/D 공통 코랩 시작 |
| cross_dataset/train.py | 외부 자료만으로 RF/XGBoost/PyTorch MLP 예제 개발 |
| cross_dataset/export.py | 고정 IDS로 X 입력을 예측해 공통 출력 생성 |
| cross_dataset/fusion.py | 학습 출처 검수·가중 정책 선택·최종 시험 |
| cross_dataset/event.py | 한 사례 입력→두 IDS→최종 결과 |
| backend/output_fusion.py | 공통 점수 결합·지표 계산 |
| contracts/ | 출력 형식·실험 규칙 |
| frontend/demo/dist/ | 웹 데모·기획 안내 |

data/external_x_v5는 데이터, runs는 각자 모델과 결과다. 둘 다 Git에 넣지 않는다. 원본과 학습 ZIP은 자료실을 이용한다. 이전 joint_ids 학습 노트북은 새 실험에서 사용하지 않는다.

현재 NIDS13 매핑은 cross_dataset/network.py, 외부 피처 비교는 cross_dataset/review_network.py다. 비교 모델은 최종 IDS가 아니다. 이전 HIDS 재사용 검수는 cross_dataset/migrate_hids.py를 사용한다.
