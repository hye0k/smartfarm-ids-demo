# 시작 안내

자료실의 v7 ZIP을 담당 용도별로 받는다. 참고 학습 코랩은 team_ids/notebooks/IDS_start.ipynb이며 RF·XGBoost·PyTorch MLP 중 예제를 선택할 수 있다. HIDS 팀은 이 예제를 사용하지 않아도 공통 출력만 맞추면 된다.

NIDS는 nids_development, Farm은 nids_farm_external, HIDS 참고는 hids_optional 폴더다. X 통합 예약 자료는 개별 개발에 사용하지 않는다. 모델과 저장 전처리·입력 설명을 전달한 뒤 변환 검수에 협력한다. 자세한 사용은 DATA_SOURCES, DEVELOPMENT_CONTRACT, ROLE_ASSIGNMENTS를 따른다.

# 개발 Contract — 출력 중심 통합 v7

NIDS와 HIDS의 입력 열·피처 수·모델 구조·프레임워크·모델 저장 형식은 서로 같을 필요가 없다. 특히 HIDS에 18개 피처, CIC 데이터, joblib 또는 특정 학습 코드를 강제하지 않는다. HIDS는 팀이 선택한 방법으로 개발하고 아래 공통 출력을 반환한다. 변환기 구현에 필요한 입력 설명과 실행 방법은 별도로 전달한다.

## 공통 출력

배치 형식은 `contracts/ids_output.schema.json`의 output-fusion-v1을 따른다. 각 배치에는 evaluation_id, split, modality, system_sha256과 records가 있다. records의 각 항목은 다음과 같다.

```json
{"event_id":"xjoint:3","observation_id":"xh:3","status":"ok","attack_score":0.82,"attack_type":null}
```

| 항목 | 규칙 |
|---|---|
| event_id | 같은 원본 사례는 양쪽 IDS가 같은 ID로 반환한다. 순서 대신 ID로 합친다 |
| observation_id | 해당 네트워크/호스트 관측의 ID. 통합 정답표와 같아야 한다 |
| status | ok / unavailable / invalid_input / error |
| attack_score | 0~1, 클수록 공격 의심. 정상/공격 이진 모델은 P(공격), 다중분류는 1-P(정상) 등 정의를 고정한다 |
| attack_type | 지원하고 검증한 경우만 이름을 반환한다. 지원하지 않거나 고장 유형이면 null |

ok 이외에는 점수와 유형이 null이다. 일부 실패 행도 삭제하지 않고 반환한다. 고장 점수를 공격 점수로 취급하지 않는다. 점수는 자동으로 보정된 실제 사고 확률을 뜻하지 않는다. 내부 점수 보정이 필요하면 개별 모델용 검증 데이터에서 마친다.

## 인계와 변환

팀은 IDS 실행 파일/서비스·실행 방법·점수 의미·원본 출처·개별 학습/검증 이력을 전달한다. 입력의 이름·순서·단위·관측 대상·시간 구간·필수 항목·결측 정책도 설명한다. HIDS에 공통 입력 JSON이나 공통 모델 형식을 강제하는 것은 아니다. 최종 변환기는 이 설명을 보고 원본을 해당 IDS 입력으로 바꾼다.

모델·저장 전처리·점수 함수·변환기를 묶은 system_sha256을 고정한다. 통합 검수는 실제 필수 피처 공급률, 시간/호스트 연결 근거, 누락·오류 처리, 대상 데이터의 학습 미사용을 확인한다. 출력 모양이 맞아도 없는 관측을 임의로 만들어 점수를 내면 통합 검수 실패다.

## 가중치와 최종 판단

`S = w × NIDS점수 + (1-w) × HIDS점수`. `S >= t`면 공격, 나머지는 정상이다. 어느 한쪽이라도 입력/실행 실패면 판단 보류하며 남은 점수를 임의로 재가중하지 않는다.

원본 통합 자료를 fusion_validation과 test로 미리 분리한다. 모델과 변환기를 고정한 뒤 fusion_validation에서만 w와 t를 고르고 test는 마지막 한 번 평가한다. test로 최종 비중을 조정하지 않는다. 현재 구현 후보는 w=0/0.25/0.5/0.75/1, t=0.3/0.5/0.7이다. Macro-F1을 우선하고 FAR·공격 재현율로 동률을 정리한다. 한 IDS만 사용하는 w=0/1도 비교 기준이다.

실행은 `python -m team_ids.fusion select ...` 후 `test ... --policy ...`다. 양쪽 공통 출력과 실제 입력 변환 승인 기록만 받으며 HIDS 내부 모델을 불러오지 않는다. 필수 피처 부재·미검수 변환·합성 사례는 가중치 최적화에 사용하지 못한다. 같은 사례 범위에서 단독 IDS·동일 비중·선택 비중·OR 참고값을 비교하고 처리 가능 비율도 보고한다.
