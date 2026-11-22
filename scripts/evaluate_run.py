"""Evaluate saved trusted models only after an explicit four-model lock. Never fits."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import confusion_matrix,accuracy_score,f1_score
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.data_integrity import verify_recorded_files

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metrics(y,p):
    tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
    return dict(rows=len(y),normal=int(tn+fp),attack=int(tp+fn),accuracy=float(accuracy_score(y,p)),
        binary_macro_f1=float(f1_score(y,p,labels=[0,1],average='macro',zero_division=0)) if len(set(y))==2 else None,
        attack_recall=float(tp/(tp+fn)) if tp+fn else None,far=float(fp/(fp+tn)) if tn+fp else None,TN=int(tn),FP=int(fp),FN=int(fn),TP=int(tp))

def main():
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--branch-root',required=True)
    p.add_argument('--split',choices=['test','farm_external','integration_check'],required=True);p.add_argument('--lock',required=True);a=p.parse_args()
    run=Path(a.run).resolve();root=Path(a.branch_root).resolve();lock=json.loads(Path(a.lock).read_text(encoding='utf-8'))
    m=json.loads((run/'manifest.json').read_text(encoding='utf-8'));c=json.loads((run/'feature_contract.json').read_text(encoding='utf-8'));features=c['features']
    entry=next(x for x in lock['models'] if x['model_id']==m['model_id'])
    assert sha(run/'pipeline.joblib')==m['artifact_sha256']==entry['artifact_sha256']
    assert sha(run/'manifest.json')==entry['manifest_sha256'] and sha(run/'feature_contract.json')==entry['feature_profile_sha256']
    path=run/f'{a.split}_predictions.parquet'
    if path.exists():raise RuntimeError('Already evaluated; preserve result')
    if m['modality']=='nids':
        if a.split=='integration_check':raise ValueError('No paired X input exists for the NIDS profile')
        data=root/'data/ip13';file='farm_external.parquet' if a.split=='farm_external' else 'nf_test.parquet';training='nf_train.parquet'
    else:
        if a.split=='farm_external':raise ValueError('Farm has no host input')
        data=root/'data';file='x_test.parquet' if a.split=='test' else 'x_integration_check.parquet';training='x_train.parquet'
    prepared=root/'reports'/('ip13_preparation.json' if m['modality']=='nids' else 'preparation.json')
    if sha(prepared)!=m['split_manifest_sha256']:raise ValueError('Preparation manifest differs from trained model')
    source=json.loads(prepared.read_text(encoding='utf-8'))
    used=[data/training,data/file]+([data/'nf_validation.parquet'] if m['modality']=='nids' and a.split=='test' else [])
    verify_recorded_files(root,source,used)
    train=pd.read_parquet(data/training);d=pd.read_parquet(data/file);removed=0
    train_hash=set(pd.util.hash_pandas_object(train[features].astype('float64'),index=False))
    keys=pd.util.hash_pandas_object(d[features].astype('float64'),index=False)
    if m['modality']=='nids' and a.split=='test':
        valid=pd.read_parquet(data/'nf_validation.parquet');seen=train_hash|set(pd.util.hash_pandas_object(valid[features].astype('float64'),index=False))
        keep=~keys.isin(seen);removed=int((~keep).sum());d=d.loc[keep].reset_index(drop=True)
        keys=pd.util.hash_pandas_object(d[features].astype('float64'),index=False)
    # Only trusted team artifacts with the exact recorded hash may be loaded.
    pipe=joblib.load(run/'pipeline.joblib');probs=[]
    for start in range(0,len(d),20000):probs.append(pipe.predict_proba(d.iloc[start:start+20000][features]))
    prob=np.concatenate(probs);assert np.isfinite(prob).all() and np.allclose(prob.sum(axis=1),1)
    labels=m['class_order'];selected=prob.argmax(axis=1);binary=(selected!=labels.index('Normal')).astype(int)
    out=d[['row_id','target_binary']].copy();out['predicted_label']=[labels[i] for i in selected]
    for i,label in enumerate(labels):out['score_'+label]=prob[:,i]
    out.to_parquet(path,index=False)
    result=dict(metrics=metrics(d.target_binary.to_numpy(),binary),removed_source_input_overlaps=removed,lock_sha256=sha(Path(a.lock)),fit_performed=False)
    views=[{'view':'all',**result['metrics']}];novel=~keys.isin(train_hash).to_numpy()
    if novel.any():views.append({'view':'unseen_training_inputs',**metrics(d.target_binary.to_numpy()[novel],binary[novel])})
    if a.split=='farm_external':
        for col in ['month','scenario_label']:
            for value in sorted(d[col].unique()):
                mask=d[col].eq(value).to_numpy();views.append({'view':col+':'+value,**metrics(d.target_binary.to_numpy()[mask],binary[mask])})
        result['label_scope']='capture-scenario binary, not verified per-flow maliciousness'
    elif 'attack_fine' in d:
        true=d.attack_fine.to_numpy();pred=np.array(labels)[selected]
        result['type_accuracy']=float(np.mean(true==pred))
        pd.DataFrame([{'type':s,'support':int((true==s).sum()),'binary_detection_recall':float(binary[true==s].mean()) if s!='Normal' else None,
            'exact_type_recall':float(np.mean(pred[true==s]==s))} for s in sorted(set(true))]).to_csv(run/f'{a.split}_type_recall.csv',index=False)
    pd.DataFrame(views).to_csv(run/f'{a.split}_views.csv',index=False)
    (run/f'{a.split}_metrics.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
