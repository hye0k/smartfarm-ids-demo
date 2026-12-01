# NIDS 인계

A/B는 고정 모델·저장 전처리·입력 명세·실행 명령·개별 정책·시스템 해시·평가 결과를 전달한다. 모델 형식과 피처는 각 IDS의 실제 학습 정의를 따른다.

공통 출력은 `output-fusion-v1`, 서비스의 관측 보고서는 `parallel-observation-v1`이다. 각 IDS 결과를 독립 보존하며 같은 라벨의 별도 사건을 임의로 연결하지 않는다.

[개발 Contract](../../docs/DEVELOPMENT_CONTRACT.md) · [연결 방법](../../docs/INTEGRATION_GUIDE.md)
