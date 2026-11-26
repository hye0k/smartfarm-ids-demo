# 외부 모델 개발 시작 — v4

A/B는 NIDS 개발 ZIP, C/D는 HIDS 개발 ZIP을 사용한다. 공통 코랩은 cross_dataset/notebooks/IDS_start.ipynb다. ROLE에 따라 source_nids 또는 source_hids를 자동 선택한다. RF/XGBoost/PyTorch MLP는 예제이며 모델 선택은 자유다.

1. DATA_USAGE.md에서 원본·분할 용도를 읽는다.
2. FEATURE_COMPATIBILITY.md에서 피처 의미와 남은 차이를 확인한다.
3. ROLE_A/B/C/D_GUIDE.md에서 본인 실행 순서·전달물을 확인한다.
4. 기술 점검 후 새 실행 폴더로 본학습한다. X는 개별 모델 개발에 사용하지 않는다.
5. 외부 개발 결과로 IDS별 방식 하나를 고정한 뒤 INTEGRATION_GUIDE.md와 DEVELOPMENT_CONTRACT.md를 따라 공동 평가한다.
