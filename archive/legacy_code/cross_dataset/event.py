"""One paired case -> two frozen IDS scores -> one frozen weighted decision."""
from pathlib import Path
import argparse,json
import joblib,numpy as np,pandas as pd
from COMMON.backend.output_fusion import final_result
from archive.legacy_code.cross_dataset.prepare import PROTOCOL,sha,write
from archive.legacy_code.cross_dataset.network import FEATURES,PROFILE as NETWORK_PROFILE,observable
from archive.legacy_code.cross_dataset.host import HOST_FEATURES,HOST_PROFILE
from archive.legacy_code.cross_dataset.fusion import validate_provenance

PROFILES={'nids':(NETWORK_PROFILE['feature_profile_id'],FEATURES),'hids':(HOST_PROFILE['feature_profile_id'],HOST_FEATURES)}

def paired_case(data,part,event_id):
    """Read only the two input views, never ground truth."""
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    if m.get('protocol_id')!=PROTOCOL or part not in ['fusion_validation','test']:raise ValueError('Current paired target required')
    case={'input_contract':'paired-case-v1','event_id':event_id,'evaluation_id':'external-x:'+sha(data/'manifest.json'),'split':part}
    for modality,(profile,features) in PROFILES.items():
        name=f'{part}/inputs/{modality}.parquet';p=data/name
        if sha(p)!=next(x['sha256'] for x in m['files'] if x['file']==name):raise ValueError('Changed paired input')
        frame=pd.read_parquet(p);row=frame[frame.pair_id.eq(event_id)]
        if len(row)!=1:raise ValueError('Exact paired observation required')
        prefix,number=event_id.split(':',1)
        if prefix!='xjoint':raise ValueError('Unknown observation mapping')
        case[modality]={'observation_id':('xn:' if modality=='nids' else 'xh:')+number,
            'feature_profile_id':profile,'features':{f:((str(row[f].iloc[0]) if f in m['profiles'][modality]['categorical'] else float(row[f].iloc[0])) if pd.notna(row[f].iloc[0]) else None) for f in features}}
    return case

def infer(case,nids_run,hids_run,policy):
    if case.get('input_contract')!='paired-case-v1' or not case.get('event_id'):raise ValueError('One paired case required')
    if policy.get('contract_version')!='output-fusion-v1' or policy.get('selection_split')!='fusion_validation' or policy.get('test_used_for_selection') is not False:raise ValueError('Frozen validation policy required')
    if case.get('evaluation_id')!=policy.get('evaluation_id'):raise ValueError('Different paired data release')
    if case.get('split') not in ['fusion_validation','test']:raise ValueError('Unknown case split')
    if case['split']=='test' and case['event_id'] in policy['validation_event_ids']:raise ValueError('Validation case cannot be a test case')
    evidence={}
    for modality,run in [('nids',nids_run),('hids',hids_run)]:
        run=Path(run);pr=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'))
        validate_provenance(pr,{'modality':modality})
        if sha(run/'system_provenance.json')!=policy[modality+'_system_sha256']:raise ValueError('Model differs from frozen policy')
        if sha(run/'pipeline.joblib')!=pr.get('artifact_sha256') or sha(run/'training_config.json')!=pr.get('training_config_sha256'):raise ValueError('Changed model/configuration')
        branch=case.get(modality);r={'event_id':case['event_id'],'observation_id':None,'status':'unavailable','attack_score':None,'attack_type':None}
        if branch is not None:
            profile,features=PROFILES[modality];r['observation_id']=branch.get('observation_id')
            if not r['observation_id'] or branch.get('feature_profile_id')!=profile or pr.get('feature_profile_id')!=profile or set(branch.get('features',{}))!=set(features):
                r['status']='invalid_input'
            else:
                values=branch['features']
                cats=set(NETWORK_PROFILE['categorical']) if modality=='nids' else set()
                if any(v is not None and (isinstance(v,bool) or not isinstance(v,(int,float)) or not np.isfinite(v) or v<0) for k,v in values.items() if 'imbalance' not in k and k not in cats) or any(v is not None and (isinstance(v,bool) or not isinstance(v,(int,float)) or not np.isfinite(v) or not 0<=v<=1) for k,v in values.items() if 'imbalance' in k):
                    r['status']='invalid_input'
                else:
                    try:
                        x=pd.DataFrame([{f:values[f] if values[f] is not None else np.nan for f in features}])
                        if modality=='nids' and not observable(x).iloc[0]:
                            r['status']='invalid_input';evidence[modality]=r;continue
                        pipe=joblib.load(run/'pipeline.joblib')
                        score=float(pipe.predict_proba(x)[:,list(pipe.classes_).index(1)][0])
                        if not np.isfinite(score) or not 0<=score<=1:raise ValueError('Invalid attack score')
                        r.update(status='ok',attack_score=score)
                    except Exception:
                        r['status']='error'
        evidence[modality]=r
    return dict(final_result(evidence['nids'],evidence['hids'],policy['weight_nids'],policy['threshold']),evidence=evidence,
        evaluation_id=case['evaluation_id'],score_semantics='weighted_attack_score_not_incident_probability')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['data','nids-run','hids-run','policy','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--split',choices=['fusion_validation','test'],required=True);p.add_argument('--event-id',required=True);a=p.parse_args()
    write(a.out,infer(paired_case(a.data,a.split,a.event_id),a.nids_run,a.hids_run,json.loads(a.policy.read_text(encoding='utf-8'))))
