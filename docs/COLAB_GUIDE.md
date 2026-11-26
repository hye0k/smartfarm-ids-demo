# Colab에서 시작하기

자료실에서 `smartfarm_model_development.zip`을 받고 자기 역할의 `joint_ids/notebooks/A_start.ipynb`~`D_start.ipynb`를 Colab에서 연다. 노트북의 ZIP 업로드 → 설치 → 선택/검사 → 학습 → 결과 확인 → 실행 폴더 다운로드 셀을 위에서부터 실행한다.

`ALGORITHM`은 직접 지정한다. 제공 선택지는 `rf`, `xgb`, `mlp`이며 다른 구현은 자기 실행기를 사용한다. 먼저 `SMOKE_CHECK=True`로 작은 연결 검사를 하고, 본학습은 새 실행에서 `False`로 진행한다. 기술 점검 모델은 실제 최종 평가에 사용하지 않는다.

노트북 실행 폴더의 `result.json`은 개별 모델의 개발 검증 결과다. 최종 통합 결과와 다르며 test 성능이 아니다. 다운로드할 때는 모델 파일 하나가 아니라 실행 폴더 전체와 선택 이유를 함께 넘긴다.

구체적인 명령·지표·인계 기준은 [모델 개발 시작](MODELING_START.md)의 자기 역할 안내를 따른다. Colab 서비스에서의 전체 설치·본학습 재현은 미확인이고, 제공 코드의 로컬 소규모 학습·복원을 점검한 상태다.
