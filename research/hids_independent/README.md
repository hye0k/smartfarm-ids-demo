# E1·E2 독립 모델

이 폴더는 **독립 HIDS 모델의 전처리·학습·재현 코드를 모은 폴더**입니다.

**요약:** E1·E2 노트북에서 입력과 실험 과정을 확인합니다. 고정 시험과 새 학습을 구분합니다.

E1은 Linux 프로세스12개, E2는 센서·구동기14개 관측을 사용합니다. RF·XGBoost·LightGBM을 검증에서 비교했고 두 모델 모두 LightGBM을 선택했습니다.

## 읽는 순서

E1_final.ipynb / E2_final.ipynb → experiment.py의 전처리·분할 → final_three_models.py의 선택 → export_web.py의 브라우저 변환

[상세 설명](../../reports/hids/20261208_independent/README.md) · [프로젝트 소개](../../README.md)
