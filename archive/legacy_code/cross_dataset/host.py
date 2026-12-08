"""Comparable SAR resource profile: external CIC-YNU x86 -> X-IIoTID."""
from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
from archive.legacy_code.cross_dataset.prepare import PROTOCOL,sha,write

# Nice is constant in the external corpus; memory accounting, tps including
# discard requests, and unavailable host log fields are deliberately excluded.
HOST_MAPPING=[
 ('user_time','cpu-load[0].usr','Std_user_time','cpu-load[0].usr + cpu-load[0].guest','percent'),
 ('system_time','cpu-load[0].sys','Std_system_time','cpu-load[0].sys + cpu-load[0].irq + cpu-load[0].soft','percent'),
 ('iowait_time','cpu-load[0].iowait','Std_iowait_time','cpu-load[0].iowait','percent'),
 ('ideal_time','cpu-load[0].idle','Std_ideal_time','cpu-load[0].idle','percent'),
 ('rtps','io.io-reads.rtps','Std_rtps','io.io-reads.rtps','read requests/second'),
 ('wtps','io.io-writes.wtps','Std_wtps','io.io-writes.wtps','write requests/second'),
 ('ldavg_1','queue.ldavg-1','Std_ldavg_1','queue.ldavg-1','one-minute system load'),
 ('num_Proc/s','process-and-context-switch.proc','Std_num_proc/s','process-and-context-switch.proc','tasks created/second'),
 ('num_cswch/s','process-and-context-switch.cswch','std_num_cswch/s','process-and-context-switch.cswch','context switches/second')]
HOST_FEATURES=[name for suffix,_,std,_,_ in HOST_MAPPING for name in ['Avg_'+suffix,std]]
HOST_PROFILE={'feature_profile_id':'cic-x-sar18-v1','features':HOST_FEATURES,'categorical':[],
              'log1p':[f for f in HOST_FEATURES if not any(c in f for c in ['user_time','system_time','iowait_time','ideal_time'])]}
HOST_SOURCE='cic-ynu-iotmal-2026-x86-sar'
KNOWN_FAMILIES={'Benign':0,'Mirai':1,'Gafgyt':1,'DarkNexus':1,'Generic':1}

def host_hash(frame):return pd.util.hash_pandas_object(frame[HOST_FEATURES].astype(float),index=False).astype('uint64')

def windows(raw):
    needed=['timestamp','interval','Hash','MalwareFamily','cpu-load[0].cpu','cpu-load[0].guest','cpu-load[0].irq','cpu-load[0].soft']+[r[1] for r in HOST_MAPPING]
    d=raw[list(dict.fromkeys(needed))].copy();initial=len(d)
    unknown=int((~d.MalwareFamily.isin(KNOWN_FAMILIES)).sum());d=d[d.MalwareFamily.isin(KNOWN_FAMILIES)].copy()
    if (d.groupby('Hash').MalwareFamily.nunique()>1).any():raise ValueError('Conflicting program identity labels')
    # A repeated timestamp may mix separate executions; do not invent a run ID.
    repeated=d.duplicated(['Hash','timestamp'],keep=False)
    bad_hash=set(d.loc[repeated,'Hash']);removed_duplicate_hash_rows=int(d.Hash.isin(bad_hash).sum())
    d=d[~d.Hash.isin(bad_hash)].copy()
    d['time']=pd.to_datetime(d.timestamp,errors='coerce')
    # pandas may infer microsecond resolution; normalize explicitly before epoch conversion.
    d['epoch']=d.time.astype('datetime64[ns]').astype('int64')//10**9
    valid=d.time.notna()&d.interval.eq(1)&d['cpu-load[0].cpu'].eq('all')
    metrics=pd.DataFrame(index=d.index)
    for suffix,col,_,_,_ in HOST_MAPPING:metrics[suffix]=pd.to_numeric(d[col],errors='coerce')
    metrics['user_time']+=pd.to_numeric(d['cpu-load[0].guest'],errors='coerce')
    metrics['system_time']+=pd.to_numeric(d['cpu-load[0].irq'],errors='coerce')+pd.to_numeric(d['cpu-load[0].soft'],errors='coerce')
    valid&=np.isfinite(metrics).all(axis=1)&metrics.ge(0).all(axis=1)
    for suffix in ['user_time','system_time','iowait_time','ideal_time']:valid&=metrics[suffix].le(100.01)
    dropped_invalid=int((~valid).sum());d=d.loc[valid].copy();metrics=metrics.loc[valid]
    d['bucket']=d.epoch//10
    for suffix in metrics:d[suffix]=metrics[suffix]
    keys=['Hash','bucket'];g=d.groupby(keys,sort=True);sizes=g.size();unique=g.epoch.nunique();span=g.epoch.max()-g.epoch.min()
    good=(sizes==10)&(unique==10)&(span==9)
    mean=g[list(metrics)].mean().loc[good];std=g[list(metrics)].std(ddof=0).loc[good]
    out=pd.DataFrame(index=mean.index)
    for suffix,_,std_col,_,_ in HOST_MAPPING:out['Avg_'+suffix]=mean[suffix];out[std_col]=std[suffix]
    labels=g.MalwareFamily.first().loc[good]
    out['attack_fine']=labels;out['target_binary']=labels.map(KNOWN_FAMILIES).astype(int)
    out=out.reset_index();out['row_id']=['cic-x86:'+h+':'+str(b) for h,b in zip(out.Hash,out.bucket)]
    out['feature_hash']=host_hash(out)
    conflicts=out.groupby('feature_hash').target_binary.nunique();bad=set(conflicts[conflicts>1].index)
    conflict_rows=int(out.feature_hash.isin(bad).sum());out=out[~out.feature_hash.isin(bad)].copy()
    return out,{'raw_rows':initial,'unknown_label_rows_excluded':unknown,'duplicate_timestamp_hashes_excluded':len(bad_hash),
                'rows_in_duplicate_timestamp_hashes_excluded':removed_duplicate_hash_rows,'invalid_rows_excluded':dropped_invalid,
                'incomplete_or_noncontiguous_buckets_excluded':int((~good).sum()),'conflicting_feature_groups_excluded':len(bad),
                'conflicting_feature_rows_excluded':conflict_rows,'std_ddof':0,'strict_window_seconds':10}

