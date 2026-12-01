# 병렬 실행과 통합 관측 연결

기준: `parallel-observation-system-v1` / 개별 IDS 출력: `output-fusion-v1` / 관측 보고서: `parallel-observation-v1`.

NIDS와 HIDS는 **별도 입력·별도 추론·별도 판정**을 수행하고 하나의 실행기·웹·보고서에서 관측한다. 점수 결합, OR 최종 판정, 통합 우선순위 점수는 계산하지 않는다.

## 실제 실행 순서

1. 각 모델팀의 고정 실행기·입력 명세·개별 정책·예제·평가 결과를 받는다.
2. 각 IDS가 자신의 원본 관측을 읽도록 변환한다. 두 입력의 피처를 같게 만들지 않는다.
3. `contracts/templates/parallel_run.example.json`을 복사하고 실제 명령 배열, 입력 파일, 작업 폴더, 시간 제한, 개별 기준·근거·모델 해시·출처·대상·구간을 채운다.
4. `python -m backend.parallel_observation --config run.json --out runs/observation.json`으로 두 추론 명령을 병렬 실행한다. 명령은 shell 없이 실행되며 임시 출력 파일을 사용해 이전 실행 결과가 섞이지 않게 한다.
5. 각 경로는 출력 스키마·개별 정책·모델 해시를 검사한다. 한쪽 시간 초과·오류·관측 없음은 그 경로에 기록하고 다른 경로의 결과는 보존한다.
6. `python -m joint_ids.serve --result runs/observation.json --port 8765`로 로컬 웹에 연결하거나 배포 웹의 결과 불러오기로 같은 JSON을 읽는다.

명령은 팀원이 제공하고 검토한 추론 명령을 사용한다. 스크립트를 임의로 찾아 실행하거나 입력 값으로 명령을 만들지 않는다. 템플릿의 YOUR_ENTRYPOINT와 해시는 실제 값으로 채우기 전에는 실행용이 아니다.

## 저장된 결과를 먼저 연결하는 경우

```powershell
python -m backend.parallel_observation --nids N.json --nids-policy NP.json --hids H.json --hids-policy HP.json --out runs/observation.json
```

한쪽 파일과 정책만 제공해도 된다. 이는 `saved_outputs`이며 두 모델의 동시 실행 증거가 아니다. 서로 다른 자료는 출처·사례 ID·대상·시간을 따로 표시하며 동일 사건 관계를 주장하지 않는다. 실제 같은 대상·구간 관계를 표시하려면 별도의 원본 근거가 필요하다.

## 검증

각 IDS의 탐지 성능은 각자의 시험 자료로 평가한다. 시스템 검사는 두 명령이 동시에 시작되는지, 한쪽 오류·시간 초과가 다른 결과를 지우지 않는지, 보고서가 원본 점수·유형·출처·개별 기준과 일치하는지 확인한다. 현재 테스트는 제어된 예제 실행기이며 HIDS 실제 모델 전달 후 실모델 병렬 실행을 확인해야 한다.

동일 사건 가중 결합과 X-IIoTID 피처 부족은 후속 연구 한계다. 기존 `team_ids.fusion` 코드는 이전 연구용으로 보존하고 새 서비스 경로는 호출하지 않는다.
