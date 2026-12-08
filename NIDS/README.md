# NIDS — 네트워크 침입 탐지

이 폴더는 **네트워크 플로우 기반 탐지 코드·모델·평가·설명을 모은 폴더**입니다.

**요약:** 현재 모델은 NF 사전 학습 A500trees에 Farm300trees를 추가한43차 XGBoost입니다. 공격 유형은 원본 A의 참고 추정이며 Farm 유형 성능은 미검증입니다.

| 위치 | 내용 |
| --- | --- |
| [docs/MODEL.md](docs/MODEL.md) | 입력13개·전처리·학습/검증/시험·성능·한계 |
| [farm_adapted/](farm_adapted/README.md) | 현재 Python 실행기 |
| [models/farm_adapted/](models/farm_adapted/README.md) |800trees·경보 기준·선택 잠금·평가 결과 |
| [reports/farm_adapted/](reports/farm_adapted/README.md) | Python/브라우저 실제 출력 일치 검사 |
| a_role/, models/modelA/ | 추가 학습 전 A 원본·비교 실행기 |
| b_role/, docs/role_b/ | B 연구 기록·공통 입력 변환 도구 |

먼저 모델 설명을 읽고 현재 실행기와 저장 정책을 확인합니다. 웹 시연은 [WEB](../WEB/README.md)에서 실행하며 모델을 다시 학습할 필요가 없습니다.
