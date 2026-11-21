from pathlib import Path
import hashlib,json,warnings
import numpy as np
import pandas as pd
from sklearn.utils.class_weight import compute_sample_weight
from train_host import build
ROOT=Path(__file__).resolve().parents[1]
def main():
    c=json.loads((ROOT/'config/feature_contract.json').read_text());p=json.loads((ROOT/'reports/preparation.json').read_text())
    ds={}
    for f in p['files']:
        path=ROOT/f['path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256']
        d=pd.read_parquet(path);assert len(d)==f['rows'];ds[path.stem[2:]]=d
    t=ds['train'].groupby('attack_fine',group_keys=False).head(32);lookup={s:i for i,s in enumerate(c['class_order'])};y=t.attack_fine.map(lookup)
    runs=[]
    for model in ['rf','xgb','mlp']:
        pipe=build(model,c,smoke=True)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always');pipe.fit(t[c['features']],y,model__sample_weight=compute_sample_weight('balanced',y))
        count=0
        for split in ['validation','integration_check','test']:
            for start in range(0,len(ds[split]),20000):
                batch=ds[split].iloc[start:start+20000][c['features']]
                prob=pipe.predict_proba(batch);assert np.isfinite(prob).all() and np.allclose(prob.sum(axis=1),1);count+=len(batch)
        runs.append(dict(model=model,fit_rows=len(t),inference_rows=count,status='passed',warnings=[str(w.message) for w in caught]))
    c['handoff_ready']=True;(ROOT/'config/feature_contract.json').write_text(json.dumps(c,indent=2),encoding='utf-8')
    result=dict(status='passed',scope='technical execution, not final performance',models=runs,fault_supported=False,
        block_overlap_with_training=False,host_input_repeats=p['host_input_train_overlap_rows'])
    (ROOT/'reports/verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
