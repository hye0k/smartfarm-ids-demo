## 역할 B — NIDS 외부 학습

새 실험은 외부 원본에서 개별 IDS를 개발하고 X에서는 고정된 결과를 함께 평가한다. 모델은 자유 선택이다. B는 NIDS 출처 증빙·어댑터와 최종 결과의 웹·보고서 연결을 맡는다.

## 1. 외부 NF 자료로 개발하기

새 `external_v3_nids_development.zip`을 사용한다. 기준 폴더는 `smartfarm_external_v3`, 개발 입력은 `data/external_x_v3/source_nids`다. X 입력/정답은 이 ZIP에 없다. 이전 joint-v2의 X train ZIP으로 시작하지 않는다.

```powershell
python -m pip install -r joint_ids/requirements.txt
python -m cross_dataset.train --data data/external_x_v3/source_nids --role B --model rf --smoke --out runs/B-external-check-01
```

`rf`는 선택 예이며 `xgb`, `mlp`도 제공한다. 다른 모델 구현도 가능하다. 작은 실행은 저장·복원 점검용으로, 그 점수를 정식 성능으로 발표하지 않는다. 본학습은 `--smoke`를 빼고 새 폴더에 실행한다. Colab 입구는 `cross_dataset/notebooks/NIDS_start.ipynb`에서 ROLE='B'와 ALGORITHM을 직접 지정한다.

입력 5개는 ip_protocol, packets_total, packet_imbalance, ip_bytes_total, ip_byte_imbalance다. 이진 기본 예제의 attack_type은 null이다. 유형 모델을 별도 개발하면 이름 체계와 지원 범위를 기록하고 X 유형을 미리 보고 재설계하지 않는다.

## 2. 무엇으로 모델을 고르나

NF source train 38,084행으로 학습·전처리를 fit하고 NF model_validation 9,556행으로 설정·모델·내부 결합을 고른다. X 검증·시험으로 개별 모델을 고르거나 보정하지 않는다. NIDS 원본과 X의 집계 도구·환경 차이가 남고 입력이 5개뿐이라는 한계를 기록한다.

제공 결과 폴더에는 pipeline.joblib, result.json, system_provenance.json이 있다. result.json은 **NF 개발 검증 결과**이며 X 최종 결과가 아니다. 출처 파일에는 NF 학습·개별 선택, X 미사용, 피처 매핑 지문·모델 지문·기술 점검 여부가 들어 있다.

## 3. 전달과 X 예측

실행 폴더 전체·실행 방법·피처 매핑·선택 이유·오탐/누락을 전달한다. A/B가 NF model_validation에서 최종 NIDS 출력 방식을 고정한 후 B가 X 입력 어댑터를 맡는다. 제공 예제는 `cross_dataset.export`로 X 입력만 읽어 점수를 만든다. X 평가 manifest를 학습 manifest와 같게 속이거나 이전 network26 모델을 재사용하지 않는다.

## 지표와 기록

정상/공격 Macro-F1, 공격 Recall, FAR, 표본 수·오류·지원 유형을 기록한다. Macro-F1은 정상 F1과 공격 F1의 평균, FAR은 실제 정상 중 오탐 비율이다. 유형을 맞힌 비율과 악성으로 경고한 비율은 다르다.

- 실행명·모델·외부 원본/분할:
- 피처 매핑·단위·관측 대상·구간:
- 변경 이유와 source model_validation 결과:
- X 개별 학습/선택 미사용 확인:
- 실행 폴더·시스템 출처 지문·재실행 방법:
- 남은 입력 호환성·희귀 유형·도구/환경 차이:

각 IDS는 출력 하나를 내고 B/D가 출처 검사를 통과시킨다. HIDS 외부 입력이 승인되고 두 모델이 고정되기 전에는 공동 성능 검증을 시작하지 않는다. X 비중 선택·시험은 07 통합 절차를 따른다. 이전 X 내부 학습 결과는 새 실험 결과로 가져오지 않는다.

## MLP를 선택하면

MLP는 숫자 입력을 은닉층에 통과시키며 가중치를 배우는 신경망이다. 제공 PyTorch 예제는 전처리 후 입력→128→64→이진 출력이다. Tensor는 계산용 숫자 배열, batch는 한 번에 처리하는 표본 묶음, epoch는 학습 자료 한 바퀴다. loss를 줄이도록 Adam이 가중치를 수정하고, NF model_validation loss가 개선되지 않으면 일찍 멈춘다. 실제 입력 차원은 one-hot 이후 값으로 정하며 X loss로 멈출 시점을 고르지 않는다.
