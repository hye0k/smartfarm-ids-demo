> **최종 제출 기준 (2026-12-08):** NIDS A와 독립 E1/E2 LightGBM은 현재 웹에서 실제 실행합니다. 자동 수집은 연결 전입니다. 최신 입력·전처리·성능·실행은 [최종 기획](SUBMISSION.md), [데이터](DATA_SOURCES.md), [웹 안내](RECORD_ANALYSIS_APP.md)를 따릅니다. 아래의 연결 대기·팀 인계 절차는 당시 설계/개발 기록입니다.

# HIDS 인계 전 준비와 인계 직후 연결

현재 서비스는 **A NIDS 실제 실행 + HIDS 연결 대기 + 설비 기록 조회**다. NIDS·HIDS는 각자의 결과를 제공하며 점수 합산이나 최종 공격 판정을 만들지 않는다. B는 연구 기록이다.

## 준비된 것과 남겨 둔 것

| 구분 | 준비 내용 | HIDS가 오면 확인할 내용 |
| --- | --- | --- |
| 출력 | output-fusion-v1, 개별 기준·시스템 해시 검사 | 실제 출력·점수 의미·유형 사전 |
| 실행 | 명령 배열, 독립 작업, 경로별 시간 제한·실패 격리 | 실제 환경에서 실행 성공·소요 시간 |
| 입력 | 모델별 변환 원칙, 필수 누락 시 판단 보류 | HIDS 실제 피처·단위·집계 구간·관측 가능 장치 |
| 화면 | 저장된 두 결과 JSON 불러오기, 개별 카드·보고서·PDF | 실제 결과와 표시 내용 대조 |
| 기록 | 출처·대상·구간 보존, 원인 관계 자동 추정 없음 | 원본 관측 ID와 장치·시간 연결 근거 |
| 자료 | A 모델 패키지, Farm100 예제, 연결 점검용 가상 결과 4개 | 실제 HIDS 예제와 평가 근거 |

인계 전에는 실제 HIDS 입력 변환기나 모델별 실행 명령을 확정할 수 없다. HIDS의 데이터·학습 방식·팀원 역할은 여기서 변경하지 않았다.

## HIDS 팀이 전달할 묶음

기존 `contracts/templates/ids_handoff.template.json`을 `manifest.json`으로 채운다. 모델 이름이나 알고리즘은 자유다.

| 파일·정보 | 포함할 내용 |
| --- | --- |
| manifest.json | release_id, modality=hids, 출력 계약, 시스템 해시, 파일별 SHA-256, 실행 명령, 점수 의미, 개별 기준 |
| 고정 모델·전처리 | 학습 때 사용한 실제 파일. 실행 중 다시 학습하지 않음 |
| INPUTS.md | 피처 이름·순서·단위·자료형·필수 여부·결측 정책, 지원 장치, 한 행/시계열 구간의 의미 |
| requirements.txt 등 | Python·라이브러리 버전과 실제 설치·실행 방법 |
| individual_policy.json | threshold, threshold_reference, system_sha256, source, target, window |
| 예제 입력·출력 | 정상·공격 의심·유형 미제공, 필수 누락·잘못된 단위·오류·관측 없음 |
| 평가 요약 | 사용 데이터 출처, 분할 방법, 정확도·공격 재현율·공격 정밀도와 한계 |
| 장치·시간 설명 | 관측 ID의 원본 근거, 장치 식별 근거, 시각 출처·시간대·집계 구간. 미확인은 미확인으로 기재 |

필수 안내 파일과 policy도 artifacts_sha256에 포함한다. 패키지 내부 상대경로를 사용한다. 시스템 해시는 모델 파일 하나의 해시와 같다고 가정하지 않으며, 실제 출력이 반환하는 시스템 식별자와 일치시킨다. score는 값이 클수록 공격 의심이라는 의미여야 하며 실제 사고 확률로 해석하지 않는다.

설비 모델이 반환하는 값이 **고장·상태 이상 점수**라면 공격 점수로 이름만 바꾸지 않는다. 설비 로그는 별도 상태 관측으로 보존하고, 실제 의미를 받은 뒤 표시 어댑터를 정한다. 호스트 HIDS와 설비 이상을 하나의 공격 원인으로 확정하지 않는다.

