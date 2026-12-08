# 스마트팜 병렬 통합 관측 시스템 — NIDS·HIDS 개별 관측과 운영 안내

이 폴더는 **이전 기획과 설명의 스냅샷을 보관하는 폴더**입니다.

**요약:** 과거 의사결정과 변경 이유를 확인합니다. 현재 모델이나 실행 기준으로 사용하지 않습니다.

스마트팜의 센서·제어기·게이트웨이·관리 서버 구조를 기준으로 네트워크와 호스트의 보안 관측 위치를 설계하고, 각 IDS의 결과와 추가 확인 항목을 한 화면과 보고서로 제공한다.

**현재 목표는 두 IDS의 결과를 각각 제공하는 서비스다. 두 점수를 가중 결합한 최종 판정은 이번 필수 범위에서 제외하고 향후 검증 과제로 둔다.**

## 개발과 검증

- NIDS: NF-ToN-IoT-v2 기반 개발 및 Farm-Flow 외부 평가. A의 이진 판정 + A80/B20 유형 결합은 유지한다.
- HIDS: 팀이 선택한 호스트 자료·모델로 개별 개발·검증하고 지원하는 장비와 관측 범위를 명시한다.
- 웹: 두 결과를 출처·대상·시간·처리 상태와 함께 별도로 표시한다. 입력이 없는 쪽은 관측 없음으로 표시한다.
- 검증: 각 IDS의 개별 성능, 입력 변환, 서비스의 결과 표시·보고서 연결을 검증한다. 동일 사건의 공통 시험 자료는 현재 완료 조건이 아니다.
- 스마트팜 전용의 의미: 농장 구성도, 관측 위치, 운영 상황별 확인 안내를 설계한다는 뜻이다. 두 IDS의 스마트팜 현장 효과를 검증했다는 뜻은 아니다.

기존 역할·모델·학습 분할·원본 데이터는 유지한다. 병렬 실행기 `backend.parallel_observation`과 개별 결과 웹을 구현했다. 실제 HIDS 전달물과 두 실제 모델의 동시 연동 완료는 별도 확인한다. 가상 예시·저장 출력 재생·실제 병렬 명령 실행을 구분한다.

[전체 설계](../../../COMMON/docs/SERVICE_DESIGN.md) · [문제 인식](../../../COMMON/docs/PROBLEM_STATEMENT.md) · [개발 Contract](../../../COMMON/docs/DEVELOPMENT_CONTRACT.md) · [데이터](../../../COMMON/docs/DATA_SOURCES.md) · [서비스 연결](../../../COMMON/docs/INTEGRATION_GUIDE.md) · [역할 B 결과](../../../NIDS/docs/role_b/README.md)

이전 가중 통합 기획은 `archive/COMMON/docs/weighted_fusion_before_service_20261201/`에 보존했다. 공통 출력 이름 `output-fusion-v1`은 기존 실행기 호환을 위해 유지하며 점수 결합을 의무화하지 않는다.

## 실행

```powershell
python -m COMMON.backend.parallel_observation --config my_run.json --out runs/observation.json
python -m joint_ids.serve --result runs/observation.json --port 8765
```

설정은 `COMMON/contracts/templates/parallel_run.example.json`을 복사해 실제 명령·입력·정책·시스템 해시를 채운다. 모델을 브라우저에서 실행하지 않는다. HIDS가 아직 없으면 null로 두고 NIDS 결과를 먼저 연결할 수 있다.