def prepare_host(source,out):
    if out.exists():raise FileExistsError(out)
    raw=pd.read_parquet(source,columns=list(dict.fromkeys(['timestamp','interval','Hash','MalwareFamily','cpu-load[0].cpu','cpu-load[0].guest','cpu-load[0].irq','cpu-load[0].soft']+[r[1] for r in HOST_MAPPING])))
    d,quality=windows(raw)
    # One program identity is confined to one source split, including all runs.
    split={h:('train' if int(hashlib.sha256(h.encode()).hexdigest()[:16],16)%100<80 else 'model_validation') for h in d.Hash.unique()}
    d['partition']=d.Hash.map(split);train_hashes=set(d.loc[d.partition.eq('train'),'feature_hash'])
    repeated=d.partition.eq('model_validation')&d.feature_hash.isin(train_hashes)
    quality['validation_repeated_inputs_purged']=int(repeated.sum());d=d[~repeated].copy()
    out.mkdir(parents=True);files=[];stats={}
    for part in ['train','model_validation']:
        selected=d[d.partition.eq(part)].sort_values('row_id').reset_index(drop=True)
        if set(selected.target_binary)!={0,1}:raise ValueError('Both source classes required')
        for view,table in [('inputs',selected[['row_id']+HOST_FEATURES]),('labels',selected[['row_id','Hash','bucket','attack_fine','target_binary','feature_hash']])]:
            p=out/f'{part}_{view}.parquet';table.to_parquet(p,index=False);files.append({'file':p.name,'sha256':sha(p),'rows':len(selected)})
        stats[part]={'rows':len(selected),'normal':int(selected.target_binary.eq(0).sum()),'attack':int(selected.target_binary.eq(1).sum()),
            'program_hashes':int(selected.Hash.nunique()),'families':selected.attack_fine.value_counts().to_dict()}
    if set(d.loc[d.partition.eq('train'),'Hash'])&set(d.loc[d.partition.eq('model_validation'),'Hash']):raise ValueError('Source program identity reuse')
    manifest={'protocol_id':PROTOCOL,'dataset_id':'cic-host-source-development-v4','source_dataset':HOST_SOURCE,'source_parquet_sha256':sha(source),
        'profile':HOST_PROFILE,'splits':stats,'files':files,'target_data_used':False,'quality':quality,
        'mapping_status':'comparable_sar_proxy_not_exact_reproduction','source_version':'public researcher Kaggle mirror; official byte hash not authenticated',
        'limitations':['Benign workloads are generated programs; attack label is malware-execution family, X labels are publisher-correlated attack events',
            'Source/target hardware, OS and workloads differ; compatibility does not prove useful target detection',
            'Source uses population std on complete aligned 10-second windows; X std estimator/window origin and SAR version unverified',
            'Same-program grouping reduces leakage but does not prove independent generated program families',
            'Nice is constant in source, memory accounting and tps definitions vary, log fields unavailable: these are excluded']}
    write(out/'manifest.json',manifest);print(json.dumps({'hids_source':stats,'quality':quality},ensure_ascii=True),flush=True)
    return manifest
