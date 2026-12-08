"""Build source-only NF development and paired, target-only X evaluation data."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pandas as pd
from archive.legacy_code.joint_ids.prepare import grouped_components

FEATURES=['ip_protocol','packets_total','packet_imbalance','ip_bytes_total','ip_byte_imbalance']
PROFILE={'feature_profile_id':'nf-x-network5-v1','features':FEATURES,'categorical':['ip_protocol'],
         'log1p':['packets_total','ip_bytes_total']}
PROTOCOL='external-train-x-eval-v5'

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
    manifest={'protocol_id':PROTOCOL,'dataset_id':'nf-source-development-v4','source_dataset':'nf-ton-iot-v2',
        'source_csv_sha256':sha(csv),'source_rows_scanned':rows,'profile':PROFILE,'splits':stats,'files':files,
        'target_data_used':False,'selected_conflicting_hashes_removed':len(bad),
        'sampling':'uint64 canonical-feature hash; 80/20 hash buckets; lowest hashes capped separately by binary label; first occurrence per feature pattern',
        'limitations':['Representative unique-pattern sample with class caps, not natural traffic prevalence',
                        'Conflicting-label patterns detected in retained candidates are excluded; full-source conflict census not claimed',
                        'NF/X exporters and acquisition domains differ; only five common inputs retained',
                        'Feature disjointness is not host/session independence']}
    write(out/'manifest.json',manifest);print(json.dumps({'source_development':stats},ensure_ascii=True),flush=True)
    return manifest

def prepare_target(source,out):
    """Rebuild paired target inputs directly from the immutable original X CSV."""
    from archive.legacy_code.joint_ids.profiles import PROFILES,clean_network,EXPECTED_SHA
    from archive.legacy_code.cross_dataset.host import HOST_FEATURES,HOST_PROFILE,host_hash
    from archive.legacy_code.cross_dataset.network import transform,hashes,PROFILE as NETWORK_PROFILE,observable
    if out.exists():raise FileExistsError(out)
    if sha(source)!=EXPECTED_SHA:raise ValueError('Unreviewed original X version')
    raw=pd.read_csv(source,low_memory=False);cols=PROFILES['hids']['features']
    h=raw[cols].apply(pd.to_numeric,errors='coerce').astype(float)
    h=h.mask(~np.isfinite(h)|(h<0));n=clean_network(raw)
    resource=pd.util.hash_pandas_object(h[cols[:24]],index=False)
    bucket=np.floor(pd.to_numeric(raw.Timestamp,errors='coerce')/10)
    valid=h[cols[:24]].notna().all(axis=1)&~h[cols[:24]].fillna(0).eq(0).all(axis=1)&bucket.notna()
    ids=np.where(valid)[0]
    groups_all=grouped_components(bucket.iloc[ids].to_numpy(),resource.iloc[ids].to_numpy())
    frame=pd.DataFrame({'source_row':ids,'group':groups_all,'bucket':bucket.iloc[ids].to_numpy(),'resource_hash':resource.iloc[ids].to_numpy()})
    frame=frame.drop_duplicates('bucket').drop_duplicates('resource_hash').sort_values('source_row').reset_index(drop=True)
    selected=frame.source_row.to_numpy();groups=frame.group.to_numpy()
    labels=raw.class1.iloc[selected].to_numpy();pairs=['xjoint:'+str(i) for i in selected]
    idx=pd.DataFrame({'pair_id':pairs,'source_row_number':selected,'target_group_id':groups,
        'nominal_10s_bucket':frame.bucket,'resource_hash':frame.resource_hash,
        'attack_fine':labels,'target_binary':(labels!='Normal').astype(int),
        'nids_observation_id':['xn:'+str(i) for i in selected],'hids_observation_id':['xh:'+str(i) for i in selected]})
    net=transform(raw.iloc[selected].reset_index(drop=True),'x');host=h.loc[selected,HOST_FEATURES].reset_index(drop=True)
    nh=hashes(net);hh=host_hash(host)
    sizes=pd.Series(groups).value_counts();assignment={};totals=[0,0]
    for group,size in sorted(sizes.items(),key=lambda r:(-r[1],r[0])):
        side=int(totals[1]<totals[0]);assignment[group]=side;totals[side]+=int(size)
    parts=np.array(['fusion_validation' if assignment[g]==0 else 'test' for g in groups])
    before={p:int((parts==p).sum()) for p in ['fusion_validation','test']}
    repeat_n=(parts=='test')&nh.isin(set(nh[parts=='fusion_validation'])).to_numpy()
    repeat_h=(parts=='test')&hh.isin(set(hh[parts=='fusion_validation'])).to_numpy()
    parts[repeat_n|repeat_h]='excluded'
    net.insert(0,'pair_id',pairs);host.insert(0,'pair_id',pairs)
    out.mkdir(parents=True);files=[];stats={}
    for part in ['fusion_validation','test']:
        take=parts==part;d=idx.loc[take].copy();d['partition']=part
        if set(d.target_binary)!={0,1}:raise ValueError('Both binary target classes required')
        (out/part/'inputs').mkdir(parents=True);(out/part/'ground_truth').mkdir();(out/part/'output_templates').mkdir()
        for modality,table in [('nids',net),('hids',host)]:
            p=out/part/'inputs'/f'{modality}.parquet';table.loc[take].reset_index(drop=True).to_parquet(p,index=False)
            files.append({'file':p.relative_to(out).as_posix(),'sha256':sha(p),'rows':len(d)})
        p=out/part/'index.parquet';d.to_parquet(p,index=False);files.append({'file':p.relative_to(out).as_posix(),'sha256':sha(p),'rows':len(d)})
        stats[part]={'rows':len(d),'normal':int(d.target_binary.eq(0).sum()),'attack':int(d.target_binary.eq(1).sum()),
            'classes':{str(k):int(v) for k,v in d.attack_fine.value_counts().items()},'groups':int(d.target_group_id.nunique())}
    for values in [nh,hh]:
        if set(values[parts=='fusion_validation'])&set(values[parts=='test']):raise ValueError('Target input repetition survived')
    manifest={'protocol_id':PROTOCOL,'dataset_id':'x-target-evaluation-v5','source_dataset':'x-iiotid',
        'source_raw_sha256':sha(source),'source_rows':len(raw),'excluded_invalid_resource_or_time_rows':int((~valid).sum()),
        'candidate_representatives':len(idx),'model_training_permitted':False,'individual_model_selection_permitted':False,
        'profiles':{'nids':NETWORK_PROFILE,'hids':HOST_PROFILE},'splits':stats,'files':files,
        'nids_observation_support':{p:{'sufficient':int(observable(net.loc[parts==p]).sum()),'insufficient':int((~observable(net.loc[parts==p])).sum())} for p in stats},
        'hids_alignment_status':'approved_with_exporter_caveat','pre_purge_splits':before,
        'test_repeats_removed':{'nids':int(repeat_n.sum()),'hids':int(repeat_h.sum()),'either':int((repeat_n|repeat_h).sum())},
        'split_rule':'original X valid resource24/time connected groups; label-blind first representative per time/resource; whole-group two-way balance; purge either-modality repeated test inputs',
        'limitations':['Industrial gateway benchmark, not smart-farm field data',
            'Publisher row correlation inherited; original raw-log alignment not independently checked',
            'Source/target SAR version, std estimator and exact window origin may differ',
            'Representative selection and repeat purge change flow/class proportions',
            'No model training or individual model selection may use any X rows; no final performance measured']}
    write(out/'manifest.json',manifest);evaluation_id='external-x:'+sha(out/'manifest.json')
    for part in stats:
        d=pd.read_parquet(out/part/'index.parquet')
        rows=[{'event_id':r.pair_id,'y_true':int(r.target_binary),'nids_observation_id':r.nids_observation_id,'hids_observation_id':r.hids_observation_id} for r in d.itertuples()]
        write(out/part/'ground_truth'/'truth.json',{'evaluation_id':evaluation_id,'split':part,'pairing_reference':'same publisher-correlated X release row; source '+manifest['source_raw_sha256'],'records':rows})
        for modality in ['nids','hids']:
            write(out/part/'output_templates'/f'{modality}.json',{'contract_version':'output-fusion-v1','evaluation_id':evaluation_id,
                'split':part,'modality':modality,'system_sha256':'0'*64,'records':[{'event_id':r['event_id'],'observation_id':r[modality+'_observation_id'],
                    'status':'unavailable','attack_score':None,'attack_type':None} for r in rows]})
    print(json.dumps({'target_evaluation':stats,'repeats_removed':manifest['test_repeats_removed']},ensure_ascii=True),flush=True)
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ton-network',type=Path,required=True);p.add_argument('--x-raw',type=Path,required=True);p.add_argument('--host-sar',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():raise FileExistsError('Use a fresh v5 directory')
    a.out.mkdir(parents=True)
    from archive.legacy_code.cross_dataset.network import prepare_source as prepare_ton
    prepare_ton(a.ton_network,a.out/'source_nids')
    from archive.legacy_code.cross_dataset.host import prepare_host
    prepare_host(a.host_sar,a.out/'source_hids')
    prepare_target(a.x_raw,a.out/'target_x')
