> **연구 기록 (2026-12-04):** 아래 B·앙상블 실행/성능은 당시 연구 내용이다. 현재 서비스는 A 단독이며 [A 운영 안내](../MODEL.md)를 따른다. 기존 실험 수치는 변경하지 않았다.

이 폴더는 **프로젝트 기획·데이터·모델·결과를 설명하는 폴더**입니다.

**요약:** 최종 문서 목차에서 읽을 내용을 고릅니다. 연구 기록과 현재 구현을 구분합니다.

# B 및 유형 앙상블 연구 기록

**과제용 NIDS 모델 개발·내부 앙상블·실행기·공통 출력 검수는 완료했다.** 현재 구성으로 모델을 고정하고 NIDS·HIDS 병렬 통합 관측 시스템에 전달한다. 실제 스마트팜 서비스 검증이나 NIDS/HIDS 전체 통합이 끝났다는 뜻은 아니다.

## 최종 동작

1. 13개 플로우 입력의 이름·단위·누락·범위를 검사한다.
2. A가 정상·공격 점수를 계산한다. 기준은 A의 기존 **0.4964379668235779**다.
3. 공격인 행만 A·B 유형 분류기를 실행한다. 유형 이름 순서를 맞춰 **0.8×A 점수 + 0.2×B 점수**의 최댓값을 선택한다.
4. 기존 `output-fusion-v1`으로 점수·유형·처리 상태를 반환한다.

이진 점수에 80:20을 적용하지 않는다. B 단독의 기준 0.42와 유형 이름 보류 기준 0.85도 이 실행기에 적용하지 않는다. A·B 원 가중치는 보존하며 새 학습을 하지 않았다.

## 팀원이 받을 파일

