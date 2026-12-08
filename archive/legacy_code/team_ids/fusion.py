"""Model-independent integration. Neither HIDS model files nor its feature schema are prescribed."""
from pathlib import Path
import argparse,json
from COMMON.backend.output_fusion import select,evaluate,digest
from COMMON.backend.contract_runtime import validate

def approve(nids,hids,truth,acceptance):
    if truth.get('pairing_kind')!='observed':raise ValueError('Actual paired observations required')
    if acceptance.get('evaluation_id')!=truth['evaluation_id']:raise ValueError('Adapter acceptance evaluation mismatch')
    if acceptance.get('model_development_used_target') is not False:raise ValueError('Reserved target cannot develop individual models')
    validate('pairing_spec',acceptance.get('pairing_spec'))
    validate('fusion_evaluation_spec',acceptance.get('evaluation_spec'))
    for name,batch in [('nids',nids),('hids',hids)]:
        proof=acceptance.get(name,{})
        if proof.get('system_sha256')!=batch['system_sha256']:raise ValueError('Frozen IDS changed')
        if proof.get('adapter_ready') is not True or not proof.get('review_reference'):raise ValueError('Review actual input conversion before selecting weights')
        if not proof.get('adapter_sha256') or not proof.get('required_input_coverage_reference'):raise ValueError('Adapter and required-input evidence required')
        if proof.get('structurally_missing_required_features')!=[]:raise ValueError('Cannot fabricate unavailable required features')
    if not acceptance.get('source_target_separation_reference'):raise ValueError('Source/target separation evidence required')

def run(stage,nids,hids,truth,acceptance,policy=None):
    approve(nids,hids,truth,acceptance)
    signature=digest(acceptance)
    if stage=='select':
        result=select(nids,hids,truth,acceptance['evaluation_spec']);result['adapter_acceptance_sha256']=signature
        return result
    if not policy or policy.get('adapter_acceptance_sha256')!=signature:raise ValueError('Frozen adapters/acceptance changed')
    return evaluate(nids,hids,truth,policy)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['select','test'])
    for name in ['nids','hids','truth','acceptance','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--policy',type=Path);a=p.parse_args()
    if a.stage=='test' and not a.policy:p.error('--policy required')
    read=lambda p:json.loads(p.read_text(encoding='utf-8'))
    result=run(a.stage,*[read(p) for p in [a.nids,a.hids,a.truth,a.acceptance]],read(a.policy) if a.policy else None)
    with a.out.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
