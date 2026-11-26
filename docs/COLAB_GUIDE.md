# Colab — v3 외부 NIDS 개발

`cross_dataset/notebooks/NIDS_start.ipynb`를 열고 `external_v3_nids_development.zip`을 업로드한다. ROLE은 A/B 중 본인 역할, ALGORITHM은 rf/xgb/mlp 중 직접 지정한다. 다른 모델은 별도 실행기를 사용한다.

처음에는 SMOKE_CHECK=True로 학습·저장·복원을 확인하고, 본학습은 False로 바꿔 새 실행 폴더를 만든다. X 입력/정답은 이 노트북에 없다. 모델은 NF source model_validation으로 선택한다.

제공 코드의 로컬 실행·복원을 점검했으며 실제 Colab 전체 재현은 미확인이다. C/D용 외부 HIDS 자료는 아직 없다. 이전 joint_ids/notebooks는 X 내부 학습을 포함했던 폐기된 시작 경로다.
