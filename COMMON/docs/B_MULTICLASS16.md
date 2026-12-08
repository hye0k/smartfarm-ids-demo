> **연구 기록 (2026-12-04):** 아래 B·앙상블 실행/성능은 당시 연구 내용이다. 현재 서비스는 A 단독이며 [A 운영 안내](../../NIDS/docs/MODEL.md)를 따른다. 기존 실험 수치는 변경하지 않았다.

# B MLP 실험16: 공격 유형 출력 추가

사용자가 최종 보고서에 공격 유형을 요구하여 이진분류를 정상과 공격9종의 다중분류로 변경했다. 기존 이진 확정 모델과 원본 데이터는 보존한다. 역할 분배와 다른 팀 모델은 변경하지 않는다.

## 구조와 출력

13개 피처를 train에서만 전처리해 17차원으로 만든다. MLP는 17 → 128 → 64 → 10, ReLU·Dropout0.1, Adam0.001, batch128, seed42다. 최대120epoch 중64epoch에서 종료하고 검증 교차엔트로피 최저58epoch를 저장했다. 별도 클래스 가중치는 사용하지 않았다.

정상, Backdoor, DDoS, DoS, Injection, MITM, Password, Ransomware, Scanning, XSS의 점수를 낸다. attack_score는 정상 제외9개 점수의 합이다. 개별 공격 기준은 source model_validation에서만 고른0.48이다. 공격으로 판정하면 공격9종 중 점수가 가장 큰 유형을 attack_type에 반환한다. 정상 판정에서는 null이다. 10개 중 argmax 결과와 이 기준을 적용한 보고서 결과는 다를 수 있어 각각 평가한다.

공통 출력 형식은 output-fusion-v1을 유지한다. independent_ids/model_output.py가 이진·다중분류를 구분해 점수와 유형을 반환하고 infer/export/Farm 평가에서 사용한다. class_mapping과 개별 기준 해시를 모델 provenance에 묶었다. 입력 오류는 기존대로 null·판단 보류다. attack_type은 추정 유형이며 실제 공격 내용의 확정이 아니다. 통합 가중치는 공격 점수에만 적용한다. NIDS와 HIDS 유형이 다르면 각 근거의 유형을 그대로 표시하고 임의로 하나의 유형으로 합치지 않는다.

## 실제 결과

| 평가 | 정상·공격 Macro-F1 | 공격 재현율 | FAR |
| --- | --- | --- | --- |
| NF 개발 검증 | 94.21% | 98.04% | 10.19% |
| NF 기존 시험 분할 | 94.10% | 97.75% | 10.08% |
| Farm 외부 시나리오 | 12.31% | 13.07% | 5.72% |

NF 기존 시험9,286건의 보고서 출력 기준10개 클래스 Macro-F1은57.05%, 유형 포함 정확도는84.88%다. 기존 이진 모델의 정상·공격 Macro-F1 94.15%와는 다른 지표다. 새 모델은 오탐231→196건으로 줄었지만 공격 누락121→165건으로 늘었다. 유형 추가가 전체 성능 향상을 뜻하지 않는다.

| 실제 유형 | 시험 표본 | 유형을 맞힌 재현율 |
| --- | --- | --- |
| Backdoor | 1 | 0.00% |
| DDoS | 1,898 | 96.63% |
| DoS | 17 | 58.82% |
| Injection | 1,299 | 59.97% |
| MITM | 10 | 0.00% |
| Password | 1,555 | 81.86% |
| Ransomware | 8 | 25.00% |
| Scanning | 166 | 43.98% |
| XSS | 2,387 | 90.57% |

희귀 유형 특히 Backdoor(train3건, validation0건)와 MITM은 신뢰할 만한 유형 식별이 입증되지 않았다. Farm은 NF9종 정답이 없어 유형 정확도를 계산하지 않는다. Farm의 시나리오 라벨은 개별 flow의 악성을 보장하지 않는다. Farm 결과는 기존 이진 모델보다도 낮아 스마트팜 적용 성능이 충분하다고 주장할 수 없다.

## 재실행과 해석

프로젝트 최상위에서 `python -m NIDS.train_multiclass_mlp --data COMMON/data/team_v7/nids_development --out 새_결과폴더`를 실행한다. 결과폴더가 이미 있으면 덮어쓰지 않는다. Farm 평가에는 `python -m team_ids.evaluate_farm --run 새_결과폴더 --data COMMON/data/team_v7/nids_farm_external --out 새_평가폴더`를 사용한다.

NF source_test와 Farm은 이전 이진 개발에서 이미 확인한 자료다. 이번 결과는 새로 확보한 미사용 독립 시험 결과가 아니다. 이번에는 source validation으로만 학습·기준을 정하고 기존 시험/Farm은 사후 진단만 했다. NF/Farm 방향·플로우 분할의 완전 일치는 확인되지 않았고 두 IDS의 동일 사건 통합 검증도 아직 완료되지 않았다. 기존 가중치 정책은 모델 버전이 달라져 새 모델에 그대로 검증된 것으로 사용할 수 없다.
