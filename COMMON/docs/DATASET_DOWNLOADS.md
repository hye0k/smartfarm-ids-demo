# 원본 데이터셋 다운로드

확인일: **2026-12-12**. 현재 프로젝트가 사용한 원본 4종을 모았습니다. 아래는 우리 가공본·모델 파일이 아니라 원본 배포처 링크입니다. 대용량 원본 전체를 이 GitHub에 다시 업로드하지 않습니다.

## 다운로드 링크와 선택할 파일

| 용도 | 데이터셋 | 다운로드 | 선택할 파일·형태 |
| --- | --- | --- | --- |
| NIDS 사전 학습 원본 | [NF-ToN-IoT-v2](https://staff.itee.uq.edu.au/marius/NIDS_datasets/) | [다운로드 포털](https://rdm.uq.edu.au/files/a4ad7080-ef9c-11ed-a964-b70596e96ad5) | `NF-ToN-IoT-v2 CSV (공식 V2 다운로드 포털에서 선택)` |
| NIDS Farm 추가 학습·검증·시험 | [Farm-Flow](https://zenodo.org/records/10964648) | [다운로드](https://zenodo.org/api/records/10964648/files/farm-flow.zip/content) | `farm-flow.zip 내 PCAP` |
| E1 호스트 HIDS | [ToN-IoT Linux process](https://research.unsw.edu.au/projects/toniot-datasets) | [다운로드](https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets/resolve/main/Train_Test_Linux_process.csv?download=true) | `Train_Test_Linux_process.csv` |
| E2-SUP·REL-PR·HYBRID-PR 설비 HIDS | [Smart-Farm-IDS](https://github.com/kadirileri/Smart-Farm-IDS) | [다운로드](https://raw.githubusercontent.com/kadirileri/Smart-Farm-IDS/main/Smart-Farm-IDS.csv) | `Smart-Farm-IDS.csv` |

## 1. NIDS — NF-ToN-IoT-v2

공식 소개에서 **NetFlow V2 → NF-ToN-IoT-v2**를 선택합니다. V1·V3나 NF-BoT-IoT-v2가 아닙니다. 위 UQ 링크는 현재 HTML 다운로드 포털로 응답하므로 CSV 직접 파일 주소처럼 사용하지 않습니다. 원본은 16,940,496개 플로우이며, 프로젝트에서는 Farm과 맞춘 13개 입력과 저장 전처리를 사용했습니다.

- [공식 소개](https://staff.itee.uq.edu.au/marius/NIDS_datasets/)
- [V2 다운로드 포털](https://rdm.uq.edu.au/files/a4ad7080-ef9c-11ed-a964-b70596e96ad5)
- [데이터 DOI](https://doi.org/10.48610/38a2d07)
- [관련 논문](https://doi.org/10.1007/s11036-021-01843-0)

## 2. NIDS — Farm-Flow

`farm-flow.zip`을 받습니다. Zenodo API 메타데이터와 다운로드 헤더에서 파일명과 크기 **500,991,597 bytes (약501MB)**를 확인했습니다. 우리는 이 원본 ZIP의 PCAP을 NFStream 6.6.0과 TCP 헤더 계산 코드로 다시 추출했습니다. 공개 가공 CSV를 열 이름만 바꾼 것이 아닙니다.

- [원본 배포 페이지](https://zenodo.org/records/10964648)
- [farm-flow.zip 직접 다운로드](https://zenodo.org/api/records/10964648/files/farm-flow.zip/content)
- [저자 PCAP 출처 안내](https://github.com/ipleiria-ciic/ia-iot-security/blob/master/Smart%20Farms/Captures/Datasets.md)
- [관련 논문](https://doi.org/10.1016/j.compeleceng.2024.109892)

재추출한 832,594개 플로우 중 `08_2022` 지정 구간은 추가 학습·검증, `09_2022`는 공통 시험, `10_2022`는 공격 전용 추가 진단입니다. **현재 Farm은 학습에도 사용합니다.** 과거의 “학습 미사용 외부 평가” 문구는 이전 단계의 설명입니다. 폴더명이 검증된 캘린더 월을 보증하지 않습니다.

## 3. E1 호스트 — ToN-IoT Linux process

필요한 파일은 **Train_Test_Linux_process.csv**입니다. 디스크·메모리·Windows·IoT 센서 CSV와 구분합니다. 공식 배포 안내와 실제 사용한 미러를 함께 제공합니다. 로컬에서는 미러임을 구분하려고 `Train_Test_Linux_process.mirror.csv`라는 이름으로 보관했습니다.

- [UNSW 공식 소개·다운로드 안내](https://research.unsw.edu.au/projects/toniot-datasets)
- [실제 확보한 공개 미러의 파일 페이지](https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets/blob/main/Train_Test_Linux_process.csv)
- [사용 미러 CSV 직접 다운로드](https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets/resolve/main/Train_Test_Linux_process.csv?download=true)
- [관련 논문](https://arxiv.org/abs/2010.08521)

확보본은 90,112행·16열이고 PID·CMD·label·type을 입력에서 제외한 12개 프로세스 지표를 사용했습니다. 미러는 공식 원본 배포처가 아니며 공식·팀 사용본과 바이트 동일성은 미확인입니다. 미러의 라이선스 표시를 공식 원본 조건의 대체 근거로 사용하지 않습니다.

## 4. E2 설비 — Smart-Farm-IDS

저자 저장소의 **Smart-Farm-IDS.csv**를 받습니다. 확보본은 172,800행·16열입니다. Timestamp·Class를 모델 피처에서 제외하고 센서11개·구동기3개를 사용했습니다.

- [저자 저장소](https://github.com/kadirileri/Smart-Farm-IDS)
- [CSV 파일 페이지](https://github.com/kadirileri/Smart-Farm-IDS/blob/main/Smart-Farm-IDS.csv)
- [CSV 직접 다운로드](https://raw.githubusercontent.com/kadirileri/Smart-Farm-IDS/main/Smart-Farm-IDS.csv)
- [관련 논문](https://doi.org/10.1177/18761364251359885)

기존 E2 LightGBM과 현재 HYBRID-PR의 정상 관계식은 같은 원본에서 개발했습니다. HYBRID-PR 때문에 별도의 원본 데이터셋이 추가된 것은 아닙니다. 배포처는 CC BY4.0을 안내합니다. 현재 사후 탐색 범위와 고장 혼동 한계는 [설비 모델 설명](../../HIDS/docs/E2_HYBRID.md)을 따릅니다.

## 내려받은 뒤 무엇을 확인하나

다운로드 원본을 바로 모든 모델에 넣는 것은 아닙니다. NIDS는 공통 피처 정합·단위·플래그 변환이 필요하고, E1/E2는 각 입력과 저장 전처리를 적용해야 합니다. 웹 시연만 하려면 원본 다운로드 없이 저장소에 포함된 브라우저 모델과 가상 로그로 실행할 수 있습니다.

- [원본 → 가공 → 용도와 분할](DATA_SOURCES.md)
- [NIDS 설명](../../NIDS/README.md) · [HIDS 설명](../../HIDS/README.md) · [WEB 실행](../../WEB/README.md)
- [출처·논문 전체 목록](REFERENCES.md)
- [링크 상태·확보본 체크섬 JSON](datasets/original_downloads.json)

2026-12-12 HTTP HEAD 확인에서 네 다운로드 링크가 200을 반환했습니다. UQ는 HTML 포털이고 나머지는 파일 응답입니다. 이는 전체 대용량 파일을 재다운로드하거나 원격 파일과 확보본의 해시를 대조했다는 뜻은 아닙니다. main 브랜치 링크의 파일은 향후 바뀔 수 있으므로 확보본의 체크섬·구조 검사 기록을 함께 확인합니다.

X-IIoTID·VAST·CIC SAR 등 이전 후보는 현재 서비스의 학습 원본이 아닙니다. 과거 조사 이력과 현재 원본 4종을 구분합니다. 가상 웹 로그도 원본 수집 데이터셋이나 성능 평가 자료가 아닙니다.
