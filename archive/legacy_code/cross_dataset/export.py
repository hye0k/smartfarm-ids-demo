"""Apply a frozen external-source IDS to paired X inputs without reading truth."""
from pathlib import Path
import argparse,json
import joblib,numpy as np,pandas as pd
from COMMON.backend.output_fusion import check_batch
from archive.legacy_code.cross_dataset.prepare import PROTOCOL,sha,write
from archive.legacy_code.cross_dataset.network import observable

def export(data,run,part,out):
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'));pr=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'))
    if m.get('protocol_id')!=PROTOCOL or m.get('model_training_permitted') is not False:raise ValueError('Target-only X data required')
    if pr.get('protocol_id')!=PROTOCOL or pr.get('modality') not in ['nids','hids'] or pr.get('technical_check_only') is not False:raise ValueError('Frozen full external IDS required')
    modality=pr['modality']
    if pr['artifact_sha256']!=sha(run/'pipeline.joblib'):raise ValueError('Changed model artifact')
    if pr.get('training_config_sha256')!=sha(run/'training_config.json'):raise ValueError('Changed training configuration')
    if pr['feature_profile_id']!=m['profiles'][modality]['feature_profile_id']:raise ValueError('Source/target input profile mismatch')
    path=data/part/'inputs'/f'{modality}.parquet';record=next(r for r in m['files'] if r['file']==f'{part}/inputs/{modality}.parquet')
    if sha(path)!=record['sha256']:raise ValueError('Changed target input')
    x=pd.read_parquet(path);pipe=joblib.load(run/'pipeline.joblib')
    valid=observable(x).to_numpy() if modality=='nids' else np.ones(len(x),dtype=bool)
    p=np.full(len(x),np.nan)
    if valid.any():p[valid]=pipe.predict_proba(x.loc[valid,m['profiles'][modality]['features']])[:,list(pipe.classes_).index(1)]
    if not np.isfinite(p[valid]).all():raise ValueError('Invalid prediction scores')
    result={'contract_version':'output-fusion-v1','evaluation_id':'external-x:'+sha(data/'manifest.json'),'split':part,'modality':modality,
            'system_sha256':sha(run/'system_provenance.json'),'records':[]}
    for pair,score,ok in zip(x.pair_id,p,valid):
        prefix,number=pair.split(':',1)
        if prefix!='xjoint':raise ValueError('Unknown X observation ID mapping')
        result['records'].append({'event_id':pair,'observation_id':('xn:' if modality=='nids' else 'xh:')+number,'status':'ok' if ok else 'invalid_input','attack_score':float(score) if ok else None,'attack_type':None})
    check_batch(result);write(out,result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','run','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--split',choices=['fusion_validation','test'],required=True);a=p.parse_args();export(a.data,a.run,a.split,a.out)
