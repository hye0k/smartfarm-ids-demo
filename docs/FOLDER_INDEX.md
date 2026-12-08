# 전체 폴더 안내

GitHub main에 추적된99개 폴더 모두에 안내를 두었습니다. 기존 README 원문은 보존하고 그 폴더에는 FOLDER_GUIDE.md를 추가했습니다. README가 없던 곳은 README.md를 만들었습니다. 로컬 가상환경·캐시·원본 대용량 데이터·추적하지 않은 임시 폴더는 대상이 아닙니다.

[프로젝트 시작](../README.md) · [최종 기획](SUBMISSION.md) · [웹 실행](RECORD_ANALYSIS_APP.md)

| 폴더 | 하는 일 |
| --- | --- |
| [.github/](../.github/README.md) | GitHub에서 사용하는 저장소 운영 설정입니다. PR 양식과 자동 검사 설정을 보관합니다. |
| [.github/workflows/](../.github/workflows/README.md) | 변경을 올렸을 때 실행할 GitHub Actions 검사 정의입니다. YAML의 실행 명령과 의존성부터 확인합니다. |
| [backend/](../backend/README.md) | 입출력 계약 검사와 독립 실행기의 병렬 호출·오류 격리를 구현합니다. 가중 결합 관련 파일은 이전 연구용으로 남아 있습니다. |
| [contracts/](../contracts/README.md) | 입력·출력·모델 인계·실행 정책의 JSON 명세입니다. 최종 서비스는 개별 결과를 보존하며 fusion 이름이 있는 명세가 모두 현재 실행 범위인 것은 아닙니다. |
| [contracts/team_inputs/](../contracts/team_inputs/README.md) | 팀에 제공했던 참고 입력 명세입니다. 실제 모델의 필수 입력은 최종 모델별 안내와 저장 정책을 우선합니다. |
| [contracts/templates/](../contracts/templates/README.md) | 실행 설정·인계·검증 문서의 작성 예시입니다. 예시 명령·경로·해시를 실제 전달물로 바꾸기 전에는 운영 설정이 아닙니다. |
| [cross_dataset/](../cross_dataset/README.md) | 여러 데이터셋을 공통 피처로 맞추려던 이전 연구 코드입니다. 현재 웹의 NIDS A·E1·E2 실행 경로가 아닙니다. |
| [cross_dataset/notebooks/](../cross_dataset/notebooks/README.md) | 상위 모듈의 실행·학습 노트북입니다. 첫 설명 셀과 입력/출력 경로부터 확인합니다. 현재 실행 대상인지 상위 안내와 대조한 뒤 새 출력 경로에서 사용합니다. |
| [data/](../data/FOLDER_GUIDE.md) | 대용량 학습·평가 자료의 안내 위치입니다. 원본 전체는 GitHub에 넣지 않고 공개 URL과 가공 내역을 제공합니다. |
| [docs/](FOLDER_GUIDE.md) | 최종 기획·데이터·모델·성능·웹·출처 설명을 모았습니다. SUBMISSION.md부터 읽고 상세 근거로 이동합니다. |
| [docs/archive/](archive/FOLDER_GUIDE.md) | 이전 기획과 문서 스냅샷입니다. 변경 이유 추적용이며 현재 구현·제출 성능의 기준이 아닙니다. |
| [docs/archive/before_navigation_cleanup_20261201/](archive/before_navigation_cleanup_20261201/FOLDER_GUIDE.md) | 이전 기획 스냅샷의 before_navigation_cleanup_20261201 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/before_navigation_cleanup_20261201/docs/](archive/before_navigation_cleanup_20261201/docs/README.md) | 이전 기획 스냅샷의 docs 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/before_navigation_cleanup_20261201/frontend/](archive/before_navigation_cleanup_20261201/frontend/README.md) | 이전 기획 스냅샷의 frontend 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/before_navigation_cleanup_20261201/frontend/demo/](archive/before_navigation_cleanup_20261201/frontend/demo/FOLDER_GUIDE.md) | 이전 기획 스냅샷의 demo 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/before_navigation_cleanup_20261201/joint_ids/](archive/before_navigation_cleanup_20261201/joint_ids/FOLDER_GUIDE.md) | 이전 기획 스냅샷의 joint_ids 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/before_navigation_cleanup_20261201/models/](archive/before_navigation_cleanup_20261201/models/README.md) | 이전 기획 스냅샷의 models 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/before_navigation_cleanup_20261201/models/nids/](archive/before_navigation_cleanup_20261201/models/nids/FOLDER_GUIDE.md) | 이전 기획 스냅샷의 nids 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/weighted_fusion_before_service_20261201/](archive/weighted_fusion_before_service_20261201/FOLDER_GUIDE.md) | 이전 기획 스냅샷의 weighted_fusion_before_service_20261201 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/weighted_fusion_before_service_20261201/docs/](archive/weighted_fusion_before_service_20261201/docs/README.md) | 이전 기획 스냅샷의 docs 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/weighted_fusion_before_service_20261201/frontend/](archive/weighted_fusion_before_service_20261201/frontend/FOLDER_GUIDE.md) | 이전 기획 스냅샷의 frontend 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/weighted_fusion_before_service_20261201/frontend_demo/](archive/weighted_fusion_before_service_20261201/frontend_demo/FOLDER_GUIDE.md) | 이전 기획 스냅샷의 frontend_demo 자료입니다. 당시 코드·안내를 보존하며 최신 제출 지침이 아닙니다. |
| [docs/archive/weighted_fusion_before_service_20261201/frontend_demo/tests/](archive/weighted_fusion_before_service_20261201/frontend_demo/tests/README.md) | 이전 화면 스냅샷의 회귀 검사입니다. 현재 웹 검사는 frontend/demo/tests를 사용합니다. |
| [docs/datasets/](datasets/README.md) | 원본 링크와 가공 데이터의 분할·행 수를 정리한 기계 판독용 색인입니다. 숫자의 평가 의미는 DATA_SOURCES.md와 함께 확인합니다. |
| [docs/hids/](hids/README.md) | 최종 웹에 연결한 E1 호스트·E2 설비 모델의 입력·전처리·성능·원 논문과의 차이를 설명합니다. |
| [docs/role_b/](role_b/FOLDER_GUIDE.md) | 역할 B의 MLP·앙상블 연구 기록입니다. B는 현재 서비스 추론에 사용하지 않습니다. |
| [docs/validation/](validation/README.md) | 이전 공통 피처/데이터 준비 단계의 확인 기록입니다. 해당 버전의 검사 결과를 최신 통합 성능으로 읽지 않습니다. |
| [examples/](../examples/README.md) | 출력 계약·보고서·정책의 예시 JSON입니다. 형식 시연용 값과 실제 고정 모델의 결과를 구분해야 합니다. |
| [frontend/](../frontend/FOLDER_GUIDE.md) | 웹 코드의 상위 폴더입니다. 현재 시연 앱은 demo/dist이며 이곳 README에서 실행 방법으로 이동합니다. |
| [frontend/demo/](../frontend/demo/FOLDER_GUIDE.md) | 최종 웹 시연 앱과 Node.js 검사를 묶습니다. dist/index.html이 진입점이고 package.json의 test가 검증 명령입니다. |
| [frontend/demo/dist/](../frontend/demo/dist/README.md) | 서버가 그대로 제공하는 최종 웹 파일입니다. index.html → record-analysis-app.js → 모델 실행기 → 보고서 코드 순서로 확인합니다. 일부 옛 화면 파일도 보존되어 있습니다. |
| [frontend/demo/dist/assets/](../frontend/demo/dist/assets/README.md) | 웹 설명에 사용하는 이미지입니다. 그림 자체는 모델의 탐지 결과나 성능 증거가 아닙니다. |
| [frontend/demo/dist/examples/](../frontend/demo/dist/examples/README.md) | 이전 NIDS 예제의 manifest입니다. 기본 데모 로그는 이곳이 아니라 record-examples/demo-logs.json입니다. |
| [frontend/demo/dist/handoff-examples/](../frontend/demo/dist/handoff-examples/README.md) | 한쪽 오류·입력 부재·서로 다른 판정 등을 보여주는 인계 테스트 예시입니다. 실제 농장 사건으로 해석하지 않습니다. |
| [frontend/demo/dist/hids-models/](../frontend/demo/dist/hids-models/README.md) | 브라우저에서 실제 실행하는 E1·E2 LightGBM 트리와 저장 전처리입니다. manifest의 경보 기준·필수 필드·체크섬부터 확인합니다. |
| [frontend/demo/dist/model/](../frontend/demo/dist/model/README.md) | 브라우저에서 실제 실행하는 역할 A NIDS의 고정 모델입니다. manifest와 frozen-nids.json을 함께 사용하며 B는 포함하지 않습니다. |
| [frontend/demo/dist/observation-samples/](../frontend/demo/dist/observation-samples/README.md) | 가상 단일 플로우 업로드 예시입니다. 파일 이름의 공격명은 작성자의 시나리오이며 실제 모델이 그 이름을 맞힌다는 보장이 아닙니다. |
| [frontend/demo/dist/record-examples/](../frontend/demo/dist/record-examples/README.md) | 웹에서 읽는 관측 JSON/CSV입니다. 현재 기본은 의도적으로 세 상태를 포함한 가상 demo-logs.json입니다. Farm·HIDS 원본 유래 별도 예제와 혼동하지 않습니다. |
| [frontend/demo/tests/](../frontend/demo/tests/README.md) | 브라우저 없이 실행하는 웹 단위·회귀 검사입니다. 입력·고정 추론·필터·보고서·오류 격리를 확인하며 실제 농장 효과 검증은 아닙니다. |
| [hids/](../hids/FOLDER_GUIDE.md) | HIDS 역할의 최상위 안내입니다. 현재 모델 상세는 docs/hids와 research/hids_independent로 이동합니다. |
| [independent_ids/](../independent_ids/README.md) | 독립 개발 모델과 입력 어댑터를 연구하던 공통 실행 코드입니다. 현재 웹은 별도 브라우저 실행기를 사용합니다. |
| [independent_ids/notebooks/](../independent_ids/notebooks/README.md) | 상위 모듈의 실행·학습 노트북입니다. 첫 설명 셀과 입력/출력 경로부터 확인합니다. 현재 실행 대상인지 상위 안내와 대조한 뒤 새 출력 경로에서 사용합니다. |
| [joint_ids/](../joint_ids/FOLDER_GUIDE.md) | 과거 공통 데이터·학습·저장 결과 조회 도구입니다. serve.py 기반 뷰어와 현재 scripts/serve_record_analysis.py 기반 최종 웹을 구분합니다. |
| [joint_ids/notebooks/](../joint_ids/notebooks/README.md) | 상위 모듈의 실행·학습 노트북입니다. 첫 설명 셀과 입력/출력 경로부터 확인합니다. 현재 실행 대상인지 상위 안내와 대조한 뒤 새 출력 경로에서 사용합니다. |
| [joint_ids/reports/](../joint_ids/reports/README.md) | 과거 공통 데이터 준비 검사 결과입니다. 당시 준비 상태이며 최신 모델의 성능표가 아닙니다. |
| [models/](../models/README.md) | 모델 공통 인터페이스와 팀 전달 모델 원본을 모읍니다. 최종 브라우저용 저장 모델은 frontend/demo/dist 아래에도 있습니다. |
| [models/hids/](../models/hids/FOLDER_GUIDE.md) | 최종 HIDS 안내로 연결하는 문서 위치입니다. 실제 브라우저 모델은 frontend/demo/dist/hids-models에 있습니다. |
| [models/nids/](../models/nids/FOLDER_GUIDE.md) | NIDS 모델 인계 원본과 설명입니다. 현재 서비스는 A만 사용하고 B는 연구 기록입니다. |
| [models/nids/modelA/](../models/nids/modelA/FOLDER_GUIDE.md) | 팀에서 받은 역할 A 모델·명세·추론·기존 평가 원본입니다. 원본 README는 당시 인계 기록이며 현재 정책은 docs/NIDS_ROLE_A.md를 따릅니다. |
| [models/nids/modelA/evaluation/](../models/nids/modelA/evaluation/README.md) | A 모델의 저장된 평가 자료입니다. 평가 데이터와 단계(이진/유형/최종)를 확인한 뒤 수치를 읽습니다. |
| [models/nids/modelA/evaluation/source_test/](../models/nids/modelA/evaluation/source_test/README.md) | NF 기존 시험의 유형별 보고서·혼동행렬·평가 메타데이터입니다. 메타데이터에서 대상7,341개 공격과 전체9,286개를 구분합니다. |
| [models/nids/modelA/models/](../models/nids/modelA/models/README.md) | A의 이진·유형 모델 가중치, 설정과 고정 판정 정책입니다. 문서 정리를 이유로 가중치나 경보 기준을 바꾸지 않습니다. |
| [models/nids/modelA/specs/](../models/nids/modelA/specs/README.md) | A 입력·출력·실행 환경 명세입니다. 이름·단위·누락 처리·출력 필드를 확인할 때 읽습니다. |
| [models/nids/modelA/src/](../models/nids/modelA/src/README.md) | A 원본 추론과 입력 검증·정규화 코드입니다. predict.py에서 입력 검증, 플래그 처리, 모델 추론 순서로 따라갑니다. |
| [nids/](../nids/FOLDER_GUIDE.md) | A 운영 실행기와 B MLP 연구 코드의 상위 폴더입니다. 현재 실행 범위는 a_role이고 나머지는 연구 재현용입니다. |
| [nids/a_role/](../nids/a_role/README.md) | 역할 A 고정 모델의 Python 운영 실행기입니다. 별도 A 패키지를 사용하는 CLI와 브라우저 내장 추론의 실행 조건을 구분합니다. |
| [nids/b_role/](../nids/b_role/README.md) | 역할 B MLP 입력 어댑터·추론·유형 앙상블 연구 코드입니다. 최종 웹에서 호출하지 않습니다. |
| [presentations/](../presentations/README.md) | 발표 초안·도표 편집 소스와 시각 자료입니다. 현재 최종 모델 문서보다 앞선 버전의 화면·설명을 포함하며 최종 제출 PPT/PDF로 자동 확정된 것은 아닙니다. |
| [presentations/notion_rebuild_20261208/](../presentations/notion_rebuild_20261208/FOLDER_GUIDE.md) | 노션 기반 발표 초안의 미리보기와 구성도·검수 기록입니다. HIDS 최종 모델 연결 전 설명은 최신 문서와 대조합니다. |
| [presentations/visuals_20261204/](../presentations/visuals_20261204/README.md) | 발표에서 사용한 기사·온실·웹 이미지와 출처 목록입니다. sources.json으로 사용 근거를 확인합니다. |
| [presentations/visuals_20261206/](../presentations/visuals_20261206/README.md) | 해당 날짜 발표 수정안의 미리보기입니다. 현재 서비스 화면이나 최신 결과표를 대신하지 않습니다. |
| [presentations/visuals_20261208/](../presentations/visuals_20261208/README.md) | 해당 날짜 발표 수정안의 미리보기입니다. 최신 모델 결과는 docs/RESULTS.md를 따릅니다. |
| [reports/](../reports/README.md) | 시험 결과·모델 인계·데이터 점검·웹 검수의 근거 자료입니다. 하위 폴더마다 날짜와 대상 모델이 다르므로 서로 섞어 성능을 계산하지 않습니다. |
| [reports/B_depth_20261129/](../reports/B_depth_20261129/README.md) | B MLP 은닉층 깊이 비교 연구 결과입니다. B 연구용이며 최종 서비스 모델은 아닙니다. |
| [reports/B_multiclass16_20261129/](../reports/B_multiclass16_20261129/README.md) | B 다중분류16차 연구의 설정·정책·기존 NF/Farm 결과입니다. 당시 모델과 평가 기준에만 해당합니다. |
| [reports/B_two_stage_20261129/](../reports/B_two_stage_20261129/README.md) | B의 이진→유형 2단계 연구 결과·선택 잠금·안정성 검사입니다. 최종 서비스 A의 결과로 이름만 바꿔 쓰지 않습니다. |
| [reports/direction_split_20261129/](../reports/direction_split_20261129/README.md) | NF/Farm 추출기의 방향 결정·플로우 분할 차이에 대한 제어된 검사입니다. 완전 동등성을 입증한 자료는 아닙니다. |
| [reports/hids/](../reports/hids/README.md) | 호스트·설비 데이터 조사와 최종 독립 모델 평가를 모읍니다. 현재 결과는20261208_independent에서 읽습니다. |
| [reports/hids/20261208/](../reports/hids/20261208/README.md) | HIDS 원본 CSV 검사·팀 전달물 확인·초기 연결 기록입니다. 독립 최종 모델 시험과 구분합니다. |
| [reports/hids/20261208_independent/](../reports/hids/20261208_independent/FOLDER_GUIDE.md) | 최종 E1/E2 독립 모델의 검증 비교·선택 잠금·시험·체크섬 자료입니다. README → final_test → 각 채널 policy/split_audit 순서로 읽습니다. |
| [reports/hids/20261208_independent/E1/](../reports/hids/20261208_independent/E1/README.md) | E1 호스트 입력 정책·기준·분할 감사와 별도 원본 예제 라벨입니다. 현재 가상 로그의 정답은 아닙니다. |
| [reports/hids/20261208_independent/E2/](../reports/hids/20261208_independent/E2/README.md) | E2 설비 입력 정책·기준·분할 감사와 별도 원본 예제 라벨입니다. 앞30관측 문맥 준비와 과거값 규칙을 확인합니다. |
| [reports/model_delivery/](../reports/model_delivery/README.md) | 팀 모델 수령과 실행 일치 점검 기록입니다. 날짜별 보고서는 당시의 연결 상태입니다. |
| [reports/model_delivery/20261206/](../reports/model_delivery/20261206/README.md) | A 원본·서비스·브라우저 Farm100 결과를 비교한 인계 검수입니다. HIDS가 나중에 연결된 사실과 구분합니다. |
| [reports/nf_farm_review_20261129/](../reports/nf_farm_review_20261129/README.md) | NF/Farm 피처 정합·플래그 변환·분포·외부 평가 점검입니다. 일부 farm_evaluation은 B 기준이므로 A 수치로 혼용하지 않습니다. |
| [reports/pre_hids/](../reports/pre_hids/README.md) | HIDS 수령 전 준비 검사 기록입니다. 이후 실제 E1/E2 연결 상태를 나타내지 않습니다. |
| [reports/pre_hids/20261204/](../reports/pre_hids/20261204/FOLDER_GUIDE.md) | HIDS 인계 전 체크섬·연결 준비 확인입니다. 현재 웹에는 이미 독립 E1/E2가 연결되어 있습니다. |
| [reports/repository/](../reports/repository/README.md) | GitHub 브랜치·원본 전달물 보존 등 저장소 정리 확인 자료입니다. 탐지 성능 보고서가 아닙니다. |
| [reports/repository/20261208_branch_cleanup/](../reports/repository/20261208_branch_cleanup/README.md) | 브랜치 정리 전후 목록·보관 태그·A/팀 HIDS 원본 내용 일치 검사입니다. 현재 main만 남긴 근거입니다. |
| [reports/role_a/](../reports/role_a/README.md) | 역할 A 단독 운영 확인 결과입니다. A의 원본 가중치·정책 유지 여부를 확인합니다. |
| [reports/role_a/20261204_a_only/](../reports/role_a/20261204_a_only/FOLDER_GUIDE.md) | A 단독 전환 당시 모델·브라우저·Python 출력 일치 확인입니다. 당시 HIDS 미연결 기록은 현재 상태와 다릅니다. |
| [reports/role_b/](../reports/role_b/README.md) | B 실험·앙상블·전이 학습의 연구 기록입니다. 일부 JSON 안의 A 결과만 최종 성능 근거로 별도 인용합니다. |
| [reports/role_b/ensemble_20261130/](../reports/role_b/ensemble_20261130/README.md) | A/B 앙상블 연구의 선택·평가 기록입니다. 최종 서비스는 결합하지 않습니다. source_test_report의 A_original과 farm_report의 A만 현재 A 결과 근거로 참조합니다. |
| [reports/role_b/experiment43_20261202/](../reports/role_b/experiment43_20261202/README.md) | 43차 Farm 전이 비교 연구 요약입니다. 서비스 A 모델로 대체하여 배포한 결과가 아닙니다. |
| [reports/role_b/review_20261129/](../reports/role_b/review_20261129/README.md) | B29~31차 오류 분석·유형 정책·NF/Farm 비교 연구입니다. 최종 A 서비스 결과와 구분합니다. |
| [reports/web/](../reports/web/README.md) | 웹 화면·보고서·가상 로그 검수 결과입니다. UI 구현 검사와 모델 일반화 성능을 구분합니다. |
| [reports/web/20261208_report_layout/](../reports/web/20261208_report_layout/FOLDER_GUIDE.md) | 보고서 PDF 양식 개편 당시 미리보기와 검수입니다. 이미지의 예제 건수는 현재 가상 로그 건수와 다를 수 있습니다. |
| [reports/web/demo_state_coverage/](../reports/web/demo_state_coverage/README.md) | 의도적으로 선택한 가상 로그가 각 IDS의 경보·무경보·보류를 모두 보여주는지 확인합니다. 실제 성능/발생 비율 평가가 아닙니다. |
| [research/](../research/README.md) | 현재 모델 연구와 재현 코드의 상위 폴더입니다. 최종 독립 HIDS 코드는 hids_independent에 있습니다. |
| [research/hids_independent/](../research/hids_independent/README.md) | E1/E2 노트북·과거값 전처리·RF/XGBoost/LightGBM 검증·고정 시험·웹 모델 내보내기 코드입니다. 과거 LR/ET 탐색 분기는 최종 후보가 아닙니다. |
| [scripts/](../scripts/README.md) | 최종 웹 실행·모델 내보내기·가상 로그 생성·자료 점검 스크립트입니다. 전체를 한꺼번에 실행하지 말고 목적에 맞는 명령만 선택합니다. |
| [submission/](../submission/FOLDER_GUIDE.md) | 최종 제출 문서의 색인·성능 계산값·배포 검수 기록입니다. 전체 설명은 최상위 README에서 시작합니다. |
| [submission/data_manifests/](../submission/data_manifests/README.md) | 대용량 가공표를 대신하여 원본·분할·행 수·해시를 보존한 manifest입니다. 데이터 파일 자체가 아니며 공통 프로필과 A 저장 전처리를 구분합니다. |
| [team_ids/](../team_ids/README.md) | 이전 팀 공통 데이터·B 학습·평가·앙상블 코드입니다. 현재 운영 A 추론이나 세 경보 병렬 표시의 필수 실행 경로가 아닙니다. |
| [team_ids/notebooks/](../team_ids/notebooks/README.md) | 상위 모듈의 실행·학습 노트북입니다. 첫 설명 셀과 입력/출력 경로부터 확인합니다. 현재 실행 대상인지 상위 안내와 대조한 뒤 새 출력 경로에서 사용합니다. |
| [tests/](../tests/README.md) | Python 계약·실행기·데이터 무결성·연구 회귀 검사입니다. 가중 결합 검사는 옛 연구 코드 보존용이며 현재 서비스에 가중 판정을 요구한다는 뜻이 아닙니다. |
| [무건경민/](../무건경민/FOLDER_GUIDE.md) | 팀에서 전달한 HIDS 연구 원본입니다. 변경 이력 보존용이며 현재 웹의 독립 E1/E2 LightGBM과 구분합니다. |
| [무건경민/model/](../무건경민/model/FOLDER_GUIDE.md) | 팀이 전달한 AE+RF 호스트·HistGradientBoosting 설비 모델과 실행 환경입니다. 그대로 보존하며 현재 웹 모델과 공정한 미사용 시험 우열 비교를 주장하지 않습니다. |
| [무건경민/model/src/](../무건경민/model/src/README.md) | 팀 전달 HIDS의 피처 가공·호스트·설비 모델 코드입니다. predict.py에서 호출되는 흐름을 원본 환경에서 확인합니다. |
