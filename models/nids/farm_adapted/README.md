# 현재 NIDS 모델 — NF→Farm43

이 폴더는 **현재 NIDS의 저장 모델과 선택·평가 근거를 담은 폴더**입니다.

**요약:** 800trees 이진 모델과 검증 기준을 사용합니다. 학습·시험 계획과 결과를 함께 확인합니다.

NF 사전 학습 A500trees에 Farm300trees를 추가한 이진 XGBoost입니다. 새 학습 없이43차 저장 모델을 서비스에 연결했습니다.

| 파일 | 내용 |
| --- | --- |
| binary.ubj | 최종800trees 저장 모델 |
| policy.json | 검증에서 고정한 기준0.8190640807151794·체크섬·브라우저 경로 |
| plan.json | 원본 자료·분할·전처리·후보·선택 규칙 |
| selection_lock.json | 시험 전 잠근 검증 선택 결과 |
| results.json | 같은 Farm 시험의 원본 A / Farm-only / 추가 학습 비교 |
| input_overlap.json | 학습과 동일한 입력 조합의 비율 |
| unrepeated_diagnostic.json | 동일 입력 조합 제외 보조 진단 |
| verification.json | 원래43차 실험 검수 기록. 당시 서비스 미반영 상태를 보존 |

09_2022 시험198,968건: 정확도98.66%, 정밀도99.87%, 공격 재현율98.76%. 공격 유형은 이 모델의 학습·평가 대상이 아닙니다.

[전처리·비교·한계](../../../docs/NIDS_ROLE_A.md) · [현재 재생 검증](../../../reports/nids/farm_adapted/verification.json).
