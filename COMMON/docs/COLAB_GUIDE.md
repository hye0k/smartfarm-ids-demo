> **연구 기록 (2026-12-04):** 아래 B·앙상블 실행/성능은 당시 연구 내용이다. 현재 서비스는 A 단독이며 [A 운영 안내](../../NIDS/docs/MODEL.md)를 따른다. 기존 실험 수치는 변경하지 않았다.

# 코랩 실행 안내

NIDS 최종 실행은 [역할 B 안내](../../NIDS/docs/role_b/README.md)에 있는 노트북과 모델 ZIP을 함께 사용한다.

- 실행 노트북: `archive/legacy_code/team_ids/notebooks/B_type_ensemble_run.ipynb`.
- 실험 결과 읽기: `archive/legacy_code/team_ids/notebooks/B_experiment_results.ipynb`.
- 두 파일 묶음·외부 입력 설정·의존성·재현 범위는 역할 B 안내를 따른다.

이 실행 노트북은 확정 모델을 복원하는 경로다. 기획 변경 때문에 모델을 다시 학습하지 않는다. 로컬 새 커널에서 실행한 기록과 실제 Google Colab 계정 실행은 구분한다. HIDS는 팀이 제공한 실행 환경·명령을 사용한다.
