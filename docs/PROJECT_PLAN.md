## 새 목표와 전체 구조

**서로 다른 외부 원본에서 NIDS/HIDS를 개발하고, 같은 X-IIoTID 사례에 각각 실행해 두 공격 점수의 결합 효과를 평가한다.** 스마트팜은 적용 시나리오이고 X는 산업용 목표 평가 자료다. 두 IDS 결합 자체를 최초 기술이라고 주장하지 않는다.

```mermaid
flowchart TB
 NF["NF · NIDS 외부 train/model_validation"] --> N["A/B · NIDS 모델·전처리·내부 결합 고정"]
 HS["별도 HIDS 외부 원본 · 입력 정합 미승인"] --> H["C/D · 호환성 승인 후 학습·선택·고정"]
 N --> X["같은 X 사례의 통신/호스트 관측에 각각 예측"]
 H --> X
 X --> V["X fusion_validation · 비중/최종 임계값 선택"]
 V --> P["정책·시스템 출처 지문 고정"]
 P --> T["X test · 단독/OR/고정 평균/선택 정책 비교"]
 T --> W["웹 · 최종 판단 하나와 근거 보고서"]
```

Farm-Flow는 별도 NIDS 원본 후보이고 VAST는 HIDS 후보 검토 자료다. 현재 네 자료를 모두 합쳐 학습하지 않는다. VAST 기반 HIDS가 X 입력을 읽을 수 있다고 가정하지 않는다. HIDS 외부 자료를 확정하기 전에는 공동 실험 준비 완료라고 할 수 없다.

## 단계별 역할

| 역할 | 모델 개발 | 모델링 이후 |
|---|---|---|
| A | NF 공통5로 NIDS 자유 모델 | NF↔X 의미·단위·결측·유형 지원 검수 |
| B | NF 공통5로 NIDS 자유 모델 | A와 NIDS 선택, 외부 학습 출처 증빙·X 출력 어댑터·웹 연결 |
| C | 외부 HIDS 원본과 X 입력 정합 우선 | 원본 매핑·분할·미지원·점수 의미 검수 |
| D | C와 외부 HIDS 경로 확정 후 자유 모델 | HIDS 출력·출처 검수, X 가중치 검증·최종 시험 |

모델은 자유이고 내부 단일 모델/앙상블은 각 외부 원본의 model_validation으로 정한다. X 검증에서 개별 모델을 고르지 않는다. B/D는 같은 X 사례에 대한 출처 검사를 통과한 출력 한 개씩을 통합한다.

## 데이터 용도와 지금 상태

# 데이터 용도 — 외부 학습·X 공동 평가 v3

모델 자체를 배우고 고르는 일은 외부 원본에서, 두 IDS 비중을 고르는 일과 최종 시험은 X에서 한다. 한 번의 행 무작위 4분할이 아니라 **출처 자체를 분리**한 설계다.

| 구간 | 원본 | 수 | 용도 |
|---|---|---:|---|
| NIDS source train | NF | 38,084 | 모델·전처리·점수 변환 학습 |
| NIDS source model_validation | NF | 9,556 | 개별 모델·피처·설정·내부 결합 선택 |
| HIDS source train/model_validation | 별도 외부 자료 미확정 | 미준비 | X 호환 입력 검수 후 별도 구성 |
| target fusion_validation | X | 18,923짝 | 두 IDS 고정 후 비중·최종 임계값만 선택 |
| target test | X | 3,857짝 | 고정한 전체 시스템 시험 |

`source_nids/`에는 train_inputs/labels.parquet, model_validation_inputs/labels.parquet, manifest.json이 있다. 입력에서 row_id를 빼고 피처5개만 읽는다. target_x의 각 구간에는 inputs/nids.parquet, inputs/hids.parquet, ground_truth/truth.json, output_templates가 있다. pair_id는 연결용이며 모델 입력이 아니다.

기존 X train/model_validation을 이름만 바꿔 외부 학습이라고 부르지 않는다. 원본 X 선택 사례를 목표 평가로 재구성하고 공통5 반복을 다시 통제했다. 바뀐 evaluation_id와 새 출력 템플릿만 사용한다. 이전 X 학습 모델·가중 정책·시험 결과는 호환되지 않는다.

전처리 fit, 개별 모델 선택, 유형 매핑 선택, 개별 점수 보정은 외부 개발 자료만 사용한다. X 검증 점수를 보고 NIDS/HIDS를 튜닝하면 현재 프로토콜 위반이다. X에는 최종 비중·임계값을 맞추므로 통합 결과를 완전 zero-shot이라고 부르지 않는다.

