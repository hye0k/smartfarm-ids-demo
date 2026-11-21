# 스마트팜 IDS 데모

공개 데이터의 기록을 가상 스마트팜 구성도에서 재생하고, NIDS·HIDS의 실제 예측과 사람이 확인할 대응 권고를 보여주는 팀 프로젝트입니다. 자동 공격 실행·차단·복구는 구현 범위에 포함하지 않습니다.

**현재 상태: 개발 계약 v0.1.0과 연결 점검 코드. 완성 모델·웹사이트는 아직 없습니다.**

- [전체 개발 계약](docs/DEVELOPMENT_CONTRACT.md)
- [4인 역할·제출물·개발 순서](docs/TEAM_HANDOFF.md)
- [REST API](contracts/openapi.json)
- [기계 검증용 스키마](contracts/)
- [허구 예시 입력·출력](examples/): 프런트엔드 개발용이며 모델 성능 근거가 아닙니다.

## 먼저 실행

Python 3.12 기준입니다.

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python scripts/validate_contracts.py
```

원본 데이터·PCAP·실제 IP·학습 모델·라이선스 키는 Git에 올리지 않습니다. 데이터는 각자 확보하고 출처·체크섬으로 확인합니다. 학습 결과물은 별도 공유 공간에 두고 저장소에는 manifest와 성능표를 남깁니다.

## 현재 실험과의 관계

NIDS는 NF-ToN-IoT-v2 학습 → Farm-Flow 외부 평가 방향입니다. 무료 NFStream으로 Farm 정상·공격 PCAP의 소규모 읽기는 성공했지만, 기존 nProbe 특징과의 정의 정합 및 최종 피처 목록은 아직 미확정입니다. 기존 31개 후보나 이전 5개 피처를 확정 계약으로 사용하지 마세요.

HIDS는 별도 입력과 별도 라벨을 사용합니다. X-IIoTID의 호스트 지표 기반 공격 탐지와 센서 고장 탐지는 다릅니다. 고장 정답·관측 가능한 피처·실행 회차 분할을 검증하기 전에는 고장 모델을 완료했다고 표시하지 않습니다.

NIDS만 있으면 공격 탐지는 시연할 수 있습니다. 고장·공격+고장 시나리오는 근거가 확보될 때까지 `blocked`이며 UI의 허구 예시로만 사용할 수 있습니다. 노션은 기획과 데이터 검증이 정리된 뒤 일괄 반영합니다.
