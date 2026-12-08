# 스마트팜 IDS — 독립 개발과 가중 최종 판단

이 폴더는 **이전 기획과 설명의 스냅샷을 보관하는 폴더**입니다.

**요약:** 과거 의사결정과 변경 이유를 확인합니다. 현재 모델이나 실행 기준으로 사용하지 않습니다.

# 시작 안내

자료실의 v7 ZIP을 담당 용도별로 받는다. 참고 학습 코랩은 team_ids/notebooks/IDS_start.ipynb이며 RF·XGBoost·PyTorch MLP 중 예제를 선택할 수 있다. HIDS 팀은 이 예제를 사용하지 않아도 공통 출력만 맞추면 된다.

NIDS는 nids_development, Farm은 nids_farm_external, HIDS 참고는 hids_optional 폴더다. X 통합 예약 자료는 개별 개발에 사용하지 않는다. 모델과 저장 전처리·입력 설명을 전달한 뒤 변환 검수에 협력한다. 자세한 사용은 DATA_SOURCES, DEVELOPMENT_CONTRACT, ROLE_ASSIGNMENTS를 따른다.

# 현재 상태

- NIDS: IoT/Farm 공통13 입력과 독립 학습·개별 시험·외부 Farm 평가 자료 준비.
- HIDS: 구현·데이터 자유, 공통 출력 준수. CIC SAR18 참고 자료 제공.
- 통합 자료: X 원본 관측을 조정용21,600 / 최종시험15,375건으로 예약 완료.
- 개별 모델 진행은 각 역할 페이지를 따른다. B는 별도 역할 브랜치에서 모델 확정·source_test 시험을 마쳤다.
- 미완료: 실제 모델별 변환기 검수, NF/Farm13의 X 부족8개 해결, 통합 비중·기준·성능 검증.
- 합성 시연은 실제 통합 성능 근거가 아니다.
- 역할별 할 일은 2026-11-27 개정으로 고정. 사용자 요청 전에는 수정하지 않는다.

[개발 Contract](docs/DEVELOPMENT_CONTRACT.md) · [자료실](docs/DATA_SOURCES.md) · [통합](docs/INTEGRATION_GUIDE.md)

Contract 개정 `2026-11-27-r2`: [팀원 인계 안내](docs/TEAM_HANDOFF.md)와 [작성 템플릿](../../../COMMON/contracts/templates)을 사용한다. 각 IDS의 단독 기준을 명시하고, 기준 IDS의 공격 재현율을 유지하는 후보 중 FAR을 최소화한다. 출력 형식·역할·모델 선택 자유는 유지한다. 기존 데이터 ZIP은 그대로 사용하되 옛 통합 승인 양식은 새 템플릿으로 보완한다.

현재 프로젝트 규약은 team-ids-v7, 출력 규약은 output-fusion-v1입니다. [버전 점검](../../../COMMON/docs/VERSION_AUDIT.md)을 확인하세요. 기본 main은 이전 버전이므로 [현재 공유 브랜치](https://github.com/hye0k/smartfarm-ids-demo/tree/project/joint-v2)를 사용합니다.
