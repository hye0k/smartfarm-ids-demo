# 선택 가능한 X-IIoTID 학습 예제

이 폴더는 **이전 기획과 설명의 스냅샷을 보관하는 폴더**입니다.

**요약:** 과거 의사결정과 변경 이유를 확인합니다. 현재 모델이나 실행 기준으로 사용하지 않습니다.

# 자유 모델 선택으로 시작하기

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

공통 통합은 `backend.output_fusion`과 `COMMON/contracts/ids_output.schema.json`을 사용합니다. 이 폴더의 network26/host30·공통 클래스·학습 코드는 선택적 예제이며 외부 HIDS가 맞춰야 할 내부 형식이 아닙니다.
