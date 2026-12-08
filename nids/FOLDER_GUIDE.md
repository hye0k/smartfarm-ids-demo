# `nids/` 폴더 안내

A 운영 실행기와 B MLP 연구 코드의 상위 폴더입니다. 현재 실행 범위는 a_role이고 나머지는 연구 재현용입니다.

## 읽는 순서

1. [README.md](README.md)부터 확인합니다.
2. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [README.md](README.md) | 기존 상세 설명. 작성 당시 버전과 이 폴더 안내를 함께 확인 |
| [__init__.py](__init__.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [multiclass_common.py](multiclass_common.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [pytorch_mlp.py](pytorch_mlp.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [train_multiclass_mlp.py](train_multiclass_mlp.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [train_two_stage_mlp.py](train_two_stage_mlp.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [two_stage_mlp.py](two_stage_mlp.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [a_role/](a_role/README.md) | 역할 A 고정 모델의 Python 운영 실행기입니다. 별도 A 패키지를 사용하는 CLI와 브라우저 내장 추론의 실행 조건을 구분합니다. |
| [b_role/](b_role/README.md) | 역할 B MLP 입력 어댑터·추론·유형 앙상블 연구 코드입니다. 최종 웹에서 호출하지 않습니다. |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
