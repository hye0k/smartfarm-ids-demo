> 현재 NIDS 서비스는 [A 단독 실행](NIDS_ROLE_A.md)이다. B·앙상블 결과는 연구용으로 남긴다.

# 문서 목차

현재 기준: `parallel-observation-system-v1`. 아래 문서를 현재 안내로 사용한다.

| 순서 | 문서 | 확인할 내용 |
| --- | --- | --- |
| 1 | [문제 인식](PROBLEM_STATEMENT.md) | 누구의 어떤 확인 업무를 지원하는가 |
| 2 | [전체 기획·구성도](SERVICE_DESIGN.md) | NIDS/HIDS 병렬 관측 구조와 범위 |
| 3 | [데이터](DATA_SOURCES.md) | 원본·가공·역할별 용도 |
| 4 | [역할 분담](ROLE_ASSIGNMENTS.md) | 모델링 이후 각자의 일 |
| 5 | [개발 Contract](DEVELOPMENT_CONTRACT.md) | 모델·입력·정책·출력 인계 규칙 |
| 6 | [병렬 실행·연결](INTEGRATION_GUIDE.md) | 두 실행기를 연결하는 방법 |
| 7 | [현재 상태](STATUS.md) | 완료·미완료·다음 작업 |
| 8 | [코드 위치](CODE_MAP.md) | 실행기·웹·모델·검사 위치 |

- [모니터링 프로그램·관측 전달 계약](MONITORING_PROGRAM.md): 수동 전달에서 자동 수집으로의 연결, 장치 상태·이력·보고서 규칙.
- [웹 NIDS 실제 실행 안내](NIDS_WEB_INFERENCE.md).
- [HIDS 인계 전 준비·수령 후 연결](PRE_HIDS_READINESS.md): 전달물 검사, 가상 연결 예제, 실제 연결 절차.
- [스마트팜 보안 기사·공식 근거](NEWS_EVIDENCE_20261204.md): 국내 제어기 침해와 농업 운영 장애 사례.

## 모델 개발과 근거

- [역할 B 연구 기록](role_b/README.md), [앙상블 실험 32~42](role_b/ENSEMBLE_20261130.md).
- [NF/Farm 피처·외부 평가 검토](NF_FARM_REVIEW_20261129.md), [방향·플로우 분할 한계](DIRECTION_FLOW_SPLIT_CHECK.md), [TCP 플래그 검토](FARM_TCP_FLAGS.md).
- [개별 모델 인계](TEAM_HANDOFF.md), [B 연구 코랩 기록](COLAB_GUIDE.md).

과거 문서명으로 연결된 링크는 현재 정본을 안내하는 짧은 페이지로 유지한다. 같은 설명을 여러 문서에서 따로 수정하지 않는다. [이전 기획·평가 기록](archive/README.md)은 현재 요구 사항과 구분한다.
