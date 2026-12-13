# E1·E2 독립 모델

이 폴더는 **독립 HIDS 모델의 전처리·학습·재현 코드를 모은 폴더**입니다.

**요약:** E1·E2 노트북에서 입력과 실험 과정을 확인합니다. 고정 시험과 새 학습을 구분합니다.

E1은 Linux 프로세스12개, E2는 센서·구동기14개 관측을 사용합니다. RF·XGBoost·LightGBM을 검증에서 비교했고 두 모델 모두 LightGBM을 선택했습니다.

## 읽는 순서

E1_final.ipynb / E2_final.ipynb → experiment.py의 전처리·분할 → final_three_models.py의 선택 → export_web.py의 브라우저 변환

[상세 설명](../reports/20261208_independent/README.md) · [프로젝트 소개](../../README.md)

## 개선안 (탐색적)

[E2 HYBRID-PR](e2_hybrid_pr/README.md): 기존 E2에 정상 관계 점수(관계별 기준)를 더한 개선안과 합성 MITM 변조 실험. 현재 웹은 저장 HYBRID-PR을 탐색 시제품으로 연결했습니다. 새 학습은 없으며 기존 E2 가중치도 그대로 하위 모델로 사용합니다.

[E1 피처 분석](e1_feature_eda/README.md): E1 입력 12개를 EDA로 분석하고 학습·검증 규칙으로 7개(TSLPI·POLI·NICE·PRI·CPUNR·Status·CPU)로 줄인 사후 분석. 7개 LightGBM의 시험 성능은 12개와 같습니다. 현재 웹 E1 모델은 바꾸지 않았습니다.
