"""Data/readiness audit only. Never trains or computes held-out predictions."""
from pathlib import Path
import argparse
from archive.legacy_code.joint_ids.common import PARTS,dataset,load_view,sha,write


def check(data,development_only=False):
    m=dataset(data);seen={k:set() for k in ['pair_id','group_id','nominal_10s_bucket','resource_hash','network_hash']};rows={}
    for part in (PARTS[:2] if development_only else PARTS):
        xn,i=load_view(data,part,'nids');xh,j=load_view(data,part,'hids')
        if not i.equals(j):raise ValueError('Network/host ground truth differs')
        for key in seen:
            if seen[key].intersection(i[key]):raise ValueError('Cross-partition reuse: '+key)
            seen[key].update(i[key])
        if not i.nids_observation_id.is_unique or not i.hids_observation_id.is_unique:raise ValueError('Repeated observation')
        if not set(i.attack_fine)<=set(m['class_order']):raise ValueError('Unknown type label')
        if i.target_binary.ne(i.attack_fine.ne('Normal').astype(int)).any():raise ValueError('Binary labels differ')
        rows[part]={'pairs':len(i),'normal':int(i.target_binary.eq(0).sum()),'attack':int(i.target_binary.eq(1).sum())}
    if set(m['profiles']['nids']['features'])&set(m['profiles']['hids']['features']):raise ValueError('Feature view overlap')
    return {'status':'passed','scope':'dataset hashes, paired IDs, feature/label isolation and split overlap; not performance',
        'dataset_id':m['dataset_id'],'manifest_sha256':sha(data/'manifest.json'),'rows':rows,
        'development_only':development_only,'fusion_and_test_cross_checks_completed':not development_only,
        'test_predictions_generated':False,'raw_alignment_independently_verified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--development-only',action='store_true')
    a=p.parse_args();r=check(a.data,a.development_only);write(a.out,r);print(r)


if __name__=='__main__':main()
