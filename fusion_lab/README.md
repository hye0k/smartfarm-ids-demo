# B 개인 보조 실험 — 같은 X-IIoTID 행의 두 관측

기존 NF/Farm NIDS와 X-HIDS 팀 작업은 유지한다. **현재 NF13 모델을 그대로 검증할 새 자료를 만든 것이 아니다.** X 원본의 네트워크26으로 별도 NIDS를 학습하여 같은 행의 host30 결과와 결합하는 보조 실험용이다. 공통 기획·C/D의 모델 선택을 변경하지 않는다.

## 찾은 자료와 판단

| 후보 | 확인한 자료 | 이번 판단 |
|---|---|---|
| X-IIoTID | 저자 저장소의 논문 III.E·Algorithm 2, 같은 행의 network/host, 저자명 Kaggle 원본 CSV | 확보·재구성·구조 검증 완료. 가장 적은 변경으로 두 관측 결합을 시험할 후보 |
| 원본 ToN-IoT | UNSW가 PCAP·Linux/Windows·공격 시각 자료의 병행 수집을 명시 | 대안. 원본 장비·시간창 매칭과 별도 host 프로필 필요. 이번에 확보·정합 완료한 자료 아님 |
| CICAPT-IIoT2024 | UNB가 네트워크 PCAP·호스트 provenance·공격 PID/시각 제공을 명시 | 대안. 현재 host30 대신 프로세스 그래프 특징 필요. 다운로드 양식·서버 오류가 있어 미확보 |

