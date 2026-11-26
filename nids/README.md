> 이전 프로토콜 보관 경로입니다. 현재 주 실험은 [joint_ids/README](../joint_ids/README.md)의 공통 v2를 사용합니다. 아래 파일·모델·명령은 새 실험에 섞지 않습니다.

# NIDS NF → Farm 학습 준비 패키지

현재 실행 파일 위치는 [전체 코드 지도](../docs/CODE_MAP.md), Colab 학습은 [준비·실행 안내](../docs/COLAB_GUIDE.md)를 따른다. 아래 2026-11-21 내용은 데이터 준비 당시 기술 검증 기록이다. 이후 B의 PyTorch MLP 개인 학습/개선은 완료했고 최종 test/Farm은 아직이다. B는 notebooks/NIDS_MLP_PyTorch_B.ipynb와 scripts/train_pytorch_mlp.py를 사용한다.

**2026-11-21: 기술 연결 검증 완료. 최종 본학습·연구 성능 평가는 미실시.**

현재 사용 프로필: `nids-nf-farm-ip13-v1`. 이전 31개 nProbe 후보와 이전 5개 공통 피처 패키지는 이번 NIDS 학습에 사용하지 않습니다. 원본 데이터·기존 결과는 삭제하지 않았습니다.

## 준비된 데이터

| 데이터 | 행 수 | 역할 |
|---|---:|---|
| `data/ip13/nf_train.parquet` | 200,000 | NF 10클래스 학습 |
| `data/ip13/nf_validation.parquet` | 40,000 | NF 검증 |
| `data/ip13/nf_test.parquet` | 39,990 | NF 시험; 정제 후 겹친 입력 10행 제외 |
| `data/ip13/farm_external.parquet` | 832,594 | Farm 외부 이진 시나리오 평가 |

Farm은 정상 5,840행, 공격 시나리오 826,754행입니다. 원본 캡처 22개만 사용했습니다. 5초 분할본 6,960개는 함께 넣지 않았고, ARP Spoofing 원본 3개는 IPv4 NetFlow 주평가에서 제외했습니다. 재추출한 플로우 개수는 기존 Farm CSV의 개수와 다릅니다.

## 실제로 검증한 것

- 알려진 TCP·UDP 패킷으로 IP 바이트·패킷 수, 방향별 ms 지속시간, 길이 최댓값, TCP 플래그 OR, raw TCP window 최댓값 확인.
- Farm 22개 원본의 SHA256·결과 파일 해시, IPv4 패킷 총계 일치, TCP 헤더 해석 오류 0.
- 전처리 후 NF 분할 사이 같은 13개 입력 지문이 겹치지 않음. 64-bit hash 충돌 가능성이 수학적으로 0이라는 뜻은 아님.
- 각 320행의 작은 NF 학습으로 RF/XGBoost/MLP를 한 번씩 실행하고, 실제 Farm 832,594행 전부에서 유한한 클래스 확률 출력 확인.
- 실제 Farm 8개 시나리오의 입력·출력이 웹 계약 JSON을 통과. 컬럼 누락은 invalid_input으로 반환.

**이 점검용 작은 모델의 정확도를 최종 모델 성능으로 사용하지 않습니다.** MLP 3회 반복의 미수렴 경고는 의도적으로 제한한 기술 검사에서 기록했습니다. 본학습에서도 경고가 나면 원인·설정을 기록하고 검증 자료로 판단합니다.

## 공통 피처 13개

`PROTOCOL`, `IN_BYTES`, `IN_PKTS`, `OUT_BYTES`, `OUT_PKTS`, `DURATION_IN`, `DURATION_OUT`, `MAX_IP_PKT_LEN`, `TCP_FLAGS`, `CLIENT_TCP_FLAGS`, `SERVER_TCP_FLAGS`, `TCP_WIN_MAX_IN`, `TCP_WIN_MAX_OUT`.

최소 패킷 길이는 NF 학습 표본에서 0이 89,858행이고 다중 패킷에서도 0이 있어 제외했습니다. 바이트 수가 `20 × 패킷 수`보다 작은 값은 결측으로 표시합니다. NF train 450행·validation 80행·test 10행에서 해당 현상이 있었습니다. 없는 컬럼을 0으로 채우지 않습니다. 대치·스케일·범주 인코딩은 NF train에서만 학습합니다.

