# `reports/hids/20261208_independent/E2/` 폴더 안내

E2 설비 입력 정책·기준·분할 감사와 별도 원본 예제 라벨입니다. 앞30관측 문맥 준비와 과거값 규칙을 확인합니다.

## 읽는 순서

1. [policy.json](policy.json)부터 확인합니다.
2. 현재 모델·성능은 [최종 제출 기획](../../../../docs/SUBMISSION.md)과 [성능표](../../../../docs/RESULTS.md)를 기준으로 대조합니다.

## 이 폴더의 파일

| 파일 | 용도·읽을 때 확인할 점 |
| --- | --- |
| [demo_reference_labels.json](demo_reference_labels.json) | 원본 유래 별도 HIDS 예제의 참고 라벨. 기본 가상 로그의 정답 아님 |
| [policy.json](policy.json) | 해당 채널 필수 입력·기준·과거 관측 수·모델 해시 |
| [split_audit.json](split_audit.json) | 해당 데이터 분할 방식과 입력 중복·시간 관련 확인 |

[상위 폴더](../FOLDER_GUIDE.md) · [전체 폴더 색인](../../../../docs/FOLDER_INDEX.md)
