# 데이터 수집·가공·사용 안내 — v5

## 1. 먼저 볼 원본 데이터

| 데이터 | 소개·규모 | 출처·실제 확보 경로 | 이번 용도 |
|---|---|---|---|
| ToN-IoT Network, Zeek CSV | 정상·9종 공격의 통신 기록. 보유 표본 211,043행·44열 | [UNSW 공식 소개](https://research.unsw.edu.au/projects/toniot-datasets), [실제 확보한 연구자 미러](https://huggingface.co/datasets/codymlewis/TON_IoT_network/blob/main/train_test_network.csv) | A/B NIDS 학습·모델 선택 |
| CIC-YNU-IoTMal 2026, x86 SAR | 정상 프로그램·악성코드 실행 중 1초 간격 호스트 자원 기록. 529,212행·409열 | [공식 소개](https://www.unb.ca/cic/datasets/ynu-iot-2026.html), [실제 확보한 연구자 미러](https://www.kaggle.com/datasets/yuvrajsingh333/cic-ynu-iotmal-dataset-2026) | C/D HIDS 학습·모델 선택 |
| X-IIoTID | 네트워크·호스트·로그가 수집자에 의해 연결된 산업용 IoT 표. 820,834행·68열 | [저자 저장소](https://github.com/Alhawawreh/X-IIoTID), [확보한 저자명 배포](https://www.kaggle.com/datasets/munaalhawawreh/xiiotid-iiot-intrusion-dataset) | 두 IDS를 같은 사례에 실행해 가중치 선택·최종 시험 |

여기서 원본은 우리가 재가공하기 전에 확보한 배포 파일을 뜻한다. ToN과 X의 CSV, CIC의 Parquet도 공개자가 이미 추출·정리한 표이며 모두 원시 패킷은 아니다. 새 농장에서 데이터를 수집하거나 악성코드를 실행하지 않았다. 원본 파일의 해시는 보관했지만 미러 파일이 공식 파일과 바이트 단위로 같다는 인증은 아니다.

NF-ToN-IoT-v2는 ToN-IoT를 nProbe NetFlow 형식으로 재추출한 별도 데이터다. 이번 NIDS 학습은 이것에서 **ToN-IoT의 Zeek 네트워크 CSV로 변경**한다. 같은 계열이어도 행 수·피처·추출 도구가 다르므로 같은 파일이라고 부르지 않는다.

| 이전에 확보한 자료 | 현재 위치·용도 |
|---|---|
| NF-ToN-IoT-v2, 16,940,496행 | 기존 EDA·최소 비교 기준의 근거. 현재 NIDS 본학습에 쓰지 않음 |
| Farm-Flow, CSV 30개·PCAP 6,985개 | 이전 NF/Farm 호환성 조사. 현재 X 공동 평가에 병합하지 않음 |
| VAST, case_study_02 16,680행 | 센서 고장·공격 연구 후보. 현재 HIDS 학습·공동 시험에 사용하지 않음 |

## 2. 우리가 어떻게 사용했나

NIDS와 HIDS는 서로 다른 외부 원본에서 개발하고, X에서는 같은 사례의 두 관측을 읽는다. 공격 이름이 비슷하다는 이유로 서로 다른 원본의 행을 짝짓지 않는다.

| 용도 | 원본 | 제공 사례 수 | 허용하는 일 |
|---|---|---:|---|
| NIDS train / model_validation | ToN Zeek | 63,954 / 30,150 | 모델·전처리 학습 / 모델·설정·내부 앙상블 선택 |
| HIDS train / model_validation | CIC SAR | 37,472 / 8,621 | 같은 방식으로 HIDS 개발 |
| 공동 fusion_validation | X | 21,600짝 | 고정한 두 IDS의 가중치·최종 임계값만 선택 |
| 공동 test | X | 15,375짝 | 모든 선택이 끝난 전체 시스템 평가 |

ToN은 같은 IP 쌍의 기록이 개발 구간을 넘지 않도록 묶었다. 입력이 같으면서 정상/공격 정답이 충돌하는 패턴과 반복 입력도 제거했다. 원본 미러에 시각·실행 회차가 없어 완전한 회차 분리는 아니다. 모델 선택용에 Ransomware가 없고 Backdoor는 5행뿐이므로 모든 공격 유형을 충분히 검증했다고 주장하지 않는다.

CIC는 같은 프로그램 Hash를 하나의 개발 구간에만 둔다. Unknown 정답, 같은 Hash의 시각 중복, 불완전한 10초 구간을 제외했다. 같은 입력도 구간을 넘지 않게 했다.

X는 시각·호스트 자원 반복 관측을 묶고 대표 사례를 선택해 검증·시험으로 나눴다. NIDS13 또는 HIDS18 입력이 검증과 반복되는 시험 사례 6,225짝을 제외해 15,375짝이 남았다. 이 대표 선택·제거 때문에 원본 클래스 비율을 그대로 대표하지 않는다. 시험은 정상 11,339짝·공격 4,036짝이고 일부 유형은 없거나 매우 적다.

**짝이 있다는 것과 모든 피처가 유효하다는 것은 다르다.** 네트워크 필수 관측이 있는 사례는 검증 17,043 / 시험 12,690짝이다. 나머지 검증 4,557 / 시험 2,685짝은 NIDS가 invalid_input을 반환하고 최종 판단을 보류한다. 전체 사례를 빼고 성능을 부풀리지 말고 처리율·보류율을 함께 보고한다.

외부 ToN 학습 입력과 완전히 같은 X 입력은 검증 326행·시험 9행이며 HIDS는 0행이다. 출처가 다르다는 이유로 모든 시험 입력이 새롭다고 주장하지 않는다. X의 정답은 입력 파일에 섞지 않았다.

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

## 배포 폴더와 파일

로컬 현재 데이터는 smartfarm-ids-demo/data/external_x_v5에 있다. 원본을 다시 다운로드하지 않아도 역할별 개발 ZIP으로 시작할 수 있다. 새 v5만 사용하며 이전 NF 5개 입력 ZIP·모델·가중 정책과 섞지 않는다.

```text
data/external_x_v5/
  source_nids/                ToN 학습·모델 선택 표, manifest
  source_hids/                CIC 학습·모델 선택 표, manifest
  target_x/
    fusion_validation/
      inputs/nids.parquet     같은 사례의 네트워크 13개
      inputs/hids.parquet     같은 사례의 호스트 18개
      index.parquet           사례·관측 연결 정보; 모델 입력 아님
      ground_truth/truth.json 별도 평가 정답
      output_templates/       정해진 출력 형식의 빈 틀
    test/                     최종 시험: 같은 구조
```

source 폴더의 train_inputs.parquet / train_labels.parquet은 학습용, model_validation_inputs.parquet / model_validation_labels.parquet은 모델 선택용이다. row_id·pair_id는 연결 키이며 학습 피처에서 제외한다. 파일 순서를 믿고 붙이지 말고 ID 일치도 검사한다. manifest.json의 입력 순서·원본·파일 지문을 따른다.

자료실에 위 이름의 ZIP 4개를 첨부한다. 새 폴더에 풀면 smartfarm_external_v5 아래 코드·문서·data 폴더가 생긴다. 개발 ZIP에는 X 행이 없다.

## 4. 누가 어떤 데이터를 쓰나

| 담당 | 받을 ZIP·쓸 폴더 | 할 일·제출물 |
|---|---|---|
| A/B | external_v5_nids_development.zip → source_nids | ToN13으로 자유 모델 개발. 서비스 제외12 비교 가능. 모델·전처리·설정·외부 검증 결과·출처 기록 제출 |
| C/D | external_v5_hids_development.zip → source_hids | CIC SAR18로 자유 모델 개발. 같은 형식의 실행기·결과·출처 제출 |
| B/D 통합 | external_v5_x_fusion_validation.zip → target_x/fusion_validation | 두 IDS 방식 고정 후 같은 event_id의 두 점수를 생성하고 비중·임계값 선택 |
| B/D 최종 시험 | external_v5_x_final_test.zip → target_x/test | 모델·전처리·비중·기준 고정 후 시험. 단독·평균·OR·선택 정책을 같은 사례에서 비교 |
| A/C 검수 | 각자 원본/분할·결과표 | 입력 의미, 유형별 지원 수, 오류·누락·보류·희귀 유형을 점검 |

모델은 자유다. 같은 IDS의 두 담당자가 외부 model_validation에서 단일 모델 또는 내부 앙상블 하나를 고정한다. X 결과로 개별 모델을 고르거나 보정하지 않는다. 웹은 두 점수·가중치·최종 결과를 연결해 보여주며 자동 차단은 하지 않는다.
