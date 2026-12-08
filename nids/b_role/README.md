# 역할 B 연구 코드

이 폴더는 **B MLP와 앙상블 연구 코드를 보존한 폴더**입니다.

**요약:** B의 입력·추론 과정을 읽을 때 참고합니다. 현재 서비스는 B를 호출하지 않습니다.

B MLP의 입력 어댑터·추론·공격 유형 앙상블 연구입니다. 현재 웹에서 호출하지 않으며 A 단독 서비스 성능과 구분합니다.

## 읽는 순서

input_adapter.py → inference.py → type_ensemble.py. 당시 평가 조건은 B 연구 문서에서 확인합니다.

[상세 설명](../../docs/role_b/README.md) · [프로젝트 소개](../../README.md)

입력 변환 도구 input_adapter.py는 현재 Python CLI에서도 공통 도구로 재사용합니다. B MLP 가중치를 서비스에 사용하는 것은 아닙니다.