## 전달물의 사전 검사

저장소 최상위에서, 준비된 Python 환경으로 실행한다.

```powershell
python -m backend.handoff_acceptance --manifest DELIVERY/manifest.json --batch DELIVERY/example_output.json --out runs/hids_delivery_check.json
```

이 도구는 스키마·파일 해시·경로·명령 자리표시자·개별 policy·출력 예제를 검사한다. **받은 코드를 실행하지 않는다.** 통과해도 모델 성능·실제 장치 호환·원본 진위를 보장하지 않는다. 기존 결과 경로는 덮어쓰지 않는다.

검토한 실제 명령이 준비되면 `contracts/templates/parallel_run.role_a.json`을 복사해 hids:null 부분만 채운다. NIDS의 원 모델·전처리·기준은 바꾸지 않는다. 두 입력은 각각 제공한다.

```powershell
python -m backend.parallel_observation --config run.json --out runs/parallel_001.json
python -m joint_ids.serve --result runs/parallel_001.json --port 8765
```

웹을 열고 **로컬 결과 연결**을 누른다. 또는 **실행 결과 불러오기**에서 위 JSON을 선택한다. 이는 Python에서 완료한 추론 결과를 웹으로 읽는 경로이며, 웹이 Python 모델을 새로 실행하는 것은 아니다. 화면이 열린 상태에서 새 결과 파일을 만들어도 자동 스트리밍하지 않는다. 다시 실행·읽기가 필요하다.

장치·시간 메타데이터가 없으면 구성도에 자동 연결하지 않는다. HIDS 결과를 Farm100의 시간에 임의로 붙이거나, 없는 필수 피처를 0으로 만들지 않는다. 두 실모델이 각자의 입력으로 병렬 실행되는 시스템 검사는 가능하지만, 공통 정답 자료 없는 결합 탐지 성능 향상을 주장할 수는 없다.

## 모델 없이 먼저 점검한 예제

`frontend/demo/dist/handoff-examples/`의 네 JSON은 전부 **가상 연결 시험 출력**이다. 학습·공격 실행·실제 HIDS 추론을 하지 않았다.

| 파일 | 확인하는 동작 |
| --- | --- |
| different_verdicts.json | NIDS 공격 의심 / HIDS 경보 없음이 각각 유지됨 |
| hids_held.json | HIDS 필수 입력 오류는 null 점수·판단 불가 |
| hids_missing.json | HIDS 관측 없음이 정상으로 바뀌지 않음 |
| hids_error.json | HIDS 실행 오류에도 NIDS 결과 유지 |

각 파일을 웹의 실행 결과 불러오기에 넣어 카드와 보고서를 확인할 수 있다. 보고서에는 가상 표시·개별 기준·시스템 식별자·출처·대상·구간이 포함되며, 같은 내용을 PDF로 저장한다. 예제를 실모델 성능표에 포함하지 않는다.

## A 모델만으로 웹 준비하기

팀 노션 자료실의 role_a_nids.zip을 `data/runtime/`에 둔다. A 실행 환경의 의존성을 설치한 뒤 다음 명령을 사용한다.

```powershell
python scripts/export_browser_nids.py --package data/runtime/role_a_nids.zip --model-only
python scripts/serve_record_analysis.py --port 8766
```

`--model-only`는 원본 NF/Farm Parquet를 읽지 않고 브라우저 모델만 만든다. 기존 입력 예제·시험 분할·모델 파라미터를 바꾸지 않는다. 다운로드한 모델 ZIP과 브라우저용 가중치는 GitHub에 추가하지 않는다.

## 지금 기다려야 하는 것

HIDS 실제 전달물과 지원 관측 명세다. 받기 전 준비는 파일 검사 도구·실행기·출력 계약·가상 연결 검사·웹 및 보고서 표시까지 가능하다. 받은 뒤에는 단독 실행, 실제 입력 호환, 병렬 실행, 표시 대조를 마쳐야 연결 완료라고 할 수 있다. 자동 로그 수집·상시 서버·영속 저장·농장 현장 성능 검증은 현재 시제품의 완료 범위와 별개다.
