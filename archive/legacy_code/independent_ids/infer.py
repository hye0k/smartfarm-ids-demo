"""Shared case -> team input adapters -> saved models -> common scores and one decision."""
from pathlib import Path
import argparse,json
import joblib,numpy as np
from archive.legacy_code.independent_ids import PROTOCOL
from archive.legacy_code.independent_ids.inputs import adapt,validate_spec
from archive.legacy_code.cross_dataset.prepare import sha,write
from COMMON.backend.output_fusion import final_result
from archive.legacy_code.independent_ids.model_output import model_output,verify_runtime_sources

def load_team(run,modality,demo=False):
    run=Path(run);pr=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'));spec=json.loads((run/'input_spec.json').read_text(encoding='utf-8'))
    validate_spec(spec)
    verify_runtime_sources(pr)
    if pr.get('protocol_id') not in {PROTOCOL,'team-ids-v7'} or pr.get('modality')!=modality or spec['modality']!=modality:raise ValueError('Wrong model/input-spec identity')
    if not demo and pr.get('technical_check_only') is not False:raise ValueError('Technical model is not a completed IDS')
    for key,name in [('artifact_sha256','pipeline.joblib'),('training_config_sha256','training_config.json'),('input_spec_sha256','input_spec.json')]:
        if pr.get(key)!=sha(run/name):raise ValueError('Changed model handoff: '+name)
    if pr.get('adapter_sha256')!=sha(Path(__file__).with_name('inputs.py')):raise ValueError('Changed reference adapter')
    if pr.get('model_input_features')!=spec['features']:raise ValueError('Model/input feature mismatch')
    if (run/'class_mapping.json').exists():
        for key,name in [('class_mapping_sha256','class_mapping.json'),('decision_policy_sha256','individual_decision_policy.json')]:
            if pr.get(key)!=sha(run/name):raise ValueError('Changed multiclass handoff: '+name)
    pipe=joblib.load(run/'pipeline.joblib')
    return spec,pipe,sha(run/'system_provenance.json')

def score_branch(case,run,modality,demo=False):
    spec,pipe,system_hash=load_team(run,modality,demo)
    a=adapt(case,spec);r={'event_id':case['event_id'],'observation_id':a['observation_id'] or modality+':unavailable:'+case['event_id'],
        'status':a['status'],'attack_score':None,'attack_type':None}
    if a['status']=='ok':
        try:
            scores,types=model_output(pipe,a['frame'],run)
            score=float(scores[0])
            if not np.isfinite(score) or not 0<=score<=1:raise ValueError('Invalid score')
            r['attack_score']=score
            r['attack_type']=types[0]
        except Exception:
            r['status']='error';a['diagnostics']={'reason':'model_execution_error'}
    return r,a['diagnostics'],system_hash

def infer(case,nids_run,hids_run,policy=None,demo=False):
    if demo:
        if case.get('pairing_kind')!='synthetic':raise ValueError('Demo mode requires explicit synthetic pairing label')
        weight,threshold=.5,.5
    else:
        if case.get('pairing_kind')!='observed' or not case.get('pairing_reference'):raise ValueError('Observed paired case evidence required')
        if not policy or policy.get('selection_split')!='fusion_validation' or policy.get('test_used_for_selection') is not False:raise ValueError('Frozen validation policy required')
        if case.get('evaluation_id')!=policy.get('evaluation_id'):raise ValueError('Case/policy evaluation mismatch')
        if case.get('split')=='test' and case['event_id'] in policy['validation_event_ids']:raise ValueError('Validation/test reuse')
        weight,threshold=policy['weight_nids'],policy['threshold']
    n,nd,ns=score_branch(case,nids_run,'nids',demo);h,hd,hs=score_branch(case,hids_run,'hids',demo)
    if not demo and (policy.get('nids_system_sha256')!=ns or policy.get('hids_system_sha256')!=hs):raise ValueError('Frozen model changed')
    return dict(final_result(n,h,weight,threshold),evidence={'nids':n,'hids':h},adapter_diagnostics={'nids':nd,'hids':hd},
        mode='synthetic_connection_demo' if demo else 'observed_paired_inference',
        limitations=['Reference demo weights are illustrative, not validated performance'] if demo else [])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['case','nids-run','hids-run','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--policy',type=Path);p.add_argument('--demo',action='store_true');a=p.parse_args()
    write(a.out,infer(json.loads(a.case.read_text(encoding='utf-8')),a.nids_run,a.hids_run,
        json.loads(a.policy.read_text(encoding='utf-8')) if a.policy else None,a.demo))