[역할 B 노션](https://www.notion.so/41eb67a952c481f688f0e5e133dbf12f)의 최신 실행 묶음은 노트북과 모델 ZIP을 함께 제공한다. 묶음의 바깥 ZIP만 풀고 아래 두 파일을 사용한다.

| 파일 | 용도 |
| --- | --- |
| `B_단일파일_전체실행.ipynb` | 코랩에서 모두 실행. 코드 셀 7개, 재학습 없음 |
| `B_MLP_data.zip` | 모델·전처리·NF 개발 표본. 압축 해제하지 않고 노트북 실행 중 선택 |
| `B_실험결과_통합.ipynb` | 로컬의 01~42회차 결과·설정·해석. 학습 코드 제외 |
| `README.md` | 로컬 실행 안내 |

GitHub의 [동일 실행 노트북](../../../archive/legacy_code/team_ids/notebooks/B_type_ensemble_run.ipynb), [통합 결과](../../../archive/legacy_code/team_ids/notebooks/B_experiment_results.ipynb), [상세 실험·CLI 설명](ENSEMBLE_20261130.md)을 참고한다. 원본·행별 예측·모델 ZIP은 GitHub에 올리지 않는다.

## 로컬·웹 연결용 실행

프로젝트 최상위에서 다음 명령을 사용한다. `cases.jsonl`은 `shared-case-v1` 사례이며 `observations.nids`에 프로필 `nids-nf-farm-ip13-v1`과 13개 입력을 둔다. 결과가 이미 있는 파일은 덮어쓰지 않는다.

```powershell
python -m NIDS.b_role.type_ensemble --package ../NIDS_B_실험/B_MLP_data.zip --cases cases.jsonl --evaluation-id demo-01 --split demo --out predictions.json --diagnostics-out diagnostics.json
```

출력의 `attack_score`는 A의 연속 점수다. 정상에서는 `attack_type=null`, 공격에서는 추정 유형 이름을 반환한다. `invalid_input`, `unavailable`, `error` 상태에서는 점수·유형 모두 null이다. 유형 확률은 실제 사고 확률로 보정된 값이 아니다.

## 외부 CSV·JSON 연결

노트북의 **3-1 외부 입력 변환**에서 `RUN_EXTERNAL=True`로 켠다. 컬럼 이름은 `COLUMN_MAP`, 단위는 `INPUT_UNITS`로 명시하며, 나머지 CSV 단위가 맞는지 확인하고 `CONFIRM_CSV_UNITS=True`로 설정한다. 프로토콜 이름을 번호로, 방향별 지속시간 초를 밀리초로 변환할 수 있다. 원본·추출 방향의 의미를 자동 검증하거나 없는 관측을 생성하지 않는다.

이미 13개 이름·의미·단위가 맞는 CSV는 다음처럼 실행한다. 이름이나 단위가 다르면 JSON 설정 파일을 `--column-map mapping.json --units units.json`으로 추가한다.

```powershell
python -m NIDS.b_role.type_ensemble --package ../NIDS_B_실험/B_MLP_data.zip --input traffic.csv --confirm-csv-units --evaluation-id preview-01 --out predictions.json --diagnostics-out conversion.json
```

`--input`은 CSV·shared-case JSON/JSONL을 읽는다. 기존 `--cases` JSONL 실행도 유지한다. 결과에는 처리하지 못한 행과 부족한 필드를 남긴다. X 계열 자료에서 8개 필수 관측이 없다면 변환만으로 보완되지 않는다. 모델·가중치는 변경하지 않았다.

## 확인한 결과

기존 NF 시험 9,286행에서 정상+공격 9종 정확도 **87.29%**, Weighted-F1 **87.15%**, 10종 Macro-F1 **62.72%**, 정확한 공격 유형 **6,328건**이다. A 단독보다 정확한 유형은 22건 늘었고 전체 정확도·Weighted-F1은 소폭 높아졌다. Macro-F1은 62.79→62.72%로 소폭 낮아 모든 유형의 균형 성능 향상을 주장하지 않는다.

A의 이진 공격 재현율 **98.60%**, FAR **8.59%**는 그대로다. 모델 복원 전후와 기존 연구 코드의 점수·이진 판단·유형을 대조했고, 35개 관련 테스트 및 공통 출력·손상 ZIP 거부·CLI 검수를 통과했다. 별도 폴더의 새 Jupyter 커널에서 노트북 7개 코드 셀을 모두 실행했다. 실제 Google Colab 서버에서 직접 검증한 것은 아니다.

## 완료와 남은 일

| 단계 | 상태 |
| --- | --- |
| A·B 개별 모델 보존, 80:20 유형 결합 | 완료 |
| 입력 검사·정상 게이트·오류 처리·모델 복원 | 완료 |
| CLI·휴대형 노트북·공통 출력 검수 | 완료 |
| 기존 NF 검증·시험 결과 재현, 실험 통합 | 완료 |
| 팀원의 실제 코랩 계정에서 1회 실행 | 인계 후 확인 |
| 웹사이트의 실제 분석 호출 연결 | 남음 |
| HIDS 실행기와 병렬 호출·개별 결과 표시 검수 | HIDS 전달 후 확인 |
| 새 독립 자료·실제 농장 운영 검증 | 남음 |

따라서 **NIDS 모델링은 마무리하고 통합 단계로 넘어갈 수 있다.** 같은 시험으로 추가 튜닝하지 않는다. 필요 피처가 없는 통합 자료를 0으로 채우지 않으며, NIDS의 새 시스템 식별자와 개별 기준을 병렬 실행 설정에 연결한다. NIDS/HIDS 가중 최종 판정은 현재 범위에서 제외한다. Farm 방향·플로우 분할의 동등성, 시나리오 라벨의 한계는 유지된다. 이진 Farm 재현율 38.00%라는 A의 외부 평가 한계도 유형 결합으로 해결되지 않았다.

B 단독 학습·유형 보류 분석을 다시 볼 때는 기존 `NIDS/b_role/inference.py`, [보존된 학습 코드](../../../archive/legacy_code/team_ids/notebooks/B_MLP_v7_two_stage_final.ipynb), 통합 실험 결과를 사용한다. 현재 최종 NIDS 실행 경로와 구분한다.
