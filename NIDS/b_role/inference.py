"""B-only output runner: preserve frozen binary scores; optionally withhold weak type names."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np,pandas as pd
from archive.legacy_code.independent_ids.infer import load_team
from archive.legacy_code.independent_ids.inputs import adapt
from COMMON.backend.output_fusion import check_batch,digest


def validate_policy(policy,run,classes):
    wanted=hashlib.sha256((Path(run)/'pipeline.joblib').read_bytes()).hexdigest()
    if policy.get('policy_version')!='B-type-abstention-v1' or policy.get('source_model_sha256')!=wanted:
        raise ValueError('B type policy/model mismatch')
    if policy.get('selection_split')!='model_validation' or policy.get('target_used_for_selection') is not False:
        raise ValueError('Policy requires source validation-only selection')
    for key in ['attack_threshold','minimum_type_score','minimum_type_margin']:
        value=policy.get(key)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not np.isfinite(value) or not 0<=value<=1:
            raise ValueError('Invalid policy value: '+key)
    original=json.loads((Path(run)/'individual_decision_policy.json').read_text(encoding='utf-8'))
    if policy['attack_threshold']!=original['threshold']:raise ValueError('Do not change frozen binary cutoff')
    allowed=policy.get('allowed_types')
    if not isinstance(allowed,list) or len(set(allowed))!=len(allowed) or not set(allowed).issubset(classes):
        raise ValueError('Invalid allowed type names')


def collect_evidence(pipe,frame,threshold=.42):
    """No labels are accepted here; stage2 only runs for stage1-positive rows."""
    scores=np.asarray(pipe.detector.predict_proba(frame)[:,list(pipe.detector.classes_).index(1)],dtype=float)
    if scores.shape!=(len(frame),) or not np.isfinite(scores).all() or (scores<0).any() or (scores>1).any():
        raise ValueError('Invalid attack scores')
    flagged=scores>=threshold;ids=np.flatnonzero(flagged)
    candidates=np.full(len(frame),None,dtype=object);maximum=np.full(len(frame),np.nan);margin=np.full(len(frame),np.nan)
    if len(ids):
        p=np.asarray(pipe.type_classifier.predict_proba(frame.iloc[ids]),dtype=float)
        if p.shape!=(len(ids),len(pipe.class_names)) or not np.isfinite(p).all() or (p<0).any() or (p>1).any() or not np.allclose(p.sum(1),1,atol=1e-5):
            raise ValueError('Invalid conditional type scores')
        candidates[ids]=np.asarray(pipe.class_names)[p.argmax(1)]
        ordered=np.sort(p,axis=1);maximum[ids]=ordered[:,-1];margin[ids]=ordered[:,-1]-ordered[:,-2]
    return dict(attack_score=scores,flagged=flagged,candidate=candidates,maximum=maximum,margin=margin)


def apply_policy(evidence,policy):
    flagged=evidence['flagged']
    supported=np.isin(evidence['candidate'],policy['allowed_types'])
    enough=(evidence['maximum']>=policy['minimum_type_score'])&(evidence['margin']>=policy['minimum_type_margin'])
    named=flagged&supported&enough
    types=np.where(named,evidence['candidate'],None)
    reasons=np.where(~flagged,'no_attack_alarm',np.where(~supported,'type_support_insufficient',np.where(~enough,'type_score_insufficient','type_estimated')))
    return types,reasons,named


def run_batch(cases,run,policy,evaluation_id,split='demo'):
    spec,pipe,model_fingerprint=load_team(run,'nids')
    if not hasattr(pipe,'type_classifier') or not hasattr(pipe,'detector'):raise ValueError('Use frozen two-stage B release')
    validate_policy(policy,run,pipe.class_names)
    if split not in ['demo','fusion_validation','test']:raise ValueError('Invalid output split')
    if not cases or len({c['event_id'] for c in cases})!=len(cases):raise ValueError('Unique nonempty events required')
    source=hashlib.sha256(Path(__file__).read_text(encoding='utf-8').encode('utf-8')).hexdigest()
    fingerprint=digest(dict(model_system_sha256=model_fingerprint,type_policy=policy,B_inference_source_text_sha256=source))
    batch=dict(contract_version='output-fusion-v1',evaluation_id=evaluation_id,split=split,modality='nids',system_sha256=fingerprint,records=[])
    diagnostics=[]
    for case in cases:
        a=adapt(case,spec)
        record=dict(event_id=case['event_id'],observation_id=a['observation_id'] or 'nids:unavailable:'+case['event_id'],status=a['status'],attack_score=None,attack_type=None)
        diagnostic=dict(event_id=case['event_id'],**a['diagnostics'])
        if a['status']=='ok':
            x=a['frame'];numeric=x[spec['features']].apply(pd.to_numeric,errors='coerce').to_numpy(float)
            flags=numeric[:,[spec['features'].index(k) for k in ['TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS']]]
            protocol=numeric[0,spec['features'].index('PROTOCOL')]
            valid=np.isfinite(numeric).all() and (numeric>=0).all() and (flags<=255).all() and (flags%1==0).all() and protocol<=255 and protocol%1==0
            if not valid:
                record['status']='invalid_input';diagnostic['reason']='invalid_NF_Farm13_values'
            else:
                x=x.copy();x['PROTOCOL']=x.PROTOCOL.map(lambda v:str(int(float(v))))
                try:
                    e=collect_evidence(pipe,x,policy['attack_threshold']);types,reasons,_=apply_policy(e,policy)
                    record.update(attack_score=float(e['attack_score'][0]),attack_type=types[0])
                    diagnostic.update(type_state=str(reasons[0]),binary_attack_detected=bool(e['flagged'][0]),type_max_score=float(e['maximum'][0]) if e['flagged'][0] else None,type_margin=float(e['margin'][0]) if e['flagged'][0] else None)
                except Exception:
                    record.update(status='error',attack_score=None,attack_type=None);diagnostic['reason']='B_model_execution_error'
        batch['records'].append(record);diagnostics.append(diagnostic)
    check_batch(batch)
    return batch,dict(records=diagnostics,type_policy_version=policy['policy_version'],note='Unknown type does not mean normal; model scores are not calibrated incident probabilities.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['cases','run','policy','out','diagnostics-out']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--evaluation-id',required=True);p.add_argument('--split',choices=['demo','fusion_validation','test'],default='demo');a=p.parse_args()
    cases=[json.loads(line) for line in a.cases.read_text(encoding='utf-8').splitlines() if line.strip()]
    batch,diagnostic=run_batch(cases,a.run,json.loads(a.policy.read_text(encoding='utf-8')),a.evaluation_id,a.split)
    for path,value in [(a.out,batch),(a.diagnostics_out,diagnostic)]:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
