# `submission/data_manifests/` 폴더 안내

대용량 가공표를 대신하여 원본·분할·행 수·해시를 보존한 manifest입니다. 데이터 파일 자체가 아니며 공통 프로필과 A 저장 전처리를 구분합니다.

## 읽는 순서

1. [farm_manifest.json](farm_manifest.json)부터 확인합니다.
2. [nf_manifest.json](nf_manifest.json)에서 세부 내용을 확인합니다.
3. 현재 모델·성능은 [최종 제출 기획](../../docs/SUBMISSION.md)과 [성능표](../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [farm_manifest.json](farm_manifest.json) | Farm 재추출 외부 평가표의 행 수·해시·용도 |
| [nf_manifest.json](nf_manifest.json) | 보존한 NF 가공 입력·분할·행 수·해시. 원본 데이터 자체는 아님 |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../docs/FOLDER_INDEX.md)
