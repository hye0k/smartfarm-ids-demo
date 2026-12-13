# E1 피처 분석 코드 (사후·탐색적)

E1 입력 12개를 EDA로 분석하고 7개로 줄인 실험의 코드입니다. 결과와 해석은 [보고서](../../reports/20261213_e1_feature_eda/README.md)에 있습니다.

| 파일 | 내용 |
| --- | --- |
| `e1_feature_eda.py` | 데이터 확인, 팀 E1과 같은 CMD 묶음 분할, EDA 통계, 필터·하나씩 빼 보기 규칙, LightGBM·RF 파이프라인, 그림 |
| `E1_feature_eda.ipynb` | EDA → 필터 → 검증 구간 하나씩 빼 보기 → 선택 잠금 → 시험 1회 |
| `E1_7f_export.ipynb` | 선택한 7개로 LightGBM·RF 학습, 웹 형식 `E1-7f.json`·계산 일치 파일 내보내기 |
| `build_notebook.py`, `build_export_notebook.py` | 위 두 노트북 생성기 (`e1_feature_eda.py`를 노트북 안에 넣음) |

**실행:** Colab에서 노트북을 열고 모두 실행합니다. 데이터는 Hugging Face 미러에서 내려받고 sha256을 확인합니다. 팀 E1 분할과 행 번호가 다르거나, 12개 모델의 시험 결과가 팀 결과와 다르면 멈춥니다.
