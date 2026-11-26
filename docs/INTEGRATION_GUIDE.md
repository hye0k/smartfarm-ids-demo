## 통합은 무엇을 합치는 작업인가

통합부가 NIDS와 HIDS의 모델 코드를 하나로 다시 학습하는 것은 아니다. **같은 사례에서 각 IDS가 만든 공격 점수 두 개를 받아 최종 점수 하나를 계산하는 작업**이다. 각 IDS 내부의 모델 선택은 그 전에 끝나 있어야 한다.

예를 들어 NIDS는 통신을 보고 0.8, HIDS는 호스트 내부를 보고 0.2를 냈다고 하자. 두 모델이 같은 사례를 본 것이 확인되면, 검증에서 정한 비중으로 합쳐 최종 판단한다. 서로 다른 사건이면 숫자 형식이 같아도 합치면 안 된다.

## 점수·가중치·임계값을 이해하기

| 항목 | 의미 | 설명용 예 |
|---|---|---|
| 공격 점수 | 각 IDS가 낸 공격 의심의 크기. 클수록 공격 의심 | NIDS 0.8, HIDS 0.2 |
| 가중치 | 두 점수에 얼마씩 비중을 줄지 | NIDS 75%, HIDS 25% |
| 결합 점수 S | 두 점수에 비중을 곱해 더한 값 | 0.75×0.8+0.25×0.2=0.65 |
| 임계값 | 공격 의심 경고를 낼 기준선 | 0.5 이상이면 공격 의심 |

이 예에서는 최종 결과가 공격 의심이다. NIDS 비중이 25%라면 결합 점수는 0.35가 되어 경고 기준을 넘지 않는다. 따라서 어느 쪽을 더 믿을지는 임의로 정답인 것처럼 정하지 않고 별도 자료에서 고른다.

공식은 `S = wN × scoreN + (1-wN) × scoreH`다. `S >= threshold`이면 공격 의심이다. 두 점수 모두 0~1이라고 같은 신뢰도의 확률인 것은 아니다. 점수 분포를 확인하고 필요 시 개발 단계에서 보정·변환을 선택해 고정한다. 시험 결과를 보고 변환을 바꾸지 않는다.

## 통합 전에 B/D가 받을 것

1. 각 IDS의 실행 방법과 필요한 입력.
2. 모델·전처리·점수 생성·내부 결합까지 고정한 버전과 해시.
3. 정답을 읽지 않고 사례별 점수를 생성하는 어댑터.
4. model_validation의 성능·오류·지원 범위 설명.

어댑터는 자기 모델의 결과를 약속한 JSON으로 바꾸는 코드다. `event_id`는 두 결과를 연결할 공동 사례 번호, `observation_id`는 해당 IDS가 실제 읽은 관측 번호다. `evaluation_id`는 같은 평가 체계인지, `system_sha256`은 같은 고정 시스템인지 확인하는 값이다. 필드 원문은 04 Contract를 따른다.

## 실제 작업 순서

### 1. 두 IDS로 공동 검증 점수 만들기

고정한 NIDS와 HIDS에 fusion_validation의 각 입력을 넣는다. 입력과 별도로 둔 정답은 예측에 넣지 않는다. 전체 사례가 결과에 한 번씩 있어야 하며 처리 실패도 상태를 남긴다.

제공 X 예제로 학습했다면 다음 어댑터를 사용할 수 있다. `runs/NIDS-final`, `runs/HIDS-final`은 실제 인계받은 폴더로 바꾼다. 별도 구현은 같은 출력 약속을 지키는 생성기를 쓴다.

```powershell
python -m joint_ids.export_outputs --data data/joint_ids_v2 --run runs/NIDS-final --split fusion_validation --out nids-validation.json
python -m joint_ids.export_outputs --data data/joint_ids_v2 --run runs/HIDS-final --split fusion_validation --out hids-validation.json
```

### 2. 비중과 기준선을 선택해 저장하기

현재 정한 후보는 NIDS 비중 0/25/50/75/100%와 임계값 0.3/0.5/0.7을 조합한 15개다. 검증 Macro-F1이 가장 큰 후보를 고른다. 동률이면 FAR이 낮은 것 → 공격 Recall이 높은 것 → 비중과 임계값이 0.5에 가까운 순으로 고른다.

```powershell
python -m backend.output_fusion select --nids nids-validation.json --hids hids-validation.json --truth data/by_purpose/03_fusion_validation/ground_truth/truth.json --out policy.json
```

`policy.json`은 선택한 비중·임계값·두 시스템 버전 등을 저장한 정책 파일이다. 이 단계에서 개별 모델을 다시 학습하거나 고르지 않는다. 한쪽 비중이 0이면 사실상 한쪽 점수를 선택한 것이므로 결합의 상승 효과라고 주장하지 않는다.

### 3. 고정한 시스템으로 test 점수 만들기

앞의 예측 명령에서 `--split test`를 사용하고 출력명을 `nids-test.json`, `hids-test.json`으로 바꿔 각각 실행한다. fusion_validation의 결과 파일을 test 파일로 이름만 바꾸지 않는다. 같은 고정 시스템을 새 test 입력에 실행해야 한다.

### 4. 최종 결과와 비교표 저장하기

```powershell
python -m backend.output_fusion test --nids nids-test.json --hids hids-test.json --truth data/by_purpose/04_test/ground_truth/truth.json --policy policy.json --out result.json
```

`result.json`은 사례별 최종 판단과 비교 성능을 담는 통합 결과다. D는 이 파일과 정책·해석을 B에게 넘긴다. 시험 결과를 보고 다시 가중치를 고르면 독립 최종 시험이 아니므로 그대로 보고한다.

## 판단이 다르거나 입력이 없으면 어떻게 하나

점수가 서로 다르지만 둘 다 유효하면 정해진 가중 계산을 따른다. 반면 입력이 없거나 예측 오류·잘못된 입력·짝 미확인이면 **판단 보류**다. 없다는 이유로 점수를 0으로 채우면 실패를 정상으로 오해하게 된다.

현재는 비중이 0인 쪽도 관측이 유효해야 계산하는 약속이다. 한쪽 장애 때 다른 쪽만 쓰도록 자동으로 비중을 바꾸는 기능은 없다. 각 IDS의 점수·유형은 근거로 남기지만 최종 고장 원인이나 통일된 공격 유형으로 확정하지 않는다.

## 잘 됐는지 무엇과 비교하나

NIDS 단독, HIDS 단독, 둘 중 하나라도 경고하는 OR, 50:50 고정 평균, 검증으로 선택한 가중 정책을 비교한다. 단독/OR는 각 점수 0.5, 고정 평균은 비중 50:50·임계값 0.5를 기준으로 한다.

Macro-F1뿐 아니라 공격 Recall·FAR·표본 수·처리율·보류율을 함께 본다. 어떤 방법이 어려운 사례를 많이 보류했다면 처리된 일부에서만 높은 점수를 받을 수 있다. 따라서 **두 IDS가 모두 처리한 같은 사례끼리의 비교**도 확인한다. 결과 파일의 `comparison_common_coverage`가 이 비교다.

결합이 개선되는지는 아직 실험할 질문이다. 개선되지 않아도 틀린 사례와 점수 분포를 설명하는 것이 결과다. 현재 선택 기준은 실제 농장의 오탐 비용이나 허용 경고량을 반영한 최적 정책은 아니다.
