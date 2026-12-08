# `frontend/demo/dist/` 폴더 안내

서버가 그대로 제공하는 최종 웹 파일입니다. index.html → record-analysis-app.js → 모델 실행기 → 보고서 코드 순서로 확인합니다. 일부 옛 화면 파일도 보존되어 있습니다.

## 읽는 순서

1. [index.html](index.html)부터 확인합니다.
2. [record-analysis-app.js](record-analysis-app.js)에서 세부 내용을 확인합니다.
3. [nids-runtime.js](nids-runtime.js)에서 세부 내용을 확인합니다.
4. [hids-runtime.js](hids-runtime.js)에서 세부 내용을 확인합니다.
5. [plain-report.js](plain-report.js)에서 세부 내용을 확인합니다.
6. [plan.html](plan.html)에서 세부 내용을 확인합니다.
7. 현재 모델·성능은 [최종 제출 기획](../../../docs/SUBMISSION.md)과 [성능표](../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [app.js](app.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [channel-view.js](channel-view.js) | 선택 IDS의 입력·개별 기준으로 상태 필터링 |
| [demo-flow.css](demo-flow.css) | 웹 화면 배치·색상·인쇄 등 스타일 |
| [device-app.js](device-app.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [device-demo.css](device-demo.css) | 웹 화면 배치·색상·인쇄 등 스타일 |
| [device-scenarios.js](device-scenarios.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [devices.js](devices.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [hids-research.js](hids-research.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [hids-runtime.js](hids-runtime.js) | E1/E2 저장 모델과 설비 과거값 계산·문맥 부족 보류 처리 |
| [index.html](index.html) | 최종 웹 진입점. 로그 분석 버튼과 세 IDS 결과·보고서 화면 |
| [live-input-app.js](live-input-app.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [live-map.js](live-map.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [map-wiring.js](map-wiring.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [model-replay.js](model-replay.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [monitoring.js](monitoring.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [nids-replay-data.js](nids-replay-data.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [nids-runtime.js](nids-runtime.js) | 역할 A 저장 전처리와 XGBoost 트리를 브라우저에서 계산 |
| [nids-worker.js](nids-worker.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [output-result.js](output-result.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [parallel-app.js](parallel-app.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [parallel-result.js](parallel-result.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [parallel-scenarios.js](parallel-scenarios.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [parallel.css](parallel.css) | 웹 화면 배치·색상·인쇄 등 스타일 |
| [plain-report.js](plain-report.js) | 선택 관측 결과를 정해진 보고서 문장으로 구성 |
| [plan.html](plan.html) | 웹에서 읽는 모델·전처리·성능·원본/논문 출처 안내 |
| [record-analysis-app.js](record-analysis-app.js) | 기본 로그 로드·실제 모델 호출·IDS/시간 필터·보고서 동작 연결 |
| [record-analysis.css](record-analysis.css) | 웹 화면 배치·색상·인쇄 등 스타일 |
| [record-analysis.js](record-analysis.js) | 파일 파싱·관측 집계·묶음 보고서의 자료 구성 |
| [record-logs.js](record-logs.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [report-layout.css](report-layout.css) | 웹 화면 배치·색상·인쇄 등 스타일 |
| [report-layout.js](report-layout.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [report-pdf.js](report-pdf.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [scenarios.js](scenarios.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [single-observation.js](single-observation.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [single-samples.js](single-samples.js) | 실행/보조 코드. 상위 호출 경로와 실행 환경 확인 |
| [styles.css](styles.css) | 웹 화면 배치·색상·인쇄 등 스타일 |

## 하위 폴더

| 폴더 | 내용 |
| --- | --- |
| [assets/](assets/README.md) | 웹 설명에 사용하는 이미지입니다. 그림 자체는 모델의 탐지 결과나 성능 증거가 아닙니다. |
| [examples/](examples/README.md) | 이전 NIDS 예제의 manifest입니다. 기본 데모 로그는 이곳이 아니라 record-examples/demo-logs.json입니다. |
| [handoff-examples/](handoff-examples/README.md) | 한쪽 오류·입력 부재·서로 다른 판정 등을 보여주는 인계 테스트 예시입니다. 실제 농장 사건으로 해석하지 않습니다. |
| [hids-models/](hids-models/README.md) | 브라우저에서 실제 실행하는 E1·E2 LightGBM 트리와 저장 전처리입니다. manifest의 경보 기준·필수 필드·체크섬부터 확인합니다. |
| [model/](model/README.md) | 브라우저에서 실제 실행하는 역할 A NIDS의 고정 모델입니다. manifest와 frozen-nids.json을 함께 사용하며 B는 포함하지 않습니다. |
| [observation-samples/](observation-samples/README.md) | 가상 단일 플로우 업로드 예시입니다. 파일 이름의 공격명은 작성자의 시나리오이며 실제 모델이 그 이름을 맞힌다는 보장이 아닙니다. |
| [record-examples/](record-examples/README.md) | 웹에서 읽는 관측 JSON/CSV입니다. 현재 기본은 의도적으로 세 상태를 포함한 가상 demo-logs.json입니다. Farm·HIDS 원본 유래 별도 예제와 혼동하지 않습니다. |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../../docs/FOLDER_INDEX.md)
