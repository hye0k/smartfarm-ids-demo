# 서로 다른 데이터의 피처를 어떻게 맞췄는가

같은 이름의 컬럼을 붙이는 것만으로 데이터가 호환되지는 않는다. 실제 측정한 대상·단위·방향·집계 구간이 비교 가능한지 확인하고, 양쪽에서 얻을 수 있는 정보만 남긴다. NIDS와 HIDS끼리 피처를 같게 만들지는 않는다. **각 IDS 안에서 외부 학습 입력과 X 평가 입력을 맞춘다.**

## 1. Farm-Flow 원본과 NF-ToN-IoT-v2: 이전 NIDS 호환 실험

Farm-Flow는 공개된 기존 데이터셋이다. 우리가 새 농장 트래픽을 수집한 것이 아니다. 확보한 원본 ZIP에는 CSV 30개와 PCAP 6,985개가 있다. CSV의 101개 컬럼을 NF의 43개로 이름만 바꿀 수 없어, 원본 중 선택한 IPv4 PCAP 22개를 NFStream 6.6.0과 추가 TCP 계산기로 다시 읽었다. **PCAP→플로우 표/CSV**로 재추출한 것이며, CSV를 PCAP으로 복원한 과정이 아니다.

NF-ToN-IoT-v2는 nProbe로 이미 추출되어 배포된 CSV다. 우리는 그 원본 CSV를 사용했다. 원본 nProbe 버전·전체 설정을 재현한 것은 아니므로 NFStream 출력과 완전히 같다고 주장하지 않는다.

| 의미 | NF 컬럼 / Farm 재계산 | 단위·처리 |
|---|---|---|
| 통신 종류 | PROTOCOL / IP protocol | IP 프로토콜 번호 |
| 양방향 통신량 | IN/OUT_BYTES, IN/OUT_PKTS / 방향별 IP 바이트·패킷 수 | 링크 계층 바이트가 아니라 IP 바이트 기준 |
| 방향별 시간 | DURATION_IN/OUT / 각 방향 첫·마지막 패킷 간 시간 | 밀리초 |
| 최대 패킷 | MAX_IP_PKT_LEN / IPv4 길이 최댓값 | 바이트 |
| TCP 상태 | TCP_FLAGS, CLIENT/SERVER_TCP_FLAGS / 누적 비트 OR | 전체·방향별 비트마스크 |
| 수신 윈도 | TCP_WIN_MAX_IN/OUT / 방향별 TCP window 최댓값 | 원시 16비트 값 |

이렇게 13개를 남겼다. 추출은 IP 바이트 계산(accounting_mode=1), 비활성 60초·활성 120초, IPv4 필터, 터널 해제 없음, 응용 프로토콜 분석 없음으로 고정했다. Farm 방향은 첫 관측 패킷 기준이다. NF 방향 정의가 완전히 같은지는 확인되지 않았다. ARP는 IPv4 과제에서 제외했다.

최소 패킷 길이는 NF의 0 패턴이 실제 IP 최솟값과 맞지 않아 제외했다. 응용 프로토콜·재전송·패킷 크기 구간·DNS/FTP 등은 도구별 정의를 입증하기 어려워 강제로 채우지 않았다. 비유한 값·음수는 결측으로, 방향별 바이트가 패킷 수×20보다 작으면 결측으로 처리하며 결측 대체 통계는 NF 학습 자료에서만 배운다. Farm의 시나리오 라벨은 개별 플로우의 악성을 전부 확인한 정답이 아니므로 해석에 제한이 있다.

**이 13개 프로필은 이전 NF/Farm 호환성 조사다. 현재 X 공동 평가용 5개 입력이나 HIDS 18개 입력과 섞어 사용하지 않는다.** Farm은 현재 배포본에 합쳐 학습하지 않았으며 별도 농업 환경 비교 후보로 남긴다.

## 2. 현재 NIDS: NF → X 공통 5개

| 입력 | NF에서 계산 | X에서 계산 |
|---|---|---|
| ip_protocol | PROTOCOL | Protocol을 IP 번호로 변환 |
| packets_total | IN_PKTS + OUT_PKTS | Scr_pkts + Des_pkts |
| packet_imbalance | abs(IN_PKTS-OUT_PKTS)/총 패킷 | abs(Scr_pkts-Des_pkts)/총 패킷 |
| ip_bytes_total | IN_BYTES + OUT_BYTES | Scr_ip_bytes + Des_ip_bytes |
| ip_byte_imbalance | abs(IN_BYTES-OUT_BYTES)/총 바이트 | abs(Scr_ip_bytes-Des_ip_bytes)/총 바이트 |

