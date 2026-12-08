"""Optional X-data model adapter; custom HIDS needs only ids_output contract."""
from pathlib import Path
import argparse
import joblib
from archive.legacy_code.joint_ids.common import load_view,dataset,probabilities,read,write,sha
from COMMON.backend.output_fusion import check_batch


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['data','run','out']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--split',choices=['fusion_validation','test'],required=True);a=p.parse_args()
    m=dataset(a.data);manifest=read(a.run/'manifest.json');modality=manifest['modality']
    if manifest['split_manifest_sha256']!=sha(a.data/'manifest.json'):raise ValueError('Wrong dataset model')
    if manifest['artifact_sha256']!=sha(a.run/'pipeline.joblib'):raise ValueError('Changed model')
    if read(a.run/'run_meta.json')['technical_check_only']:raise ValueError('Technical model cannot supply actual evaluation scores')
    # Only restore trusted teammate-produced artifacts; joblib may execute code.
    pipe=joblib.load(a.run/'pipeline.joblib');x,index=load_view(a.data,a.split,modality)
    values=probabilities(pipe,x,m['class_order']);normal=m['class_order'].index('Normal')
    result={'contract_version':'output-fusion-v1','evaluation_id':'x-joint:'+sha(a.data/'manifest.json'),
            'split':a.split,'modality':modality,'system_sha256':sha(a.run/'manifest.json'),'records':[]}
    for r,prob in zip(index.itertuples(),values):
        label=m['class_order'][int(prob.argmax())]
        result['records'].append({'event_id':r.pair_id,'observation_id':getattr(r,modality+'_observation_id'),
                'status':'ok','attack_score':float(1-prob[normal]),'attack_type':None if label=='Normal' else label})
    check_batch(result);write(a.out,result);print('Saved IDS output; not a selected final policy')
