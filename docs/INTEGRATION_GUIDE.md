# 같은 사례로 두 IDS 통합하기

1. 각 외부 원본에서 NIDS/HIDS 방식 하나씩 고정한다. 모델·전처리·점수 변환·출처 파일을 함께 보관한다.
2. X 검증 ZIP의 같은 event_id를 두 모델에 넣는다. 정답은 입력에서 분리한다.
3. cross_dataset.export로 IDS별 검증 출력 JSON을 만든다. cross_dataset.fusion select로 15개 가중치·임계값 후보를 비교해 policy.json을 고정한다.
4. X 시험 ZIP에서 두 모델을 같은 사례에 실행한다. cross_dataset.fusion test로 단독/OR/평균/선택 정책을 비교한다. 시험 결과를 보고 모델·정책을 바꾸지 않는다.
5. 한 사례를 웹에 표시할 때 cross_dataset.event를 사용한다. 같은 입력 묶음에서 점수 두 개와 최종 결과 하나를 반환한다. 한쪽 실패는 판단 보류다.

```powershell
python -m cross_dataset.export --data data/external_x_v4/target_x --run runs/B-final --split fusion_validation --out runs/nids-validation.json
python -m cross_dataset.export --data data/external_x_v4/target_x --run runs/D-final --split fusion_validation --out runs/hids-validation.json
python -m cross_dataset.fusion select --nids runs/nids-validation.json --hids runs/hids-validation.json --truth data/external_x_v4/target_x/fusion_validation/ground_truth/truth.json --nids-provenance runs/B-final/system_provenance.json --hids-provenance runs/D-final/system_provenance.json --out runs/policy.json
```

시험은 두 export 명령의 split과 출력명을 test로 바꾸고, fusion test에 --policy runs/policy.json을 추가한다. 기술 점검 모델은 실제 평가에서 거부된다. 자유 모델·내부 앙상블을 만들었다면 같은 Contract에 맞는 출력 어댑터를 제공한다.

결합 이득은 실제 동일 시험 사례로 입증해야 한다. 비중 0/1도 유효한 결과다. X에서 최종 비중을 골랐으므로 목표 환경 검증으로 정책을 조정한 실험이며 완전한 무조정 외부 검증은 아니다.
