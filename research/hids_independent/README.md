# `research/hids_independent/` 폴더 안내

E1/E2 노트북·과거값 전처리·RF/XGBoost/LightGBM 검증·고정 시험·웹 모델 내보내기 코드입니다. 과거 LR/ET 탐색 분기는 최종 후보가 아닙니다.

## 읽는 순서

1. [E1_final.ipynb](E1_final.ipynb)부터 확인합니다.
2. [E2_final.ipynb](E2_final.ipynb)에서 세부 내용을 확인합니다.
3. [experiment.py](experiment.py)에서 세부 내용을 확인합니다.
4. [final_three_models.py](final_three_models.py)에서 세부 내용을 확인합니다.
5. [predict.py](predict.py)에서 세부 내용을 확인합니다.
6. [export_web.py](export_web.py)에서 세부 내용을 확인합니다.
7. 현재 모델·성능은 [최종 제출 기획](../../docs/SUBMISSION.md)과 [성능표](../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [E1_final.ipynb](E1_final.ipynb) | 호스트 입력·학습·검증·최종 결과를 설명하는 재현 노트북 |
| [E2_final.ipynb](E2_final.ipynb) | 설비 과거 변화 입력·학습·검증·최종 결과 재현 노트북 |
| [check_method.py](check_method.py) | HIDS 피처 계산·분할·평가 방법 확인 |
| [experiment.py](experiment.py) | 호스트/설비 데이터 로드·분할·피처·전처리·평가 공통 코드. 이전 탐색 분기 포함 |
| [export_web.py](export_web.py) | 저장된 HIDS 모델과 전처리를 브라우저 JSON으로 변환 |
| [extend_validation.py](extend_validation.py) | 기존 HIDS 검증 후보 비교를 확장한 연구 코드 |
| [final_three_models.py](final_three_models.py) | RF·XGBoost·LightGBM으로 후보를 제한하여 검증 선택을 고정 |
| [predict.py](predict.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [requirements.txt](requirements.txt) | 실행 의존성 또는 사용 가능한 검사 명령 |
| [team_smoke_summary.py](team_smoke_summary.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../../docs/FOLDER_INDEX.md)
