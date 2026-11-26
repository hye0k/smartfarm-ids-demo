# 팀원에게 공유할 시작 페이지

> 2026-11-26 공통 개정: 두 IDS의 이진 가중 결합을 실험 확장으로 추가했습니다. 같은 IDS 안의 50:50·argmax, 개별 모델/데이터는 유지합니다. 가상 조합만 시연하며 실제 최적 가중치·결합 성능은 짝 검증 전 보류합니다. 아래 기존 v0.1 설명 중 OR/병렬 표시는 기본 계약 설명이며 새 단계·역할·평가는 [가중 결합 공통 기획](WEIGHTED_FUSION_PLAN.md)을 함께 따릅니다.


2026-11-25 단독 MLP 2차 개선 완료. 현재 개발 후보는 **b-nids-torch-20261125-14**다. 같은 validation에서 이진 Macro-F1 **91.56%**, 정상 FAR **19.12%**, 공격 Recall **99.12%**, 정확한 유형 Accuracy **78.26%**다. 07~18의 추가 12회(설정 비교 10회+초기값 확인 2회)를 수행했다. test/Farm은 사용하지 않았다.

선택 설정: 은닉층 128/64, adamw, lr 0.001, batch 512, 클래스 weight power 0.0, weight decay 0.0001, Dropout 0.0, BatchNorm False, label smoothing 0.0, 최대 100 epoch/patience 12.

[2차 전체 결과](B_PYTORCH_PHASE2_RESULTS.md) · [방법 공부](B_PYTORCH_PHASE2_STUDY.md) · [사전 계획](B_PYTORCH_PHASE2_PLAN.md). 기존01~06과 후보05는 1차 기록으로 보존한다. 17/18은 선택에서 제외한 seed 확인이다. 아래의 1차 실험 설명은 과거 기록이며 현재 후보는 위와 같다.

같은 설정의 세 seed Macro-F1 평균은 **89.50%**, 범위는 **88.12–91.56%**다. 최고값이 다른 초기값에서 유지되지 않아 안정적 개선이 입증됐다고 하지 않는다. 현재 후보는 개발 선택 기록이며 운영 모델 확정이 아니다.


코드를 찾을 때는 [전체 코드 지도](CODE_MAP.md), 모델을 Colab에서 실행할 때는 [Colab 안내](COLAB_GUIDE.md)를 먼저 본다. 권장 구분은 개인 학습/validation은 Colab, 실제 API/웹은 로컬·별도 배포다. 현재 실제 학습은 로컬에서 완료했고 Colab 전체 실행 검증은 아직이다.

최종 안내 점검: 2026-11-25. 데이터·모델링 패키지는 **2026-11-21.1**, 웹 출력 계약은 **v0.1.0**입니다. 날짜가 다른 것은 안내 점검일과 데이터 버전이 다르기 때문입니다.

역할 배정은 완료되었고 사용자는 B입니다. B의 PyTorch MLP 학습·개선은 완료됐고, HIDS의 X/VAST 선택은 아직 미정입니다. [현재 준비 상태·역할 조정·B MLP 시작 안내](READINESS_2026-11-24.md)를 확인하세요. NIDS와 기본 X-HIDS의 실제 배포 데이터 검사 및 계약 검사는 통과했고, VAST 4상태는 별도 데이터/출력 준비가 필요합니다.

B의 MLP는 이후 **PyTorch 기본 MLP**로 구현했습니다. [입문 개념·실행 안내](B_PYTORCH_MLP.md), [첫 본학습 결과·해석](B_PYTORCH_RESULT.md), [실습 노트북](../nids/notebooks/NIDS_MLP_PyTorch_B.ipynb)을 사용하세요. 기존 sklearn MLP 명령과 구분합니다. 첫 validation은 높은 정상 오탐률이 남는 기초 기준 결과이며 최종 test/Farm은 평가하지 않았습니다.

## 먼저 현재 기획과 평가 범위 확인

B가 처음 공부할 순서는 [공부 가이드 01~12](B_MODELING_STUDY_GUIDE.md) → [실행 안내](B_PYTORCH_MLP.md) → [실제 개선 결과](B_PYTORCH_IMPROVEMENT_RESULTS.md)다. 웹의 B 모델 학습노트와 코랩 마지막 절에도 같은 설명을 넣었다. 자료 정리 완료와 학습자가 설명할 수 있다는 것은 구분하고 각 절의 질문에 스스로 답한다.

[전체 기획](PROJECT_PLAN.md)은 공격 징후 탐지·확인 지원을 목표로 합니다. [평가 계획](EVALUATION_PLAN.md)은 각 IDS의 탐지 성능과 화면의 이해 효과를 분리합니다. 고장 판별·두 계층 결합 성능·현장 피해 감소는 현재 달성 목표에 넣지 않습니다. 소규모 과제 평가는 아직 미실시입니다.

## 실행을 위한 네 링크

B의 개선 실험 01~06도 완료했습니다. [회차별 결과와 선택 이유](B_PYTORCH_IMPROVEMENT_RESULTS.md)를 확인하세요. 이진 Macro-F1 기준 후보는 05이며 정상 오탐과 공격 유형 구분의 약점은 남습니다. 모든 수치는 validation이고 test/Farm·실제 웹 연결은 아직입니다.

