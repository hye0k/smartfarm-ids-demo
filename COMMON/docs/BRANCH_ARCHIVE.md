# 최종 브랜치와 이전 작업 보존

2026-12-08 사용자 요청에 따라 GitHub 작업 브랜치는 **main 하나**로 정리한다. 기존 project/joint-v2의 최신 시제품·연구 기록·문서에 main의 A 원본과 add-mugeonkyungmin-results의 팀 HIDS 원본을 함께 보존한다. 가중치·모델의 내부 구현을 변경하지 않으며 최종 시제품은 NIDS A 및 독립 E1/E2 LightGBM을 사용한다.

## 삭제 전 보존한 것

11개 원격 브랜치의 원래 커밋을 `archive/20261208/<이전 브랜치명>` 태그로 GitHub에 보존했다. 태그는 작업 브랜치가 아닌 고정 스냅샷이다. 별도로 로컬 Git bundle을 만들고 `git bundle verify`를 통과했다. [원래 브랜치·커밋·태그 목록](../../archive/reports/repository/20261208_branch_cleanup/before.json).

| 이전 브랜치 | 처리 |
| --- | --- |
| project/joint-v2 | 현재 최종 시제품·문서를 main으로 통합 |
| main (정리 전) | A 전달 원본을 최종본에 보존. 당시 README는 models/nids/modelA/README.md에 별도 보존 |
| add-mugeonkyungmin-results | 팀 원본 README·실행기·가중치를 무건경민/에 보존. 운영 모델과 별도 자료 |
| joint-v2/b-nids | 옛 B 1~15회차 독립 기록4개 파일·5커밋은 보관 태그에 보존. 현재 B 후속 연구를 덮어쓰지 않음 |
| 그 외 model/*, joint-v2/a-nids, joint-v2/c-hids, joint-v2/d-hids | 기존 통합본에 이미 포함된 커밋. 원래 끝점도 태그로 보존 |

최종 구현의 HIDS 설명은 [호스트](../../HIDS/docs/E1_HOST.md)·[설비](../../HIDS/docs/E2_EQUIPMENT.md)에 있다. 역할 C/D 안내에서 두 문서로 연결하며 담당자 배정을 바꾸지 않는다.

## 이전 코드 확인·복구

조회만 하려면 다음과 같이 태그의 파일을 연다.

```powershell
git show archive/20261208/joint-v2/b-nids:team_ids/notebooks/B_MLP_v7_final_README.md
```

이전 작업을 실제로 재개해야 할 때만 새 로컬 브랜치를 만든다.

```powershell
git switch -c restored-b archive/20261208/joint-v2/b-nids
```

현재 작업은 main에서 진행한다. 예전 문서의 브랜치명·PR 제목·연구 수치는 당시 기록이며 최신 운영 지시로 사용하지 않는다. 노션은 갱신하지 않는다.
