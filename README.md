# 온실지킴 · 스마트팜 통합 관측 시스템

NIDS와 HIDS를 병렬 실행하고 **각자의 판정·유형·입력 상태를 한 화면과 보고서로 제공**한다. 점수 가중합이나 하나의 최종 공격 판정은 만들지 않는다.

```text
네트워크 기록 → NIDS 입력·추론 → 네트워크 관측 ┐
                                                ├→ 통합 관측 화면·보고서
호스트 기록   → HIDS 입력·추론 → 호스트 관측   ┘
```

최종 목표는 통합 모니터링 프로그램이며 현재는 웹 인터페이스로 시연한다. 지금은 JSON 관측을 수동 전달하고 이후 자동 수집기가 같은 입력 형식으로 전달하도록 설계한다. 장치별 최근 상태·관측 이력·IDS별 결과·보고서를 제공한다. 자동 수집과 HIDS 실모델 연결은 아직 완료되지 않았다. [프로그램·입력·이력 계약](docs/MONITORING_PROGRAM.md) · [실제 NIDS 웹 실행](docs/NIDS_WEB_INFERENCE.md)

## 처음 읽는 순서

1. [전체 기획](docs/SERVICE_DESIGN.md): 문제·구성·검증 범위.
2. [데이터 안내](docs/DATA_SOURCES.md): 원본·가공·용도·한계.
3. [개발 Contract](docs/DEVELOPMENT_CONTRACT.md): 팀원이 전달할 입력·출력·실행 방법.
4. [역할과 할 일](docs/ROLE_ASSIGNMENTS.md) → [병렬 실행 가이드](docs/INTEGRATION_GUIDE.md).

| 현재 상태 | 내용 |
| --- | --- |
| NIDS | A 이진 탐지 + A 공격 유형 확정. 기존 NF 시험·Farm 외부 평가 보존 |
| 웹 시제품 | 수동 JSON·고정 NIDS 실제 추론·장치별 최근 관측·최근100건 이력·개별/세션 보고서·PDF |
| 병렬 실행기 | 예제 기반 동시 실행·실패 격리 검사. 실제 HIDS 연결은 별도 |
| HIDS 실제 연동 | 전달물·개별 정책을 받은 뒤 두 실모델 병렬 실행 확인 필요 |

[전체 진행 상태](docs/STATUS.md) · [문서 목차](docs/README.md) · [NIDS A 운영 안내](docs/NIDS_ROLE_A.md) · [B 연구 기록](docs/role_b/README.md)

## 실행

프로젝트 최상위와 준비된 Python 환경에서 실행한다. [설정 예제](contracts/templates/parallel_run.example.json)의 명령·입력·개별 정책·해시는 실제 값으로 채운다.

```powershell
python -m backend.parallel_observation --config my_run.json --out runs/observation.json
python -m joint_ids.serve --result runs/observation.json --port 8765
```

한쪽이 없거나 실패해도 다른 유효 결과는 유지한다. 저장 결과 불러오기와 실제 명령 병렬 실행을 구분한다. 모델·데이터 분할은 이번 정리에서 변경하지 않았다.

## 팀 링크

- [노션 프로젝트](https://www.notion.so/41eb67a952c4817f9112fc5305cf780b)
- [통합 관측 데모](https://smartfarm-ids-lab-demo.sinhyeog68.chatgpt.site) — 소유자 비공개
- 현재 공통 브랜치: `project/joint-v2`. 이전 배포본·옛 문서는 [기록 안내](docs/archive/README.md)에서 구분한다.

스마트팜 전용은 관측 배치·구성도·확인 안내의 설계 대상이다. 두 모델의 현장 효과, 동일 사건 점수 결합, 자동 차단·고장 원인 진단을 입증했다는 뜻은 아니다.