| 링크 | 용도 |
|---|---|
| [팀 노션 기획서](https://app.notion.com/p/41eb67a952c4817f9112fc5305cf780b) | 목표·역할·완료/미완료 범위 |
| [노션 자료실](https://app.notion.com/p/41eb67a952c481c1b1e5e2cd37cfa82d) | NIDS 3개 / HIDS 5개 분할 ZIP 다운로드 |
| [모델링 시작 명령](MODELING_START.md) | 복원·검사·학습·평균·최종 평가 |
| [개발 Contract](DEVELOPMENT_CONTRACT.md) | 데이터 규칙·출력 JSON·인계·통합·웹/API 규약 |

노션에서도 [08 개발 Contract](https://app.notion.com/p/420b67a952c4813aa8b6fd6c628d3cf2)를 읽을 수 있습니다. [최종 점검 기록](FINAL_REVIEW.md)에 통과한 검사와 남은 권한·배정 확인을 분리했습니다.

[웹 데모](https://smartfarm-ids-lab-demo.sinhyeog68.chatgpt.site)는 예시 데이터 기반·소유자 비공개입니다. 실제 모델은 미연결입니다. 팀원은 [웹 소스 실행 안내](../frontend/README.md)로 로컬에서도 확인할 수 있습니다.

## 각자 할 일

1. 역할은 A/B=NIDS, C/D=HIDS입니다. B는 PyTorch MLP로 완료했습니다. A는 RF/XGBoost 중 확정 모델을 기록하고 C/D는 같은 HIDS 버전에서 서로 다른 두 알고리즘을 정합니다. [현재 인계 상태](PROJECT_STATUS.md)를 확인합니다.
2. 담당 파트의 분할 ZIP을 모두 같은 폴더에 받습니다. 한 개를 압축 해제해 복원 스크립트를 꺼내고 `python restore_modeling_packages.py`를 실행합니다.
3. 복원된 원본 ZIP을 프로젝트 폴더에 풉니다. `nids/` 또는 `hids/`가 직접 보이는 위치가 프로젝트 최상위입니다. 해시와 `check_ready.py`를 확인합니다.
4. 일반 시작 노트북은 PROJECT·MODEL·RUN_ID를, B PyTorch 노트북은 PROJECT·RUN_ID·구조/가중치/seed 설정을 지정하거나 명령줄로 본학습합니다. **본학습에는 --smoke를 붙이지 않습니다.** 기본 명령은 validation만 평가합니다.
5. 아래 제출물을 파트너에게 전달합니다. 시험·Farm 결과는 네 모델과 규칙을 고정한 뒤 공통 담당이 엽니다.

일반 개인 본학습은 담당 ZIP 안의 코드·노트북으로 시작할 수 있습니다. B의 PyTorch 구현·개선은 최신 model/b-nids 브랜치의 코드가 추가로 필요합니다. 공통 평균·시험 도구와 웹 소스는 GitHub 저장소에 있으므로 통합 담당은 저장소도 확보하세요. Colab 기본 경로는 `/content/drive/MyDrive/smartfarm-ids-demo/nids` 또는 `.../hids`이며 실제 업로드 위치에 맞게 PROJECT만 변경합니다.

## 제출물: runs/실행ID 폴더 전체

- `pipeline.joblib`: 전처리를 포함한 모델
- `manifest.json`: 모델·클래스·피처·분할·파일 해시
- `feature_contract.json`: 해당 실행의 피처 계약 사본
- `validation_predictions.parquet`: 관측 ID·정답·예측·클래스 점수
- `result.json`, `validation_type_recall.csv`: 검증 성능·유형별 재현율·경고
- 개인 메모: 모델/환경/경고/실행시간/결과 해석/한계

모델 파일과 데이터는 Git에 올리지 않습니다. 보고서용 실제 지표는 본학습 뒤 각자 생성한 파일만 사용합니다.

## 바꾸지 않을 것

공통 피처·클래스 이름·분할·전처리 학습 범위·50:50 규칙을 임의로 바꾸지 않습니다. 같은 파트끼리만 클래스 점수를 평균하고, NIDS/HIDS 확률을 서로 평균하지 않습니다. Farm 결과로 모델·임계값을 고르지 않습니다.

고장 판별은 지원하지 않으며 출력은 null입니다. Farm과 X는 같은 사건의 짝 데이터가 아닙니다. 통합 화면은 병렬 관측 또는 명시적인 가상 조합이며 현장 통합 탐지 성능으로 주장하지 않습니다. 실제 공격·자동 차단·장비 제어는 하지 않습니다.

## 공유 전 담당자가 확인

- [ ] A~D 실제 이름과 담당 모델 기록
- [ ] 팀원에게 노션 상위 페이지·자료실 열람 권한 부여
- [ ] 비공개 GitHub 저장소에 팀원 계정 초대
- [ ] 각자 담당 ZIP을 다운로드·복원하고 준비 검사 통과
- [ ] 결과 파일 공유 위치와 인계 담당 확인

현재 실제 이름·팀원 계정은 제공되지 않아 임의로 배정하거나 초대하지 않았습니다. 비공개 저장소와 데모를 전체 공개로 변경하지 않았습니다.
