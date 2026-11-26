## 3. 재가공: 학습과 평가의 입력 구조 통일

같은 사례 묶음에서 NIDS는 네트워크 13개, HIDS는 호스트 18개를 읽는다. 두 IDS끼리 피처를 같게 만들지는 않는다. **각 IDS 안에서 외부 학습 입력과 X 입력의 의미·단위·순서를 맞춘다.**

### NIDS: ToN Zeek → X, 공통 입력 13개

| 통일한 입력 | ToN 원본 | X 원본 / 계산 | 의미 |
|---|---|---|---|
| ip_protocol | proto | Protocol | TCP·UDP·ICMP |
| dst_port_service | dst_port | Des_port | 같은 고정 포트표로 계산한 서비스 그룹 |
| duration_seconds | duration | Duration | 연결 지속시간, 초 |
| src_payload_bytes | src_bytes | Scr_bytes | 출발 측이 보낸 페이로드 바이트 |
| dst_payload_bytes | dst_bytes | Des_bytes | 반대 측 페이로드 바이트 |
| missed_payload_bytes | missed_bytes | missed_bytes | 관측된 내용 공백의 바이트; 공격량 자체가 아님 |
| src_packets | src_pkts | Scr_pkts | 출발 측 패킷 수 |
| dst_packets | dst_pkts | Des_pkts | 반대 측 패킷 수 |
| src_ip_bytes | src_ip_bytes | Scr_ip_bytes | 출발 측 IP 바이트 |
| dst_ip_bytes | dst_ip_bytes | Des_ip_bytes | 반대 측 IP 바이트 |
| packets_per_second | 양쪽 패킷 합 / 지속시간 | 같은 식으로 재계산 | 초당 패킷 수 |
| ip_bytes_per_second | 양쪽 IP 바이트 합 / 지속시간 | 같은 식으로 재계산 | 초당 IP 바이트 |
| mean_ip_packet_bytes | IP 바이트 합 / 패킷 합 | 같은 식으로 재계산 | 평균 IP 패킷 크기 |

앞의 10개는 원본에서 읽거나 포트를 같은 규칙으로 묶은 입력이고, 뒤의 3개는 전송 속도·평균 크기를 표현하는 파생 입력이다. 파생 입력 3개가 독립적인 새 원시 관측이라는 뜻은 아니다. 원핫 인코딩으로 늘어난 열 수도 13개와 구분한다.

IP 바이트와 페이로드 바이트는 다르므로 합쳐 세지 않는다. X의 기존 total_bytes·byte_rate를 그대로 쓰지 않고 위 식으로 재계산한다. 지속시간 0은 실제 값으로 유지하되 전송률의 분모로 쓸 수 없어 해당 비율만 결측으로 둔다. 음수·무한값·해석 불가 문자는 결측으로 처리한다. 결측 대체·로그 변환·표준화·범주 인코딩은 외부 train에서만 학습한다.

필수 관측은 알려진 프로토콜, 유효 지속시간, 양방향 패킷·IP 바이트다. 패킷 수 합이 0이거나 IP 바이트가 패킷 수×20보다 작은 등 일관성이 없으면 추론을 보류한다. 선택적 페이로드 결측이나 지속시간 0의 전송률 결측만 학습 자료의 통계로 대체한다. 없는 관측을 정상/0으로 만들지 않는다.

X Conn_state는 실제로 0/1인데 ToN conn_state는 13종 Zeek 상태다. 대응 변환이 확인되지 않아 제외했다. X의 SYN/ACK·FIN/RST 불리언도 ToN의 요약 상태만으로 정확히 복원했다고 주장하지 않는다. IP·원시 포트 번호·정답·기존 IDS 경고·호스트 지표는 NIDS 입력에서 제외한다. 서비스 그룹은 지름길 학습 위험이 있어 이를 뺀 **12개 입력**도 외부 검증에서 비교한다. 최종 NIDS는 인코딩 전 의미 있는 입력을 10개 이상 유지한다.

### HIDS: CIC SAR → X, 공통 입력 18개

사용자 CPU(usr+guest), 시스템 CPU(sys+irq+soft), I/O 대기, 유휴 비율, 초당 읽기·쓰기 요청, 1분 부하 평균, 초당 task 생성·문맥 전환의 **9종 지표×10초 평균·표준편차**다. 외부 1초 관측 10개가 같은 프로그램에서 연속된 경우만 집계하며 표준편차는 ddof=0이다. nice는 외부에서 항상 0이라 제외했고, 메모리·tps·로그 항목은 정의 또는 외부 관측이 맞지 않아 제외했다.

HIDS 입력·학습 표는 이전 SAR18 버전과 같다. NIDS 변경 때문에 HIDS를 무조건 다시 학습할 필요는 없지만, 기존 모델의 실제 입력·학습 출처를 확인하고 새 실험 버전의 출처 파일·X 출력은 다시 맞춰야 한다. 과거 모델을 그대로 새 모델이라고 표시하지 않는다.

두 자료의 SAR 버전·구간 시작·표준편차 방식이 완전히 같다는 보장은 없다. 더구나 CIC의 악성코드 실행 정답과 X의 공격 사건 정답은 의미가 다르다. 공통 입력을 만들었다는 사실과 실제 탐지 성능은 구분한다. 고장 진단용 라벨로 바꾸어 부르지 않는다.


정의 근거: [Zeek 연결 로그](https://docs.zeek.org/en/current/scripts/base/protocols/conn/main.zeek.html). 실제 변환은 cross_dataset/network.py와 host.py에 있다. 이전 NF/Farm의 nids-nf-farm-ip13-v1과 현재 ton-x-zeek13-v1은 숫자가 같아도 다른 피처 목록이다. 현재 배포본을 따른다.
