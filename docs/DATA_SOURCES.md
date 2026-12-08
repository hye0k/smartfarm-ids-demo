# 데이터 수집 — 원본·가공·현재 사용 위치

## HIDS 원본 자료 확보 현황
확인 기준: 2026-12-08. 팀이 보고한 E1·E2의 원본 출처를 조사하고 아래 CSV를 별도 보관했다. 기존 NIDS 배포본과 학습·평가 분할은 변경하지 않았다.

| 구분 | 확보한 자료 | 크기·라벨 | 용도·주의 |
| --- | --- | --- | --- |
| E1 호스트 | Train_Test_Linux_process.mirror.csv | 90,112행·16열. normal 30,000, 공격 60,112 | Linux 프로세스 관측의 입력 구조 확인. 제3자 미러이며 공식 원본·팀 사용본과 바이트 일치는 미확인 |
| E2 설비 | Smart-Farm-IDS.csv | 172,800행·16열. Normal 156,252, Attack 16,548 | 센서·구동기 관측 구조 확인. 저자 저장소에서 확보했으나 팀 사용본과 일치는 미확인 |

E1 공식 출처는 [UNSW ToN_IoT](https://research.unsw.edu.au/projects/toniot-datasets)다. 공식 다운로드의 접근이 되지 않아 [공개 미러](https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets/tree/main)에서 별도 이름으로 받았다. 원본 이용 조건과 논문 인용은 UNSW 안내를 따른다. 관련 논문은 [Data Analytics-enabled Intrusion Detection: Evaluations of ToN_IoT Linux Datasets](https://arxiv.org/abs/2010.08521)다.

E2는 [저자 GitHub](https://github.com/kadirileri/Smart-Farm-IDS)의 CSV다. 저장소는 CC BY 4.0을 안내한다. 관련 논문은 [A Hybrid Feature Selection Method for Anomaly Detection Using Shallow and Deep ANN Classifiers in Smart Farming](https://doi.org/10.1177/18761364251359885)다.

| 자료 | 실제 열 | 해석 범위 |
| --- | --- | --- |
| E1 | PID, TRUN, TSLPI, TSLPU, POLI, NICE, PRI, RTPR, CPUNR, Status, EXC, State, CPU, CMD, label, type | 프로세스·CPU·상태 정보. 로그인 기록이나 절대 Timestamp는 없음 |
| E2 | Timestamp, WaterLevel, WaterPumpToTank, WaterPumpFromTank, WaterTemperature, Ec, Tds, LightIntensity, Humidity, Temperature, HeatIndex, AirQuality, SoilHumidity1, SoilHumidity2, Light, Class | 센서·구동기 14개 값과 시간·정답. Attack이라는 라벨만으로 공격 원인·고장 여부를 확정하지 않음 |

현재는 원본 CSV와 열·행 수·라벨 분포·SHA256 검사 기록을 확보한 단계다. 새 전처리, 피처 선택, 재분할, 재학습은 수행하지 않았다. label·type·Class는 정답이며 모델 입력과 분리해야 한다. Timestamp와 PID 등의 사용 여부도 팀 모델 명세를 확인한 뒤 결정한다.

로컬 보관: output/hids_sources_20261208/. README와 inspection JSON에 출처·체크섬·한계를 기록했다. 큰 CSV는 GitHub에 추가하지 않고 출처와 검사 기록을 공유한다. HIDS 실행 모델·저장 전처리·입력 명세는 팀원 인계 후 대조한다.


현재 운영 모델은 **역할 A 단독**이며 B는 연구 기록이다. [A 실행 안내](NIDS_ROLE_A.md).

현재 NIDS는 **NF 개발 자료로 모델을 만들고, Farm 외부 자료로 다른 환경의 성능을 확인**한다. 새 병렬 관측 구조 때문에 기존 모델이나 데이터를 다시 가공하지 않는다. HIDS 공통 데이터 배포·개발 안내는 제거하고 인계 대기 상태로 둔다. NIDS 데이터·분할은 유지한다.

## 평가 해석 보완 — 2026-12-01

기존 A·B·앙상블 성능은 시험 정답을 참고한 충돌 제거와 반복 시험 확인을 포함한 정제 자료의 탐색 결과다. 완전히 독립적인 일반화 성능으로 주장하지 않는다. 처리 이유와 한계는 [평가 한계·근거](NIDS_EVALUATION_LIMITATIONS.md)를 따른다. 이번 점검에서 모델·분할·기준·수치는 바꾸지 않았다.

## 바로 찾는 원본 링크

| 자료 | 원본 안내 | 다운로드·내용 |
| --- | --- | --- |
| NF-ToN-IoT-v2 | [UQ 연구자 안내 — NetFlow V2](https://staff.itee.uq.edu.au/marius/NIDS_datasets/) · [데이터 DOI](https://doi.org/10.48610/38a2d07) | [UQ 데이터 다운로드](https://rdm.uq.edu.au/files/a4ad7080-ef9c-11ed-a964-b70596e96ad5). 공개 NetFlow CSV를 사용. v1·v3와 구분 |
| Farm-Flow | [공개자 프로젝트](https://github.com/ipleiria-ciic/ia-iot-security/tree/master/Smart%20Farms) · [PCAP 원본 안내](https://github.com/ipleiria-ciic/ia-iot-security/blob/master/Smart%20Farms/Captures/Datasets.md) | [Zenodo 원본 배포](https://zenodo.org/records/10964648) · [farm-flow.zip](https://zenodo.org/records/10964648/files/farm-flow.zip?download=1). Captures와 Datasets가 함께 들어 있음 |

Farm의 공개 가공 CSV를 그대로 NF 입력으로 바꾼 것이 아니다. 확보한 PCAP 원본을 다시 추출해 아래의 13개 입력 표를 만들었다. 공개 배포본의 약 131만 행과 우리가 만든 832,594행은 서로 다른 표다. 원본 다운로드 링크를 확인한 것이며 이번에 전체 원본을 다시 다운로드하지 않았다.

## 현재 사용하는 폴더와 용도

아래 경로는 팀 저장소 최상위 기준이다. GitHub에는 원본·Parquet·모델 가중치를 올리지 않고 출처와 실행 방법을 제공한다. 데이터는 기존 노션 자료실 ZIP 또는 로컬 폴더를 사용한다.

| 폴더·파일 | 내용 | 사용하는 때 |
| --- | --- | --- |
| `data/team_v7/nids_development/train_inputs.parquet`, `train_labels.parquet` | 22,401행 | 전처리 학습과 NIDS 모델 학습 |
| `data/team_v7/nids_development/model_validation_inputs.parquet`, `model_validation_labels.parquet` | 6,723행 | 모델·개별 기준 선택 (내부 앙상블은 과거 연구) |
| `data/team_v7/nids_development/source_test_inputs.parquet`, `source_test_labels.parquet` | 9,286행 | 고정 모델 시험. 이미 평가한 결과를 보존 |
| `data/team_v7/nids_farm_external/farm_external.parquet` | 832,594행 | 고정 NIDS의 외부 평가. 학습·기준 튜닝에 섞지 않음 |
| 각 폴더의 `manifest.json` | 입력 정의·분할·파일 해시·출처 | 파일과 버전·용도 확인 |
| `data/team_v7/integration_reserved/` | 기존 X 예약 자료 | 후속 연구 보존. 현재 병렬 서비스 필수 평가에서 제외 |

팀원이 받는 ZIP은 `team_v7_nids_development.zip`, `team_v7_farm_external.zip`이다. 노션 03 자료실에서 다운로드한다. 이 ZIP의 데이터를 현재 공통 GitHub 코드와 사용한다. ZIP 안의 옛 가중 통합 안내를 현재 지침으로 쓰지 않는다.

로컬 원본 보관: 작업 공간의 `스마트팜_데이터/Farm-Flow/farm-flow.zip`과 `스마트팜_데이터/Farm-Flow/source/Captures/`. `nids_nf_farm_ready/data/`는 이전 준비 자료이며 최종 모델 개발 자료는 위 `data/team_v7/`를 기준으로 찾는다. 원본·이전본을 현재 입력과 합치거나 중복 평가하지 않는다.

파일 확인: 2026-12-01, NIDS 개발 입력·정답 6개와 Farm 외부 표 1개의 SHA-256이 기존 manifest와 일치했다. 데이터 값·행 수·분할은 변경하지 않았다.


## 가공 과정

| 단계 | 우리가 한 작업 | 남기는 근거 |
| --- | --- | --- |
| NF 준비 | NF와 Farm에서 의미를 맞춘 13개 피처 선택. 결측·비정상 값·정상/공격 정답 충돌·반복 입력 정리 | nids_development/manifest.json의 입력 목록·정리 전후 행 수·해시 |
| 분할 | 같은 입력 지문이 학습·검증·source 시험에 겹치지 않게 정리. 호스트 분리를 보장하는 방식은 아님 | train/model_validation/source_test 입력·정답과 분할 기록 |
| Farm 재추출 | 공개 PCAP에서 NFStream 6.6.0과 TCP 헤더 코드로 피처 계산. IPv4 주평가 22개 원본 사용, ARP 3개 제외 | farm_capture_manifest.csv, farm_capture_audit.json, feature_contract.json |
| 의미·단위 맞춤 | IP 계층 바이트, 방향별 ms 지속시간, TCP 플래그 OR 비트마스크, 방향별 raw TCP window 최대값 사용 | NF_FARM_REVIEW_20261129.md와 추출 계약 |
| 모델 입력 | A 학습 때 저장한 인코딩을 그대로 적용. B 로그·표준화는 연구 기록 | 각 고정 실행기의 저장 전처리 |

13개 피처는 `PROTOCOL`, `IN_BYTES`, `IN_PKTS`, `OUT_BYTES`, `OUT_PKTS`, `DURATION_IN`, `DURATION_OUT`, `MAX_IP_PKT_LEN`, `TCP_FLAGS`, `CLIENT_TCP_FLAGS`, `SERVER_TCP_FLAGS`, `TCP_WIN_MAX_IN`, `TCP_WIN_MAX_OUT`이다. IP·포트 식별자와 이상 전체 지속시간은 기본 입력에서 제외한다.

NF의 nProbe와 Farm의 NFStream은 서로 다른 추출기다. 방향 결정과 플로우 분할이 완전히 같다고 보장하지 않는다. Farm의 정답은 수집 시나리오에 기반하며 각 flow의 악성을 직접 확인한 정답은 아니다. 정상 5,840건·공격 시나리오 826,754건으로 불균형하다. 처리된 데이터가 원본의 발생 빈도를 그대로 대표하지도 않는다.

원본에 없는 필수 피처는 0·평균으로 생성하지 않는다. 학습·검증·시험의 목적을 섞지 않고, 이미 본 시험을 추가 튜닝한 모델의 새 독립 시험으로 재사용하지 않는다.

[피처 정합·외부 평가 근거](NF_FARM_REVIEW_20261129.md) · [방향·분할 한계](DIRECTION_FLOW_SPLIT_CHECK.md) · [전처리 원칙](PREPROCESSING_GUIDE.md) · [원본 링크·로컬 위치 색인](datasets/nids_sources.json)

## HIDS는 인계 후 반영

공통 자료실에서 HIDS 데이터셋·가공본·피처 목록·학습 안내를 제거했다. HIDS 담당자가 개발 완료 후 실제 입력 설명·실행기·개별 기준·출력 예제·검증 범위를 전달하면 연결 문서를 채운다. 현재 특정 호스트 데이터나 피처 수를 전제로 하지 않는다.

## 후속 연구와 기존 자료

`integration_reserved`의 X-IIoTID는 이전 가중 결합 연구용 예약 자료다. NIDS의 필수 8개 입력이 부족해 호환 미승인 상태를 유지한다. 현재 병렬 관측 시스템의 필수 시험 자료로 요구하지 않고 기존 학습에 임의 편입하지 않는다. [X 공개자](https://github.com/Alhawawreh/X-IIoTID).

이전 별도 자료를 현재 NIDS 입력에 혼합하지 않는다. 승인한 HIDS 원본·가공본·옛 실험 데이터는 로컬 휴지통으로 정리하며 NIDS 데이터 값·분할은 바꾸지 않는다.
