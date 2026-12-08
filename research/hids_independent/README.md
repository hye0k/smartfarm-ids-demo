# E1·E2 독립 모델

E1은 Linux 프로세스12개, E2는 센서·구동기14개 관측을 사용합니다. RF·XGBoost·LightGBM을 검증에서 비교했고 두 모델 모두 LightGBM을 선택했습니다.

## 읽는 순서

E1_final.ipynb / E2_final.ipynb → experiment.py의 전처리·분할 → final_three_models.py의 선택 → export_web.py의 브라우저 변환

[상세 설명](../../reports/hids/20261208_independent/README.md) · [프로젝트 소개](../../README.md)