불균형 값은 방향 차이의 절댓값을 합으로 나눈 0~1 값이다. 방향이 반대여도 같은 값이며 0이면 양방향 양이 같고 1이면 한 방향뿐이다. 분모가 0인 비율은 결측으로 처리한다. X의 total_bytes는 IP 바이트 합과 별도 필드이므로 중복 합산하지 않는다. IP·포트·TTL·원본 전체 duration·응용 프로토콜처럼 방향/도구/테스트베드 의존이 큰 입력은 이 공통 프로필에 없다. 입력 수를 줄인 만큼 정보 손실도 있어 높은 성능을 미리 보장할 수 없다. 도구별 플로우 경계·방향 차이는 여전히 남는다.

## 3. 현재 HIDS: CIC SAR → X 공통 18개

외부 원본은 [CIC-YNU-IoTMal 2026 공식 소개](https://www.unb.ca/cic/datasets/ynu-iot-2026.html)의 x86 SAR 호스트 자원 표다. 실제 확보 경로는 [연구자 공개 Kaggle 미러](https://www.kaggle.com/datasets/yuvrajsingh333/cic-ynu-iotmal-dataset-2026)다. 529,212행·409컬럼의 Parquet만 받았고 악성 실행 파일은 사용하지 않았다. 파일 SHA-256은 기록했으나 공식 배포 파일과 바이트 단위 동일성을 인증한 것은 아니다.

| 1초 원본 SAR 값 | X 평균·표준편차 컬럼 | 의미 |
|---|---|---|
| usr + guest | Avg_user_time / Std_user_time | 사용자 CPU % |
| sys + irq + soft | Avg_system_time / Std_system_time | 시스템 CPU %; 인터럽트 포함 |
| iowait | Avg_iowait_time / Std_iowait_time | I/O 대기 CPU % |
| idle | Avg_ideal_time / Std_ideal_time | 유휴 CPU %; X의 원래 철자 유지 |
| io-reads.rtps | Avg_rtps / Std_rtps | 초당 읽기 요청 |
| io-writes.wtps | Avg_wtps / Std_wtps | 초당 쓰기 요청 |
| ldavg-1 | Avg_ldavg_1 / Std_ldavg_1 | 1분 부하 평균 |
| proc | Avg_num_Proc/s / Std_num_proc/s | 초당 생성 task 수 |
| cswch | Avg_num_cswch/s / std_num_cswch/s | 초당 문맥 전환 |

같은 프로그램 Hash에서 1초 간격 관측 10개가 빠짐없이 있는 10초 구간만 평균·표준편차(ddof=0)로 집계했다. 프로그램 경계를 넘어 이어붙이지 않는다. Unknown 20,570행, 같은 Hash에 시각 중복이 있는 5개 프로그램(600행), 불완전/비연속 구간을 제외했다. Hash 단위로 학습/모델 선택을 분리하고 두 쪽의 같은 입력도 제거했다.

nice는 외부 원본에서 항상 0이라 학습할 수 없어 제외했다. 메모리는 계산 정의·장비 용량이 다르고 tps는 discard 포함 여부가 달라 제외했다. 외부에 없는 로그 지표도 제외했다. 그래서 기존 X host30을 그대로 쓰지 않고 **9종 지표×평균·표준편차=18개**를 쓴다.

[sysstat SAR 공식 설명](https://github.com/sysstat/sysstat/blob/master/man/sar.in)에 따라 CPU 하위 항목을 합쳤다. 단, X의 정확한 SAR 버전·명령·구간 시작·표준편차 방식은 확인되지 않았다. 따라서 **비교 가능한 대체 입력**이며 완전 동등한 계측의 재현은 아니다.

더 큰 차이는 정답이다. 외부는 정상 프로그램 실행 대 악성코드 실행, X는 수집자가 연결한 공격 사건 라벨이다. 정상 작업도 CPU가 높을 수 있고 공격 플로우가 항상 호스트 부하를 올리지는 않는다. 이것이 HIDS가 실제 X에서 유용한지 검증해야 하는 이유다. 센서 고장 진단용 데이터로 바꾸어 부르지 않는다.
