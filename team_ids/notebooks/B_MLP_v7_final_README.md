# 역할 B — PyTorch MLP 최종 개발 후보

01~15를 실제 실행하고 학습06 + 판정 기준 실험10을 선정했다.10·15는 재학습이 아닌 개별 판정 기준 실험이다. 회차별 문제·변경·결과·다음결정을 번호별 노트북과 노션에 보관한다.

- 입력 NF/Farm공통13 → 인코딩17차원. 구조[17, 128, 64, 2], Dropout0.1, BatchNorm=False.
- Adam, 초기학습률0.001, batch128, 최대120epoch, patience6, seed42.
- checkpoint 기준:unweighted validation cross entropy. 실제72epoch 종료·66epoch 선택. 스케줄러=False, focal_gamma=0.
- 학습모델 기준0.5: Macro-F1 94.47%, FAR 9.55%, 공격재현율 98.08%.
- 최종개별기준0.42: Macro-F1 94.66%, FAR 10.43%, 공격재현율 98.46%. 오탐131/1,256·누락84/5,467.

## 실행과 통합 전달

Jupyter/Colab에서 위에서부터 실행한다. v7 NIDS 개발 ZIP 또는 저장소와 팀 requirements가 필요하다. 새 학습은 run_name을 변경해 과거 결과를 보존한다. 마지막에는 실제 표·학습곡선·혼동행렬·유형별검출률·기준탐색·15회차비교와공통출력 검사가 있다.

output-fusion-v1에는 원래 연속 attack_score를 반환한다. 판정기준은별도 individual_decision_policy.json이며 두IDS통합 가중치가 아니다. 필수입력부족은invalid_input/null, 이진모델이므로 attack_type은null이다. 저장·복원 예측 일치 및 출력양식을 검사했다.

같은 source검증 자료의 반복선택·단일시드 결과로 현장성능이나 독립시험 결과가 아니다. source_test·Farm·X는 선택·평가하지 않았다. 희귀유형 소수·호스트미분리·실제통합입력호환성은 남은 한계다. 추가개선폭이작으면 검증자료에맞춰진 결과일수있다.

GitHub에는 선정최종 노트북과안내만, 중간노트북·가중치는올리지않는다. 공통기획·역할배정·데이터분할은유지했다.