- [X 저자 저장소와 논문](https://github.com/Alhawawreh/X-IIoTID)
- [저자명 Kaggle 배포본](https://www.kaggle.com/datasets/munaalhawawreh/xiiotid-iiot-intrusion-dataset)
- [UNSW ToN-IoT](https://research.unsw.edu.au/projects/toniot-datasets)
- [UNB CICAPT-IIoT2024](https://www.unb.ca/cic/datasets/iiot-dataset-2024.html)

저자 논문은 네트워크 연결과 호스트 로그/자원을 결합하는 절차를 설명하며 자원 지표의 시간창은 10초이다. 따라서 동일 CSV 행을 두 피처 집합으로 투영하면 공격 이름을 보고 다른 행을 임의 결합할 필요가 없다. 원본 로그부터 이 시간 동기화를 독립적으로 재현한 것은 아니며 **배포자가 만든 상관관계에 의존한 benchmark**이다. 전용 원본 PCAP·호스트 로그가 없는 만큼 현장 정확한 사건 단위 일치까지 증명하지 않는다.

원본 820,834행·68열의 SHA-256은 `7b9290057ee42e784da3c0d84b781815502c9205c74175c96374e71a5ffd98a0`. 새로 받은 저자명 Kaggle CSV가 기존 연구용 미러와 바이트 단위로 일치했다. 원저자 저장소의 구 CloudStor 링크에 있는 배포본까지 직접 인증한 것은 아니다.

## 만든 파일

원본과 준비 결과는 GitHub에 올리지 않는다. 로컬 `스마트팜_데이터/paired_fusion_sources/x_native_pairs_v1`에 각 구간별 파일 3개를 둔다.

- `*_network.parquet`: pair_id와 네트워크 피처26. 별도 X-network 모델의 입력.
- `*_host.parquet`: 같은 순서의 pair_id와 기존 host30. 값이 현재 HIDS 준비 자료와 일치함을 검사했다.
- `*_index.parquet`: pair_id·출처 행 번호·두 관측 ID·정답·분할/점검 정보. **모델 입력으로 넣지 않는다.**
- `manifest.json`: 원본/파일 해시·피처·정합 근거·정리 규칙·지원 범위.

두 피처 집합은 겹치지 않는다. 라벨3개, IP/포트, Date/Timestamp와 기존 IDS의 alert3개는 모델 입력에서 제외했다. 논문의 전체 복제·NF13 이름으로 변환·누락 피처 조작을 하지 않는다. 숫자의 결측은 유지하며 imputer/인코더/스케일러는 학습 자료에서만 맞춘다.

## 분할과 반복 제거

기존 HIDS row_id에서 원본 행을 찾아 대응시켰다. 기존 파일은 변경하지 않았다.

| 보조 구간 | 원래 HIDS 구간 | 목적 | 짝 수 | 정상 | 공격 |
|---|---|---|---:|---:|---:|
| train | train | 별도 X-network 학습; 기존 HIDS fit 자료와 같음 | 200,000 | 85,219 | 114,781 |
| model_validation | validation | 별도 모델 선택 | 3,376 | 2,925 | 451 |
| fusion_validation | integration_check | 모델 고정 후 가중치/임계값 선택 | 1,468 | 1,275 | 193 |
| test | test | 정책 고정 후 독립 평가 | 7,144 | 5,174 | 1,970 |

학습 구간은 기존 200,000행을 보존했다. 이후 구간은 앞의 모든 원래 pool과 겹치는 명목10초 버킷·host 자원24 해시·network26 입력 해시를 제외한다. 검증/시험에서는 각 키당 원본 행 번호가 가장 작은 대표를 남긴다. 선택에 라벨·모델 점수는 사용하지 않는다. 원래 같은 호스트 창에 여러 흐름이 있으므로 이를 독립 사건인 것처럼 중복 집계하지 않기 위한 보수적인 규칙이다.

전 구간에서 위 세 키의 교집합은 0이다. 다만 이는 완전한 호스트 분리·공격 실행 회차 분리를 증명하지 않는다. 원본 시각 품질 문제와 실행 ID 부재는 남는다. flow 전체에 대한 평가와도 표본 가중치가 다르다.

**범위 제한:** fusion_validation의 공격은 False_data_injection 114, TCP Relay 59, fuzzing 20뿐이다. test에는 이 중 및 다른 11개 공격 유형이 있지만 RDOS·Generic_scanning 등은 없다. 따라서 이 자료로 DDoS/Scanning을 포함한 모든 유형에 최적인 정책을 골랐다고 하지 않는다. 결합 가중치의 유형 이동 민감도와 미지원 범위를 함께 보고해야 한다.

## 다음 실행 순서

1. X-network26 전용 모델을 새 ID로 학습한다. 기존 NF/Farm 모델 성능과 구분한다.
2. HIDS는 host30·학습200,000행·정상/유형 체계를 맞춘 모델을 사용한다. fusion_validation/test를 학습·선택에 사용하지 않았다는 실행 기록을 확인한다. HIDS가 VAST라면 이 자료를 그대로 쓸 수 없다.
3. 각 분할의 pair_id 순서로 두 IDS 점수를 반환한다. 정확한 ID 교집합으로 연결하고 누락·오류는 따로 기록한다. 라벨이 같은 다른 행끼리 연결하지 않는다.
4. fusion_validation에서만 기존 선택 도구로 가중치/임계값을 고른다. `split`은 모델 점수 묶음에서 validation으로 표시하되 원래 partition=fusion_validation도 보존한다.
5. test에서 고정 정책과 NIDS·HIDS·OR를 비교한다. 현재는 데이터 준비만 했으며 실제 모델 성능·최적 가중치를 계산하지 않았다.

준비/검사 명령은 프로젝트 최상위에서 실행한다. 출력 경로는 새 폴더/파일을 사용한다.

```powershell
python -m fusion_lab.prepare_x_native_pairs --source "원본 CSV 경로" --out "새 데이터 폴더"
python -m fusion_lab.check_x_native_pairs --data "데이터 폴더" --out "새 검사결과.json"
```

이는 고장·공격+고장을 검증하는 데이터가 아니며, 산업용 게이트웨이 벤치마크 결과를 스마트팜 현장 성능으로 확대하지 않는다. 같은 원본의 네트워크/호스트 정보가 상호 보완하는지 시험할 수 있는 **별도 보조 연구 경로**를 확보한 것이다.
