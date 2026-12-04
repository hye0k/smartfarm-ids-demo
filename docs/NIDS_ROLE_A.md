# NIDS 운영: 역할 A 단독

2026-12-04 사용자 결정에 따라 **정상·공격 판정과 공격 유형 모두 A의 고정 XGBoost 모델만 사용**한다. B MLP·A80/B20 결합·실험43은 연구 결과다. 이를 현재 서비스의 성능으로 대체하여 제시하지 않는다.

## 실행 흐름

공통13개 실제 관측값 → 저장된 A 전처리 → A 이진 점수 → 기준 이상인 행만 A 공격 유형 → 웹·개별 보고서.
정상 행은 유형 null, 입력 누락·오류는 점수와 유형 null로 보류한다. A의 원 가중치·전처리·0.4964379668235779 기준과 데이터 분할은 바꾸지 않았다. Farm TCP 플래그의 하위8비트 변환과 방향·분할 한계도 유지한다.

## 파일과 명령

[팀 노션 자료실](https://www.notion.so/41eb67a952c481c1b1e5e2cd37cfa82d)에서 `role_a_nids.zip`을 내려받아 저장소의 `data/runtime/`에 둔다. 압축을 풀지 않는다. 모델 가중치는 GitHub에 올리지 않고 기존 팀 노션 첨부로 전달한다.


- Python 운영 실행기: `nids/a_role/runtime.py` (B·PyTorch 의존 없음)
- A 전용 패키지: `data/runtime/role_a_nids.zip` (원 패키지의 A 파일을 해시 검증 후 그대로 복사)
- 브라우저 실행기: `frontend/demo/dist/nids-runtime.js`
- 브라우저 아티팩트·해시: `frontend/demo/dist/model/manifest.json`
- 원본 B·앙상블 코드와 노트북은 재현 가능한 연구 기록으로 유지한다.

```powershell
python -m nids.a_role.runtime --package data/runtime/role_a_nids.zip --input frontend/demo/dist/examples/nids_example.csv --input-profile farm --confirm-csv-units --out runs/a_predictions.json --diagnostics-out runs/a_diagnostics.json
```

출력 파일을 덮어쓰지 않으므로 새 경로를 사용한다. Python CSV 변환 출력은 실행기뿐 아니라 변환 설정까지 반영한 시스템 해시를 갖는다. 병렬 실행 정책은 실제 출력의 `system_sha256`과 일치시킨다. 실행 예제 `contracts/templates/parallel_run.role_a.json`은 이 작업 공간의 `../.venv_smartfarm/Scripts/python.exe`를 사용한다. 다른 환경에서는 같은 의존성을 가진 Python 경로로 바꾼다. HIDS는 별도 팀의 실제 전달물을 받은 뒤 연결한다.

## 연구 기록과 평가

`docs/role_b/`, B 노트북·기존 실험 보고서는 연구용이다. 현재 A 성능은 기존 A 평가 자료와 비교하며, 과거 앙상블 지표를 A 단독 지표로 이름만 바꿔 쓰지 않는다. 이번 변경의 QA는 구현 일치성 확인이며 새 일반화 성능 실험·튜닝이 아니다. 실험43의 NF→Farm 결과 역시 별도 연구 후보다.

## 식별자

- A 패키지 SHA-256: `f4cdf1e644e87c42e505fe4b7c1df63fb477e38414ae05251a04c048b22167e0`
- 브라우저 모델 SHA-256: `3cf8b76019999e776598b2e6dabb4fdec73bb1ecbdc5ec502fd75a67723e4688`
- NF Python 모델 시스템 SHA-256: `60b8b0a7ee983cae2c58f854dc0f6c5f1549f2f219cb76e386419d76f05c79d4`

## 원본 데이터 없이 웹 실행 준비

A ZIP만 받은 팀원은 `python scripts/export_browser_nids.py --package data/runtime/role_a_nids.zip --model-only`로 브라우저 모델을 만든다. NF/Farm 원본 Parquet를 읽거나 예제를 다시 뽑지 않는다. 이후 로컬 화면을 실행한다. [인계 전 준비 안내](PRE_HIDS_READINESS.md)를 참고한다.
