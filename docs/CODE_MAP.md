> **최종 제출 기준 (2026-12-08):** NIDS A와 독립 E1/E2 LightGBM은 현재 웹에서 실제 실행합니다. 자동 수집은 연결 전입니다. 최신 입력·전처리·성능·실행은 [최종 기획](SUBMISSION.md), [데이터](DATA_SOURCES.md), [웹 안내](RECORD_ANALYSIS_APP.md)를 따릅니다. 아래의 연결 대기·팀 인계 절차는 당시 설계/개발 기록입니다.

# 코드 위치

| 용도 | 위치 | 사용하는 방법 |
| --- | --- | --- |
| 병렬 추론 호출·관측 보고서 | `backend/parallel_observation.py` | `python -m backend.parallel_observation` |
| 실행 설정 예제 | `contracts/templates/parallel_run.example.json` | 실제 명령·입력·정책·해시 입력 |
| 각 IDS 출력 스키마 | `contracts/ids_output.schema.json` | 기존 `output-fusion-v1` 유지 |
| 로컬 결과 API·웹 뷰어 | `joint_ids/serve.py` | `python -m joint_ids.serve` |
| 현재 웹 | `frontend/demo/dist/index.html`, `device-app.js`, `device-scenarios.js`, `device-demo.css`, `parallel-result.js` | 장치별 시나리오·관측 지점·하단 개별 결과·보고서 |
| NIDS 최종 실행기 | `nids/a_role/runtime.py` | A 이진 판정 + A 공격 유형 |
| NIDS 운영 안내 | `docs/NIDS_ROLE_A.md` | A 전용 패키지와 Python 명령 |
| B·앙상블 연구 실행 | `team_ids/notebooks/B_type_ensemble_run.ipynb` | 운영용이 아닌 과거 연구 재현 |
| 모델 실험 결과 | `team_ids/notebooks/B_experiment_results.ipynb`, `reports/role_b/` | 기록·해석용 |
| 연결 검사 | `tests/test_parallel_observation.py`, `frontend/demo/tests/parallel.test.js`, `frontend/demo/tests/device-scenarios.test.js` | 병렬·실패 격리·보고서·장치별 지원 범위 검증 |

`backend/output_fusion.py`, `team_ids/fusion.py`, `fusion_lab/`는 이전 가중 통합 연구 경로다. 현재 병렬 관측 실행기가 호출하지 않는다. `joint_ids`의 예전 학습 코드는 참고 예제이며 `joint_ids.serve`만 현재 웹 실행 경로다. 모델 파일이나 데이터 경로는 이번 정리에서 이동하지 않았다.
