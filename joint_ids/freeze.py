"""Lock exactly four v2 role models before fusion-validation or test inference."""
from pathlib import Path
import argparse
from backend.contract_runtime import validate
from joint_ids.common import ROLES,dataset,read,write,sha


def freeze(data,runs,out,technical=False):
    m=dataset(data);entries=[]
    for role,path in zip(ROLES,runs):
        manifest=read(path/'manifest.json');meta=read(path/'run_meta.json');validate('model_manifest',manifest)
        if meta['role']!=role or manifest['modality']!=ROLES[role][0]:raise ValueError('Role/branch mismatch')
        if meta['technical_check_only']!=technical:raise ValueError('Smoke/final models cannot be mixed')
        if manifest['split_manifest_sha256']!=sha(data/'manifest.json'):raise ValueError('Old dataset model forbidden')
        if meta['fusion_validation_used'] or meta['test_used']:raise ValueError('Held-out data already used in fit/selection')
        if sha(path/'training_config.json')!=meta['training_config_sha256']:raise ValueError('Training configuration changed')
        for name,key in [('pipeline.joblib','artifact_sha256'),('feature_contract.json','feature_profile_sha256')]:
            if sha(path/name)!=manifest[key]:raise ValueError('Changed model/profile')
        entries.append({'role':role,'run_path':str(path.resolve()),'model_id':manifest['model_id'],'modality':manifest['modality'],
            'algorithm':manifest['algorithm'],'artifact_sha256':manifest['artifact_sha256'],
            'profile_sha256':manifest['feature_profile_sha256'],'manifest_sha256':sha(path/'manifest.json'),
            'run_meta_sha256':sha(path/'run_meta.json'),'class_order':manifest['class_order']})
        entries[-1]['training_config_sha256']=sha(path/'training_config.json')
    if len({e['model_id'] for e in entries})!=4:raise ValueError('Four distinct role models required')
    for branch in ['nids','hids']:
        group=[e for e in entries if e['modality']==branch]
        if len({e['algorithm'] for e in group})!=2:raise ValueError('Choose two different algorithms in each IDS')
        if len({e['profile_sha256'] for e in group})!=1 or any(e['class_order']!=m['class_order'] for e in group):raise ValueError('Different branch profiles or classes')
    lock={'protocol_version':'joint-v2','technical_check_only':technical,'dataset_id':m['dataset_id'],
        'data_manifest_sha256':sha(data/'manifest.json'),'within_branch_weights':[.5,.5],'models':entries}
    write(out,lock);return lock


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True)
    for role in ROLES:p.add_argument('--'+role.lower(),type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--technical-check',action='store_true');a=p.parse_args()
    freeze(a.data,[getattr(a,r.lower()) for r in ROLES],a.out,a.technical_check);print('Four role models locked; no held-out predictions generated')


if __name__=='__main__':main()
