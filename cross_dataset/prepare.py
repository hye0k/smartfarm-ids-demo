"""Build source-only NF development and paired, target-only X evaluation data."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pandas as pd
from joint_ids.prepare import grouped_components

FEATURES=['ip_protocol','packets_total','packet_imbalance','ip_bytes_total','ip_byte_imbalance']
PROFILE={'feature_profile_id':'nf-x-network5-v1','features':FEATURES,'categorical':['ip_protocol'],
         'log1p':['packets_total','ip_bytes_total']}
PROTOCOL='external-train-x-eval-v3'

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def write(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def normalized(frame):
    out=frame[FEATURES].copy()
    for col in FEATURES:out[col]=pd.to_numeric(out[col],errors='coerce').astype(float)
    out=out.mask(~np.isfinite(out)|(out<0))
    for col in ['packet_imbalance','ip_byte_imbalance']:out[col]=out[col].mask(out[col]>1)
    return out

def x_network(frame):
    p=frame['Protocol'].astype('string').str.lower().map({'tcp':6.,'udp':17.,'icmp':1.})
    def num(c):return pd.to_numeric(frame[c],errors='coerce').astype(float)
    a,b=num('Scr_pkts'),num('Des_pkts');c,d=num('Scr_ip_bytes'),num('Des_ip_bytes')
    packets=a+b;ip_bytes=c+d
    return normalized(pd.DataFrame({'ip_protocol':p,'packets_total':packets,
        'packet_imbalance':(a-b).abs()/packets.where(packets>0),
        'ip_bytes_total':ip_bytes,'ip_byte_imbalance':(c-d).abs()/ip_bytes.where(ip_bytes>0)}))

def fingerprint(frame):
    # Same canonical float representation for both domains. Missing remains missing.
    return pd.util.hash_pandas_object(normalized(frame),index=False).astype('uint64')

def prepare_source(csv,out,train_cap=20000,val_cap=5000,chunk_size=200000):
    if out.exists():raise FileExistsError(out)
    pools={(part,y):pd.DataFrame() for part in ['train','model_validation'] for y in [0,1]}
    rows=0
    for ch in pd.read_csv(csv,chunksize=chunk_size,usecols=['row_id','attack_fine','target_binary']+FEATURES):
        rows+=len(ch);x=normalized(ch)
        if not ch.target_binary.isin([0,1]).all():raise ValueError('Unexpected source labels')
        x.insert(0,'row_id',ch.row_id);x['attack_fine']=ch.attack_fine;x['target_binary']=ch.target_binary.astype(int)
        x['feature_hash']=fingerprint(x)
        x['partition']=np.where(x.feature_hash%100<80,'train','model_validation')
        for (part,y),prev in pools.items():
            candidates=x[x.partition.eq(part)&x.target_binary.eq(y)]
            cap=train_cap if part=='train' else val_cap
            pools[(part,y)]=pd.concat([prev,candidates],ignore_index=True).sort_values('feature_hash').drop_duplicates('feature_hash').head(cap)
        if rows%2000000==0:print(f'NF scanned: {rows:,}',flush=True)
    combined=pd.concat(list(pools.values()),ignore_index=True)
    conflict=combined.groupby('feature_hash').target_binary.nunique()
    bad=set(conflict[conflict>1].index)
    combined=combined[~combined.feature_hash.isin(bad)].copy()
    if combined.row_id.duplicated().any():raise ValueError('Repeated source ID')
    out.mkdir(parents=True);files=[];stats={}
    for part in ['train','model_validation']:
        d=combined[combined.partition.eq(part)].sort_values('row_id').reset_index(drop=True)
        if set(d.target_binary)!={0,1}:raise ValueError('Both source classes required')
        features=d[['row_id']+FEATURES];labels=d[['row_id','target_binary','attack_fine','feature_hash']]
        for name,table in [('inputs',features),('labels',labels)]:
            p=out/f'{part}_{name}.parquet';table.to_parquet(p,index=False)
            files.append({'file':p.name,'sha256':sha(p),'rows':len(d)})
        stats[part]={'rows':len(d),'normal':int(d.target_binary.eq(0).sum()),'attack':int(d.target_binary.eq(1).sum())}
    a=set(combined.loc[combined.partition.eq('train'),'feature_hash']);b=set(combined.loc[combined.partition.eq('model_validation'),'feature_hash'])
    if a&b:raise ValueError('Source feature group reuse')
    manifest={'protocol_id':PROTOCOL,'dataset_id':'nf-source-development-v3','source_dataset':'nf-ton-iot-v2',
        'source_csv_sha256':sha(csv),'source_rows_scanned':rows,'profile':PROFILE,'splits':stats,'files':files,
        'target_data_used':False,'selected_conflicting_hashes_removed':len(bad),
        'sampling':'uint64 canonical-feature hash; 80/20 hash buckets; lowest hashes capped separately by binary label; first occurrence per feature pattern',
        'limitations':['Representative unique-pattern sample with class caps, not natural traffic prevalence',
                        'Conflicting-label patterns detected in retained candidates are excluded; full-source conflict census not claimed',
                        'NF/X exporters and acquisition domains differ; only five common inputs retained',
                        'Feature disjointness is not host/session independence']}
    write(out/'manifest.json',manifest);print(json.dumps({'source_development':stats},ensure_ascii=True),flush=True)
    return manifest

def prepare_target(legacy,out):
    if out.exists():raise FileExistsError(out)
    old=json.loads((legacy/'manifest.json').read_text(encoding='utf-8'))
    frames={k:pd.concat([pd.read_parquet(legacy/f'{part}_{k}.parquet') for part in old['splits']],ignore_index=True) for k in ['index','nids','hids']}
    for part in old['splits']:
        for k in frames:
            p=legacy/f'{part}_{k}.parquet';record=next(r for r in old['files'] if r['file']==p.name)
            if sha(p)!=record['sha256']:raise ValueError('Changed X reference data')
    idx,n,h=frames['index'],frames['nids'],frames['hids']
    if not idx.pair_id.equals(n.pair_id) or not idx.pair_id.equals(h.pair_id):raise ValueError('X pairing mismatch')
    net=x_network(n);nh=fingerprint(net)
    # Preserve original time/resource dependency groups. Projection to five
    # inputs creates coincidences, not proof of physical event dependence.
    # Remove repeated projected inputs from the later test split instead.
    groups=idx.group_id.to_numpy()
    sizes=pd.Series(groups).value_counts();assignment={};totals=[0,0]
    for group,size in sorted(sizes.items(),key=lambda r:(-r[1],r[0])):
        side=int(totals[1]<totals[0]);assignment[group]=side;totals[side]+=int(size)
    parts=np.array(['fusion_validation' if assignment[g]==0 else 'test' for g in groups])
    before={p:int((parts==p).sum()) for p in ['fusion_validation','test']}
    repeats=(parts=='test')&nh.isin(set(nh[parts=='fusion_validation'])).to_numpy()
    parts[repeats]='excluded'
    out.mkdir(parents=True);files=[];stats={};common_groups={}
    net.insert(0,'pair_id',idx.pair_id)
    for part in ['fusion_validation','test']:
        take=parts==part;d=idx.loc[take].copy();d['partition']=part;d['target_group_id']=groups[take]
        if set(d.target_binary)!={0,1}:raise ValueError('Both binary target classes required in each split')
        (out/part/'inputs').mkdir(parents=True);(out/part/'ground_truth').mkdir();(out/part/'output_templates').mkdir()
        for modality,table in [('nids',net),('hids',h)]:
            p=out/part/'inputs'/f'{modality}.parquet';table.loc[take].reset_index(drop=True).to_parquet(p,index=False)
            files.append({'file':str(p.relative_to(out)).replace('\\','/'),'sha256':sha(p),'rows':len(d)})
        p=out/part/'index.parquet';d.to_parquet(p,index=False);files.append({'file':str(p.relative_to(out)).replace('\\','/'),'sha256':sha(p),'rows':len(d)})
        stats[part]={'rows':len(d),'normal':int(d.target_binary.eq(0).sum()),'attack':int(d.target_binary.eq(1).sum()),
                     'classes':{str(k):int(v) for k,v in d.attack_fine.value_counts().items()},'groups':int(d.target_group_id.nunique())}
        common_groups[part]=set(nh[take])
    if common_groups['fusion_validation']&common_groups['test']:raise ValueError('Target common5 reuse')
    manifest={'protocol_id':PROTOCOL,'dataset_id':'x-target-evaluation-v3','source_dataset':'x-iiotid',
        'source_raw_sha256':old['source_sha256'],'reference_selection_manifest_sha256':sha(legacy/'manifest.json'),
        'reference_rows':len(idx),'model_training_permitted':False,'individual_model_selection_permitted':False,
        'profiles':{'nids':PROFILE,'hids':old['profiles']['hids']},'splits':stats,'files':files,
        'hids_alignment_status':'pending_external_source_approval','pre_purge_splits':before,
        'test_common5_repeats_removed':int(repeats.sum()),
        'split_rule':'reuse selected X representative cases; greedy whole original time/resource-group two-way balance; purge test common5 inputs seen in fusion_validation',
        'limitations':old['limitations'][:5]+['All X partitions here are target-only; former X train IDs are NOT external training data',
            'HIDS host30 inputs provided as target observations only, not proof VAST can process them',
            'NIDS/HIDS source datasets must be external and reviewed; no final model/fusion performance measured']}
    write(out/'manifest.json',manifest);evaluation_id='external-x:'+sha(out/'manifest.json')
    for part in stats:
        d=pd.read_parquet(out/part/'index.parquet')
        rows=[{'event_id':r.pair_id,'y_true':int(r.target_binary),'nids_observation_id':r.nids_observation_id,'hids_observation_id':r.hids_observation_id} for r in d.itertuples()]
        write(out/part/'ground_truth'/'truth.json',{'evaluation_id':evaluation_id,'split':part,'pairing_reference':'same publisher-correlated X release row; source '+old['source_sha256'],'records':rows})
        for modality in ['nids','hids']:
            write(out/part/'output_templates'/f'{modality}.json',{'contract_version':'output-fusion-v1','evaluation_id':evaluation_id,
                'split':part,'modality':modality,'system_sha256':'0'*64,'records':[{'event_id':r['event_id'],'observation_id':r[modality+'_observation_id'],
                    'status':'unavailable','attack_score':None,'attack_type':None} for r in rows]})
    print(json.dumps({'target_evaluation':stats,'hids_alignment':'pending'},ensure_ascii=True),flush=True)
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--nf-common',type=Path,required=True);p.add_argument('--x-reference',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():raise FileExistsError('Use a fresh v3 directory')
    a.out.mkdir(parents=True)
    prepare_source(a.nf_common,a.out/'source_nids')
    prepare_target(a.x_reference,a.out/'target_x')
