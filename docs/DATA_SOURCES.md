# 현재 데이터와 용도 — v4

| 담당·용도 | 확보한 원본 | 제공 가공본 | 행 수 |
|---|---|---|---|
| A/B NIDS 학습 | NF-ToN-IoT-v2 공개 CSV 16,940,496행 | source_nids 공통5, train / model_validation | 38,084 / 9,556 |
| C/D HIDS 학습 | CIC-YNU-IoTMal 2026 x86 SAR Parquet 529,212행 | source_hids SAR18, train / model_validation | 37,472 / 8,621 |
| 두 IDS 가중치·기준 선택 | X-IIoTID 원본 CSV 820,834행 | target_x/fusion_validation의 NIDS5 + HIDS18 동시 관측 | 21,600짝 |
| 고정 최종 시험 | 같은 X 원본의 분리 구간 | target_x/test의 두 관측 | 3,949짝 |

원본이 달라도 각 IDS 안에서 의미·단위·집계 정의를 맞춘다. X의 같은 배포 행에서 두 관측을 꺼내므로 실제 짝이 있다. 서로 다른 데이터셋을 같은 공격 이름으로 짝짓지 않는다.

## 무엇을 확보했고 무엇을 만들었나

NF와 X는 이미 공개된 CSV를 확보했고, CIC는 연구자 미러의 SAR Parquet만 받았다. 새 실험 데이터를 직접 수집하거나 악성코드를 실행하지 않았다. Farm-Flow는 원본 ZIP의 CSV/PCAP을 확보해 이전에 일부 PCAP을 NFStream으로 재추출했다. VAST는 별도 센서 고장·공격 연구 후보로 확보했으나 현재 외부 HIDS 학습본에 섞지 않았다.

출처: NF [UQ](https://doi.org/10.48610/38a2d07), X [공개 원본](https://github.com/Alhawawreh/X-IIoTID), CIC [공식 설명](https://www.unb.ca/cic/datasets/ynu-iot-2026.html)·[실제 미러](https://www.kaggle.com/datasets/yuvrajsingh333/cic-ynu-iotmal-dataset-2026). 상세 단위·제외 이유·Farm 호환 과정은 FEATURE_COMPATIBILITY.md를 따른다. 원본은 재현용으로 남기고 교체된 가공본과 팀 배포 ZIP은 삭제한다.

## 왜 네 용도로 나누나

train은 모델과 결측 대체·정규화 통계를 배운다. model_validation은 같은 외부 원본 안에서 모델·설정·내부 앙상블·점수 변환을 고른다. X fusion_validation은 이미 고정된 두 IDS의 최종 가중치와 임계값만 선택한다. test는 그 모든 선택 후 한 번 확인하는 자료다. X를 개별 모델 학습·선택에 쓰면 외부 학습 평가라는 목적이 바뀐다.

NF는 공통 입력 패턴이 두 개발 구간을 넘지 않도록 분리했다. CIC는 동일 프로그램 Hash를 묶고 구간 간 동일 입력을 제거했다. X는 먼저 시각·호스트 자원 반복 관측을 묶고 대표 사례를 뽑은 뒤 그룹을 분리했다. 검증과 시험 양쪽에서 NIDS5 또는 HIDS18 입력이 반복되는 시험 사례는 둘의 짝 전체를 제거했다. 따라서 최종 시험은 전체 X의 원래 클래스 분포를 대표하지 않으며 희귀 유형이 빠질 수 있다.

X 원본 820,834행 중 시각/자원 값이 부적합한 1,653행을 제외했다. 라벨을 보지 않고 구간·자원별 대표 43,200개를 만든 뒤 검증·시험 후보를 각 21,600개로 나누고, 시험 후보 중 반복 17,651짝을 제거해 3,949짝이 남았다. 상세 클래스 수는 manifest.json에 있다. 시험 공격은 538개이며 일부 유형이 없거나 매우 적다. 클래스별 성능을 과장하지 않는다.

외부 NF 학습 입력과 X 공통5 입력은 검증 1,149행·시험 8행이 정확히 같다. 출처가 다르다는 사실만으로 입력이 새롭다고 주장하지 않는다. HIDS에서는 이 정확 일치가 0행이다. 최종 결과에 이 수와 환경·라벨 차이를 함께 공개한다.

## 배포 파일

- external_v4_nids_development.zip: A/B용 NF 학습·모델 선택 표, 공통 코드·문서·코랩. X 행 없음.
- external_v4_hids_development.zip: C/D용 CIC 학습·모델 선택 표와 같은 공통 코드·문서·코랩. X 행 없음.
- external_v4_x_fusion_validation.zip: 고정된 두 모델에 넣을 X 검증 입력·관측 ID·별도 정답·빈 출력 틀.
- external_v4_x_final_test.zip: 마지막 평가용 X 시험 자료. 모델/정책 선택에 사용하지 않는다.

두 개발 ZIP은 각각 새 폴더에 풀거나 같은 v4 프로젝트에 합쳐도 된다. 같은 공통 파일은 동일하다. X ZIP은 학습 완료 뒤 통합 담당자가 같은 최상위에 푼다. data/external_x_v4 아래 source_nids, source_hids, target_x가 생긴다. 이전 v2/v3 파일과 섞지 않는다.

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