## 실행

Python 3.12에서 `pip install -r requirements.txt` 후 다음을 실행합니다. 데이터 파일을 동일 폴더 구조로 확보하세요.

```powershell
python scripts/check_ready.py
python scripts/train_ip13.py --model rf --run-id nids-a-rf-01
python scripts/train_ip13.py --model xgb --run-id nids-b-xgb-01
```

MLP는 `--model mlp`입니다. 개인별로 담당 모델 하나를 실행하세요. 본학습을 우리가 대신 진행한 상태가 아닙니다. 각 실행은 파이프라인·manifest·해당 피처 계약·분할별 예측·성능을 새 runs 폴더에 저장합니다. 기존 runs를 덮어쓰지 않습니다.

기본 학습 명령은 validation만 출력하고 시험·Farm 점수를 열지 않습니다. 네 모델과 규칙을 잠근 뒤 저장된 모델을 별도 공통 평가기로 시험합니다. Farm 결과로 모델·임계값을 다시 고르지 않습니다. `--profile no_duration`은 11개 피처 민감도 분석이며 이 조건의 입력 지문 중복을 다시 제외하고 별도 프로필로 저장합니다.

NIDS/HIDS 공통 웹 계약에 연결할 때는 `scripts/prediction_adapter.py`의 `NIDSAdapter`를 사용합니다. 자신의 `pipeline.joblib`, `manifest.json`, 해당 run의 `feature_contract.json`을 전달하세요. 서버는 manifest와 artifact 해시를 확인하고 신뢰한 팀 모델만 로딩해야 합니다. 이 어댑터는 NIDS 결과만 내며 고장은 null입니다.

## 연구 해석에 남는 한계

1. NF 원본 nProbe 버전·설정이 없어 NFStream과 **완전히 같은 추출**은 인증할 수 없습니다. 이 자료는 의미를 맞춘 비교용 proxy이고, 추출기·분할·환경 차이가 섞입니다.
2. Farm DURATION_IN의 약 43.72%가 NF 학습 표본 범위를 벗어납니다. 13피처 결과와 시간 제외 11피처 조건을 함께 해석해야 합니다. 이 차이를 공격 특성이라고 단정하지 않습니다.
3. Farm 정답은 폴더 기반 캡처 시나리오 라벨이며 모든 개별 플로우가 악성이라고 확인한 정답이 아닙니다. 공격 캡처에도 배경 정상 통신이 있을 수 있습니다.
4. NF와 Farm 공격 유형은 일대일 대응시키지 않습니다. 외부 주평가는 이진 탐지이며 모델이 낸 NF 공격 유형은 예측으로만 표시합니다.
5. Farm 정상 캡처는 2개뿐이고, 10월에는 정상 자료가 없습니다. 10월 FAR·이진 Macro-F1은 null입니다. 플로우 수가 독립된 사건 수와 같지 않습니다.
6. Farm 77,789행은 source train과 같은 13입력 지문이고 754,805행은 미관측 지문입니다. 전체와 미관측 입력을 따로 평가합니다. source 내부에도 반복·상충 라벨 입력이 남습니다.
7. 이것만으로 센서 고장, 실제 농장 피해, HIDS 결합 효과, 실시간 대응 효과를 검증하지 않습니다.

## 근거 문서

- [NF 공식 데이터 소개](https://staff.itee.uq.edu.au/marius/NIDS_datasets/)
- [NFStream API·accounting_mode·시간 정의](https://www.nfstream.org/docs/api)
- [Farm-Flow 배포](https://zenodo.org/records/10964648)
- [Farm 원저자 처리 스크립트](https://github.com/ipleiria-ciic/ia-iot-security/tree/master/Smart%20Farms/Scripts)

`reports/transfer_verification.json`, `reports/web_contract_verification.json`, `reports/ip13_preparation.json`이 실제 실행 증거입니다. 스크립트의 경로·캡처 정보는 로컬 provenance이며 외부 공개용 로그에는 실제 IP·원본 경로를 담지 않습니다. 데이터·실행 파일·상용 nProbe 도구는 GitHub에 업로드하지 않습니다.
