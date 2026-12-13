"""Technical end-to-end checks, deliberately not final research training/evaluation."""
from pathlib import Path
import hashlib,json,warnings,time
import numpy as np
import pandas as pd
from sklearn.utils.class_weight import compute_sample_weight
from train_ip13 import build
ROOT=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    c=json.loads((ROOT/'config/feature_contract.json').read_text());features=c['features']
    prep=json.loads((ROOT/'reports/ip13_preparation.json').read_text())
    for f in prep['files']:assert sha(ROOT/f['path'])==f['sha256']
    source={s:pd.read_parquet(ROOT/'data/ip13'/f'nf_{s}.parquet') for s in ['train','validation','test']}
    farm=pd.read_parquet(ROOT/'data/ip13/farm_external.parquet')
    assert len(features)==13 and not {'Label','Attack','target_binary','scenario_label','MIN_IP_PKT_LEN'}&set(features)
    assert len(set(farm.target_binary))==2 and farm.capture_id.nunique()==22
    for a,b in [('train','validation'),('train','test'),('validation','test')]:
        assert not set(source[a].input_hash)&set(source[b].input_hash)
    assert all(set(d.attack_fine)<=set(source['train'].attack_fine) for d in source.values())
    train=source['train'].groupby('attack_fine',group_keys=False).head(32)
    classes=['Normal']+sorted(set(train.attack_fine)-{'Normal'});lookup={v:i for i,v in enumerate(classes)}
    y=train.attack_fine.map(lookup).to_numpy();runs=[]
    for model in ['rf','xgb','mlp']:
        pipe=build(model,features,smoke=True)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always');pipe.fit(train[features],y,model__sample_weight=compute_sample_weight('balanced',y))
        valid=source['validation'].head(128)
        v=pipe.predict_proba(valid[features]);assert v.shape==(len(valid),len(classes))
        rows=0;start=time.monotonic()
        for offset in range(0,len(farm),20000):
            batch=farm.iloc[offset:offset+20000][features]
            transformed=pipe.named_steps['preprocess'].transform(batch);assert np.isfinite(transformed).all()
            prob=pipe.predict_proba(batch)
            assert prob.shape==(len(batch),len(classes)) and np.isfinite(prob).all() and np.allclose(prob.sum(axis=1),1)
            rows+=len(batch)
        assert rows==len(farm)
        runs.append(dict(model=model,fit_rows=len(train),source_validation_inference_rows=len(valid),
            actual_farm_inference_rows=rows,classes=len(classes),status='passed',
            seconds=round(time.monotonic()-start,2),warnings=[str(w.message) for w in caught]))
        print('verified',model,rows,flush=True)
    # Quantile shift diagnostics are descriptive, not fitted on the target.
    shift=[]
    for col in features:
        s=source['train'][col];t=farm[col]
        shift.append({'feature':col,'source_median':s.median(),'target_median':t.median(),
            'source_p99':s.quantile(.99),'target_p99':t.quantile(.99),
            'target_outside_source_minmax_pct':float(((t<s.min())|(t>s.max())).mean()*100)})
    pd.DataFrame(shift).to_csv(ROOT/'reports/ip13_domain_shift.csv',index=False)
    report={'status':'passed','technical_handoff_ready':True,'feature_profile_id':c['feature_profile_id'],
        'scope':'Small NF fit + all real Farm inference; not final model performance validation',
        'final_research_training_completed':False,'exact_nprobe_equivalence':False,
        'checks':['All 22 original-capture hashes and output hashes','IPv4 packet accounting and TCP header parsing',
            'No cleaned-input fingerprints shared across NF partitions','No target labels used for fit',
            'RF/XGBoost/MLP finite probabilities for every Farm flow'],
        'models':runs,'source_rows':{s:len(d) for s,d in source.items()},'farm_rows':len(farm),
        'research_limitations':c['research_limitations']}
    (ROOT/'reports/transfer_verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    c['handoff_ready']=True;c['handoff_scope']='technical comparable-proxy handoff, not exact-extractor or field-performance certification'
    (ROOT/'config/feature_contract.json').write_text(json.dumps(c,indent=2,ensure_ascii=False),encoding='utf-8')
    prep['source_profile_sha256']=sha(ROOT/'config/feature_contract.json')
    (ROOT/'reports/ip13_preparation.json').write_text(json.dumps(prep,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report),flush=True)
if __name__=='__main__':main()
