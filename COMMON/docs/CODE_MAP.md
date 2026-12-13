# 코드 위치

| 영역 | 코드와 자료 | 읽는 순서 |
|---|---|---|
| NIDS | `NIDS/farm_adapted/runtime.py`, `NIDS/models/`, `NIDS/reports/` | NIDS README → 모델 설명 → 평가 결과 |
| HIDS | `HIDS/research/`, `HIDS/docs/`, `HIDS/reports/` | HIDS README → E1 호스트·E2 설비 설명 |
| WEB | `WEB/dist/`, `WEB/serve.py`, `WEB/tests/` | WEB README → 실행 → 로그·보고서 확인 |
| 공통 | `COMMON/backend/`, `COMMON/contracts/`, `COMMON/scripts/`, `COMMON/tests/` | 출력 계약 → 병렬 실행 → 검사 |
| 보존 자료 | `archive/` | 이전 연구를 확인할 때만 사용 |

웹 실행용 모델 자산은 `WEB/dist/model/`과 `WEB/dist/hids-models/`에 포함됩니다. Python NIDS 실행 모델은 `NIDS/models/`에 있습니다.

[주요 폴더 설명](FOLDER_INDEX.md) · [웹 실행 방법](../../WEB/README.md)

## 데이터에서 보고서까지 실제 코드

이 문서는 현재 실행 코드와 과거 가공·연구 코드를 구분해 읽는 지도입니다. 가공 스크립트를 전부 다시 돌려야 웹을 볼 수 있는 것은 아닙니다.

| 순서 | 위치 | 역할과 실행 조건 |
| --- | --- | --- |
| 1. 원본 확보 | [다운로드 안내](DATASET_DOWNLOADS.md) | NF CSV·Farm PCAP·Linux CSV·설비 CSV의 출처와 사용 파일 |
| 2. NF/Farm 가공 | [전처리 안내](../../NIDS/preprocessing/README.md) | NF/Farm 추출·정제 소스와 필요한 입력·실행 환경. 현재 모델 실행에는 재가공 불필요 |
| 3. A 원본 | [modelA](../../NIDS/models/modelA/README.md) | NF 비교 모델·저장 전처리·9개 참고 유형 분류·실행 코드 |
| 4. Farm 추가 학습 연구 | [experiment43_farm_transfer.py](../scripts/experiment43_farm_transfer.py) | Farm 단독·NF 무수정·NF→Farm 비교. 별도 원본·가공 데이터와 작업 공간이 필요한 역사적 실험 코드이며 이번 작업에서는 재학습하지 않음 |
| 5. 현재 NIDS 실행 | [runtime.py](../../NIDS/farm_adapted/runtime.py) | 고정 800트리 이진 모델·고정 기준과 A 참고 유형 적용 |
| 6. E1/E2 학습·추론 연구 | [HIDS 연구](../../HIDS/research/README.md) | 독립 모델과 REL-PR, 피처 EDA의 코드·노트북·실험 조건 |
| 7. 모델을 웹 형식으로 변환 | [NIDS 내보내기](../scripts/export_farm_adapted_nids.py), [HIDS 설명](../../HIDS/README.md) | 저장 모델을 JSON 트리·전처리로 변환. 웹 자산은 이미 포함 |
| 8. 웹 추론 | [hids-runtime.js](../../WEB/dist/hids-runtime.js), [WEB](../../WEB/README.md) | 브라우저에서 실제 저장 모델 실행, 입력 검사와 채널별 보류 유지 |
| 9. 병렬 실행·보고서 | [backend](../backend/README.md), [보고서 양식](../../WEB/dist/report-layout.js) | 개별 결과 보존·오류 격리·고정 양식 출력. 점수의 최종 합산 없음 |
| 10. 검사 | [공통 검사](../tests/), [웹 검사](../../WEB/tests/) | 출력 계약·입력 변환·모델 계산·병렬 결과·PDF 구성을 검사. 실제 농장 효과 시험은 아님 |

[최종 구현과 코드](FINAL_CODE.md) · [브랜치별 반영 내역](BRANCH_ARCHIVE.md)
