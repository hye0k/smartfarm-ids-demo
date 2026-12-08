"""Distinguish independently trainable source data from supported paired evaluation."""
from pathlib import Path
import argparse,json
import pandas as pd
from archive.legacy_code.independent_ids import PROTOCOL
from archive.legacy_code.independent_ids.nf import PROFILE as NF_PROFILE,SOURCE
from archive.legacy_code.cross_dataset.host import HOST_PROFILE,HOST_SOURCE
from archive.legacy_code.cross_dataset.prepare import sha,write

def check(data,modality='both'):
    requested=['nids','hids'] if modality=='both' else [modality];report={}
    for mod in requested:
        folder=data/f'source_{mod}';m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        if m.get('protocol_id')!=PROTOCOL or m.get('target_data_used') is not False or m['profile']!=(NF_PROFILE if mod=='nids' else HOST_PROFILE) or m['source_dataset']!=(SOURCE if mod=='nids' else HOST_SOURCE):raise ValueError('Wrong independent source input profile')
        for f in m['files']:
            p=folder/f['file']
            if sha(p)!=f['sha256']:raise ValueError('Changed source file')
            if len(pd.read_parquet(p))!=f['rows']:raise ValueError('Source row count mismatch')
        labels=[]
        for part in ['train','model_validation']:
            x=pd.read_parquet(folder/f'{part}_inputs.parquet');y=pd.read_parquet(folder/f'{part}_labels.parquet')
            if not x.row_id.equals(y.row_id) or x.columns.tolist()!=['row_id']+m['profile']['features'] or set(y.target_binary)!={0,1}:raise ValueError('Source input/label/profile mismatch')
            labels.append(y)
        a,b=labels
        if set(a.feature_hash)&set(b.feature_hash):raise ValueError('Source repeated input across splits')
        group='endpoint_group' if mod=='nids' else 'Hash'
        if set(a[group])&set(b[group]):raise ValueError('Source dependency group crosses partitions')
        report[mod]={'features':len(m['profile']['features']),'source':m['source_dataset'],'splits':m['splits']}
    return {'protocol_id':PROTOCOL,'source_modeling_ready':True,'verified_sources':report,
        'joint_evaluation_ready':False,'fusion_weight_selection_ready':False,
        'reason':'Current X CSV cannot supply all NF32 fields. Real paired observations and team adapter acceptance are required.',
        'old_ton13_x_path':'limited-feature reference only, not evidence that NF32 is supported'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--modality',choices=['nids','hids','both'],default='both');p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=check(a.data,a.modality);write(a.out,r);print(json.dumps(r),flush=True)
