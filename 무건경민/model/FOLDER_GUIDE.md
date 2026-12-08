# `무건경민/model/` 폴더 안내

팀이 전달한 AE+RF 호스트·HistGradientBoosting 설비 모델과 실행 환경입니다. 그대로 보존하며 현재 웹 모델과 공정한 미사용 시험 우열 비교를 주장하지 않습니다.

## 읽는 순서

1. [README.md](README.md)부터 확인합니다.
2. [requirements.txt](requirements.txt)에서 세부 내용을 확인합니다.
3. [predict.py](predict.py)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../docs/SUBMISSION.md)과 [성능표](../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [README.md](README.md) | 기존 상세 설명. 작성 당시 버전과 이 폴더 안내를 함께 확인 |
| [farm_ids.joblib](farm_ids.joblib) | 저장 모델/전처리. 신뢰하는 전달물만 맞는 환경에서 로드 |
| [host_ids.joblib](host_ids.joblib) | 저장 모델/전처리. 신뢰하는 전달물만 맞는 환경에서 로드 |
| [model_card.json](model_card.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [predict.py](predict.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [requirements.txt](requirements.txt) | 실행 의존성 또는 사용 가능한 검사 명령 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [src/](src/README.md) | 팀 전달 HIDS의 피처 가공·호스트·설비 모델 코드입니다. predict.py에서 호출되는 흐름을 원본 환경에서 확인합니다. |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../docs/FOLDER_INDEX.md)