NF 표본은 클래스별 상한과 반복/정답충돌 제외를 거친 고유 패턴 표본이다. X도 대표 선택과 15,066시험 후보의 공통5 반복 제외로 분포가 바뀌었다. 원본 비율·현장 FAR을 그대로 추정하는 자료가 아니다. HIDS 외부 입력 정합은 아직 미승인이다.


## 한 사례의 최종 판단

```mermaid
flowchart LR
 X["같은 X 평가 사례"] --> NI["NIDS 입력 · 공통5"]
 X --> HI["HIDS 입력 · 외부 매핑 승인 필요"]
 NI --> N["고정 외부 NIDS 점수"]
 HI --> H["고정 외부 HIDS 점수"]
 N --> C{"사례·출처·입력 상태 검수"}
 H --> C
 C -->|"유효"| S["두 점수 가중합 → 고정 기준 → 최종 공격 의심 여부"]
 C -->|"미승인·누락·오류"| U["평가 미착수 또는 판단 보류"]
 S --> W["웹·보고서"]
 U --> W
```

HIDS 매핑 미승인은 사례별 정상 점수로 채우는 오류가 아니라 실험 준비 미완료다. 적합한 두 모델을 고정한 뒤 일부 입력 오류가 발생하면 사례별 판단 보류로 기록한다. 최종 유형·고장을 가중합으로 만들거나 자동 대응을 실행하지 않는다.

## 지금부터의 순서

1. A/B는 새 NF 개발 자료와 코드로 작은 실행·복원을 점검한 뒤 본학습한다.
2. C/D는 외부 HIDS 자료와 X에서 동일하게 계산 가능한 피처를 확정한다. VAST나 ToN OS가 자동 호환된다고 가정하지 않는다.
3. 각 파트의 모델·전처리·점수 변환·내부 결합을 외부 개발 구간에서 선택하고 출처 파일로 고정한다.
4. 새 X 평가 ID·템플릿으로 정답 없이 예측한다. X는 비중·최종 임계값 선택과 최종 시험에만 사용한다.
5. 시험 결과를 웹에 연결한다. 목표 환경 검증으로 정책을 조정한 실험임을 명시한다.

구상은 외부 학습·공동 평가로 바뀌었지만 HIDS 외부 학습 자료 준비는 아직 끝나지 않았다. 최종 가중치·시험 성능·스마트팜 현장 성능도 미측정이다.

<details>
<summary>개발 Contract 원문 — 출력·학습 출처·평가 경계</summary>

# 개발 Contract — 외부 학습·X 공동 평가 v3

## 1. 실험의 경계

실험 ID는 `external-train-x-eval-v3`다. NIDS와 HIDS는 **서로 다른 외부 데이터셋으로 학습·개별 모델 선택**하고, **X-IIoTID는 두 IDS의 공동 가중치 검증·최종 시험 전용**으로 사용한다. X로 개별 모델, 전처리 통계, 점수 보정기를 학습하거나 모델·피처·내부 앙상블을 선택하지 않는다.

현재 NIDS의 준비된 출발점은 NF-ToN-IoT-v2 공통 5피처다. Farm-Flow는 별도 NIDS 후보이며 NF와 자동 병합하지 않는다. HIDS의 외부 원본/입력 매핑은 아직 승인되지 않았다. VAST와 ToN-IoT OS 후보는 이름만으로 X 호스트 지표와 동등하다고 볼 수 없다. 준비가 안 됐다는 이유로 X 학습으로 되돌아가면서 같은 실험으로 보고하지 않는다.

모델·라이브러리·저장 형식은 자유다. RF/XGBoost/MLP는 제공 예제일 뿐 역할별 강제가 아니다. 각 IDS 내부 단일 모델 선택/앙상블은 외부 원본의 model_validation에서 정해 IDS당 출력 하나를 고정한다.

## 2. 입력 정합 승인

각 파트는 원본 컬럼→공통 의미→단위→관측 대상→집계 구간→결측 처리의 매핑표를 제출한다. 없는 피처를 0으로 만들어 맞추거나 정답을 보고 입력을 구성하지 않는다. NIDS/HIDS의 피처를 서로 같게 만드는 것이 아니라 **각 IDS의 외부 학습 입력과 X 평가 입력을 각각 맞춘다.**

