"""Same-branch, same-observation 50:50 soft vote. Does not join NIDS to HIDS."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pandas as pd
from evaluate_run import metrics
def main():
    p=argparse.ArgumentParser();p.add_argument('--first',required=True);p.add_argument('--second',required=True)
    p.add_argument('--split',choices=['validation','test','farm_external','integration_check'],default='validation');p.add_argument('--out',required=True);a=p.parse_args()
    folders=[Path(a.first),Path(a.second)];ms=[json.loads((f/'manifest.json').read_text(encoding='utf-8')) for f in folders]
    for key in ['modality','label_namespace','feature_profile_sha256','class_order']:
        assert ms[0][key]==ms[1][key],key
    assert ms[0]['algorithm']!=ms[1]['algorithm']
    if a.split!='validation':
        evals=[json.loads((f/f'{a.split}_metrics.json').read_text(encoding='utf-8')) for f in folders]
        assert evals[0]['lock_sha256']==evals[1]['lock_sha256']
    dfs=[pd.read_parquet(f/f'{a.split}_predictions.parquet').sort_values('row_id').reset_index(drop=True) for f in folders]
    assert dfs[0].row_id.is_unique and dfs[1].row_id.is_unique and dfs[0].row_id.equals(dfs[1].row_id)
    assert dfs[0].target_binary.equals(dfs[1].target_binary)
    labels=ms[0]['class_order'];cols=['score_'+s for s in labels]
    for frame in dfs:
        values=frame[cols].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values<0).any() or (values>1).any() or not np.allclose(values.sum(axis=1),1):
            raise ValueError('Invalid individual class probabilities')
    prob=(dfs[0][cols].to_numpy()+dfs[1][cols].to_numpy())/2
    assert np.isfinite(prob).all() and np.allclose(prob.sum(axis=1),1)
    result=dfs[0][['row_id','target_binary']].copy();pred=prob.argmax(axis=1);result['predicted_label']=[labels[i] for i in pred]
    for i,col in enumerate(cols):result[col]=prob[:,i]
    out=Path(a.out)
    if out.exists():raise RuntimeError('Do not overwrite an ensemble result')
    out.mkdir(parents=True);result.to_parquet(out/f'{a.split}_predictions.parquet',index=False)
    info=dict(weights=[.5,.5],namespace=ms[0]['label_namespace'],modality=ms[0]['modality'],metrics=metrics(result.target_binary,(pred!=labels.index('Normal')).astype(int)),
        models=[m['model_id'] for m in ms],cross_modal_fusion=False)
    (out/'result.json').write_text(json.dumps(info,indent=2),encoding='utf-8');print(json.dumps(info))
if __name__=='__main__':main()
