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
