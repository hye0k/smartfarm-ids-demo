# 팀 데이터 위치

현재 원본 링크·가공 방법·분할과 역할별 사용 위치는 [데이터 안내](../docs/DATA_SOURCES.md)에서 관리한다.

| 폴더 | 용도 |
| --- | --- |
| `team_v7/nids_development/` | NIDS 학습·모델 선택·기존 source 시험 |
| `team_v7/nids_farm_external/` | 고정 NIDS의 Farm 외부 평가 |
| `team_v7/hids_optional/` | HIDS 담당팀 관리. 이번 정리에서 변경하지 않음 |
| `team_v7/integration_reserved/` | 후속 가중 결합 연구 보존. 현재 필수 시험에서 제외 |

각 폴더의 manifest가 행 수·파일 해시·입력 정의의 기준이다. 데이터 ZIP은 노션 03 자료실을 사용한다. GitHub에는 데이터 원문을 올리지 않으므로 저장소만 내려받으면 데이터 파일이 자동 생기지 않는다.

데이터와 모델을 재가공하거나 재학습하지 않았다. 현재 공통 코드는 `project/joint-v2`다. [현재 상태](../docs/STATUS.md) · [입력·출력 Contract](../docs/DEVELOPMENT_CONTRACT.md).
