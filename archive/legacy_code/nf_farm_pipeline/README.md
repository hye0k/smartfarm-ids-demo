# NF·Farm 초기 추출·정제 코드 보존본

이 폴더는 NF-ToN-IoT-v2와 Farm-Flow 원본을 공통 입력으로 준비했던 실제 스크립트와 처리 기록을 보존한 폴더입니다. 가공 방법을 확인하기 위한 자료이며, 현재 웹 실행에 필요하지 않습니다. 데이터를 새로 처리하거나 학습하지 않고 기존 코드를 복원했습니다.

## 어떤 순서로 만들어졌나

| 단계 | 코드 | 하는 일 |
| --- | --- | --- |
| NF 원본 복구 | `scripts/prepare_nf.py` | 이전에 정한 원본 행 ID에서 NF 피처를 읽고 잘못된 수치를 결측으로 표시 |
| Farm 캡처 확인 | `scripts/build_manifest.py`, `reports/farm_capture_manifest.csv` | PCAP별 시나리오·월·사용 여부를 기록 |
| Farm PCAP 추출 | `scripts/free_extractor.py`, `scripts/export_farm_free.py` | NFStream과 TCP 헤더 분석으로 방향별 패킷·바이트·시간·플래그·윈도 크기를 추출 |
| 공통 입력 확정 | `scripts/lock_profile.py` | 호환 근거가 부족한 최소 패킷 길이 등을 제외해 13개 입력으로 정리 |
| 팀 배포본 정제 | `historical_workspace/prepare_team_v7.py` | 유한 수치·중복·충돌 처리 후 입력과 정답 파일을 분리 |
| 재추출 검토 | `historical_workspace/reextract_nf_farm_review.py` | 원본 PCAP 재추출 값과 저장된 Farm 값·시간을 대조 |

`reports/`는 당시 처리 근거이고 `config/`는 당시 명세입니다. `feature_contract_nprobe_candidate_archived.json`은 폐기한 nProbe 후보 명세이며 현재 계약으로 사용하지 않습니다. 현재 입력 검사는 [NIDS 모델 문서](../../../NIDS/docs/MODEL.md)와 [코드 안내](../../../NIDS/preprocessing/README.md)를 따릅니다.

## 실행 환경과 한계

- 원본 NF CSV, Farm PCAP, 당시 분할 메타데이터·가공 parquet는 이 작은 소스 보존본에 포함하지 않습니다. [원본 다운로드](../../../COMMON/docs/DATASET_DOWNLOADS.md)와 각 스크립트 경로를 먼저 확인해야 합니다.
- 원래 스크립트는 작업 공간 상대 경로를 사용합니다. `주제2/`, `스마트팜_데이터/`, `team_ids/`, `cross_dataset/` 등 옛 경로가 남아 있습니다. **현재 저장소에서 일괄 실행하지 마세요.** 당시 환경과 입력을 복원하거나 경로를 지정하도록 수정한 후 별도 출력 폴더에서 재현해야 합니다.
- PCAP 추출은 NFStream 6.6.0·dpkt와 Windows Npcap 환경을 사용했습니다. nProbe와 방향 결정·플로우 종료 기준이 완전히 같다는 보장은 없습니다.
- `prepare_nf.py`의 nProbe 설명은 초기 후보 단계 설명입니다. 최종 Farm 추출은 `export_farm_free.py`의 NFStream 경로였습니다.
- `prepare_team_v7.py`의 NF 충돌 제거는 학습·검증·시험 정답을 함께 참조합니다. 파일 안의 “Source-only cleaning” 주석은 시험과 독립된 정제를 뜻하지 않습니다. 이 평가 한계를 그대로 공개합니다.
- `train_ip13.py`는 초기 공통 피처 검토용 RF·XGBoost·MLP 학습기입니다. **원본 A 500트리 모델의 최초 학습 코드가 아닙니다.**
- 예전 X/HIDS·가중 결합을 준비하는 코드가 들어 있어도 현재 적용 범위는 아닙니다. 현 서비스는 세 IDS의 개별 결과를 병렬 표시합니다.

원본 코드는 바이트를 보존했고, 복원 출처와 SHA-256은 [복원 기록](../../../COMMON/reports/repository/20261213_branch_review/restored_sources.json)에 남겼습니다. 소스 복원은 현재 모델·데이터·시험 분할을 변경하지 않습니다.
