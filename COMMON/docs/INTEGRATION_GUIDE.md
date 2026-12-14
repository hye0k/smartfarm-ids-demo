# 실행과 결과 연결

현재 웹은 NIDS NF→Farm43차, E1 호스트, E2 설비를 독립 실행하여 각 결과를 보여줍니다. 입력·전처리·점수를 강제로 통일하거나 합산하지 않습니다.

## 웹

저장소 최상위에서 `python COMMON/scripts/serve_record_analysis.py --port 8766`를 실행하고 로컬 주소를 엽니다. manifest가 현재 모델을 지정하며 가상100건을 실제 계산합니다. 모델 변경 시 manifest와 아티팩트 해시를 함께 갱신합니다.

## Python

[nids/farm_adapted 실행 안내](../../NIDS/farm_adapted/README.md)의 CLI를 사용합니다. 별도 A ZIP은 전처리·참고 유형 로딩용이고 이진 모델은 현재 binary.ubj입니다. 배치 결과의 system_sha256에는 CSV 변환 설정까지 포함되므로 브라우저 모델 수준 해시와 구분합니다.

backend.parallel_observation은 검토한 명령을 병렬 호출하는 별도 실행기입니다. 각 경로의 실제 출력 해시·개별 기준·입력 경로를 설정합니다. [현재 NIDS 예제 설정](../contracts/templates/parallel_run.current_nids.json)은 수동 CSV 시연용이고 HIDS 명령은 별도 실제 입력과 실행기로 채웁니다.

[현재 Contract](DEVELOPMENT_CONTRACT.md) · [웹 입력·보류·보고서](../../WEB/docs/USAGE.md). 한쪽 오류·관측 없음이 다른 유효 결과를 지우지 않으며 같은 사건 연결은 주장하지 않습니다.

같은 사건을 출처로 잇는 방법은 [세 IDS 통합 설계](INTEGRATION_DESIGN.md)에 추후 과제로 정리했습니다. 현재 구현에는 포함하지 않습니다.
