# COMMON — 공통 규약·문서·도구

이 폴더는 **NIDS·HIDS·WEB이 함께 사용하는 자료를 모은 폴더**입니다.

**요약:** 개별 모델 코드와 화면은 각 영역에 두고, 공통 실행 규칙·전체 설명·검사·제출 근거를 관리합니다.

| 폴더 | 내용 |
| --- | --- |
| [docs/](docs/README.md) | 전체 기획·데이터 출처·결과·구조 설명 |
| [contracts/](contracts/README.md) | 입출력·개별 기준·전달 규칙 |
| [backend/](backend/README.md) | 계약 검사·독립 결과 실행·오류 격리 |
| [scripts/](scripts/README.md) | 모델 내보내기·가상 로그 생성·자료 점검 |
| tests/ | Python 회귀 검사151개 |
| [submission/](submission/README.md) | 제출 근거·집계 지표·검증 기록 |
| [data/](data/README.md) | 원본·가공표 위치 안내. 대용량 파일은 GitHub에 미포함 |

모델 성능은 각 평가 자료의 범위로 해석합니다. 점수 가중합·자동 사건 연결·고장 원인 확정은 현재 서비스 범위가 아닙니다.
