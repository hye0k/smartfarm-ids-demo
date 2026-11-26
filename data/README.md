# 데이터 용도별 구분

| 구간 | 준비된 X 사례 수 | 용도 | 이용자 | 금지 사항 |
|---|---:|---|---|---|
| train | 25,987 | 각 IDS 모델·전처리·점수 변환 학습 | A/B/C/D | 검증·시험으로 fit |
| model_validation | 4,556 | 각 IDS 모델/설정/내부 앙상블 선택 | A/B/C/D | 최종 성능으로 발표 |
| fusion_validation | 2,887 | 고정된 두 IDS를 동일 사례에 실행, 비중/임계값 선택 | 통합 담당자 | 개별 모델 재튜닝 |
| test | 4,416 | 고정 모델·비중·임계값의 최종 평가 | 통합 담당자 | 결과 보고 비중·모델 선택 |

`data/by_purpose/01_train`, `02_model_validation`, `03_fusion_validation`, `04_test`에 실제 파일을 나눠 둔다. 각 폴더 inputs/nids.parquet, inputs/hids.parquet가 같은 pair_id를 가진다. 둘 다 정답 열이 없다. 학습/모델 선택의 labels.parquet와 공동 평가의 ground_truth/truth.json은 입력과 분리한다. 공동 평가에는 output_templates/nids.json·hids.json도 제공한다. 템플릿은 unavailable/null이며 실제 예측 결과가 아니다.

배포 ZIP도 모델개발용(학습+모델선택), 가중치검증용, 최종시험용으로 나눈다. 모델개발용에는 fusion_validation/test 입력과 정답이 없다. 가중치검증용과 최종시험용은 통합 담당자가 보관한다. 파일 배포 분리이지 보안 접근제어 시스템은 아니다.

호환 학습 입구용 `data/joint_ids_v2`는 선택 가능한 참조 데이터 형식이다. 네트워크 network26·호스트 host30은 준비된 입력 예시이며 HIDS의 의무 피처가 아니다. 자체 HIDS가 이 공동 평가 입력을 처리할 수 있는지 먼저 확인한다. 다른 시뮬레이터로 학습한 HIDS를 의미가 다른 X 피처에 바로 적용할 수 있다고 가정하지 않는다.

원본: X-IIoTID 820,834행·68열. 저자 저장소 https://github.com/Alhawawreh/X-IIoTID, 저자명 Kaggle 배포 https://www.kaggle.com/datasets/munaalhawawreh/xiiotid-iiot-intrusion-dataset . SHA256 7b9290057ee42e784da3c0d84b781815502c9205c74175c96374e71a5ffd98a0. 같은 배포 행의 두 관측이며 원본 로그 동기화를 독립 재검증한 것은 아니다.

원본 전체에서 유효 호스트 자원/시각 확인, 명목10초 창·동일 자원24 벡터의 연결 그룹, 라벨 비의존 대표 선택, 그룹 단위 분할, 구간 간 반복 네트워크 입력 제거를 거쳤다. 구간 사이 pair_id·그룹·명목 시간창·자원 해시·네트워크 해시 중복은0이다. 완전한 호스트/공격 회차 분리의 증명은 아니다.

학습 클래스18(정상+17공격), 보류 구간은 정상+13공격의 support다. Fake_notification은 유효 자원 부족으로 제외, BruteForce/RDOS/Scanning_vulnerability/crypto-ransomware는 train-only. MiTM은 시험 표본이 매우 작다. 모든 유형의 안정적 성능을 주장하지 않는다. 센서 고장 정답·스마트팜 현장 실측은 없다.
