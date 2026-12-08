"""Validate the current external source packages and paired target data."""
from pathlib import Path
import argparse,json
import pandas as pd
from archive.legacy_code.cross_dataset.prepare import PROTOCOL,sha,write,fingerprint
from archive.legacy_code.cross_dataset.host import HOST_SOURCE,HOST_PROFILE,host_hash
from archive.legacy_code.cross_dataset.network import TON_SOURCE,PROFILE as NETWORK_PROFILE,hashes as network_hash,observable

def check(root,source_only=False,modality='both'):
    requested=['nids','hids'] if modality=='both' else [modality]
    manifests={};source_hashes={}
    for branch in requested:
        source=root/f'source_{branch}';m=json.loads((source/'manifest.json').read_text(encoding='utf-8'))
        expected=TON_SOURCE if branch=='nids' else HOST_SOURCE
        if m.get('protocol_id')!=PROTOCOL or m.get('source_dataset')!=expected or m.get('target_data_used') is not False:raise ValueError('Wrong external source protocol')
        if m['profile']!=(NETWORK_PROFILE if branch=='nids' else HOST_PROFILE):raise ValueError('Unreviewed input profile')
        for record in m['files']:
            path=source/record['file']
            if sha(path)!=record['sha256']:raise ValueError('Source file hash mismatch')
            if len(pd.read_parquet(path))!=record['rows']:raise ValueError('Source row count mismatch')
        a=pd.read_parquet(source/'train_labels.parquet');b=pd.read_parquet(source/'model_validation_labels.parquet')
        if set(a.feature_hash)&set(b.feature_hash):raise ValueError('Source feature reuse')
        if branch=='hids' and set(a.Hash)&set(b.Hash):raise ValueError('HIDS program identity reuse')
        if branch=='nids' and set(a.endpoint_group)&set(b.endpoint_group):raise ValueError('Source endpoint pair reuse')
        source_hashes[branch]=set(a.feature_hash)|set(b.feature_hash);manifests[branch]=m
    report={'protocol_id':PROTOCOL,'verified_sources':{k:m['splits'] for k,m in manifests.items()},
        'requested_source_data_ready':True,'hids_external_source_ready':True if 'hids' in requested else None,
        'target_checked':False,'frozen_models_provided':False,'fusion_ready':False,
        'reason':'Data verification does not train/freeze models or select a fusion policy'}
    if source_only:return report
    target=root/'target_x';t=json.loads((target/'manifest.json').read_text(encoding='utf-8'))
    if t.get('protocol_id')!=PROTOCOL or t.get('model_training_permitted') is not False or t.get('individual_model_selection_permitted') is not False:raise ValueError('Target-only use required')
    for r in t['files']:
        if sha(target/r['file'])!=r['sha256']:raise ValueError('Target file hash mismatch')
    seen={};overlap={}
    for part in ['fusion_validation','test']:
        tables={b:pd.read_parquet(target/part/'inputs'/f'{b}.parquet') for b in ['nids','hids']}
        ix=pd.read_parquet(target/part/'index.parquet');truth=json.loads((target/part/'ground_truth/truth.json').read_text(encoding='utf-8'))
        n,h=tables['nids'],tables['hids']
        if not n.pair_id.equals(h.pair_id) or not n.pair_id.equals(ix.pair_id) or not n.pair_id.is_unique:raise ValueError('Target pairing mismatch')
        if n.pair_id.tolist()!=[r['event_id'] for r in truth['records']] or ix.target_binary.tolist()!=[r['y_true'] for r in truth['records']]:raise ValueError('Truth identity/labels mismatch')
        if truth['evaluation_id']!='external-x:'+sha(target/'manifest.json'):raise ValueError('Evaluation ID mismatch')
        hashes={'nids':network_hash(n),'hids':host_hash(h)}
        seen[part]={'groups':set(ix.target_group_id),'events':set(n.pair_id),**{b:set(v) for b,v in hashes.items()}}
        overlap[part]={b:int(hashes[b].isin(source_hashes[b]).sum()) for b in requested}
        for b in ['nids','hids']:
            temp=json.loads((target/part/'output_templates'/f'{b}.json').read_text(encoding='utf-8'))
            if any(r['status']!='unavailable' or r['attack_score'] is not None for r in temp['records']):raise ValueError('Template pretends to predict')
    for key in ['groups','events','nids','hids']:
        if seen['fusion_validation'][key]&seen['test'][key]:raise ValueError('Target validation/test reuse: '+key)
    report.update(target_checked=True,paired_evaluation_data_ready=True,target_splits=t['splits'],
        source_target_exact_input_overlap_rows=overlap,nids_observation_support=t['nids_observation_support'],
        caveat='Data shapes are comparable proxies; source/target acquisition, labels, workloads, and aggregation details differ')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--source-only',action='store_true')
    p.add_argument('--modality',choices=['nids','hids','both'],default='both');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    r=check(a.data,a.source_only,a.modality);write(a.out,r);print(json.dumps(r,ensure_ascii=True))
