# Farm TCP 플래그 입력 변환

2026-11-29 / 변환 버전 `farm-tcp-low8-v1`

원본 Farm Parquet·PCAP, NF 학습 자료, 고정 모델·전처리는 변경하지 않는다.
검토한 Farm 추출기는 dpkt의 9비트 플래그를 저장하지만, nProbe의 해당 세
플래그 필드는 1바이트다. 모델 입력 직전에 하위 8비트로 표현을 통일한다.

## 모델 담당자가 적용할 위치

원본 읽기 → Farm 플래그 변환 → 기존 입력 검사 → 저장된 전처리 → 추론.

```python
from team_ids.farm_inputs import normalize_farm_tcp_flags

# 세 플래그 컬럼이 포함된 원본 입력. 반환된 복사본을 사용한다.
converted, valid_flags, audit = normalize_farm_tcp_flags(raw)
# valid_flags가 False인 행은 점수 null과 invalid_input으로 유지한다.
# True인 행도 나머지 피처·단위·필수값 검사를 통과해야 추론한다.
```

`TCP_FLAGS`, `CLIENT_TCP_FLAGS`, `SERVER_TCP_FLAGS` 각각을 먼저 유한한
정수 0~511인지 검사한 뒤 `value & 0xFF`를 적용한다. 변환 후 범위는
0~255이며 255를 포함한다. 음수·소수·512 이상·NaN·무한대는 유효하게
만들지 않는다. 반환된 변환 표에서 해당 값은 NaN이고 유효성은 False다.
이 값은 모델 입력에 전달하거나 전처리의 대체값으로 채우면 안 된다.

262→6, 278→22, 285→29, 286→30, 287→31이다. 상한값 255로 잘라내거나
허용 범위만 511로 확대하는 처리는 사용하지 않는다. 이 규칙은 검토한
Farm 원시 표현에만 적용한다. 다른 데이터의 플래그 정의를 추정하지 않는다.

공통 NF/Farm13 입력을 쓰는 실행기는 `prepare_farm_inputs(raw)`를 사용하면
플래그 변환, 수치 유효성 검사, 저장된 인코더용 PROTOCOL 문자열 변환까지
함께 수행할 수 있다. 반환 순서는 `inputs, valid_rows, audit`이다.
피처가 없는 경우에는 오류이며 필수 컬럼을 추가해서 채우지 않는다.

```python
from team_ids.farm_inputs import prepare_farm_inputs

inputs, valid_rows, audit = prepare_farm_inputs(raw)
# pipe는 학습 때 저장한 전처리와 모델이다. fit은 실행하지 않는다.
if valid_rows.any():
    probabilities = pipe.predict_proba(inputs.loc[valid_rows])
    attack_scores = probabilities[:, list(pipe.classes_).index(1)]
# valid_rows가 False인 원본 행은 삭제하지 않고 invalid_input/null로 출력한다.
```

반환 표 전체를 그대로 predict_proba에 전달하면 안 된다. 반드시 유효 행만
선택해야 하며, 거부된 행을 저장 전처리가 임의로 대체하도록 두지 않는다.

## 공용 Farm 평가 실행

```text
python -m team_ids.evaluate_farm --run MODEL_DIR --data data/team_v7/nids_farm_external --out NEW_RESULT_DIR
```

`MODEL_DIR/individual_decision_policy.json`에 모델 SHA-256과 검증에서 확정한
threshold가 있어야 한다. B의 고정 기준은 0.42다. 다른 모델에 0.42를
공통 적용하지 않는다. 파일이 없거나 모델 해시가 다르면 평가를 중단하며,
Farm 정답으로 기준을 새로 선택하지 않는다. 기존 기준 0.5의 모형도 검증
근거와 함께 정책 파일로 명시해야 한다.

평가기는 원본 파일 해시를 검증한 뒤 메모리에서만 변환하고, 원래 행 ID를
유지한다. report.json에는 변환 버전·코드 해시·변환 행 수·거부 수·원본
데이터 해시·정책 해시·실제 기준값을 기록한다. 출력 디렉터리는 새 경로를
사용하여 이전 결과를 보존한다. 연속 공격 점수는 이진화하지 않고 출력한다.

## 재현성과 한계

현재 배포본 832,594행 중 1,766행(0.2121%)이 변환된다. 세 플래그 외의
관측값·행 ID·정답은 변경하지 않는다. 원본에 저장된 input_hash는 원래
9비트 입력의 지문이므로 변환 후 입력의 지문이라고 해석하지 않는다.
별도 변환 파일을 만들거나 입력 중복을 분석할 때는 고정된 자료형으로
input_hash를 다시 계산하고 변환 버전을 함께 기록한다. 원본을 덮어쓰지 않는다.

추가 비트를 켠 패킷을 네 영향 캡처에서 확인했지만, 그 비트가 정상적으로
협상된 기능인지 비정상 패킷인지는 확정하지 않았다. 하위 8비트 사용은
NF 학습 표현에 맞추기 위한 투영이며 실제 원본이 완전히 정상이라는 판정이 아니다.
플로우 경계·방향 등 nProbe와 NFStream의 다른 차이가 해결된 것도 아니다.
Farm 정답은 캡처 시나리오 기준이며 모든 플로우의 실제 악성을 검증한 정답이 아니다.

근거: https://www.ntop.org/guides/nprobe/cli_options.html
