# `frontend/demo/` 폴더 안내

최종 웹 시연 앱과 Node.js 검사를 묶습니다. dist/index.html이 진입점이고 package.json의 test가 검증 명령입니다.

## 읽는 순서

1. [package.json](package.json)부터 확인합니다.
2. [dist](dist/README.md)에서 세부 내용을 확인합니다.
3. [tests](tests/README.md)에서 세부 내용을 확인합니다.
4. 현재 모델·성능은 [최종 제출 기획](../../docs/SUBMISSION.md)과 [성능표](../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [README.md](README.md) | 기존 상세 설명. 작성 당시 버전과 이 폴더 안내를 함께 확인 |
| [package.json](package.json) | 실행 의존성 또는 사용 가능한 검사 명령 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [dist/](dist/README.md) | 서버가 그대로 제공하는 최종 웹 파일입니다. index.html → record-analysis-app.js → 모델 실행기 → 보고서 코드 순서로 확인합니다. 일부 옛 화면 파일도 보존되어 있습니다. |
| [tests/](tests/README.md) | 브라우저 없이 실행하는 웹 단위·회귀 검사입니다. 입력·고정 추론·필터·보고서·오류 격리를 확인하며 실제 농장 효과 검증은 아닙니다. |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../docs/FOLDER_INDEX.md)
