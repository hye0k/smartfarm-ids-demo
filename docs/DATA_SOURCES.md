# 데이터 수집 — 원본·가공·현재 사용 위치

현재 NIDS는 **NF 개발 자료로 모델을 만들고, Farm 외부 자료로 다른 환경의 성능을 확인**한다. 새 병렬 관측 구조 때문에 기존 모델이나 데이터를 다시 가공하지 않는다. 이번 최신화는 NIDS와 공통 자료 안내에 한정하며 HIDS 전용 자료·설정은 변경하지 않았다.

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
| `data/team_v7/nids_development/model_validation_inputs.parquet`, `model_validation_labels.parquet` | 6,723행 | 모델·개별 기준·내부 앙상블 선택 |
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
| 모델 입력 | train에서 정한 인코딩·로그·표준화를 저장해 검증·시험·Farm에 그대로 적용 | 각 고정 실행기의 저장 전처리 |

13개 피처는 `PROTOCOL`, `IN_BYTES`, `IN_PKTS`, `OUT_BYTES`, `OUT_PKTS`, `DURATION_IN`, `DURATION_OUT`, `MAX_IP_PKT_LEN`, `TCP_FLAGS`, `CLIENT_TCP_FLAGS`, `SERVER_TCP_FLAGS`, `TCP_WIN_MAX_IN`, `TCP_WIN_MAX_OUT`이다. IP·포트 식별자와 이상 전체 지속시간은 기본 입력에서 제외한다.

NF의 nProbe와 Farm의 NFStream은 서로 다른 추출기다. 방향 결정과 플로우 분할이 완전히 같다고 보장하지 않는다. Farm의 정답은 수집 시나리오에 기반하며 각 flow의 악성을 직접 확인한 정답은 아니다. 정상 5,840건·공격 시나리오 826,754건으로 불균형하다. 처리된 데이터가 원본의 발생 빈도를 그대로 대표하지도 않는다.

원본에 없는 필수 피처는 0·평균으로 생성하지 않는다. 학습·검증·시험의 목적을 섞지 않고, 이미 본 시험을 추가 튜닝한 모델의 새 독립 시험으로 재사용하지 않는다.

[피처 정합·외부 평가 근거](NF_FARM_REVIEW_20261129.md) · [방향·분할 한계](DIRECTION_FLOW_SPLIT_CHECK.md) · [전처리 원칙](PREPROCESSING_GUIDE.md) · [원본 링크·로컬 위치 색인](datasets/nids_sources.json)

## HIDS 참고 정보 — 기존 내용 유지

| 원본 | 확보한 형태·설명 | 현재 용도와 출처 |
| --- | --- | --- |
| CIC-YNU-IoTMal 2026 SAR | x86_sar.parquet, 529,212행·409열. 호스트 자원 기록이며 악성 실행 파일은 사용하지 않음 | HIDS 선택 가능한 참고 학습 자료. [공식](https://www.unb.ca/cic/datasets/ynu-iot-2026.html)·[실제 확보 미러](https://www.kaggle.com/datasets/yuvrajsingh333/cic-ynu-iotmal-dataset-2026) |

### HIDS: 팀이 독립 선택

HIDS 팀은 데이터·피처·모델을 자유롭게 정하고 공통 점수만 맞춘다. 참고 ZIP은 CIC SAR의 9종 지표를 10초 평균·표준편차로 집계한 18개 입력이다. 프로그램 Hash를 분리하여 train 37,472건, model_validation 8,621건을 제공한다. 다른 HIDS 자료를 쓰면 팀이 같은 원칙으로 학습/검증을 나누고 실제 입력 요건을 알려준다. CIC 사용이나 18개 피처는 의무가 아니다.

## 후속 연구와 기존 자료

`integration_reserved`의 X-IIoTID는 이전 가중 결합 연구용 예약 자료다. NIDS의 필수 8개 입력이 부족해 호환 미승인 상태를 유지한다. 현재 병렬 관측 시스템의 필수 시험 자료로 요구하지 않고 기존 학습에 임의 편입하지 않는다. [X 공개자](https://github.com/Alhawawreh/X-IIoTID).

VAST·ToN Zeek 등 이전 확보 자료는 현재 NIDS 입력에 혼합하지 않는다. HIDS 전용 자료·설정·모델은 이번 정리에서 변경하지 않았다. 데이터 출처·폴더·용도를 설명한 문서 개정이며 파일 값·분할을 바꾼 작업이 아니다.
