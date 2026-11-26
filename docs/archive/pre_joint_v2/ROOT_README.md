# 스마트팜 공격 징후 탐지·확인 지원 프로토타입

> 최신 공통 개정 (2026-11-26): [두 IDS 가중 결합 기획·계약·팀 역할](docs/WEIGHTED_FUSION_PLAN.md). 웹 데모에 가중치/기준·불일치·보류·보고서를 반영했습니다. 실제 짝 기반 가중치 검증과 모델 API 연결은 아직입니다.

공개 데이터에서 네트워크·호스트 공격 징후를 각각 탐지하고, 운영자가 경고 출처·미확인 사항·다음 확인 대상을 이해하도록 돕는 프로토타입입니다. 두 IDS는 독립 평가하고 병렬/명시적 가상 조합으로 표시합니다. 고장 원인 판별·통합 탐지율 향상·농장 피해 감소를 검증한 시스템은 아닙니다.

[현재 전체 기획](docs/PROJECT_PLAN.md) · [탐지 성능·확인 지원 평가 계획](docs/EVALUATION_PLAN.md). 2026-11-25 기획 개정으로 목표와 평가를 좁혔으며 신규 평가/기능 구현 완료를 뜻하지 않습니다. 자동 공격 실행·차단·복구는 범위 밖입니다.

**팀원에게 처음 공유할 때는 [여기서 시작](docs/START_HERE.md)을 보내세요.** 데이터 복원·담당 모델·제출물·개발 Contract·공유 권한 확인을 한곳에 모았습니다.

**현재 상태: B의 PyTorch MLP 본학습·개선 01~18 완료. A/C/D 결과는 미수신이며 최종 앙상블·test/Farm 본평가·실제 모델/API 연결은 아직입니다.** NIDS/X-HIDS 데이터 준비와 예시 결과 기반 웹 데모는 완료했습니다. [현재 상태·다음 인계](docs/PROJECT_STATUS.md)에서 완료와 남은 일을 구분합니다.

[온실지킴 웹 데모](https://smartfarm-ids-lab-demo.sinhyeog68.chatgpt.site) · [웹 소스·로컬 실행 안내](frontend/README.md)

- [전체 개발 계약](docs/DEVELOPMENT_CONTRACT.md)
- [B 모델 공부 가이드 — 12단계](docs/B_MODELING_STUDY_GUIDE.md)
- [전체 코드 지도 — 파일별 역할](docs/CODE_MAP.md)
- [Colab 실행 준비·저장·인계](docs/COLAB_GUIDE.md)
- [웹 개선·학습 자료 반영 기록](docs/WEB_UPDATE_20261125.md)
- [4인 역할·제출물·개발 순서](docs/TEAM_HANDOFF.md)
- [바로 모델링 시작하기](docs/MODELING_START.md)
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

NIDS는 NF-ToN-IoT-v2 학습 → Farm-Flow 외부 평가 방향입니다. 무료 NFStream으로 원본 22개를 전부 재추출했고, 13개 공통 비교 피처를 잠갔습니다. 832,594개 실제 Farm 플로우 모두에서 RF/XGBoost/MLP 기술 추론을 확인했습니다. 원래 nProbe 설정을 알 수 없어 추출기까지 동일한 조건의 외부 검증은 아닙니다. 이전 31개 후보·5개 공통 피처와 섞지 마세요.

HIDS는 X-IIoTID의 별도 호스트 30피처와 19개 클래스를 사용합니다. 블록 분할·결측·지원 유형·작은 3모델 실행을 점검했으며 공격 탐지 학습을 시작할 수 있습니다. 호스트 입력 반복과 시각 품질·희귀 클래스 한계를 기록했습니다. 센서 고장 탐지는 지원하지 않습니다.

학습 준비 완료와 완성 모델은 다릅니다. 모델·재생 manifest가 준비될 때까지 model 모드 시나리오는 blocked입니다. 서로 다른 사건을 같은 사건이라고 합치지 않습니다. 고장·공격+고장 시나리오는 고장 근거 확보 전에는 허구 UI 예시뿐입니다. 팀 노션은 공동 전달사항·역할·자료실로 사용하고 GitHub의 실행 규약과 함께 관리합니다.

B 단독 2차 개선: [전체 결과](docs/B_PYTORCH_PHASE2_RESULTS.md), [쉬운 방법 설명](docs/B_PYTORCH_PHASE2_STUDY.md). 현재 후보 b-nids-torch-20261125-14는 개발 validation 결과이며 독립 시험·앙상블 결과가 아닙니다.
