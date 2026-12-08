# 코드 위치

| 영역 | 코드와 자료 | 읽는 순서 |
|---|---|---|
| NIDS | `NIDS/farm_adapted/runtime.py`, `NIDS/models/`, `NIDS/reports/` | NIDS README → 모델 설명 → 평가 결과 |
| HIDS | `HIDS/research/`, `HIDS/docs/`, `HIDS/reports/` | HIDS README → E1 호스트·E2 설비 설명 |
| WEB | `WEB/dist/`, `WEB/serve.py`, `WEB/tests/` | WEB README → 실행 → 로그·보고서 확인 |
| 공통 | `COMMON/backend/`, `COMMON/contracts/`, `COMMON/scripts/`, `COMMON/tests/` | 출력 계약 → 병렬 실행 → 검사 |
| 보존 자료 | `archive/` | 이전 연구를 확인할 때만 사용 |

웹 실행용 모델 자산은 `WEB/dist/model/`과 `WEB/dist/hids-models/`에 포함됩니다. Python NIDS 실행 모델은 `NIDS/models/`에 있습니다.

[주요 폴더 설명](FOLDER_INDEX.md) · [웹 실행 방법](../../WEB/README.md)
