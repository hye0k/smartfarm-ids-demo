"""Rich NF-ToN-IoT-v2 source development, independent of target feature availability."""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd
from archive.legacy_code.independent_ids import PROTOCOL
from archive.legacy_code.cross_dataset.prepare import sha,write
from archive.legacy_code.cross_dataset.network import SERVICES

SOURCE='nf-ton-iot-v2'
FEATURES=['PROTOCOL','L7_PROTO','IN_BYTES','IN_PKTS','OUT_BYTES','OUT_PKTS','TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS',
 'DURATION_IN','DURATION_OUT','MIN_TTL','MAX_TTL','SHORTEST_FLOW_PKT','MAX_IP_PKT_LEN',
 'RETRANSMITTED_IN_BYTES','RETRANSMITTED_IN_PKTS','RETRANSMITTED_OUT_BYTES','RETRANSMITTED_OUT_PKTS',
 'NUM_PKTS_UP_TO_128_BYTES','NUM_PKTS_128_TO_256_BYTES','NUM_PKTS_256_TO_512_BYTES','NUM_PKTS_512_TO_1024_BYTES','NUM_PKTS_1024_TO_1514_BYTES',
 'TCP_WIN_MAX_IN','TCP_WIN_MAX_OUT','ICMP_TYPE','ICMP_IPV4_TYPE','DNS_QUERY_TYPE','DNS_TTL_ANSWER','FTP_COMMAND_RET_CODE','DST_PORT_SERVICE']
CATS=['PROTOCOL','L7_PROTO','DST_PORT_SERVICE']
PROFILE={'feature_profile_id':'nf-independent32-v1','features':FEATURES,'categorical':CATS,
 'log1p':[f for f in FEATURES if f not in CATS and any(s in f for s in ['BYTES','PKTS','PKT','DURATION','WIN','DNS_TTL'])]}

def convert(raw):
    needed=[f for f in FEATURES if f!='DST_PORT_SERVICE']+['L4_DST_PORT']
    if not set(needed).issubset(raw):raise ValueError('Missing NF source fields: '+','.join(sorted(set(needed)-set(raw))))
    x=pd.DataFrame(index=raw.index)
    for f in FEATURES:
        if f=='DST_PORT_SERVICE':continue
        v=pd.to_numeric(raw[f],errors='coerce').astype(float);v=v.mask(~np.isfinite(v)|(v<0))
        x[f]=v.map(lambda n:format(n,'.12g') if pd.notna(n) else '__MISSING__') if f in CATS else v
    port=pd.to_numeric(raw.L4_DST_PORT,errors='coerce');valid=port.between(0,65535)&port.mod(1).eq(0)
    service=pd.Series('__MISSING__',index=raw.index,dtype='string');tcpudp=x.PROTOCOL.isin(['6','17'])&valid
    service.loc[tcpudp]=port[tcpudp].map(SERVICES).fillna(port[tcpudp].map(lambda p:'system-other' if p<1024 else 'registered-other' if p<49152 else 'dynamic'))
    service.loc[x.PROTOCOL.eq('1')]='icmp-not-a-port';x['DST_PORT_SERVICE']=service
    return x[FEATURES]

