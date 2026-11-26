# 자유 모델 선택으로 시작하기

역할별 상세 안내: [A NIDS](ROLE_A_GUIDE.md), [B NIDS](ROLE_B_GUIDE.md), [C HIDS](ROLE_C_GUIDE.md), [D HIDS](ROLE_D_GUIDE.md). 각 페이지에 시작 파일, 선택 가능한 구현 경로, 개발 검증, 기록 지표, 인계물과 모델링 이후 작업을 정리했다.

1. A/B는 NIDS, C/D는 HIDS다. 모델·전처리·파트 내부 선택/앙상블은 자유롭게 정한다. 알고리즘 중복도 허용한다.
2. 모델개발용 ZIP만 풀고 train/model_validation으로 개발한다. HIDS는 제공 host30 예제를 쓸 수도 있고 별도 구현할 수도 있다.
3. 내부 코드보다 DEVELOPMENT_CONTRACT.md의 출력과 동일 사례 처리 가능 여부를 먼저 맞춘다.
4. 각 파트의 최종 점수 생성기를 고정하고 통합 담당자에게 인계한다.
5. 통합 담당자가 보관한 fusion_validation/test를 순서대로 두 IDS에 실행한다.

제공 예제는 --model을 직접 지정한다. 지정된 기본 모델은 없다.

```powershell
python -m joint_ids.check_ready --data data/joint_ids_v2 --development-only --out development-check.json
python -m joint_ids.train --data data/joint_ids_v2 --role A --model rf --out runs/A-my-choice
```

위 rf는 명령 문법 예시이며 역할 지정이 아니다. xgb/mlp로 바꿀 수 있다. 다른 모델은 자신이 구현한 학습/출력 생성기를 사용한다. 개발 ZIP의 데이터로 학습하는 예제는 test/fusion_validation을 읽지 않는다.

HIDS는 자신의 학습 데이터/피처를 사용할 수 있지만 최종 결합 평가 사례를 처리할 입력 근거가 필요하다. 출력 JSON만 임의로 맞춰 같은 사건으로 가정하지 않는다.
