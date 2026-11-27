# 스마트팜 IDS — 독립 개발과 가중 최종 판단

# 시작 안내

자료실의 v7 ZIP을 담당 용도별로 받는다. 참고 학습 코랩은 team_ids/notebooks/IDS_start.ipynb이며 RF·XGBoost·PyTorch MLP 중 예제를 선택할 수 있다. HIDS 팀은 이 예제를 사용하지 않아도 공통 출력만 맞추면 된다.

NIDS는 nids_development, Farm은 nids_farm_external, HIDS 참고는 hids_optional 폴더다. X 통합 예약 자료는 개별 개발에 사용하지 않는다. 모델과 저장 전처리·입력 설명을 전달한 뒤 변환 검수에 협력한다. 자세한 사용은 DATA_SOURCES, DEVELOPMENT_CONTRACT, ROLE_ASSIGNMENTS를 따른다.

# 현재 상태

- NIDS: IoT/Farm 공통13 입력과 독립 학습·개별 시험·외부 Farm 평가 자료 준비.
- HIDS: 구현·데이터 자유, 공통 출력 준수. CIC SAR18 참고 자료 제공.
- 통합 자료: X 원본 관측을 조정용21,600 / 최종시험15,375건으로 예약 완료.
- 미완료: 새 모델 학습, 실제 모델별 변환기 검수, NF/Farm13의 X 부족8개 해결, 통합 비중·기준·성능 검증.
- 합성 시연은 실제 통합 성능 근거가 아니다.
- 역할별 할 일은 2026-11-27 개정으로 고정. 사용자 요청 전에는 수정하지 않는다.

[개발 Contract](docs/DEVELOPMENT_CONTRACT.md) · [자료실](docs/DATA_SOURCES.md) · [통합](docs/INTEGRATION_GUIDE.md)

현재 프로젝트 규약은 team-ids-v7, 출력 규약은 output-fusion-v1입니다. [버전 점검](docs/VERSION_AUDIT.md)을 확인하세요. 기본 main은 이전 버전이므로 [현재 공유 브랜치](https://github.com/hye0k/smartfarm-ids-demo/tree/project/joint-v2)를 사용합니다.
