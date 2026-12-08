# 현재 개발 Contract

이 문서는 현재 모델을 실행하고 개별 결과를 웹·보고서로 전달하는 규칙입니다. 기존 output-fusion-v1 스키마는 호환성을 위해 유지하되 모델 간 점수 결합은 하지 않습니다.

## 모델 정책

| 경로 | 현재 모델 | 경보 기준 | 유형 출력 |
| --- | --- | ---: | --- |
| NIDS | NF 사전 학습 A500trees + Farm300trees /43차 | 0.8190640807151794 | 기존 A의 참고 추정. Farm/새 관문에서 유형 성능 미검증 |
| E1 | 독립 LightGBM | 0.7373761649311246 | null |
| E2 | 독립 LightGBM | 0.8646740600386619 | null |

[NIDS 실행 정책](../contracts/CURRENT_NIDS.json), [E1 정책](../../HIDS/reports/20261208_independent/E1/policy.json), [E2 정책](../../HIDS/reports/20261208_independent/E2/policy.json)이 기준입니다. 원본 A는 비교용이고 B는 연구 기록입니다. 이번 변경에서 새 학습·시험 기반 튜닝은 하지 않았습니다.

## 입력 규칙

관측 JSON에는 input_contract, observation_id, device_id, observed_at을 넣고 해당 경로의 nids/hids/equipment 객체를 제공합니다. 장치ID는 실제 연결 근거가 없으면 시연 매핑입니다. observed_at은 시간대를 포함한ISO 시각이며 서로 다른 자료의 시각을 같은 사건으로 위장하지 않습니다.

- NIDS:13개 실제 관측값과 nf/farm 프로필. 프로토콜 문자열 정규화·저장 원핫, Farm 플래그 low8 변환을 적용합니다.
- E1:12개 필수 프로세스 필드. 저장 전처리를 사용합니다.
- E2:14개 센서·구동기 필드와 같은 장치·수집열의 연속31관측. 과거만 사용하고 파일마다 문맥을 다시 시작합니다.
- 피처가 없으면 임의0·평균으로 생성하지 않습니다. 정답·시나리오 설명·파일명·장치명으로 점수를 결정하지 않습니다.

## 출력과 오류

Python은 contracts/ids_output.schema.json에 맞는 배치 결과를 반환합니다. evaluation_id·split·modality·system_sha256과 행별 식별자·status·attack_score·attack_type을 보존합니다. 브라우저는 nids-browser-run-v1 표시 결과와 관측 메타데이터를 사용하며 모델 출처·해시·개별 기준을 함께 기록합니다.

| 상태 | 처리 |
| --- | --- |
| ok | 유효한0~1점수, 기준 이상이면 공격 의심 |
| invalid_input | 필수 값 누락·범위·형식 오류. 점수와 유형null |
| unavailable | 관측 부재 또는 E2 문맥 부족. 점수와 유형null |
| error | 실행 오류. 해당 경로만 실패로 보존 |

정상/보류를 서로 바꾸지 않습니다. 한 모델의 오류로 다른 모델의 유효 결과를 지우지 않습니다. 원본 A 유형은 NIDS가 경보를 낸 행에만 참고용으로 실행하고 Farm 유형 탐지 검증이라고 표시하지 않습니다.

## 실행과 화면 연결

현재 Python 실행은 nids.farm_adapted.runtime, 현재 브라우저 모델은 frontend/demo/dist/model/manifest.json이 지정하는 farm-adapted-nids.json입니다. 원본 frozen-nids.json은 회귀 검사·비교용입니다. 시스템 해시는 실제 실행기·입력 변환·모델 정책을 반영한 값으로 전달합니다. 예전 A 해시를 새 모델의 해시로 재사용하지 않습니다.

[Python 명령](../../NIDS/farm_adapted/README.md) · [웹 실행](../../WEB/docs/USAGE.md). 자료를 내보낼 때 선택 시간 범위와 모델 해시를 유지합니다. 웹의 IDS 필터는 개별 경로 입력에만 적용하고 다른 경로의 입력 부재를 보류 수에 섞지 않습니다.

## 검증 범위

43차 이진 시험과 HIDS 고정 시험은 별도 자료입니다. 가상100건은 세 상태 UI 시연을 위해 선택했으므로 성능 평가에 쓰지 않습니다. 모델·분할·선택 기준은 잠근 상태로 유지하며 새 시험 기반 튜닝을 하지 않습니다. 자동 로그 수집·장기 저장·동일 사건 결합·원인 확정·현장 피해 감소는 후속 과제입니다.
