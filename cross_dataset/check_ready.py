"""Check source development files and optionally paired target data; no fitting."""
from pathlib import Path
import argparse,json
import pandas as pd
from cross_dataset.prepare import PROTOCOL,sha,write,fingerprint

def check(root,source_only=False):
    source=root/'source_nids';m=json.loads((source/'manifest.json').read_text(encoding='utf-8'))
    if m.get('protocol_id')!=PROTOCOL or m.get('target_data_used') is not False:raise ValueError('Wrong source protocol')
    for record in m['files']:
        path=source/record['file']
        if sha(path)!=record['sha256']:raise ValueError('Source hash mismatch: '+record['file'])
        if len(pd.read_parquet(path))!=record['rows']:raise ValueError('Source row count mismatch')
    a=pd.read_parquet(source/'train_labels.parquet');b=pd.read_parquet(source/'model_validation_labels.parquet')
    if set(a.feature_hash)&set(b.feature_hash):raise ValueError('Source feature overlap')
    report={'protocol_id':PROTOCOL,'nids_source_files_valid':True,'nids_source_development_rows':m['splits'],
            'hids_external_source_ready':False,'fusion_ready':False,'target_checked':False,
            'reason':'External HIDS source and source-to-X input alignment not approved'}
    if source_only:return report
    target=root/'target_x';t=json.loads((target/'manifest.json').read_text(encoding='utf-8'))
    if t.get('protocol_id')!=PROTOCOL or t.get('model_training_permitted') is not False or t.get('individual_model_selection_permitted') is not False:
        raise ValueError('Target-only use required')
    for r in t['files']:
        if sha(target/r['file'])!=r['sha256']:raise ValueError('Target file hash mismatch')
    groups={};hashes={};events={};domains=set(a.feature_hash)|set(b.feature_hash);overlap={}
    for part in ['fusion_validation','test']:
        n=pd.read_parquet(target/part/'inputs/nids.parquet');h=pd.read_parquet(target/part/'inputs/hids.parquet')
        ix=pd.read_parquet(target/part/'index.parquet');truth=json.loads((target/part/'ground_truth/truth.json').read_text(encoding='utf-8'))
        if not n.pair_id.equals(h.pair_id) or not n.pair_id.equals(ix.pair_id) or not n.pair_id.is_unique:raise ValueError('Target pairing/order mismatch')
        if n.pair_id.tolist()!=[r['event_id'] for r in truth['records']]:raise ValueError('Truth identity mismatch')
        if ix.target_binary.tolist()!=[r['y_true'] for r in truth['records']]:raise ValueError('Truth labels mismatch')
        if truth['evaluation_id']!='external-x:'+sha(target/'manifest.json'):raise ValueError('Evaluation ID mismatch')
        groups[part]=set(ix.target_group_id);hashes[part]=set(fingerprint(n));events[part]=set(n.pair_id)
        overlap[part]=int(fingerprint(n).isin(domains).sum())
        for modality in ['nids','hids']:
            temp=json.loads((target/part/'output_templates'/f'{modality}.json').read_text(encoding='utf-8'))
            if any(r['status']!='unavailable' or r['attack_score'] is not None for r in temp['records']):raise ValueError('Template pretends to predict')
    for collections in [groups,hashes,events]:
        if collections['fusion_validation']&collections['test']:raise ValueError('Target validation/test reuse')
    report.update(target_checked=True,target_splits=t['splits'],source_target_exact_common5_overlap_rows=overlap,
                  caveat='Source/target input coincidences may exist even across datasets; this is not proof of shared physical events or leakage')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--source-only',action='store_true');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    r=check(a.data,a.source_only);write(a.out,r);print(json.dumps(r,ensure_ascii=True))
