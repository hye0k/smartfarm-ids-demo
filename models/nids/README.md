# NIDS Model A

## 1. 모델 개요

네트워크 Flow 기반 2단계 침입 탐지 모델이다.

- Stage 1: XGBoost Binary Classification
  - 정상 / 공격 이진분류
- Stage 2: XGBoost Multiclass Classification
  - 공격으로 판정된 데이터의 세부 유형 분류

기존 이진분류 모델과 임계값은 변경하지 않았다.

## 2. 입력 피처

총 13개 공통 네트워크 피처를 사용한다.

- PROTOCOL
- IN_BYTES
- IN_PKTS
- OUT_BYTES
- OUT_PKTS
- DURATION_IN
- DURATION_OUT
- MAX_IP_PKT_LEN
- TCP_FLAGS
- CLIENT_TCP_FLAGS
- SERVER_TCP_FLAGS
- TCP_WIN_MAX_IN
- TCP_WIN_MAX_OUT

## 3. 공격 유형

- backdoor
- ddos
- dos
- injection
- mitm
- password
- ransomware
- scanning
- xss

## 4. 판정 정책

- 이진분류 임계값: 0.4964379668235779
- 임계값 미만: 정상 판정, attack_type = null
- 임계값 이상: 공격 유형 분류 실행
- 공격 유형 분류: 다중분류 점수의 argmax

attack_score는 보정된 공격 확률이 아닌
연속형 공격 의심 점수이다.

## 5. 입력 데이터 처리

### PROTOCOL

정수 형태의 프로토콜 번호를 문자열로 정규화한 후
One-Hot Encoding을 적용한다.

### TCP Flags

NF 입력은 0~255 범위를 허용한다.

Farm 입력은 0~511 범위의 유한한 정수인지 검사한 뒤
value & 0xFF를 적용하여 하위 8비트만 사용한다.

원본 데이터는 변경하지 않는다.

## 6. Source Test 평가 결과

전체 9,286건 (정상 1,945건, 공격 7,341건)

### 이진분류

| Metric | Result |
|---|---:|
| Accuracy | 97.09% |
| Attack Recall | 98.60% |
| FAR | 8.59% |
| FNR | 1.40% |

### 공격 유형 분류

실제 공격 데이터 7,341건 기준

| Metric | Result |
|---|---:|
| Accuracy | 86.95% |
| Macro-F1 | 0.747029 |
| Weighted-F1 | 0.867492 |

### End-to-End 공격 유형 식별

1단계 공격 누락까지 포함한 최종 유형 식별 성능

| Metric | Result |
|---|---:|
| Correct Identification | 6,306 / 7,341 |
| End-to-End Type Accuracy | 85.90% |

## 7. Farm 외부 평가

TCP Flags 입력 변환 적용 후 이진분류 평가 결과

| Metric | Result |
|---|---:|
| Total Records | 832,594 |
| Coverage | 100% |
| Attack Recall | 38.00% |
| FAR | 6.44% |
| Macro-F1 | 0.285704 |
| ROC-AUC | 0.485456 |

Farm의 라벨은 capture-scenario 기반이며,
개별 Flow의 실제 악성 여부를 보증하지 않는다.

Farm 공격 유형 분류 성능은 별도로 검증하지 않았다.

## 8. 실행 방법

패키지 루트에서 실행한다.

### 의존성 설치

```bash
pip install -r requirements.txt
```

### NF 입력

```bash
python src/predict.py --input input.json --output output.json --input-profile nf
```

### Farm 입력

```bash
python src/predict.py --input input.json --output output.json --input-profile farm
```

## 9. 앙상블 연계 시 주의사항

- A/B 공격 점수 결합 시 동일한 row_id 또는 검증된
  event_id를 기준으로 결과를 연결한다.
- A의 attack_score는 1단계 이진분류 모델의 점수이다.
- attack_type은 A의 개별 이진 판정이 공격인 경우에만
  생성된다.
- A/B 앙상블 최종 판정과 개별 모델 판정은 구분한다.
- 공격 유형 결합 정책은 별도로 협의해야 한다.
- 가중치와 판정 기준은 Validation에서 결정하고
  Source Test에서는 고정한다.

## 10. 한계 및 인계 상태

- 희소 공격 유형의 학습 및 평가 표본 부족
- Backdoor Validation 표본 없음
- Injection, Password, XSS 간 유형 혼동
- Scanning의 이진 탐지 누락
- Farm 외부 데이터 일반화 성능 제한
- NF와 Farm 추출기의 완전한 의미적 동일성 미검증
- 2단계 추론 실패 시 출력 계약 오류 처리 보완 필요
- 팀 공식 출력 스키마 호환성 최종 검증 필요
- 최종 반복 실행 및 인계 검증 미완료

현재 버전은 A/B 앙상블 개발을 위한 인계 버전이며,
최종 배포 승인 버전은 아니다.
