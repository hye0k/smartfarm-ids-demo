# `joint_ids/` 폴더 안내

과거 공통 데이터·학습·저장 결과 조회 도구입니다. serve.py 기반 뷰어와 현재 scripts/serve_record_analysis.py 기반 최종 웹을 구분합니다.

## 읽는 순서

1. [README.md](README.md)부터 확인합니다.
2. [requirements.txt](requirements.txt)에서 세부 내용을 확인합니다.
3. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [README.md](README.md) | 기존 상세 설명. 작성 당시 버전과 이 폴더 안내를 함께 확인 |
| [__init__.py](__init__.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [check_ready.py](check_ready.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [common.py](common.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [export_outputs.py](export_outputs.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [input_profiles.json](input_profiles.json) | 구조화된 설정·예제·결과. 실제 필드와 출처 확인 |
| [output_templates.py](output_templates.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [prepare.py](prepare.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [profiles.py](profiles.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [requirements.txt](requirements.txt) | 실행 의존성 또는 사용 가능한 검사 명령 |
| [serve.py](serve.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [train.py](train.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [notebooks/](notebooks/README.md) | 상위 모듈의 실행·학습 노트북입니다. 첫 설명 셀과 입력/출력 경로부터 확인합니다. 현재 실행 대상인지 상위 안내와 대조한 뒤 새 출력 경로에서 사용합니다. |
| [reports/](reports/README.md) | 과거 공통 데이터 준비 검사 결과입니다. 당시 준비 상태이며 최신 모델의 성능표가 아닙니다. |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
