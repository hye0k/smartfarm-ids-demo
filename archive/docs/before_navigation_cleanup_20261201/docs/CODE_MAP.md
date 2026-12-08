# 코드 위치

- team_ids/train.py: 현재 선택용 RF/XGBoost/PyTorch MLP 학습 시작점.
- team_ids/network.py: NF/Farm 공통13 정의와 X 호환 공백.
- team_ids/fusion.py: 모델 내부를 모르는 출력 기반 통합, 변환 승인 확인.
- backend/output_fusion.py: 비중·기준 선택과 고정 정책 시험.
- contracts/ids_output.schema.json: 두 IDS의 공통 출력.
- contracts/role_freeze.json: 이번에 확정한 역할 안내 지문.
- independent_ids, cross_dataset, joint_ids: 재사용 유틸과 이전 경로. 현재 데이터·시작점은 team_v7/team_ids다.
