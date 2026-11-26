"""Apply a frozen external-source NIDS to paired X inputs without reading truth."""
from pathlib import Path
import argparse,json
import joblib,numpy as np,pandas as pd
from backend.output_fusion import check_batch
from cross_dataset.prepare import PROTOCOL,sha,write

def export(data,run,part,out):
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'));pr=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'))
    if m.get('protocol_id')!=PROTOCOL or m.get('model_training_permitted') is not False:raise ValueError('Target-only X data required')
    if pr.get('protocol_id')!=PROTOCOL or pr.get('modality')!='nids' or pr.get('technical_check_only') is not False:raise ValueError('Frozen full external NIDS required')
    if pr['artifact_sha256']!=sha(run/'pipeline.joblib'):raise ValueError('Changed model artifact')
    if pr['feature_profile_id']!=m['profiles']['nids']['feature_profile_id']:raise ValueError('Source/target input profile mismatch')
    path=data/part/'inputs'/'nids.parquet';record=next(r for r in m['files'] if r['file']==f'{part}/inputs/nids.parquet')
    if sha(path)!=record['sha256']:raise ValueError('Changed target input')
    x=pd.read_parquet(path);pipe=joblib.load(run/'pipeline.joblib');p=pipe.predict_proba(x[m['profiles']['nids']['features']])[:,list(pipe.classes_).index(1)]
    if not np.isfinite(p).all():raise ValueError('Invalid prediction scores')
    result={'contract_version':'output-fusion-v1','evaluation_id':'external-x:'+sha(data/'manifest.json'),'split':part,'modality':'nids',
            'system_sha256':sha(run/'system_provenance.json'),'records':[]}
    for pair,score in zip(x.pair_id,p):
        prefix,number=pair.split(':',1)
        if prefix!='xjoint':raise ValueError('Unknown X observation ID mapping')
        result['records'].append({'event_id':pair,'observation_id':'xn:'+number,'status':'ok','attack_score':float(score),'attack_type':None})
    check_batch(result);write(out,result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','run','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--split',choices=['fusion_validation','test'],required=True);a=p.parse_args();export(a.data,a.run,a.split,a.out)
