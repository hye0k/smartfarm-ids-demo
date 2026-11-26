## 2. 우리가 어떻게 사용했나

NIDS와 HIDS는 서로 다른 외부 원본에서 개발하고, X에서는 같은 사례의 두 관측을 읽는다. 공격 이름이 비슷하다는 이유로 서로 다른 원본의 행을 짝짓지 않는다.

| 용도 | 원본 | 제공 사례 수 | 허용하는 일 |
|---|---|---:|---|
| NIDS train / model_validation | ToN Zeek | 63,954 / 30,150 | 모델·전처리 학습 / 모델·설정·내부 앙상블 선택 |
| HIDS train / model_validation | CIC SAR | 37,472 / 8,621 | 같은 방식으로 HIDS 개발 |
| 공동 fusion_validation | X | 21,600짝 | 고정한 두 IDS의 가중치·최종 임계값만 선택 |
| 공동 test | X | 15,375짝 | 모든 선택이 끝난 전체 시스템 평가 |

ToN은 같은 IP 쌍의 기록이 개발 구간을 넘지 않도록 묶었다. 입력이 같으면서 정상/공격 정답이 충돌하는 패턴과 반복 입력도 제거했다. 원본 미러에 시각·실행 회차가 없어 완전한 회차 분리는 아니다. 모델 선택용에 Ransomware가 없고 Backdoor는 5행뿐이므로 모든 공격 유형을 충분히 검증했다고 주장하지 않는다.

CIC는 같은 프로그램 Hash를 하나의 개발 구간에만 둔다. Unknown 정답, 같은 Hash의 시각 중복, 불완전한 10초 구간을 제외했다. 같은 입력도 구간을 넘지 않게 했다.

X는 시각·호스트 자원 반복 관측을 묶고 대표 사례를 선택해 검증·시험으로 나눴다. NIDS13 또는 HIDS18 입력이 검증과 반복되는 시험 사례 6,225짝을 제외해 15,375짝이 남았다. 이 대표 선택·제거 때문에 원본 클래스 비율을 그대로 대표하지 않는다. 시험은 정상 11,339짝·공격 4,036짝이고 일부 유형은 없거나 매우 적다.

**짝이 있다는 것과 모든 피처가 유효하다는 것은 다르다.** 네트워크 필수 관측이 있는 사례는 검증 17,043 / 시험 12,690짝이다. 나머지 검증 4,557 / 시험 2,685짝은 NIDS가 invalid_input을 반환하고 최종 판단을 보류한다. 전체 사례를 빼고 성능을 부풀리지 말고 처리율·보류율을 함께 보고한다.

외부 ToN 학습 입력과 완전히 같은 X 입력은 검증 326행·시험 9행이며 HIDS는 0행이다. 출처가 다르다는 이유로 모든 시험 입력이 새롭다고 주장하지 않는다. X의 정답은 입력 파일에 섞지 않았다.

## 배포 폴더와 파일

로컬 현재 데이터는 smartfarm-ids-demo/data/external_x_v5에 있다. 원본을 다시 다운로드하지 않아도 역할별 개발 ZIP으로 시작할 수 있다. 새 v5만 사용하며 이전 NF 5개 입력 ZIP·모델·가중 정책과 섞지 않는다.

```text
data/external_x_v5/
  source_nids/                ToN 학습·모델 선택 표, manifest
  source_hids/                CIC 학습·모델 선택 표, manifest
  target_x/
    fusion_validation/
      inputs/nids.parquet     같은 사례의 네트워크 13개
      inputs/hids.parquet     같은 사례의 호스트 18개
      index.parquet           사례·관측 연결 정보; 모델 입력 아님
      ground_truth/truth.json 별도 평가 정답
      output_templates/       정해진 출력 형식의 빈 틀
    test/                     최종 시험: 같은 구조
```

source 폴더의 train_inputs.parquet / train_labels.parquet은 학습용, model_validation_inputs.parquet / model_validation_labels.parquet은 모델 선택용이다. row_id·pair_id는 연결 키이며 학습 피처에서 제외한다. 파일 순서를 믿고 붙이지 말고 ID 일치도 검사한다. manifest.json의 입력 순서·원본·파일 지문을 따른다.



## 4. 누가 어떤 데이터를 쓰나

| 담당 | 받을 ZIP·쓸 폴더 | 할 일·제출물 |
|---|---|---|
| A/B | external_v5_nids_development.zip → source_nids | ToN13으로 자유 모델 개발. 서비스 제외12 비교 가능. 모델·전처리·설정·외부 검증 결과·출처 기록 제출 |
| C/D | external_v5_hids_development.zip → source_hids | CIC SAR18로 자유 모델 개발. 같은 형식의 실행기·결과·출처 제출 |
| B/D 통합 | external_v5_x_fusion_validation.zip → target_x/fusion_validation | 두 IDS 방식 고정 후 같은 event_id의 두 점수를 생성하고 비중·임계값 선택 |
| B/D 최종 시험 | external_v5_x_final_test.zip → target_x/test | 모델·전처리·비중·기준 고정 후 시험. 단독·평균·OR·선택 정책을 같은 사례에서 비교 |
| A/C 검수 | 각자 원본/분할·결과표 | 입력 의미, 유형별 지원 수, 오류·누락·보류·희귀 유형을 점검 |

모델은 자유다. 같은 IDS의 두 담당자가 외부 model_validation에서 단일 모델 또는 내부 앙상블 하나를 고정한다. X 결과로 개별 모델을 고르거나 보정하지 않는다. 웹은 두 점수·가중치·최종 결과를 연결해 보여주며 자동 차단은 하지 않는다.
