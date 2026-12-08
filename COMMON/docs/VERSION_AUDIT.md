> **2026-12-04 운영 기준:** NIDS는 A 단독. B·앙상블은 연구 기록. [현재 실행 안내](../../NIDS/docs/MODEL.md)

# 현재 기준 — 2026-12-01 병렬 통합 관측

서비스: parallel-observation-system-v1 / 개별 IDS 출력: output-fusion-v1 / 웹 보고서: parallel-observation-v1.
NIDS A 단독 운영 정책·기존 모델·데이터 분할은 유지한다. 새 병렬 실행기·개별 관측 웹과 개정 기획·Contract를 공통 project/joint-v2에 반영한다. 이전 가중 통합 점검은 아래의 역사적 기록이며 현재 완료 조건이 아니다.

---

# v7 문서·배포 정합 점검 — 2026-11-27

프로젝트 기준은 team-ids-v7, 공통 출력은 output-fusion-v1이다. 두 버전은 역할이 다른 규약이며 숫자가 같을 필요가 없다. 이번 점검은 문서 보완이며 데이터 분할·모델 구조·역할 배분을 바꾸지 않는다.

| 점검 대상 | 확인 결과 |
|---|---|
| 노션 메인과 하위12개 | 전체 조회. 메인8단계·하위 페이지 연결과 자료실 첨부5개 확인. 빈 토글 제목 없음 |
| 역할A/B/C/D | 확정본과 내용 동일. Notion의 굵게/밑줄 escape 표시 차이만 존재. 내용 수정하지 않음 |
| 현재 기획 | NF/Farm13 NIDS, 자율 HIDS, 출력 기반 가중합, 실제 입력 부족은 판단 보류 |
| 발견·보완 | 문제 인식의 NF32 잔여 문장, 웹의 이전 Zeek 학습 표, 이전 피처 검토 문서의 현재/과거 구분 |
| 데이터 | IoT 개발·Farm 외부 평가·HIDS 선택용·통합 조정·최종 시험의5개 ZIP. 입력/정답·해시·분할 유지 |
| 원격 브랜치 | 점검 시작 시 project/joint-v2와 역할4개 브랜치는 모두3c813da. 기본 main은5cb33a8로 이전 버전 |
| 통합 준비 | X 원본 조정21,600/시험15,375 예약. NF/Farm13 필수8개 부재로 변환·실제 비중 선택 미승인 |

현재 시작 링크는 [공유 브랜치](https://github.com/hye0k/smartfarm-ids-demo/tree/project/joint-v2)와 [학습 노트북](https://github.com/hye0k/smartfarm-ids-demo/blob/main/archive/legacy_code/team_ids/notebooks/IDS_start.ipynb)이다. 저장소 기본 화면 main을 최신 기획으로 간주하지 않는다. [PR2](https://github.com/hye0k/smartfarm-ids-demo/pull/2)는 검토 중이며 이번 점검에서 main 병합은 수행하지 않는다.

LID-DS 2021 최신 공식 배포 링크를 실제 브라우저로 열어 시나리오 ZIP15개 목록을 확인했다. 가장 작은 CVE-2014-0160.zip은391.91MB, Bruteforce_CWE-307.zip은1.26GB다. 다운로드 목록이 정상 표시된 것까지 확인했으며 ZIP 전체·모델 호환 검수 완료는 아니다. 이전의 JavaScript 때문에 목록 미확인이라는 상태를 갱신했다.

자세한 데이터 후보와 한계는 INTEGRATION_DATASET_RESEARCH.md, 현재 모델 개발 안내는 DEVELOPMENT_CONTRACT.md와 ROLE_ASSIGNMENTS.md를 따른다.
