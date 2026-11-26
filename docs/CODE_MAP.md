# 현재 코드 지도

- cross_dataset/prepare.py: NF source 개발과 X target-only 평가 재현.
- cross_dataset/train.py: 외부 NF 이진 RF/XGBoost/PyTorch MLP 예제. HIDS 미승인 시 거부.
- cross_dataset/export.py: 외부 고정 NIDS를 새 X 입력에 적용. truth를 읽지 않음.
- cross_dataset/fusion.py: 두 IDS 학습 출처/매핑 승인/지문 검사 후 기존 가중 결합 호출.
- contracts/cross_dataset_protocol.json: 새 데이터 용도·준비 상태.
- contracts/ids_output.schema.json: 기존 공통 점수 출력 양식 유지.
- backend/output_fusion.py: 저수준 점수/비중 계산·비교. 새 실험은 출처 검사를 포함한 cross_dataset.fusion으로 진입.
- joint_ids/common.py와 nids/pytorch_mlp.py: 공통 변환/MLP 구현 재사용.
- joint_ids/train.py 및 이전 A~D 노트북: X 내부 학습 설계의 이전 입구. 새 실험에 사용하지 않음.
- frontend/demo/dist: 저장된 최종 판단 표시. 실시간 모델 추론 아님.
