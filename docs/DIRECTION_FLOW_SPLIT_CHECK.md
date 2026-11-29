# NF와 Farm의 방향 결정 및 플로우 분할 확인

2026-11-29. 결론은 **완전 동일성을 확인하지 못했으며, 동일하다고 가정하면 안 된다**.
서로 다르다고 확정한 항목과 원본 설정 부족으로 미확인인 항목도 구분한다.
모델·데이터·변환 규칙을 성능에 맞춰 바꾸지는 않았다.

## 공개 원본 근거

NF-ToN-IoT-v2 원 논문 3.1절은 nProbe로 PCAP에서 43개 NetFlow v9 피처를
추출했다고 설명한다. 그러나 확인한 논문과 저자 배포 안내에는 생성에
사용한 실제 명령, nProbe 바이너리 버전, idle/active timeout 수치,
클라이언트 판정·방향 보정 규칙이 명시돼 있지 않다.

NF CSV에는 FIRST_SWITCHED·LAST_SWITCHED·flow start/end timestamp 또는
active/idle timeout 값이 없다. 따라서 기존 CSV만으로 각 플로우가 원본
패킷의 어디에서 잘렸는지 복원하거나 실제 timeout을 역산할 수 없다.
FLOW_DURATION_MILLISECONDS의 이상값도 이 정보를 대신하지 못한다.

공식 nProbe 설명에서 -t는 최대 수명, -d는 비활성 제한이다. 특정 버전의
기본값을 알더라도 논문 저자가 그 값을 사용했다는 근거가 되지는 않는다.
ntop은 방향 보정 휴리스틱도 설명하지만, 현재 설명을 2021년 NF 생성기에
그대로 적용할 수는 없다. 논문 표의 client/server는 필드의 의미이며,
정상적인 TCP client가 항상 식별됐다는 검증 결과가 아니다.

## 우리 Farm 추출기의 실제 동작

설치된 NFStream 6.6.0과 기존 TCPFields 플러그인을 사용해 오프라인 제어
PCAP 7개를 생성하고 실행했다. 실제 공격 패킷을 네트워크에 보내지 않았다.
같은 IP·포트·프로토콜을 유지하며 패킷 순서와 시각·TCP 플래그만 바꿨다.

| 시험 조건 | 확인 결과 |
|---|---|
| 알려진 client의 SYN을 먼저 관측 | 해당 client가 src2dst, 1개 플로우 |
| server의 SYN ACK를 먼저 관측하고 나중에 client SYN 도착 | server 방향을 src2dst로 유지, 1개 플로우. client로 재보정되지 않음 |
| 양쪽 FIN과 ACK 뒤 같은 튜플로 새 SYN | 1개 플로우로 합쳐짐 |
| RST 뒤 같은 튜플로 새 SYN | 1개 플로우로 합쳐짐 |
| 마지막 패킷 후 60초 초과, 역방향 패킷부터 재개 | 2개 플로우. 두 번째 플로우의 방향도 반대로 시작 |
| 시작 후 정확히 120초 경과, 역방향 패킷 도착 | 2개 플로우. 두 번째 플로우는 역방향이 순방향이 됨 |
| 첫 패킷 후 59.999초에 역방향 응답 | 1개 플로우로 유지 |

우리 설정은 idle_timeout=60, active_timeout=120이며 처음 관측된 방향을
기준으로 IN/OUT 및 CLIENT/SERVER 필드를 연결한다. 제어 시험에서는
FIN/RST가 있다고 바로 연결 단위로 분리하지 않았다. 실제 TCP 연결의
개수와 데이터 행 수가 일치한다고 해석하면 안 된다.

## 무엇이 확정됐고 무엇이 미확인인가

| 항목 | Farm에서 확인한 것 | NF 원본과의 비교 판단 |
|---|---|---|
| 순방향 | 최초 관측 방향, 항상 실제 client는 아님 | 원래 nProbe의 버전·보정 설정이 없어 동일성 미확인 |
| idle 분할 | 60초, 제어 시험에서 분리 확인 | 원래 생성 값이 명시되지 않아 미확인 |
| active 분할 | 120초, 경계 시험에서 분리 확인 | 원래 생성 값이 명시되지 않아 미확인 |
| TCP 종료·재연결 | 제어 예제에서 FIN/RST 뒤 같은 튜플이 합쳐짐 | 원래 nProbe의 종료 처리와 직접 비교하지 못함 |
| 실제 패킷 구성 | 앞선 전체 PCAP 재추출과 기존 Farm의 피처·시각 일치 | Farm 추출 재현성이고 NF 생성기 동등성은 아님 |

## 영향을 받는 피처

방향이 반대가 되면 IN/OUT 바이트·패킷·지속시간·TCP 윈도와
CLIENT/SERVER 플래그가 서로 바뀔 수 있다. TCP_FLAGS의 전체 OR와
MAX_IP_PKT_LEN은 방향 교환 자체에는 불변이지만, 플로우 경계가 달라지면
이 값들까지 달라질 수 있다. 따라서 학습된 방향별 모델에 열 이름만 맞춘
입력이 완전히 호환된다고 보장할 수 없다.

## 동일성을 검증하거나 확보하는 방법

1. 저자 제공 원래 nProbe 버전·실행 명령·템플릿·timeout·방향 보정·TCP 종료
   규칙을 확보한다. 현재 도구 기본값으로 대신하지 않는다.
2. 적법한 실행 환경에서 같은 제어 PCAP과 같은 실제 PCAP을 그 nProbe와
   NFStream에 넣어 비교한다. 양방향 키와 시작·종료 구간, 포함 패킷 집합을
   기준으로 비교해야 하며 CSV 행 순서로 연결하지 않는다.
3. 원래 설정을 끝내 확보하지 못하면 NF와 Farm이 동일하다는 주장은 유지할 수
   없다. 추출기 차이를 함께 포함한 외부 평가로 보고한다.
4. 학습·평가의 추출 규칙을 직접 통일하려면 원본 ToN-IoT와 Farm PCAP을
   같은 추출기·고정 설정으로 다시 만들고, 정답 연결도 재검수하여 새 모델을
   학습한다. 이것은 현재 확정 B 모델의 단순 입력 변환과 다른 새 실험이다.

분할된 CSV의 단순 합산만으로는 정확한 변환이 되지 않는다. 원본 패킷과
시각이 없으면 연결 경계·방향·최대값을 정확하게 재구성할 수 없기 때문이다.
이번 확인으로 Farm 성능 저하의 원인이 방향·분할 차이라고 확정한 것은 아니다.

## 근거

- [원 논문 3.1절](https://arxiv.org/html/2101.11315v2)
- [저자 배포 안내](https://staff.itee.uq.edu.au/marius/NIDS_datasets/)
- [nProbe 설정 설명](https://www.ntop.org/guides/nprobe/cli_options.html)
- [ntop의 흐름과 방향 설명](https://www.ntop.org/how-flow-based-traffic-classification-works/)
- [ntop 방향 보정 설명](https://www.ntop.org/flow-direction-swapping-explained/)
- [제어 시험 실제 출력](../reports/direction_split_20261129/controlled_tests.json)
