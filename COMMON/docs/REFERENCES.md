# 원본 데이터 및 논문 출처

확인일: 2026-12-12. 원 논문의 수치는 우리 모델의 수치가 아닙니다. 원본 전체 파일을 GitHub에 중복 업로드하지 않고 공개 원본 URL과 가공·평가 근거를 제공합니다. 데이터 사용 시 각 배포처의 조건과 인용 안내를 따릅니다.

| 자료 | 배포처·원본 링크 | 관련 논문 | 현재 용도 |
| --- | --- | --- | --- |
| NF-ToN-IoT-v2 | [UQ 공식 소개](https://staff.itee.uq.edu.au/marius/NIDS_datasets/) · [데이터 DOI](https://doi.org/10.48610/38a2d07) · [V2 다운로드](https://rdm.uq.edu.au/files/a4ad7080-ef9c-11ed-a964-b70596e96ad5) | Sarhan, Layeghy & Portmann (2022), [Towards a Standard Feature Set for Network Intrusion Detection System Datasets](https://doi.org/10.1007/s11036-021-01843-0) | A NIDS 학습·검증·기존 시험 |
| Farm-Flow | [Zenodo 원본](https://zenodo.org/records/10964648) · [farm-flow.zip 다운로드](https://zenodo.org/api/records/10964648/files/farm-flow.zip/content) · [PCAP 설명](https://github.com/ipleiria-ciic/ia-iot-security/blob/master/Smart%20Farms/Captures/Datasets.md) | Ferreira et al. (2025), [Farm-flow dataset: Intrusion detection in smart agriculture based on network flows](https://doi.org/10.1016/j.compeleceng.2024.109892) | PCAP 재추출 후 현재 NIDS의 Farm 추가 학습·검증·시험 |
| ToN-IoT Linux process | [UNSW 공식](https://research.unsw.edu.au/projects/toniot-datasets) · [사용 CSV 공개 미러](https://huggingface.co/datasets/SilverDragon9/UNSW_TON-IoT_Train_Test_OS_Datasets/tree/main) | Moustafa, Ahmed & Ahmed (2020), [Data Analytics-enabled Intrusion Detection: Evaluations of ToN_IoT Linux Datasets](https://arxiv.org/abs/2010.08521) | E1 호스트 HIDS 학습·검증·시험 |
| Smart-Farm-IDS | [저자 GitHub·CSV](https://github.com/kadirileri/Smart-Farm-IDS) | Ileri (2025), [A hybrid feature selection method for anomaly detection using shallow and deep ANN classifiers in smart farming](https://doi.org/10.1177/18761364251359885) | E2 설비 HIDS 학습·검증·시험 |

Smart-Farm-IDS 배포처는 CC BY4.0을 안내합니다. E1은 공식 CSV에 직접 접근하지 못해 미러를 사용했으며 공식·팀 사용본과 바이트 동일성을 확인하지 못했습니다. NF V2를 V1/V3 또는 Bot-IoT와 혼동하지 않습니다. Farm 원본 공개 CSV와 우리가 PCAP에서 재추출한 표는 행 수·피처가 다릅니다.

## 원본 직접 다운로드

[다운로드 링크·파일명·용도 정리](DATASET_DOWNLOADS.md)에서 원본 4종을 확인합니다. E1은 실제 확보한 공개 미러, NF는 공식 V2 다운로드 포털, Farm은 원본 PCAP ZIP, E2는 저자 CSV입니다.

## 우리 근거 파일

- [NF 입력·분할 출처 색인](datasets/nids_sources.json), [방향·분할 점검](DIRECTION_FLOW_SPLIT_CHECK.md).
- [A 설정](../../NIDS/models/modelA/models/training_config.json), [A 시험 메타데이터](../../NIDS/models/modelA/evaluation/source_test/evaluation_metadata.json).
- [HIDS 원본 검사](../../HIDS/reports/20261208), [HIDS 분할·선택·시험](../../HIDS/reports/20261208_independent).
- [최종 웹 모델](../../WEB/dist/model/manifest.json), [호스트·설비 모델](../../WEB/dist/hids-models).

원본 수집 연구와 우리 재가공·실험·프로그램 구현을 구분하여 인용합니다. 우리 결과로 최초성·원 논문 대비 우월성·실제 농장 적용 효과를 주장하지 않습니다.
