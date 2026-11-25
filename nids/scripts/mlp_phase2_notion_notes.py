"""Render per-trial notes for publishing, without contacting Notion."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
LABELS={7:'학습 기회 확대',8:'학습률 0.0003',9:'batch 256',10:'Dropout 0.10',
        11:'BatchNorm1d',12:'은닉층 256/128',13:'label smoothing 0.05',
        14:'AdamW',15:'희귀 클래스 가중치 power 0.25',16:'상위 두 변경 조합',
        17:'선택 설정 seed 7 확인',18:'선택 설정 seed 2026 확인'}
notes=[]
for n,title in LABELS.items():
    folder=ROOT/'runs'/f'b-nids-torch-20261125-{n:02}'
    if not (folder/'result.json').exists():continue
    r=json.loads((folder/'result.json').read_text(encoding='utf-8'))
    c=json.loads((folder/'training_config.json').read_text(encoding='utf-8'))
    m=r['metrics']['validation']
    detail=pd.read_csv(folder/'validation_type_recall.csv').set_index('type')
    dos=detail.loc['dos'];xss=detail.loc['xss']
    comparison=''
    baseline=ROOT/'runs/b-nids-torch-20261125-07/result.json'
    if baseline.exists():
        b=json.loads(baseline.read_text(encoding='utf-8'))['metrics']['validation']
        comparison=f'같은 학습 예산의 07 대비 이진 Macro-F1 {(m["binary_macro_f1"]-b["binary_macro_f1"])*100:+.2f} pp, FAR {(m["far"]-b["far"])*100:+.2f} pp다.'
    decision='07~16이 모두 끝나면 사전 주지표로 선택한다. 지금은 회차 기록이며 선택 확정이 아니다.' if n<17 else '설정 확인용 반복이다. 후보 선택에서 제외하며 더 높은 seed로 모델을 교체하지 않는다.'
    settings={k:c.get(k,0 if k not in ['optimizer','batch_norm'] else ('adam' if k=='optimizer' else False)) for k in ['hidden_dims','learning_rate','batch_size','class_weight_power','weight_decay','dropout','batch_norm','label_smoothing','optimizer','seed']}
    body=f'''<toggle heading="h2">
개선 {n:02} — {title}

실행: `{folder.name}`. 설정: `{json.dumps(settings,ensure_ascii=False)}`. 최대 {c['max_epochs']} epoch, patience {c['patience']}, 실제 {r['epochs_completed']} epoch 중 {r['best_epoch']} epoch 선택. 로컬 PyTorch CPU 실제 학습이다.

| 검증 지표 | 결과 |
|---|---|
| 이진 Macro-F1 | {m['binary_macro_f1']*100:.2f}% |
| 정상 FAR | {m['far']*100:.2f}% |
| 공격 Recall | {m['attack_recall']*100:.2f}% |
| 정확한 유형 Accuracy | {m['type_accuracy']*100:.2f}% |
| 유형 Macro-F1 (지원 유형만) | {m['type_macro_f1_supported']*100:.2f}% |
| FP / FN | {m['FP']} / {m['FN']} |

{comparison} {decision}

DoS {int(dos.support)}개: 악성 탐지 {dos.binary_detection_recall*100:.2f}%, 정확한 유형 {dos.exact_type_recall*100:.2f}%. XSS {int(xss.support)}개: 악성 탐지 {xss.binary_detection_recall*100:.2f}%, 정확한 유형 {xss.exact_type_recall*100:.2f}%. 탐지와 유형 식별을 구분한다. Backdoor 검증 0개, MITM 3개, Ransomware 4개는 강한 결론을 내릴 표본이 아니다.

공통 train 200,000 / validation 40,000, 같은 13피처·전처리·클래스 순서·argmax 판정. test/Farm은 사용하지 않았다. 반복 검증 선택의 낙관성이 있다. 설정·학습 곡선·관측별 점수·유형별 Recall·가중치·메모는 해당 실행 폴더에 보존한다.
</toggle>'''
    notes.append(dict(round=n,content=body))
print(json.dumps(notes))
