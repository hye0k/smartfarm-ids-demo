# `scripts/` 폴더 안내

최종 웹 실행·모델 내보내기·가상 로그 생성·자료 점검 스크립트입니다. 전체를 한꺼번에 실행하지 말고 목적에 맞는 명령만 선택합니다.

## 읽는 순서

1. [serve_record_analysis.py](serve_record_analysis.py)부터 확인합니다.
2. [build_demo_logs.py](build_demo_logs.py)에서 세부 내용을 확인합니다.
3. [balance_demo_logs.mjs](balance_demo_logs.mjs)에서 세부 내용을 확인합니다.
4. [check_role_a_service.mjs](check_role_a_service.mjs)에서 세부 내용을 확인합니다.
5. 현재 모델·성능은 [최종 제출 기획](../docs/SUBMISSION.md)과 [성능표](../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [balance_demo_logs.mjs](balance_demo_logs.mjs) | 고정 모델 판정을 확인해 경보·무경보·보류 시연용 가상 입력 선택 |
| [build_demo_logs.py](build_demo_logs.py) | 가상100건을 작성하고 상태 구성 스크립트 호출. 학습/평가 아님 |
| [build_farm100_web_example.py](build_farm100_web_example.py) | Farm 재추출 원본에서100개 예제를 선택하고 출처·시각 기록 |
| [build_handoff_fixtures.py](build_handoff_fixtures.py) | 인계 연결의 오류·누락·판정 차이 등 제어된 예제 생성 |
| [check_browser_nids.mjs](check_browser_nids.mjs) | 고정 브라우저 NIDS 추론과 입력·출력 구현 확인 |
| [check_role_a_service.mjs](check_role_a_service.mjs) | 현재 서비스가 역할 A 모델·정책을 사용하는지 점검 |
| [experiment43_farm_transfer.py](experiment43_farm_transfer.py) | 43차 Farm 전이 비교 연구. 최종 운영 모델을 자동 대체하지 않음 |
| [export_browser_nids.py](export_browser_nids.py) | 저장 A 모델/전처리를 브라우저용 아티팩트로 내보내기 |
| [export_demo_replay.py](export_demo_replay.py) | 이전 표본 재생 시연 자료 생성. 현재 가상 기본 로그와 구분 |
| [make_observation_upload_samples.py](make_observation_upload_samples.py) | 한 관측 단위의 업로드용 가상 JSON 예제 구성 |
| [make_synthetic_flow_examples.py](make_synthetic_flow_examples.py) | 가상 네트워크 수치 예제 작성. 실제 공격 정답 자료가 아님 |
| [prepare_role_a_runtime.py](prepare_role_a_runtime.py) | 역할 A 원본 패키지의 고정 실행 자료 준비 |
| [serve_record_analysis.py](serve_record_analysis.py) | 최종 웹 정적 서버. Python 표준 라이브러리로127.0.0.1에서 실행 |
| [summarize_experiment43.py](summarize_experiment43.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [validate_contracts.py](validate_contracts.py) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |

[상위 폴더](../README.md) · [전체 폴더 색인](../docs/FOLDER_INDEX.md)
