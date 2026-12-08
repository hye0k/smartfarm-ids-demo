# HIDS — 호스트와 설비 관측

이 폴더는 **E1 호스트·E2 설비 모델의 연구 코드·평가·설명을 모은 폴더**입니다.

**요약:** E1은 Linux 프로세스12개, E2는 센서·구동기14개와 과거 이력을 사용합니다. 두 모델 모두 독립 LightGBM이며 현재 웹에서 각 결과를 제공합니다.

| 위치 | 내용 |
| --- | --- |
| [docs/E1_HOST.md](docs/E1_HOST.md) | 호스트 입력·전처리·성능·한계 |
| [docs/E2_EQUIPMENT.md](docs/E2_EQUIPMENT.md) | 설비 변화량·문맥 조건·성능·한계 |
| [research/](research/README.md) | E1/E2 노트북·학습·전처리·내보내기 코드 |
| [reports/20261208_independent/](reports/20261208_independent/README.md) | 최종 검증 비교·선택·고정 시험 |

각 모델 설명 → 노트북 → 시험 결과 순서로 읽습니다. 웹 실행용 트리·저장 전처리는 [WEB/dist/hids-models](../WEB/dist/hids-models/)에 포함합니다. 팀 전달 원본은 [archive/team_hids](../archive/team_hids/README.md)에 별도 보존합니다.

공격 유형·고장 원인 판별이나 실제 농장 일반화가 입증된 모델은 아닙니다. E2 앞30관측은 문맥 부족으로 보류합니다.
