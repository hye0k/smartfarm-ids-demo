# 외부 원본으로 모델 개발 시작

현재 프로토콜은 `external-train-x-eval-v3`다. X로 학습하는 joint-v2 노트북·ZIP은 새 실험의 입구가 아니다.

- A/B: [역할 A](ROLE_A_GUIDE.md), [역할 B](ROLE_B_GUIDE.md). 새 external_v3_nids_development.zip과 `cross_dataset/notebooks/NIDS_start.ipynb`를 사용한다.
- C/D: [역할 C](ROLE_C_GUIDE.md), [역할 D](ROLE_D_GUIDE.md). 외부 원본과 X 입력 정합 승인 전에는 본학습 준비 완료가 아니다.

원본 안에서 train/model_validation을 나누고 모델·전처리·내부 결합·점수 보정을 고정한다. 그 다음 X fusion_validation에서 비중·최종 임계값만 고른다. [데이터 용도](DATA_USAGE.md)와 [새 Contract](DEVELOPMENT_CONTRACT.md)를 따른다.
