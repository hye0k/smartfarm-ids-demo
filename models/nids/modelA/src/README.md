# `models/nids/modelA/src/` 폴더 안내

A 원본 추론과 입력 검증·정규화 코드입니다. predict.py에서 입력 검증, 플래그 처리, 모델 추론 순서로 따라갑니다.

## 읽는 순서

1. [predict.py](predict.py)부터 확인합니다.
2. 현재 모델·성능은 [최종 제출 기획](../../../../docs/SUBMISSION.md)과 [성능표](../../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [inference.py](inference.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [input_normalization.py](input_normalization.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [input_validation.py](input_validation.py) | 검증 구간의 모델 비교 또는 준비 검사 기록 |
| [predict.py](predict.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [tcp_flag_normalization.py](tcp_flag_normalization.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../../../docs/FOLDER_INDEX.md)
