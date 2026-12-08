"""Frozen NIDS-only external evaluation; never use Farm to fit preprocessing or choose weights."""
from pathlib import Path
import argparse,json
import joblib,numpy as np,pandas as pd
from archive.legacy_code.team_ids.network import FEATURES
from archive.legacy_code.team_ids.farm_inputs import prepare_farm_inputs
from archive.legacy_code.cross_dataset.prepare import sha,write
from COMMON.backend.output_fusion import metrics
from archive.legacy_code.independent_ids.model_output import model_output,verify_runtime_sources

def evaluate(run,data,out,technical=False):
    if out.exists():raise FileExistsError(out)
    p=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'))
    verify_runtime_sources(p)
    if p.get('protocol_id')!='team-ids-v7' or p.get('modality')!='nids' or p.get('model_input_features')!=FEATURES:raise ValueError('Current NF/Farm13 NIDS required')
    if not technical and p.get('technical_check_only') is not False:raise ValueError('Use completed model for research evaluation')
    if p['artifact_sha256']!=sha(run/'pipeline.joblib'):raise ValueError('Changed model')
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    if sha(data/'farm_external.parquet')!=m['file_sha256']:raise ValueError('Changed external data')
    policy_path=run/'individual_decision_policy.json'
    if not policy_path.exists():raise ValueError('Frozen individual_decision_policy.json required; no implicit 0.5 threshold')
    policy=json.loads(policy_path.read_text(encoding='utf-8'))
    threshold=policy.get('threshold')
    if isinstance(threshold,bool) or not isinstance(threshold,(int,float)) or not np.isfinite(threshold) or not 0<=threshold<=1:raise ValueError('Invalid frozen decision threshold')
    if policy.get('model_sha256')!=p['artifact_sha256']:raise ValueError('Decision policy does not match model')
    d=pd.read_parquet(data/'farm_external.parquet');x,valid,input_audit=prepare_farm_inputs(d)
    good=valid.to_numpy()
    if (run/'class_mapping.json').exists():
        for key,name in [('class_mapping_sha256','class_mapping.json'),('decision_policy_sha256','individual_decision_policy.json')]:
            if p.get(key)!=sha(run/name):raise ValueError('Changed multiclass handoff: '+name)
    pipe=joblib.load(run/'pipeline.joblib');scores=np.full(len(d),np.nan);types=[None]*len(d)
    for start in range(0,len(d),20000):
        ids=np.flatnonzero(good[start:start+20000])+start
        if len(ids):
            values,type_values=model_output(pipe,x.iloc[ids],run);scores[ids]=values
            for i,t in zip(ids,type_values):types[i]=t
    if not (np.isfinite(scores[good])&(scores[good]>=0)&(scores[good]<=1)).all():raise ValueError('Invalid output score')
    rows=[(int(y),bool(s>=threshold) if ok else None) for y,s,ok in zip(d.target_binary,scores,good)]
    report={'protocol_id':'team-ids-v7','scope':'NIDS-only external capture-scenario evaluation','technical_check_only':technical,'metrics':metrics(rows),'model_sha256':p['artifact_sha256'],'input_support':{'ok':int(good.sum()),'invalid_input':int((~good).sum())},'used_for_fit_or_selection':False,'limitations':['Scenario labels are not per-flow verified attack truth.','NFStream and nProbe segmentation may differ.','No host or weighted integration evaluation is performed.']}
    report.update(threshold=threshold,decision_policy_sha256=sha(policy_path),
                  source_data_sha256=m['file_sha256'],input_adapter=input_audit,
                  input_adapter_sha256=sha(Path(__file__).with_name('farm_inputs.py')))
    out.mkdir(parents=True);write(out/'report.json',report)
    report['attack_type_note']='Predicted types only; Farm provides no verified NF attack-type ground truth.'
    report['predicted_type_counts']=pd.Series(types,dtype='object').value_counts().to_dict()
    write(out/'report.json',report)
    pd.DataFrame({'row_id':d.row_id,'status':np.where(good,'ok','invalid_input'),'attack_score':scores,'attack_type':types}).to_parquet(out/'outputs.parquet',index=False)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','data','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--technical-check-only',action='store_true');a=p.parse_args();print(json.dumps(evaluate(a.run,a.data,a.out,a.technical_check_only)))
