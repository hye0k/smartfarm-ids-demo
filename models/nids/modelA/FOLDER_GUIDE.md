# `models/nids/modelA/` 폴더 안내

팀에서 받은 역할 A 모델·명세·추론·기존 평가 원본입니다. 원본 README는 당시 인계 기록이며 현재 정책은 docs/NIDS_ROLE_A.md를 따릅니다.

## 읽는 순서

1. [specs](specs/README.md)부터 확인합니다.
2. [models](models/README.md)에서 세부 내용을 확인합니다.
3. [src](src/README.md)에서 세부 내용을 확인합니다.
4. [evaluation](evaluation/README.md)에서 세부 내용을 확인합니다.
5. 현재 모델·성능은 [최종 제출 기획](../../../docs/SUBMISSION.md)과 [성능표](../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [README.md](README.md) | 기존 상세 설명. 작성 당시 버전과 이 폴더 안내를 함께 확인 |
| [requirements.txt](requirements.txt) | 실행 의존성 또는 사용 가능한 검사 명령 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [evaluation/](evaluation/README.md) | A 모델의 저장된 평가 자료입니다. 평가 데이터와 단계(이진/유형/최종)를 확인한 뒤 수치를 읽습니다. |
| [models/](models/README.md) | A의 이진·유형 모델 가중치, 설정과 고정 판정 정책입니다. 문서 정리를 이유로 가중치나 경보 기준을 바꾸지 않습니다. |
| [specs/](specs/README.md) | A 입력·출력·실행 환경 명세입니다. 이름·단위·누락 처리·출력 필드를 확인할 때 읽습니다. |
| [src/](src/README.md) | A 원본 추론과 입력 검증·정규화 코드입니다. predict.py에서 입력 검증, 플래그 처리, 모델 추론 순서로 따라갑니다. |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../../docs/FOLDER_INDEX.md)
