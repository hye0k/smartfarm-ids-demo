"""Optional within-IDS score average, independent of model families/features."""
import argparse,json
from pathlib import Path
from COMMON.backend.output_fusion import check_batch,digest,load


def average(left,right,weight=.5):
    a=check_batch(left);b=check_batch(right)
    if not 0<=weight<=1:raise ValueError('Weight outside [0,1]')
    if any(left[k]!=right[k] for k in ['evaluation_id','split','modality']) or set(a)!=set(b):raise ValueError('Unmatched within-IDS outputs')
    out={k:left[k] for k in ['contract_version','evaluation_id','split','modality']}
    out['system_sha256']=digest({'left':left['system_sha256'],'right':right['system_sha256'],'weight':weight,'method':'binary-score-average-v1'})
    out['records']=[]
    for event,x in a.items():
        y=b[event]
        if x['observation_id']!=y['observation_id']:raise ValueError('Different observation units')
        valid=x['status']==y['status']=='ok'
        out['records'].append(dict(x,status='ok' if valid else 'unavailable',
             attack_score=weight*x['attack_score']+(1-weight)*y['attack_score'] if valid else None,
             attack_type=x['attack_type'] if valid and x['attack_type']==y['attack_type'] else None))
    check_batch(out);return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['left','right','out']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--weight',type=float,default=.5);a=p.parse_args();result=average(load(a.left),load(a.right),a.weight)
    with a.out.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
