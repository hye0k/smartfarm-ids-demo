## 외부 모델을 고정하고 X에서 결합

NIDS는 NF 등 외부 원본, HIDS는 승인된 별도 호스트 원본으로 학습·모델 선택을 끝낸다. X는 둘의 최종 비중·임계값 선택과 시험 전용이다. HIDS 외부 입력 미승인 상태에서는 공동 평가를 시작하지 않는다.

## 1. 출처 증빙과 같은 사례 확인

각 IDS는 `system_provenance.json`과 실행기·출력 JSON을 제출한다. 새 입구 `cross_dataset.fusion`은 X 개별 학습/선택 선언, 미승인 매핑, 기술 점검 모델, 출처 파일 지문 불일치를 거부한다. 실제 X 관측의 같은 event_id를 연결하며 공격 라벨로 다른 원본 행을 붙이지 않는다.

## 2. X 검증 예측과 정책 선택

제공 NIDS의 예측 명령은 다음과 같다. HIDS는 승인된 매핑과 자체 어댑터로 같은 출력 형식을 만든다. 예측은 X 입력 파일만 읽고 truth를 읽지 않는다.

```powershell
python -m cross_dataset.export --data data/external_x_v3/target_x --run runs/NIDS-final --split fusion_validation --out nids-validation.json
python -m cross_dataset.fusion select --nids nids-validation.json --hids hids-validation.json --truth data/external_x_v3/target_x/fusion_validation/ground_truth/truth.json --nids-provenance runs/NIDS-final/system_provenance.json --hids-provenance runs/HIDS-final/system_provenance.json --out policy.json
```

폴더명은 실제 고정 시스템으로 바꾼다. HIDS의 내부 폴더/모델 파일 형식은 강제하지 않는다. 정책 후보는 비중 0/25/50/75/100%와 임계값 .3/.5/.7의 15개로 유지한다. 검증 Macro-F1 최대→FAR 최소→공격 Recall 최대→.5에 가까운 비중/기준 순으로 선택한다.

## 3. 최종 시험

정책을 고정한 후 두 IDS에 X test를 실행해 nids-test.json과 hids-test.json을 만든다. 제공 NIDS는 export의 split을 test로 바꾼다. 같은 시스템 지문을 유지한다.

```powershell
python -m cross_dataset.fusion test --nids nids-test.json --hids hids-test.json --truth data/external_x_v3/target_x/test/ground_truth/truth.json --nids-provenance runs/NIDS-final/system_provenance.json --hids-provenance runs/HIDS-final/system_provenance.json --policy policy.json --out result.json
```

S=wN×scoreN+(1-wN)×scoreH를 고정 기준과 비교해 최종 공격 의심 여부를 낸다. 입력 오류·짝 미확인은 보류다. 현재는 비중0인 쪽도 유효 관측을 요구한다. 개별 유형은 근거이고 최종 고장·공격 유형을 가중합으로 추론하지 않는다.

## 결과를 어떻게 설명하나

X test 3,857짝에서 단독 NIDS/HIDS, OR 참고, 50:50 평균, 선택 정책을 비교한다. Macro-F1/FAR/공격 Recall과 처리율·보류율, 같은 유효 사례 비교를 함께 본다. 시험 475공격·10유형의 지원 수를 명시하고 표본이 없는 유형의 점수를 만들지 않는다.

개별 모델은 외부 학습이지만 최종 정책은 X 검증에서 조정했다. 따라서 완전한 zero-shot 통합이나 스마트팜 현장 성능으로 부르지 않는다. X 시험 결과를 보고 모델·피처·보정을 고치지 않는다. 결합이 나빠지거나 비중0/1이 선택돼도 그대로 보고한다.
