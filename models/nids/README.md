# NIDS 인계

A/B는 고정 모델·저장 전처리·입력 명세·실행 명령·개별 정책·시스템 해시·평가 결과를 전달한다. 모델 형식과 피처는 각 IDS의 실제 학습 정의를 따른다.

공통 출력은 `output-fusion-v1`, 서비스의 관측 보고서는 `parallel-observation-v1`이다. 각 IDS 결과를 독립 보존하며 같은 라벨의 별도 사건을 임의로 연결하지 않는다.

[개발 Contract](../../docs/DEVELOPMENT_CONTRACT.md) · [연결 방법](../../docs/INTEGRATION_GUIDE.md)

## 보존한 제공 원문

[역할 A 원본 README](modelA/README.md)는 제공 당시의 기록으로 보존한다. 현재 서비스는 [NIDS A 운영 안내](../../docs/NIDS_ROLE_A.md)를 기준으로 한다. 원문에 남아 있는 A/B 앙상블 제안은 현재 운영에 사용하지 않는다.
