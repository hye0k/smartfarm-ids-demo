# 최종 NIDS — 역할 A XGBoost

## 사용하는 모델과 흐름

최종 웹은 **A의 이진 XGBoost와 공격 유형 XGBoost**만 실행합니다. B MLP와 A80/B20은 연구 기록입니다.

```text
13개 실제 피처 → 입력 검사·저장 전처리 → 이진 공격 점수
    ├─ 0.4964379668235779 미만 → 경보 없음, attack_type=null
    └─ 기준 이상 → 유형 XGBoost → 가장 높은 점수의 공격 이름
```

유형은 backdoor, ddos, dos, injection, mitm, password, ransomware, scanning, xss입니다. 입력이 없거나 잘못되면 점수null·미실행/보류이며 정상으로 바꾸지 않습니다. 점수는 보정된 실제 사고 확률이 아닙니다.

## 데이터와 전처리

NF-ToN-IoT-v2로 개발하고 Farm-Flow PCAP 재추출 자료로 외부 평가했습니다. Farm을 학습 자료에 섞지 않았습니다. [원본과 논문](REFERENCES.md) · [가공·13개 입력·분할](DATA_SOURCES.md).

PROTOCOL은 정수 번호를 문자열로 정규화한 뒤 저장된 범주로 원핫 인코딩합니다. 숫자12개는 그대로 사용하고 로그 변환·표준화·결측 대체는 하지 않습니다. 이진 입력은 프로토콜 범주5개+수치12개=17차원, 유형 입력은 저장 범주2개+수치12개=14차원입니다. `17→128→64`는 B MLP 구조이며 A가 아닙니다.

NF TCP 플래그는0~255, Farm은0~511을 검사한 후 하위8비트 `value & 0xFF`를 씁니다. 255는 유효합니다. 원본 CSV/Parquet를 수정하지 않고 입력 변환에서 처리합니다. 추출기 방향·플로우 분할의 완전 동등성은 미검증입니다.

## 학습 설정과 기준

이진 모델의 저장 설정: XGBoost, 500trees, max_depth5, learning_rate0.1, subsample0.7, colsample_bytree0.8, min_child_weight3, reg_alpha0.5, reg_lambda1, random_state42. 학습22,401/검증6,723/기존시험9,286행입니다. 검증에서 공격 재현율 제약 아래 정상 오경보를 줄이는 기준을 선택했습니다. 최종 정리에서 가중치·기준·분할은 변경하지 않았습니다.

[전체 저장 설정](../models/nids/modelA/models/training_config.json) · [유형 정책](../models/nids/modelA/models/attack_type_policy.json). 전체 학습 탐색 코드는 전달되지 않아 처음부터 동일 모델을 재학습하는 완전 재현은 확인하지 못했습니다. 저장 모델 추론과 평가 기록을 제공합니다.

## 결과

| 평가 | 정확도 | 정밀도 | 공격 재현율 |
| --- | ---: | ---: | ---: |
| NF 기존시험9,286 | 97.09% | 97.74% | 98.60% |
| Farm 외부832,594 | 38.39% | 99.88% | 38.00% |

공격 유형 모델을 실제 NF 공격7,341건에 적용한 유형 정확도86.95%, 1단계 누락까지 포함한 정확한 공격 이름 식별은6,306/7,341=85.90%입니다. Farm의 공격 유형 성능은 검증하지 않았습니다. [혼동행렬·수치 근거](RESULTS.md).

NF는 시험 라벨을 참고한 충돌 제거 및 반복 평가의 한계가 있습니다. Farm은 극단적인 클래스 불균형과 시나리오 라벨을 갖습니다. 높은 Farm 정밀도를 전체 탐지 성공으로 설명하지 않습니다.

## 실행 코드와 배포 형태

| 파일 | 역할 |
| --- | --- |
| [브라우저 실행기](../frontend/demo/dist/nids-runtime.js) | 웹에서 저장 전처리와 트리 실제 실행 |
| [브라우저 모델 manifest](../frontend/demo/dist/model/manifest.json) | A 전용 모델·체크섬·기준 |
| [Python 실행기](../nids/a_role/runtime.py) | 별도 A ZIP이 있는 환경에서 CSV 추론 |
| [원본 A 추론 코드](../models/nids/modelA/src/predict.py) | 팀 인계 원본 실행 코드 |
| [동작 일치 확인](../reports/role_a/20261204_a_only/verification.json) | Python/JS 판정·유형 일치 및 오차 기록 |

웹은 포함된 `frontend/demo/dist/model/frozen-nids.json`을 사용하므로 별도 ZIP 없이 실행합니다. Python 실행기는 별도 전달한 `data/runtime/role_a_nids.zip`이 필요합니다. ZIP은 GitHub에 포함하지 않았으며 웹 시연과 Python 패키지 실행의 조건을 혼동하지 않습니다.

```powershell
python scripts/serve_record_analysis.py --port 8766
```

[웹 전체 안내](RECORD_ANALYSIS_APP.md). 원본 A README는 당시 인계 기록으로 보존하며 그 안의 앙상블·미완료 안내는 현재 제출 기준이 아닙니다.
