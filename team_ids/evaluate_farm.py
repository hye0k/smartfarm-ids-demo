"""Frozen NIDS-only external evaluation; never use Farm to fit preprocessing or choose weights."""
from pathlib import Path
import argparse,json
import joblib,numpy as np,pandas as pd
from team_ids.network import FEATURES
from cross_dataset.prepare import sha,write
from backend.output_fusion import metrics

def evaluate(run,data,out,technical=False):
    if out.exists():raise FileExistsError(out)
    p=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'))
    if p.get('protocol_id')!='team-ids-v7' or p.get('modality')!='nids' or p.get('model_input_features')!=FEATURES:raise ValueError('Current NF/Farm13 NIDS required')
    if not technical and p.get('technical_check_only') is not False:raise ValueError('Use completed model for research evaluation')
    if p['artifact_sha256']!=sha(run/'pipeline.joblib'):raise ValueError('Changed model')
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    if sha(data/'farm_external.parquet')!=m['file_sha256']:raise ValueError('Changed external data')
    d=pd.read_parquet(data/'farm_external.parquet');x=d[FEATURES].copy()
    good=np.isfinite(x.to_numpy(float)).all(axis=1)&(x.to_numpy(float)>=0).all(axis=1)
    x['PROTOCOL']=x.PROTOCOL.map(lambda v:str(int(v)))
    pipe=joblib.load(run/'pipeline.joblib');scores=np.full(len(d),np.nan)
    for start in range(0,len(d),20000):
        ids=np.flatnonzero(good[start:start+20000])+start
        if len(ids):scores[ids]=pipe.predict_proba(x.iloc[ids])[:,list(pipe.classes_).index(1)]
    if not np.isfinite(scores[good]).all():raise ValueError('Invalid output score')
    rows=[(int(y),bool(s>=.5) if ok else None) for y,s,ok in zip(d.target_binary,scores,good)]
    report={'protocol_id':'team-ids-v7','scope':'NIDS-only external capture-scenario evaluation','technical_check_only':technical,'metrics':metrics(rows),'model_sha256':p['artifact_sha256'],'input_support':{'ok':int(good.sum()),'invalid_input':int((~good).sum())},'used_for_fit_or_selection':False,'limitations':['Scenario labels are not per-flow verified attack truth.','NFStream and nProbe segmentation may differ.','No host or weighted integration evaluation is performed.']}
    out.mkdir();write(out/'report.json',report)
    pd.DataFrame({'row_id':d.row_id,'status':np.where(good,'ok','invalid_input'),'attack_score':scores}).to_parquet(out/'outputs.parquet',index=False)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','data','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--technical-check-only',action='store_true');a=p.parse_args();print(json.dumps(evaluate(a.run,a.data,a.out,a.technical_check_only)))
