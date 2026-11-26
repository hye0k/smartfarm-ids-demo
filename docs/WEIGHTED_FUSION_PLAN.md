# 가중 결합 — joint-v2

이전 unpaired NF/Farm+X 구상은 주 실험에서 제외했다. 현재는 X의 같은 배포 행의 network26+host30을 새 공통 분할로 학습한다. 별도 모달리티와 네 모델 구조는 유지한다. [전체 기획](PROJECT_PLAN.md), [실행 안내](../joint_ids/README.md), [계약](DEVELOPMENT_CONTRACT.md), [평가](EVALUATION_PLAN.md)를 현재 정본으로 사용한다.

현재 가중치·임계값은 미확정이다. 네 본학습 모델이 고정되면 fusion_validation의2,887쌍으로15개 후보를 비교하고,4,416쌍 test로 단독/OR/고정평균/선택 정책을 평가한다. 데이터의 쌍은 배포자 상관관계에 의존한다. 고장 판별과 현장 확률 보정은 수행하지 않는다.
