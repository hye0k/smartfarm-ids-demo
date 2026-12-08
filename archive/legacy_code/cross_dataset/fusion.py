"""Protocol gate around generic fusion: require reviewed external-only lineage."""
from pathlib import Path
import argparse,json,re
from COMMON.backend.output_fusion import select,evaluate
from archive.legacy_code.cross_dataset.prepare import PROTOCOL,sha,write

def validate_provenance(p,batch):
    if p.get('protocol_id')!=PROTOCOL or p.get('modality')!=batch['modality']:raise ValueError('Wrong experiment/modality provenance')
    if p.get('technical_check_only') is not False:raise ValueError('Technical model cannot enter final evaluation')
    for key in ['training_datasets','preprocessing_fit_datasets','individual_model_selection_datasets']:
        values=p.get(key)
        if not isinstance(values,list) or not values or any(not isinstance(v,str) or not v.strip() for v in values):raise ValueError('External dataset lineage required: '+key)
        if any(re.sub('[^a-z0-9]','',v.lower()).startswith('xiiot') or re.sub('[^a-z0-9]','',v.lower()).startswith('xjoint') for v in values):raise ValueError('X target cannot train/select individual models')
    if p.get('target_used_for_model_fit') is not False or p.get('target_used_for_model_selection') is not False:raise ValueError('Target model-development use forbidden')
    if p.get('feature_alignment_status')!='approved_with_exporter_caveat':raise ValueError('Input alignment not approved')
    if not re.fullmatch('[a-f0-9]{64}',p.get('feature_mapping_sha256','')):raise ValueError('Reviewed mapping fingerprint required')
    if batch['modality']=='nids':
        from archive.legacy_code.cross_dataset.network import FEATURES,PROFILE
        features=p.get('model_input_features',[])
        if p.get('feature_profile_id')!=PROFILE['feature_profile_id'] or not isinstance(features,list) or len(features)!=len(set(features)) or not 10<=len(features)<=len(FEATURES) or not set(features).issubset(FEATURES):
            raise ValueError('NIDS requires at least 10 reviewed logical input features')
    # Metadata declarations require human review; this cannot audit a dishonest training program.

def run(stage,n,h,truth,npv,hpv,out,policy=None):
    nb=json.loads(n.read_text(encoding='utf-8'));hb=json.loads(h.read_text(encoding='utf-8'));t=json.loads(truth.read_text(encoding='utf-8'))
    if not nb.get('evaluation_id','').startswith('external-x:'):raise ValueError('New target-only evaluation identity required')
    for batch,path in [(nb,npv),(hb,hpv)]:
        validate_provenance(json.loads(path.read_text(encoding='utf-8')),batch)
        if batch['system_sha256']!=sha(path):raise ValueError('System provenance hash mismatch')
    result=select(nb,hb,t) if stage=='select' else evaluate(nb,hb,t,json.loads(policy.read_text(encoding='utf-8')))
    result['experiment_protocol']=PROTOCOL
    result['model_development_domain']='external_sources_only'
    result['fusion_policy_domain']='X-IIoTID fusion_validation; target policy calibration, not zero-shot fusion'
    write(out,result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['select','test'])
    for name in ['nids','hids','truth','nids-provenance','hids-provenance','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--policy',type=Path);a=p.parse_args()
    if a.stage=='test' and not a.policy:p.error('--policy required')
    run(a.stage,a.nids,a.hids,a.truth,a.nids_provenance,a.hids_provenance,a.out,a.policy)
