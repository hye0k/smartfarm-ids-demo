# `models/nids/modelA/specs/` 폴더 안내

A 입력·출력·실행 환경 명세입니다. 이름·단위·누락 처리·출력 필드를 확인할 때 읽습니다.

## 읽는 순서

1. [input_spec.json](input_spec.json)부터 확인합니다.
2. [output_spec.json](output_spec.json)에서 세부 내용을 확인합니다.
3. [runtime_environment.json](runtime_environment.json)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../../../docs/SUBMISSION.md)과 [성능표](../../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [input_spec.json](input_spec.json) | 모델에 전달할 입력 열·단위·유효 범위 정의 |
| [output_spec.json](output_spec.json) | 모델이 반환할 필드·점수·유형·오류 상태 정의 |
| [runtime_environment.json](runtime_environment.json) | 팀 전달 모델이 요구하는 실행 환경 기록 |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../../../docs/FOLDER_INDEX.md)
