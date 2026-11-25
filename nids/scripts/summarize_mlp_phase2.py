"""Publish complete/partial phase-2 validation records, without held-out data."""
from pathlib import Path
import argparse
import hashlib
import json
import pandas as pd
from run_mlp_phase2 import BASE, run_id

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT.parent/'docs'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--final',action='store_true');args=parser.parse_args()
    rows=[]
    for folder in [ROOT/'runs'/f'b-nids-torch-20261124-{n:02}' for n in range(1,7)]+[ROOT/'runs'/run_id(n) for n in range(7,19)]:
        if not (folder/'result.json').exists():
            if args.final:raise ValueError('Missing trial: '+folder.name)
            continue
        r=json.loads((folder/'result.json').read_text(encoding='utf-8'))
        c=json.loads((folder/'training_config.json').read_text(encoding='utf-8'))
        if r['smoke_only'] or r['final_test_used'] or r['external_evaluated'] or c['train_rows']!=200000 or c['validation_rows']!=40000:
            raise ValueError('Unexpected evaluation scope')
        row=dict(run_id=folder.name,round=int(folder.name.rsplit('-',1)[1]),seed=c['seed'],
            best_epoch=r['best_epoch'],epochs_completed=r['epochs_completed'],seconds=r['seconds'],
            **{k:c.get(k,v) for k,v in BASE.items() if k not in ['seed','epochs']},**r['metrics']['validation'])
        row['max_epochs']=c['max_epochs']
        rows.append(row)
    frame=pd.DataFrame(rows)
    chosen=frame[frame.seed.eq(42)].sort_values(['binary_macro_f1','far'],ascending=[False,True]).iloc[0]
    frame.to_csv(ROOT/'reports/b_pytorch_phase2_experiments.csv',index=False)
    type_tables=[]
    for row in rows:
        table=pd.read_csv(ROOT/'runs'/row['run_id']/'validation_type_recall.csv')
        table.insert(0,'run_id',row['run_id']);table.insert(1,'seed',row['seed'])
        type_tables.append(table)
    pd.concat(type_tables,ignore_index=True).to_csv(ROOT/'reports/b_pytorch_phase2_type_recall.csv',index=False)
    payload=dict(status='complete_development_search' if args.final else 'partial_development_search',
        selected_run=chosen.run_id,selection_rule='seed42 binary Macro-F1 descending; tie lower FAR',
        repeat_seeds_excluded_from_selection=True,test_used=False,farm_used=False,
        experiments=frame.to_dict(orient='records'))
    lines=['# B 단독 MLP 2차 개선 결과','',
        '사전 계획: [2차 실험 계획](B_PYTORCH_PHASE2_PLAN.md). 01~06은 1차 기록이며 모두 보존한다. 모든 수치는 같은 개발 validation 결과다. 독립 test/Farm 점수가 아니다.','',
        '| 회차 | seed | best/실행 epoch | 이진 Macro-F1 (%) | FAR (%) | 공격 Recall (%) | 유형 Accuracy (%) |',
        '|---|---|---|---|---|---|---|']
    for _,r in frame.iterrows():
        lines.append(f'| {r["round"]:02} | {r.seed} | {r.best_epoch}/{r.epochs_completed} | {r.binary_macro_f1*100:.2f} | {r.far*100:.2f} | {r.attack_recall*100:.2f} | {r.type_accuracy*100:.2f} |')
        if r['round']>=7:
            folder=ROOT/'runs'/r.run_id
            config=json.loads((folder/'training_config.json').read_text(encoding='utf-8'))
            memo=f'# {r.run_id}\n\n설정: '+json.dumps({k:config.get(k,v) for k,v in BASE.items() if k!='epochs'},ensure_ascii=False)+f'\n\n최대 epoch {r.max_epochs}, 선택 {r.best_epoch}, 실행 {r.epochs_completed}. 검증 이진 Macro-F1 {r.binary_macro_f1*100:.2f}%, FAR {r.far*100:.2f}%, 공격 Recall {r.attack_recall*100:.2f}%, 정확한 유형 Accuracy {r.type_accuracy*100:.2f}%. FP {r.FP}, FN {r.FN}.\n\n같은 validation을 반복 사용한 개발 기록이다. test/Farm 미사용, 최고 seed 골라 바꾸지 않음. 전체 해석: docs/B_PYTORCH_PHASE2_RESULTS.md\n'
            (folder/'improvement_memo.md').write_text(memo,encoding='utf-8')
    lines+=['',f'현재 seed-42 주지표 선택: **{chosen.run_id}**. 초기화 확인 회차 17/18은 후보에서 제외한다.','']
    if args.final:
        selected_folder=ROOT/'runs'/chosen.run_id
        repeats=frame[frame['round'].isin([17,18])]
        chosen_config=json.loads((selected_folder/'training_config.json').read_text(encoding='utf-8'))
        for _,r in repeats.iterrows():
            config=json.loads((ROOT/'runs'/r.run_id/'training_config.json').read_text(encoding='utf-8'))
            for k in ['max_epochs',*[k for k in BASE if k not in ['seed','epochs']]]:
                if config.get(k,BASE.get(k))!=chosen_config.get(k,BASE.get(k)):
                    raise ValueError('Repeat configuration differs: '+k)
        old=frame[frame['round'].eq(5)].iloc[0]
        payload['delta_from_05_pp']={k:100*(float(chosen[k])-float(old[k])) for k in ['binary_macro_f1','far','attack_recall','type_accuracy']}
        family=frame[frame.run_id.isin([chosen.run_id,*repeats.run_id.tolist()])]
        payload['selected_config_three_seeds']={k:dict(mean=float(family[k].mean()),sample_std=float(family[k].std(ddof=1)),min=float(family[k].min()),max=float(family[k].max())) for k in ['binary_macro_f1','far','attack_recall','type_accuracy']}
        payload['robust_improvement_established']=False
        payload['artifact_hashes']={name:hashlib.sha256((selected_folder/name).read_bytes()).hexdigest() for name in ['pipeline.joblib','model.pt','manifest.json','feature_contract.json']}
        payload['relative_run_path']='nids/runs/'+chosen.run_id
        payload['settings']=chosen_config
        type_best=frame[frame.seed.eq(42)].sort_values(['type_accuracy','type_macro_f1_supported'],ascending=[False,False]).iloc[0]
        payload['secondary_exact_type_comparison']=dict(run_id=type_best.run_id,
            type_accuracy=float(type_best.type_accuracy),binary_macro_f1=float(type_best.binary_macro_f1),
            far=float(type_best.far),used_to_replace_primary_selection=False,
            seed_confirmation_completed=bool(type_best.run_id==chosen.run_id))
        verification=json.loads((selected_folder/'reload_verification.json').read_text(encoding='utf-8'))
        if verification['status']!='passed':raise ValueError('Selected model not verified')
        lines+=['## 기존 후보05와 비교','']
        for k,v in payload['delta_from_05_pp'].items():lines.append(f'- {k}: {v:+.2f} pp')
        lines+=['',f'정상 오탐 FP {int(old.FP)} → {int(chosen.FP)}, 공격 누락 FN {int(old.FN)} → {int(chosen.FN)}. 오탐 증가/감소와 누락 증가/감소를 숨기지 않는다.',
            '', 'Macro-F1과 FAR가 반대 방향으로 움직일 수 있다. Macro-F1은 정상·공격 각각의 precision과 recall을 함께 반영한다. 공격을 정상으로 놓치는 FN이 줄면 정상으로 예측한 집합에 섞이는 공격도 줄어 정상 precision이 좋아질 수 있다. FAR만 최적화한 모델은 아니며, 운영 적합성을 이 주지표 하나로 확정하지 않는다.']
        lines+=['','## 초기값에 따른 변화','']
        for k,v in payload['selected_config_three_seeds'].items():
            lines.append(f'- {k}: 3개 seed 평균 {v["mean"]*100:.2f}%, 표본 표준편차 {v["sample_std"]*100:.2f} pp, 범위 {v["min"]*100:.2f}–{v["max"]*100:.2f}%.')
        lines+=['','세 seed는 같은 validation에서 설정의 민감도를 확인한다. 독립 표본의 신뢰구간이나 현장 성능 입증이 아니다. 가장 높은 확인 seed를 골라 교체하지 않는다.','',
            '이번 확인에서는 seed-42 최고값이 다른 seed에서 유지되지 않았다. 14의 최고 epoch는 76이지만 17/18은 각각 8/14 epoch가 선택되어 같은 조기 종료 정책 아래 학습 경로도 달라졌다. 안정적인 개선이 입증됐다고 하지 않으며 개발 후보 선택과 운영 모델 확정을 구분한다.','',
            '## 목적별 절충','',
            f'정확한 유형 Accuracy가 가장 높은 seed-42 회차는 {type_best.run_id} ({type_best.type_accuracy*100:.2f}%)다. 이 회차의 이진 Macro-F1은 {type_best.binary_macro_f1*100:.2f}%, FAR는 {type_best.far*100:.2f}%다. 이는 유형 구분의 보조 비교이며, 사전 이진 주지표의 선택을 사후 교체하지 않는다. 이 회차가 주후보와 다르면 초기값 반복 검증은 별도로 완료된 것이 아니다.',
            '', '낮은 오탐과 높은 공격 탐지는 반드시 함께 좋아지지 않는다. 10은 05보다 이진 Macro-F1·FAR·공격 Recall이 모두 좋아졌지만 주지표 최고는 아닐 수 있다. 운영 목적을 바꾸려면 팀과 지표를 먼저 합의한 뒤 새 개발 평가로 비교해야 한다.','',
            '## 유형별 탐지와 정확한 유형 구분','',
            '| 유형 | 검증 표본 | 악성 탐지 Recall (%) | 정확한 유형 Recall (%) |','|---|---|---|---|']
        types=pd.read_csv(selected_folder/'validation_type_recall.csv')
        for _,r in types.iterrows():
            detect='—' if pd.isna(r.binary_detection_recall) else f'{r.binary_detection_recall*100:.2f}'
            exact='—' if pd.isna(r.exact_type_recall) else f'{r.exact_type_recall*100:.2f}'
            lines.append(f'| {r.type} | {r.support} | {detect} | {exact} |')
        lines+=['','Backdoor는 검증 표본이 없고 MITM 3개, Ransomware 4개여서 해당 유형의 성능을 일반화하지 않는다. Normal은 악성 탐지율을 표시하지 않는다.','',
            '## 해석 범위','',
            '같은 검증 자료를 여러 번 보고 설정과 epoch를 선택했다. 따라서 개선 수치에는 선택 낙관성이 있다. 두 층의 MLP, 원 피처 13개, 공통 전처리·클래스 순서·argmax 판정은 유지했다. 데이터 수정, 새로운 특징, threshold 최적화, 다른 모델/앙상블은 하지 않았다. 08~15의 단일 설정은 같은 학습 예산의 07과 비교한다. 05와 비교할 때 학습 예산 변화도 포함된다.','',
            '개발 데이터 안에 동일 입력의 서로 다른 라벨이 존재한다(별도 진단 JSON). 현재 피처로 구별할 정보가 없는 사례가 있으며 모든 오류가 최적화로 해결된다고 보장할 수 없다. 정답 기반 재라벨링/삭제는 하지 않았다.','',
            '저장 모델 복원·동일 validation 예측·팀 JSON 계약과 입력 누락 거부를 확인한다. A와 동일 IDS 내 확률 평균은 다음 단계이며, test/Farm은 네 모델/정책 고정 뒤 공통 평가기로 확인한다.']
        # Historical selection remains untouched; this file is the new current pointer.
        (ROOT/'reports/b_pytorch_phase2_selection.json').write_text(json.dumps(payload,indent=2,allow_nan=False),encoding='utf-8')
    (ROOT/'reports/b_pytorch_phase2_experiments.json').write_text(json.dumps(payload,indent=2,allow_nan=False),encoding='utf-8')
    (DOCS/'B_PYTORCH_PHASE2_RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(completed=frame['round'].tolist(),selected=chosen.run_id),ensure_ascii=False))


if __name__=='__main__':main()
