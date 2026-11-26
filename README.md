# 스마트팜 IDS

각 IDS는 **X가 아닌 외부 원본에서 학습·개별 모델 선택**하고, X-IIoTID의 같은 사례에서 두 공격 점수의 가중 결합을 검증합니다. 현재 NIDS는 NF 공통5 개발 표가 준비됐고, HIDS 외부 원본·입력 정합은 미승인입니다. X 내부 학습용 joint-v2 ZIP·시작 노트북은 새 실험에 사용하지 않습니다.

처음 개발한다면 [처음 읽을 문서](docs/START_HERE.md)부터 시작하세요. 개념 → 데이터 → 내 역할의 실행 순서로 안내합니다. 구상도와 역할표는 [전체 기획](docs/PROJECT_PLAN.md)에 모았습니다.

- [8단계 진행 순서](docs/PROJECT_FLOW.md)
- [전체 기획](docs/PROJECT_PLAN.md)
- [전체 구상도·확인할 문제·담당별 통과 기준](docs/ARCHITECTURE.md)
- [개발 Contract](docs/DEVELOPMENT_CONTRACT.md)
- [용도별 데이터](docs/DATA_USAGE.md)
- [모델 개발 시작](docs/MODELING_START.md)
- [결합·시험](docs/EVALUATION_PLAN.md)
- [코드 지도](docs/CODE_MAP.md)

## 설명과 역할별 가이드

- [문제 인식: 어떤 판단 문제를 해결하려는가](docs/PROBLEM_STATEMENT.md)
- [도메인 이해: 스마트팜 구조·관측 위치·위협과 한계](docs/DOMAIN_GUIDE.md)
- [원본 데이터: 확보 범위·가공 과정·현재 용도](docs/DATA_SOURCES.md)
- [전처리: 입력·정답·반복 통제·유형별 지원 표본](docs/PREPROCESSING_GUIDE.md)
- 모델링: [A NIDS](docs/ROLE_A_GUIDE.md) · [B NIDS](docs/ROLE_B_GUIDE.md) · [C HIDS](docs/ROLE_C_GUIDE.md) · [D HIDS](docs/ROLE_D_GUIDE.md)
- [통합 실행·가중치 선택·실패 처리·공정 비교](docs/INTEGRATION_GUIDE.md)
- [웹 구성·결과 연결·검수 범위](docs/WEB_GUIDE.md)
- [결과 보고서·지표 해설·예상 질문·한계](docs/RESULT_REPORT_GUIDE.md)

이전 실험·옛 기획은 현재 트리에서 제거했습니다. 실제 모델 성능·최종 가중치는 아직 측정 전입니다.
