# 온실지킴 — 같은 관측의 네트워크·호스트 결합 IDS

**현재 기준: 공통 joint-v2.** X-IIoTID 같은 배포 행의 network26 / host30으로 네 모델을 새로 학습하고 검증된 비중/기준으로 결합합니다. 스마트팜 관제를 가정한 프로토타입이며 산업용 benchmark 결과를 스마트팜 현장 성능으로 확대하지 않습니다.

1. [네 명 모두 시작할 실행 안내](joint_ids/README.md)
2. [전체 기획·역할·데이터·범위](docs/PROJECT_PLAN.md)
3. [개발 계약](docs/DEVELOPMENT_CONTRACT.md) · [평가 계획](docs/EVALUATION_PLAN.md)
4. [코드 지도](docs/CODE_MAP.md) · [Colab](docs/COLAB_GUIDE.md) · [현재 상태](docs/PROJECT_STATUS.md)

기존 NF/Farm 모델과 이전 X/VAST 자료는 삭제하지 않고 역사 자료로 보존했습니다. 새 본실험에는 섞지 않습니다. 네 모델 모두 새 분할로 재학습해야 합니다. 이전 계획은 docs/archive/pre_joint_v2에 있습니다.

코드/작은 집계는 GitHub, 원본·팀 데이터/모델 ZIP은 비공개 자료실/로컬에 있습니다. 데이터 준비·기술 연결은 점검했지만 네 명의 본학습·실제 최종 정책/시험 성능은 아직입니다. 웹은 기본 허구 시연이고 실행 점검/실제 저장 모델 결과 파일을 구분해 불러옵니다. 고장 진단·자동 차단은 지원하지 않습니다.
