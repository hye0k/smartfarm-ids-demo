# `submission/` 폴더 안내

최종 제출 문서의 색인·성능 계산값·배포 검수 기록입니다. 전체 설명은 최상위 README에서 시작합니다.

## 읽는 순서

1. [metrics.json](metrics.json)부터 확인합니다.
2. [verification.json](verification.json)에서 세부 내용을 확인합니다.
3. [data_manifests](data_manifests/README.md)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [README.md](README.md) | 기존 상세 설명. 작성 당시 버전과 이 폴더 안내를 함께 확인 |
| [metrics.json](metrics.json) | 최종 혼동행렬·정확도·정밀도·재현율과 원본 근거 경로 |
| [verification.json](verification.json) | 동작·무결성·준비 상태 등의 확인 기록 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [data_manifests/](data_manifests/README.md) | 대용량 가공표를 대신하여 원본·분할·행 수·해시를 보존한 manifest입니다. 데이터 파일 자체가 아니며 공통 프로필과 A 저장 전처리를 구분합니다. |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
