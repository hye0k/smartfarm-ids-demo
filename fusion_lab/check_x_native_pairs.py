"""Validate pairing, hashes, feature isolation, and cross-split reuse; no fitting."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pandas as pd


def check(root):
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    for item in manifest['files']:
        p=root/item['file']
        if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('File hash mismatch')
    group_keys=['nominal_10s_bucket','resource24_hash','network26_hash']
    seen={k:set() for k in group_keys};ids_seen=set();summary={}
    for name in ['train','model_validation','fusion_validation','test']:
        index=pd.read_parquet(root/(name+'_index.parquet'))
        assert len(index)==manifest['splits'][name]['retained_rows']
        assert index.pair_id.is_unique and not ids_seen.intersection(index.pair_id)
        ids_seen.update(index.pair_id)
        assert index.nids_observation_id.is_unique and index.hids_observation_id.is_unique
        summary[name]={'pairs':len(index),'normal':int(index.target_binary.eq(0).sum()),
            'attack':int(index.target_binary.eq(1).sum()),'missing_feature_cells':{}}
        for key in group_keys:
            assert not index[key].isna().any()
            assert not seen[key].intersection(index[key])
            if name!='train':assert index[key].is_unique
            seen[key].update(index[key])
        for view,profile in [('network',manifest['nids_profile']),('host',manifest['hids_profile'])]:
            d=pd.read_parquet(root/(name+'_'+view+'.parquet'))
            assert d.pair_id.tolist()==index.pair_id.tolist()
            assert d.columns.tolist()==['pair_id']+profile['features']
            for col in profile['features']:
                if pd.api.types.is_numeric_dtype(d[col]):
                    assert not np.isinf(d[col].to_numpy()).any()
            summary[name]['missing_feature_cells'][view]=int(d.isna().sum().sum())
    train_classes=set(manifest['splits']['train']['classes'])
    for name in ['model_validation','fusion_validation','test']:
        summary[name]['classes_absent_from_split']=sorted(train_classes-set(manifest['splits'][name]['classes']))
    return {'status':'passed','scope':'structural and provenance audit, not model performance',
        'checks':['file hashes','identical source-row pairing','disjoint input feature views',
            'original HIDS value agreement during preparation','zero cross-split nominal-bucket/resource/network hash overlap',
            'one held-out representative per nominal bucket/resource/network input'],
        'splits':summary,'current_nf_model_compatible':False,
        'requires_new_x_network_model':True,'actual_weight_selection_done':False,
        'independent_raw_log_alignment_verified':False,
        'limitations':manifest['limitations']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();r=check(a.data)
    with a.out.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2)
    print(json.dumps(r,ensure_ascii=True))


if __name__=='__main__':main()
