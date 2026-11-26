# 데이터 — 외부 학습·X 공동 평가 v3

현재 프로토콜은 `external-train-x-eval-v3`다. 기존 `joint_ids_v2`와 `by_purpose`는 이전 X 내부 학습 설계의 보존 자료이며 현재 실험에 사용하지 않는다.

| 위치 | 원본 | 용도·실제 수 |
|---|---|---|
| external_x_v3/source_nids | NF-ToN-IoT-v2 | NIDS 학습 38,084 / 모델 선택 9,556 |
| HIDS 외부 개발 자료 | 미확정 | X 입력 정합 승인 전, 학습 자료 준비 미완료 |
| external_x_v3/target_x/fusion_validation | X-IIoTID | 고정 두 IDS의 비중·기준 선택 18,923짝 |
| external_x_v3/target_x/test | X-IIoTID | 고정 시스템 최종 시험 3,857짝 |

원본 CSV·Parquet·모델 가중치는 GitHub에 넣지 않는다. 팀 노션 자료실이나 작업 폴더의 `배포자료_외부학습_X검증_v3`에서 다음 파일을 받는다.

- external_v3_nids_development.zip: NF 개발 입력/정답과 v3 코드, A/B용. X 행 없음.
- external_v3_x_fusion_validation.zip: 같은 X 검증 사례의 두 입력·별도 정답, 모델 고정 후 사용.
- external_v3_x_final_test.zip: 같은 X 시험 사례의 두 입력·별도 정답, 정책 고정 후 사용.

개발 검사: `python -m cross_dataset.check_ready --data data/external_x_v3 --source-only --out source-check.json`. 공동 평가 검사에는 두 X ZIP도 같은 프로젝트 폴더에 복원한 뒤 `--source-only`를 뺀다. 검사가 성공해도 HIDS 매핑 미승인은 그대로 보고하므로 `fusion_ready`는 false다.

자세한 사용 경계는 [데이터 용도](../docs/DATA_USAGE.md), [원본·가공·현재 상태](../docs/DATA_SOURCES.md), [Contract](../docs/DEVELOPMENT_CONTRACT.md)를 따른다. X로 개별 모델·전처리·점수 보정을 학습하거나 모델을 고르지 않는다.
