# NIDS 원본에서 모델 입력까지

이 폴더는 NIDS 데이터가 어떻게 만들어졌고 추론 때 어떤 검사를 거치는지 안내하는 폴더입니다. 현재 제공된 모델을 실행하려면 원본 PCAP를 다시 추출할 필요가 없습니다.

## 1. 원본과 가공 과정

| 원본 | 가공 | 최종 용도 |
| --- | --- | --- |
| NF-ToN-IoT-v2 CSV | 선택 행 복구 → 공통 13개 열 → 수치 검사·중복/라벨 충돌 제거 → 입력/정답 분리 | 원본 A의 사전 학습·기존 NF 평가 기반 |
| Farm-Flow PCAP | 캡처 목록 확인 → NFStream·TCP 헤더 추출 → 13개 열과 단위 정합 → 캡처 내 시간 분할 | Farm 추가 학습·검증·공통 시험 |
| 사용자가 넣은 NF/Farm 관측 | 출처·필수 열·단위·정수 범위 확인 → Farm TCP flags 하위 8비트 → 저장 A 전처리 | 현재 NIDS 추론 |

13개는 프로토콜, 양방향 바이트·패킷·지속시간, 최대 IP 패킷 길이, TCP 플래그 3개, 윈도 크기 2개입니다. 프로토콜 원핫 변환 후 모델 입력은 17차원입니다. `target`과 장치ID·시간은 모델 피처가 아닙니다.

## 2. 실제 코드 위치

| 확인할 내용 | 코드·근거 |
| --- | --- |
| 당시 NF/Farm 추출과 정제 | [원본 스크립트 보존본](../../archive/legacy_code/nf_farm_pipeline/README.md) |
| 현재 Python 입력 정합 | [input_adapter.py](../b_role/input_adapter.py), [A 추론 어댑터](../a_role/runtime.py) |
| Farm 추가 학습 비교 | [43차 실험](../../COMMON/scripts/experiment43_farm_transfer.py) |
| 현재 고정 모델 실행 | [farm_adapted/runtime.py](../farm_adapted/runtime.py) |
| 브라우저 모델과 입력 검사 | [웹 실행 설명](../../WEB/README.md) |
| 원본·가공본·분할 | [데이터 출처](../../COMMON/docs/DATA_SOURCES.md) |

현재 파일명은 [코드 지도](../../COMMON/docs/CODE_MAP.md)에서도 확인할 수 있습니다. 옛 스크립트의 실행 경로는 현 구조와 다르므로 보존본 안내를 먼저 읽습니다.

## 3. 해석할 때 지킬 것

NF와 Farm은 같은 열을 갖도록 맞췄지만 동일한 추출 환경은 아닙니다. 원본에 없는 필수 열을 0으로 만들지 않습니다. 단위·범위 오류는 추론 보류 사유입니다. 최초 NF 충돌 제거에 시험 정답이 참조됐고 Farm 시험도 과거 확인했으므로, 보고된 결과를 새로운 농장에 대한 독립 검증으로 부르지 않습니다.
