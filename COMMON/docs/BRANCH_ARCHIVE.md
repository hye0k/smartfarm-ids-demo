# 브랜치와 main 반영 현황

2026-12-13 원격 3개 작업 브랜치, 로컬 브랜치 7개, 기존 보관 태그 11개를 다시 대조했습니다. main은 최종 서비스와 필요한 연구·근거를 함께 담으며, 연구 파일의 병합과 운영 모델 교체는 구분합니다. 이번 작업에서는 브랜치를 삭제하지 않았습니다.

| 브랜치·태그 | 점검 결과 | main 처리 |
| --- | --- | --- |
| `main` | 현재 정본 | NIDS 43차, E1 12개, E2 HYBRID-PR 유지 |
| `hids/e2-hybrid-pr` | 이미 main에 포함 | 현재 E2 구현·연구·한계 유지 |
| `hids/e1-feature-eda` | 새 EDA·7개 피처 후보·그림·노트북 17개 파일 | 연구로 반영. 현재 E1 모델은 교체하지 않음 |
| `hids/integration-design` | 2026-12-14 추가된 세 IDS 출처 기반 연결 설계 | [향후 설계](INTEGRATION_DESIGN.md)로 반영. 현재 모델·병렬 실행 변경 없음 |
| 로컬 `joint-v2/b-nids` 및 같은 이름 보관 태그 | 초기 B 4개 파일·5개 고유 커밋 | [초기 연구 보존](../../archive/legacy_code/team_ids/notebooks/initial_b_20261127/README.md) |
| 로컬 `model/a-nids`, `model/b-nids`, `model/c-hids`, `model/d-hids`, `project/joint-v2` | 커밋은 main 이력에 이미 포함 | 옛 구조로 되돌리지 않음 |
| `archive/20261208/*` 11개 태그 | 12월 8일 정리 전 고정 스냅샷 | 원본 A·팀 HIDS·과거 B 및 가공 코드의 보존 근거 |

조상 커밋에 포함됐더라도 정리 과정에서 파일이 지워진 경우가 있어 파일 내용도 점검했습니다. NF/Farm 추출·정제 소스는 [이전 실행 코드 보존본](../../archive/legacy_code/nf_farm_pipeline/README.md)에 복원하고 [현재 전처리 안내](../../NIDS/preprocessing/README.md)에서 연결했습니다.

[전체 점검 기록·복원 해시](../reports/repository/20261213_branch_review/README.md) · [최종 구현과 코드](FINAL_CODE.md)

2026-12-14 재확인에서 원격 작업 브랜치가 4개로 늘었습니다. 새 통합 설계는 구현·성능 결과와 분리했습니다. 단순 IP·PID 일치로 사건을 확정하지 않고 연결의 유효 기간·장치별 명령 맵·중복 경보를 검증해야 한다는 조건을 보완했습니다.

## 과거 자료 조회

```powershell
git show archive/20261208/joint-v2/b-nids:team_ids/notebooks/B_MLP_v7_final_README.md
```

태그는 고정 스냅샷입니다. 과거 실험의 분할·경로·가중 최종 판정은 현재 운영 지시가 아닙니다. 현재는 NIDS·E1·E2 개별 관측을 병렬로 보여주며 노션은 갱신하지 않습니다. 12월 8일 보관 전 목록은 [기존 기록](../../archive/reports/repository/20261208_branch_cleanup/before.json)에 있습니다.
