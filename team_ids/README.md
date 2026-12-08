# `team_ids/` 폴더 안내

이전 팀 공통 데이터·B 학습·평가·앙상블 코드입니다. 현재 운영 A 추론이나 세 경보 병렬 표시의 필수 실행 경로가 아닙니다.

## 읽는 순서

1. [check_handoff.py](check_handoff.py)부터 확인합니다.
2. [check_ready.py](check_ready.py)에서 세부 내용을 확인합니다.
3. [evaluate_farm.py](evaluate_farm.py)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [__init__.py](__init__.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [check_handoff.py](check_handoff.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [check_ready.py](check_ready.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [evaluate_farm.py](evaluate_farm.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [farm_inputs.py](farm_inputs.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [fusion.py](fusion.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [network.py](network.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [train.py](train.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [notebooks/](notebooks/README.md) | 상위 모듈의 실행·학습 노트북입니다. 첫 설명 셀과 입력/출력 경로부터 확인합니다. 현재 실행 대상인지 상위 안내와 대조한 뒤 새 출력 경로에서 사용합니다. |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