현재 NIDS 프로필은 `nf-x-network5-v1`: ip_protocol, packets_total, packet_imbalance, ip_bytes_total, ip_byte_imbalance. 추출 도구·환경 차이는 남는다. X의 host30은 사용 가능한 목표 관측의 참조 목록이며 HIDS 학습 피처 강제가 아니고 외부 호환성 승인도 아니다.

## 3. 출력 약속은 유지

공통 출력 형식은 `output-fusion-v1`이다. 배치에는 contract_version, evaluation_id, split, modality, system_sha256, records를 넣는다. records는 event_id, observation_id, status, attack_score, attack_type을 담는다. 정확한 JSON Schema는 `contracts/ids_output.schema.json`을 따른다.

- split은 X의 fusion_validation 또는 test다. evaluation_id는 새 X 평가 manifest의 지문으로 만든 `external-x:...`다. 기존 `x-joint:...` 결과는 재사용하지 않는다.
- status는 ok/unavailable/invalid_input/error다. ok의 점수는 0~1 유한 실수이며 클수록 공격 의심이다. 확률 모델은 1-P(Normal)을 사용한다. 점수 변환은 외부 개발 자료로만 고정한다.
- 실패/입력 부재는 점수·유형 모두 null이다. 정상/0으로 바꾸지 않는다.
- 공격 유형은 선택 사항이며 서로 다른 이름 체계를 강제 통일하지 않는다. 제공 v3 이진 기준 모델은 유형을 출력하지 않는다. 최종 가중합으로 새 유형·센서 고장을 추론하지 않는다.
- 같은 X 배포 행의 두 관측과 같은 event_id를 연결한다. 다른 데이터셋 행을 공격 이름으로 짝짓지 않는다.

## 4. 학습 출처 증빙 추가

출력 JSON에 임의 필드를 추가하지 않고 **별도 `system_provenance.json`**을 제출한다. 최소 항목은 protocol_id, modality, training_datasets, preprocessing_fit_datasets, individual_model_selection_datasets, target_used_for_model_fit=false, target_used_for_model_selection=false, feature_profile_id, feature_mapping_sha256, feature_alignment_status, technical_check_only=false, 모델/설정/데이터 버전 근거다.

feature_alignment_status는 매핑 검토를 통과하면 approved_with_exporter_caveat다. pending 상태는 결합 성능 검증을 시작하지 않는다. HIDS 내부 아티팩트 이름은 자유지만 모델·전처리·보정·내부 결합의 전체 지문을 출처 파일에 기록한다. 배치 system_sha256은 이 출처 파일의 SHA-256이다. 모델이 바뀌면 출처 파일·지문도 새로 고정해야 한다.

새 평가 입구는 `cross_dataset.fusion`이다. X 학습/개별 선택 선언, 미승인 매핑, 소규모 점검 모델, 출처 해시 불일치를 거부한다. 이 검사는 정직한 기록과 담당자 검토를 전제로 하며 거짓으로 작성한 학습 이력을 자동 인증하지는 않는다. 일반 `backend.output_fusion`은 저수준 구현이며 새 실험의 출처 검사를 대신하지 않는다.

## 5. X에서 허용하는 선택과 최종 주장

외부에서 각 IDS를 고정한 뒤 X fusion_validation에서 최종 비중·임계값 15후보만 비교한다. NIDS 비중 0/.25/.5/.75/1과 임계값 .3/.5/.7이며 Macro-F1 최대→FAR 최소→공격 Recall 최대→비중 .5 근접→임계값 .5 근접 순서다. test는 모든 설정을 고정한 뒤 평가한다.

최종 점수 S=wN×scoreN+(1-wN)×scoreH이며 S>=임계값이면 공격 의심이다. 한쪽 입력 실패·짝 미확인은 판단 보류다. 비중 0인 쪽도 현재 계약은 유효 관측을 요구한다. OR는 비교 기준이다.

X에서 비중을 선택했으므로 최종 통합은 **목표 환경 검증 자료로 정책을 조정한 외부 학습 모델의 결합 평가**다. 완전한 zero-shot 통합이라고 부르지 않는다. X 시험 점수를 보고 개별 모델이나 비중을 바꾸지 않는다.

## 6. 완료와 인계

각 파트는 외부 원본·외부 train/model_validation 분할·입력 매핑·실행기·출처 증빙·개발 결과를 인계한다. 공동 평가의 입력만 읽어 예측한 뒤 별도 truth로 평가한다. 최종 policy.json, result.json, 단독/OR/고정 평균 비교, 처리율·보류율·유형별 표본 수를 보관한다. HIDS 외부 입력 호환성 미승인 상태에서는 공동 결합 완료를 선언하지 않는다.

</details>
