"""Check source packages and reserved raw cases without claiming adapter compatibility."""
from pathlib import Path
import argparse,json
import pandas as pd
from archive.legacy_code.cross_dataset.prepare import sha

def check(data):
    data=Path(data);report={}
    for name in ['nids_development','hids_optional']:
        folder=data/name
        if not folder.exists():continue
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        if manifest.get('protocol_id')!='team-ids-v7':raise ValueError('Wrong current source package')
        for entry in manifest['files']:
            if sha(folder/entry['file'])!=entry['sha256']:raise ValueError('Changed development input')
        for part in ['train','model_validation']:
            x=pd.read_parquet(folder/f'{part}_inputs.parquet');y=pd.read_parquet(folder/f'{part}_labels.parquet')
            if not x.row_id.equals(y.row_id) or x.columns.tolist()!=['row_id']+manifest['profile']['features']:raise ValueError('Input/label linkage mismatch')
        report[name]=manifest['splits']
    joint=data/'integration_reserved'
    if joint.exists():
        m=json.loads((joint/'manifest.json').read_text(encoding='utf-8'))
        for entry in m['files']:
            if sha(joint/entry['file'])!=entry['sha256']:raise ValueError('Changed reserved data')
        a,b=[pd.read_parquet(joint/p/'pair_index.parquet') for p in ['fusion_validation','test']]
        if set(a.pair_id)&set(b.pair_id) or set(a.target_group_id)&set(b.target_group_id):raise ValueError('Reserved group overlap')
        report['integration_reserved']=m['split_counts']
    return {'protocol_id':'team-ids-v7','verified':report,'source_modeling_ready':bool(report.get('nids_development') or report.get('hids_optional')),'joint_adapter_ready':False,'weight_selection_ready':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);a=p.parse_args();print(json.dumps(check(a.data)))