def prepare(source,out,train_cap=15000,val_cap=4000,chunksize=100000):
    if out.exists():raise FileExistsError('Fresh independent data directory required')
    pools={};count=0;invalid_values={f:0 for f in FEATURES}
    usecols=[f for f in FEATURES if f!='DST_PORT_SERVICE']+['L4_DST_PORT','IPV4_SRC_ADDR','IPV4_DST_ADDR','Label','Attack']
    for ch in pd.read_csv(source,usecols=usecols,chunksize=chunksize):
        x=convert(ch);size=len(x)
        for f in FEATURES:invalid_values[f]+=int((x[f].eq('__MISSING__') if f in CATS else x[f].isna()).sum())
        labels=pd.to_numeric(ch.Label,errors='raise').astype(int);fine=ch.Attack.astype(str).str.strip()
        if not labels.isin([0,1]).all() or not labels.eq(fine.str.lower().ne('benign').astype(int)).all():raise ValueError('NF label mismatch')
        h=pd.util.hash_pandas_object(x,index=False).astype('uint64')
        endpoints=ch[['IPV4_SRC_ADDR','IPV4_DST_ADDR']].astype(str).apply(lambda r:'|'.join(sorted(r)),axis=1)
        group=pd.util.hash_pandas_object(endpoints,index=False).astype('uint64')
        x.insert(0,'row_id',['nf-native:'+str(i) for i in range(count,count+size)])
        x['feature_hash']=h;x['endpoint_group']=group;x['target_binary']=labels;x['attack_fine']=fine
        x['partition']=np.where(group%100<80,'train','model_validation')
        for (part,attack),d in x.groupby(['partition','attack_fine'],sort=False):
            cap=train_cap if part=='train' else val_cap
            pools[part,attack]=pd.concat([pools.get((part,attack),pd.DataFrame()),d],ignore_index=True).sort_values('feature_hash').drop_duplicates('feature_hash').head(cap)
        count+=size
        if count%2000000==0:print('NF source scanned: '+str(count),flush=True)
    combined=pd.concat(list(pools.values()),ignore_index=True)
    conflicts=combined.groupby('feature_hash').target_binary.nunique();bad=set(conflicts[conflicts>1].index)
    conflicting=int(combined.feature_hash.isin(bad).sum());combined=combined[~combined.feature_hash.isin(bad)].copy()
    train_hash=set(combined.loc[combined.partition.eq('train'),'feature_hash'])
    repeated=combined.partition.eq('model_validation')&combined.feature_hash.isin(train_hash)
    removed=int(repeated.sum());combined=combined[~repeated].drop_duplicates(['partition','feature_hash']).copy()
    out.mkdir(parents=True);files=[];stats={}
    for part in ['train','model_validation']:
        d=combined[combined.partition.eq(part)].sort_values('row_id').reset_index(drop=True)
        if set(d.target_binary)!={0,1}:raise ValueError('Both source binary classes required')
        for view,table in [('inputs',d[['row_id']+FEATURES]),('labels',d[['row_id','target_binary','attack_fine','feature_hash','endpoint_group']])]:
            p=out/f'{part}_{view}.parquet';table.to_parquet(p,index=False);files.append({'file':p.name,'sha256':sha(p),'rows':len(table)})
        stats[part]={'rows':len(d),'normal':int(d.target_binary.eq(0).sum()),'attack':int(d.target_binary.eq(1).sum()),
            'classes':d.attack_fine.value_counts().to_dict(),'endpoint_groups':int(d.endpoint_group.nunique())}
    a=combined[combined.partition.eq('train')];b=combined[combined.partition.eq('model_validation')]
    if set(a.endpoint_group)&set(b.endpoint_group) or set(a.feature_hash)&set(b.feature_hash):raise ValueError('Source partition reuse')
    m={'protocol_id':PROTOCOL,'source_dataset':SOURCE,'dataset_id':'nf-independent-source-v6','source_csv_sha256':sha(source),'source_rows_scanned':count,
        'profile':PROFILE,'files':files,'splits':stats,'target_data_used':False,'joint_evaluation_ready':False,
        'sampling':{'endpoint_pair_hash_split':'80/20 buckets','per_attack_train_cap':train_cap,'per_attack_validation_cap':val_cap,'priority':'lowest feature hashes'},
        'quality':{'invalid_values':invalid_values,'retained_conflict_patterns_removed':len(bad),'retained_conflicting_rows_removed':conflicting,'repeated_validation_rows_removed':removed},
        'limitations':['Rich source training does not imply X input compatibility; X cannot supply this complete profile',
            'Retained-candidate conflict checks, not a full-source conflicting-label census',
            'Endpoint pairs are separated, but hosts may occur in both source splits; rare class support can be absent',
            'Sampling/unique-pattern selection changes prevalence; no target performance has been measured',
            'TTL, destination service and L7 context can encourage shortcuts; assess source-only ablations',
            'No raw IP/port identifiers, broken overall duration, redundant longest length, unverified rate fields, DNS transaction ID or problematic minimum IP length']}
    write(out/'manifest.json',m);print(json.dumps({'nids_independent':stats,'features':len(FEATURES)}),flush=True);return m

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();prepare(a.source,a.out)
