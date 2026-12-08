# `frontend/demo/dist/model/` 폴더 안내

브라우저에서 실제 실행하는 역할 A NIDS의 고정 모델입니다. manifest와 frozen-nids.json을 함께 사용하며 B는 포함하지 않습니다.

## 읽는 순서

1. [manifest.json](manifest.json)부터 확인합니다.
2. [frozen-nids.json](frozen-nids.json)에서 세부 내용을 확인합니다.
3. 현재 모델·성능은 [최종 제출 기획](../../../../docs/SUBMISSION.md)과 [성능표](../../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [frozen-nids.json](frozen-nids.json) | 최종 브라우저용 A 트리·저장 전처리. 모델 점수 실제 계산에 사용 |
| [manifest.json](manifest.json) | 파일·입력·출처·체크섬 등의 목록 |

[상위 폴더](../README.md) · [전체 폴더 색인](../../../../docs/FOLDER_INDEX.md)
