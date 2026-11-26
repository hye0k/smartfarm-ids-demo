# 코드 위치

- contracts/ids_output.schema.json: IDS별 공통 출력 Contract.
- backend/output_fusion.py: 출력 검증·사례 연결·가중치 선택·고정 시험·최종 판정 하나.
- backend/ensemble_outputs.py: 선택적 같은 IDS 내부 점수 평균. 의무 방식 아님.
- joint_ids/output_templates.py: 공통 평가 정답/짝·빈 출력 템플릿 생성.
- joint_ids/export_outputs.py: 제공 X 학습 예제 모델을 공통 출력으로 변환하는 선택적 어댑터.
- joint_ids/train.py: RF/XGBoost/PyTorch MLP 예제. --model 필수. HIDS 구현 강제 아님.
- joint_ids/prepare.py, profiles.py, check_ready.py: 준비된 참조 데이터의 재현·무결성 검사.
- joint_ids/notebooks/A_start.ipynb 등: 각자 모델을 선택하는 Colab 입구.
- frontend/demo/dist: 최종 결과 JSON을 설명하는 데모 웹.
- docs/DATA_USAGE.md: 용도별 파일과 평가 담당자.

backend의 나머지 schema/runtime 모듈은 검증·테스트용 공통 지원 코드다. 이전 실험 보고서·개발 회차·구 학습 입구는 현재 저장소에서 제거했다. Git 과거 커밋은 보존한다.
