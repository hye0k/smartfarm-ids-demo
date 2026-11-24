"""Summarize completed validation experiments; never loads test/Farm/model weights."""
from pathlib import Path
import argparse
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def collect():
    rows=[]
    contracts=set()
    for folder in sorted((ROOT/'runs').glob('b-nids-torch-20261124-*')):
        if not (folder/'result.json').exists():continue
        result=json.loads((folder/'result.json').read_text(encoding='utf-8'))
        config=json.loads((folder/'training_config.json').read_text(encoding='utf-8'))
        if result['smoke_only']:continue
        if result['final_test_used'] or result['external_evaluated']:raise ValueError('Not validation-only')
        if result['source_fit_rows']!=200000 or result['validation_rows']!=40000:
            raise ValueError('Not the common full-data development split')
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        contracts.add((manifest['feature_profile_sha256'],manifest['split_manifest_sha256'],tuple(manifest['class_order'])))
        m=result['metrics']['validation']
        rows.append(dict(run_id=folder.name,seed=config['seed'],hidden_dims='/'.join(map(str,config['hidden_dims'])),
            class_weight_power=config.get('class_weight_power',1.),weight_decay=config.get('weight_decay',0.),
            best_epoch=result['best_epoch'],epochs=result['epochs_completed'],seconds=result['seconds'],
            **{key:m[key] for key in ['accuracy','binary_macro_f1','attack_recall','far','type_accuracy','type_macro_f1_supported','TN','FP','FN','TP']}))
    if len(contracts)!=1:raise ValueError('Experiments changed features, split, or class order')
    return pd.DataFrame(rows)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run-id');parser.add_argument('--plot',action='store_true');args=parser.parse_args()
    frame=collect()
    selected=frame[frame.seed.eq(42)].sort_values(['binary_macro_f1','far'],ascending=[False,True]).iloc[0]
    frame.to_csv(ROOT/'reports/b_pytorch_experiments.csv',index=False)
    summary=dict(selection_scope='development validation only; seed-7 confirmation excluded from selection',
        selected_development_run=selected.run_id,experiments=frame.to_dict(orient='records'),
        held_out_test_used=False,farm_used=False)
    (ROOT/'reports/b_pytorch_experiments.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    if args.plot:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        labels=[s.rsplit('-',1)[-1]+('*' if seed!=42 else '') for s,seed in zip(frame.run_id,frame.seed)]
        colors=['#20836b' if s==selected.run_id else ('#999999' if seed!=42 else '#4677ad') for s,seed in zip(frame.run_id,frame.seed)]
        fig,axes=plt.subplots(1,2,figsize=(11,4))
        for ax,col,title in zip(axes,['binary_macro_f1','far'],['Validation binary Macro-F1 (higher is better)','Validation FAR (lower is better)']):
            bars=ax.bar(labels,frame[col]*100,color=colors)
            ax.set(ylim=(0,100),xlabel='Experiment (* = seed confirmation)',ylabel='Percent',title=title)
            ax.bar_label(bars,fmt='%.2f',padding=3,fontsize=9);ax.grid(axis='y',alpha=.2)
        fig.tight_layout();fig.savefig(ROOT/'reports/b_pytorch_improvements.png',dpi=180);plt.close(fig)
    row=frame[frame.run_id.eq(args.run_id)].iloc[0] if args.run_id else selected
    types=pd.read_csv(ROOT/'runs'/row.run_id/'validation_type_recall.csv')
    weak=types[(types.type!='Normal')&types.support.ge(20)].sort_values('binary_detection_recall').head(3)
    baseline=frame[frame.run_id.eq('b-nids-torch-20261124-01')].iloc[0]
    print(json.dumps(dict(round=row.to_dict(),selected_development_run=selected.run_id,
        delta_from_baseline_pp={key:100*(row[key]-baseline[key]) for key in ['accuracy','binary_macro_f1','attack_recall','far']},
        weakest_supported=weak.to_dict(orient='records')),allow_nan=False))


if __name__=='__main__':main()
