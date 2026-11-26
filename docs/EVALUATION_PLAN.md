# 출력 기반 가중 결합 평가

공통 출력 형식과 사례 연결이 확인된 NIDS·HIDS를 각각 고정한다. 통합부는 두 내부 모델을 직접 불러올 필요가 없고 각 파트가 생성한 JSON 배치를 받는다. system_sha256은 검증 이후 변경할 수 없다.

```powershell
python -m backend.output_fusion select --nids nids-validation.json --hids hids-validation.json --truth fusion_validation_truth.json --out policy.json
python -m backend.output_fusion test --nids nids-test.json --hids hids-test.json --truth test_truth.json --policy policy.json --out result.json
```

select는 fusion_validation만 받는다. test는 같은 시스템 해시/평가 ID와 고정 정책만 받으며 검증 ID 중복을 거부한다. 가중치15후보와 동률 규칙은 Contract에 고정한다. 모델별 학습/설정 선택에 fusion_validation/test를 사용하지 않는다.

result.json의 final_results는 사례마다 최종 판정 하나다. comparison은 단독NIDS/HIDS·OR참고·고정평균·선택정책의 평가 표이며 사용자에게 두 최종 판정을 제시하는 기능이 아니다. 판단 보류율과 전체 support를 함께 보고한다. 비교 대상의 처리율이 다르면 같은 유효 사례 교집합 비교를 추가해야 하며 처리율이 낮은 모델의 점수를 우월성으로 해석하지 않는다.

다른 환경에서 학습한 모델이라는 사실만으로 검증이 불가능한 것은 아니다. 그러나 공동 평가의 관측 의미와 실제 입력 어댑터가 맞아야 한다. 라벨 조건으로 가상 짝을 만든 실험은 시뮬레이션으로만 표시하고 실제 결합 성능 근거에서 제외한다.
