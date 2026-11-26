# 모델 개발을 시작하는 순서

처음 개발한다면 [도메인·용어](DOMAIN_GUIDE.md) → [데이터와 다운로드 설명](DATA_SOURCES.md) → [전처리·구간 분리](PREPROCESSING_GUIDE.md)를 읽고 자기 역할 페이지로 이동한다. 출력 규격 전체를 외운 뒤 시작할 필요는 없다.

1. 모델개발용 ZIP만 준비한다. 기준 폴더는 `smartfarm_joint_v2`다.
2. 자기 역할의 시작 노트북을 열고 데이터를 검사한다.
3. 제공 예제 또는 독립 구현을 선택한다. HIDS는 공동 입력을 처리할 수 있는지 먼저 확인한다.
4. 작은 실행으로 연결·저장·복원을 확인한다. 그 점수는 실제 성능으로 발표하지 않는다.
5. train으로 본학습하고 model_validation으로 선택한다. fusion_validation/test는 이때 열지 않는다.
6. 실행 폴더와 선택 이유를 전달해 IDS별 최종 출력 하나를 고정한다.

- [A: NIDS 개발·네트워크 검수](ROLE_A_GUIDE.md)
- [B: NIDS 개발·출력/웹 연결](ROLE_B_GUIDE.md)
- [C: HIDS 개발·입력 호환성 검수](ROLE_C_GUIDE.md)
- [D: HIDS 개발·공동 통합/시험](ROLE_D_GUIDE.md)

각 역할 페이지에 실행 명령, 결과 파일 읽는 법, 인계 기준을 정리했다. 모델은 자유 선택이며 같은 알고리즘도 가능하다. [전체 기획](PROJECT_PLAN.md), [통합 순서](INTEGRATION_GUIDE.md), [출력 Contract 원문](DEVELOPMENT_CONTRACT.md)은 필요한 단계에서 참고한다.
