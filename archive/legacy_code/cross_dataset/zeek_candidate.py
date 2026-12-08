"""Audited ToN Zeek -> X candidate. Does not change the active v4 protocol."""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd
from archive.legacy_code.cross_dataset.prepare import sha,write

BASE=['ip_protocol','dst_port_service','duration_seconds','src_payload_bytes','dst_payload_bytes',
      'missed_payload_bytes','src_packets','dst_packets','src_ip_bytes','dst_ip_bytes']
DERIVED=['packets_per_second','ip_bytes_per_second','mean_ip_packet_bytes']
FEATURES=BASE+DERIVED
PROFILE={'feature_profile_id':'ton-x-zeek13-candidate-v1','features':FEATURES,
         'categorical':['ip_protocol','dst_port_service'],'log1p':FEATURES[2:]}
MAP={
'duration_seconds':('duration','Duration'),'src_payload_bytes':('src_bytes','Scr_bytes'),
'dst_payload_bytes':('dst_bytes','Des_bytes'),'missed_payload_bytes':('missed_bytes','missed_bytes'),
'src_packets':('src_pkts','Scr_pkts'),'dst_packets':('dst_pkts','Des_pkts'),
'src_ip_bytes':('src_ip_bytes','Scr_ip_bytes'),'dst_ip_bytes':('dst_ip_bytes','Des_ip_bytes')}
SERVICES={20:'ftp-data',21:'ftp',22:'ssh',25:'mail',53:'dns',80:'web',81:'web',110:'mail',
          123:'ntp',135:'rpc',137:'netbios',138:'netbios',139:'smb',143:'mail',443:'web-tls',
          445:'smb',465:'mail',502:'modbus',587:'mail',636:'directory',993:'mail',995:'mail',
          1433:'database',1883:'mqtt',3306:'database',3389:'rdp',5353:'mdns',5683:'coap',
          5684:'coap-tls',8080:'web',8443:'web-tls',8883:'mqtt-tls'}

def transform(raw,domain):
    if domain not in ['ton','x']:raise ValueError('Known schema required')
    i=0 if domain=='ton' else 1
    out=pd.DataFrame(index=raw.index)
    proto=raw['proto' if domain=='ton' else 'Protocol'].astype('string').str.strip().str.lower()
    out['ip_protocol']=proto.where(proto.isin(['tcp','udp','icmp']),'__MISSING__')
    port=pd.to_numeric(raw['dst_port' if domain=='ton' else 'Des_port'],errors='coerce')
    valid=port.notna()&port.between(0,65535)&port.mod(1).eq(0)
    service=pd.Series('__MISSING__',index=raw.index,dtype='string')
    mask=valid&proto.isin(['tcp','udp'])
    service.loc[mask]=port[mask].map(SERVICES).fillna(port[mask].map(lambda p:'system-other' if p<1024 else 'registered-other' if p<49152 else 'dynamic'))
    service.loc[proto.eq('icmp').fillna(False)]='icmp-not-a-port'
    out['dst_port_service']=service
    for feature,names in MAP.items():
        x=pd.to_numeric(raw[names[i]],errors='coerce').astype(float)
        out[feature]=x.mask(~np.isfinite(x)|(x<0))
    # Missing one direction does not mean zero; do not use skipna sum here.
    packets=out.src_packets+out.dst_packets;ipbytes=out.src_ip_bytes+out.dst_ip_bytes
    duration=out.duration_seconds.where(out.duration_seconds>0)
    out['packets_per_second']=packets/duration
    out['ip_bytes_per_second']=ipbytes/duration
    out['mean_ip_packet_bytes']=ipbytes/packets.where(packets>0)
    for f in FEATURES[2:]:out[f]=out[f].mask(~np.isfinite(out[f])|(out[f]<0))
    return out[FEATURES]

def hashes(x):return pd.util.hash_pandas_object(x[FEATURES],index=False).astype('uint64')

def prepare(source,x_source,target_v4,out,scan_nf=None):
    if out.exists():raise FileExistsError('Fresh candidate directory required')
    out.mkdir(parents=True)
    raw=pd.read_csv(source,low_memory=False);target=pd.read_csv(x_source,low_memory=False)
    a,b=transform(raw,'ton'),transform(target,'x')
    labels=pd.to_numeric(raw.label,errors='raise').astype(int)
    if not set(labels).issubset({0,1}) or not labels.eq(raw.type.astype(str).str.lower().ne('normal').astype(int)).all():raise ValueError('Invalid source labels')
    h=hashes(a);conflicts=labels.groupby(h).nunique();bad=set(conflicts[conflicts>1].index)
    # Group bidirectional endpoint pairs, but do not place endpoint values in model inputs.
    endpoints=raw[['src_ip','dst_ip']].astype(str).apply(lambda r:'|'.join(sorted(r)),axis=1)
    group=pd.util.hash_pandas_object(endpoints,index=False).astype('uint64')
    part=pd.Series(np.where(group%100<80,'train','model_validation'),index=raw.index)
    allowed=~h.isin(bad)
    duplicate=allowed&h.duplicated(keep='first');allowed&=~duplicate
    repeated=allowed&(part=='model_validation')&h.isin(set(h[(part=='train')&allowed]));allowed&=~repeated
    stats={};files=[]
    for split in ['train','model_validation']:
        take=(part==split)&allowed;idx=np.flatnonzero(take)
        x=a.loc[take].reset_index(drop=True);x.insert(0,'row_id',['ton-zeek:'+str(n) for n in idx])
        y=pd.DataFrame({'row_id':x.row_id,'target_binary':labels.loc[take].to_numpy(),'attack_fine':raw.loc[take,'type'].to_numpy(),
                        'feature_hash':h.loc[take].to_numpy(),'endpoint_group':group.loc[take].to_numpy()})
        if set(y.target_binary)!={0,1}:raise ValueError('Both source classes required')
        for view,frame in [('inputs',x),('labels',y)]:
            p=out/f'{split}_{view}.parquet';frame.to_parquet(p,index=False);files.append({'file':p.name,'sha256':sha(p),'rows':len(frame)})
        stats[split]={'rows':len(x),'normal':int(y.target_binary.eq(0).sum()),'attack':int(y.target_binary.eq(1).sum()),
                      'endpoint_groups':int(y.endpoint_group.nunique()),'classes':y.attack_fine.value_counts().to_dict()}
    # Keep original paired target IDs and partition boundaries. Never fit on X.
    target_files=[];target_support={}
    for split in ['fusion_validation','test']:
        idx=pd.read_parquet(target_v4/split/'index.parquet');x=b.iloc[idx.source_row_number].reset_index(drop=True);x.insert(0,'pair_id',idx.pair_id.to_numpy())
        p=out/f'x_{split}_nids.parquet';x.to_parquet(p,index=False);target_files.append({'file':p.name,'sha256':sha(p),'rows':len(x)})
        target_support[split]={'rows':len(x),'missing_pct':{f:round(float(x[f].isna().mean()*100),3) for f in FEATURES},
                               'all_numeric_missing_rows':int(x[FEATURES[2:]].isna().all(axis=1).sum())}
    fv=pd.read_parquet(out/'x_fusion_validation_nids.parquet');te=pd.read_parquet(out/'x_test_nids.parquet')
    target_overlap=len(set(hashes(fv))&set(hashes(te)))
    t1=pd.read_parquet(out/'train_labels.parquet');t2=pd.read_parquet(out/'model_validation_labels.parquet')
    if set(t1.endpoint_group)&set(t2.endpoint_group) or set(t1.feature_hash)&set(t2.feature_hash):raise ValueError('Source partition overlap')
    summary={'candidate_only':True,'active_protocol_changed':False,'source_dataset':'ton-iot-zeek-network-mirror',
        'source_csv_sha256':sha(source),'target_csv_sha256':sha(x_source),'profile':PROFILE,'base_fields':BASE,'derived_fields':DERIVED,
        'raw_source_rows':len(raw),'raw_target_rows':len(target),'source_splits':stats,
        'source_label_conflict_patterns_removed':len(bad),'source_conflicting_rows_removed':int(h.isin(bad).sum()),
        'source_duplicate_rows_removed':int(duplicate.sum()),'source_validation_repeated_rows_removed':int(repeated.sum()),
        'source_missing_pct':{f:float(a[f].isna().mean()*100) for f in FEATURES},'target_support':target_support,
        'target_validation_test_repeated_input_patterns':target_overlap,'files':files,'target_files':target_files,
        'decision_required':'Replace NIDS source NF-ToN-IoT-v2 with ToN-IoT Zeek CSV, or retain NF and change paired target dataset',
        'excluded':['X Conn_state is binary 0/1 while ToN contains 13 Zeek states; conversion provenance not known',
                    'X flag booleans are not recovered as exact per-packet flag combinations from ToN released conn_state',
                    'Raw detected Service differs; use fixed destination port groups instead',
                    'Raw IPs, source/destination port IDs, labels, alerts, host metrics are not NIDS inputs'],
        'limitations':['Collector versions/flow boundaries can differ despite shared Zeek field definitions',
                       'No original timestamp/run ID in source mirror; endpoint-pair grouping is not host/session isolation',
                       'Service shortcuts require ablation; missing and unseen target values remain',
                       'No target model fitting, model selection, performance evaluation or fusion policy selection performed']}
    if scan_nf:
        count={'rows':0,'duration_zero':0,'duration_ge_4000000':0,'duration_between_1_3999999':0}
        for ch in pd.read_csv(scan_nf,usecols=['FLOW_DURATION_MILLISECONDS'],chunksize=500000):
            d=pd.to_numeric(ch.FLOW_DURATION_MILLISECONDS,errors='coerce');count['rows']+=len(d)
            count['duration_zero']+=int(d.eq(0).sum());count['duration_ge_4000000']+=int(d.ge(4000000).sum());count['duration_between_1_3999999']+=int(d.between(1,3999999).sum())
        summary['nf_duration_full_scan']=count
    write(out/'audit.json',summary)
    print(json.dumps({k:summary[k] for k in ['source_splits','source_label_conflict_patterns_removed','target_validation_test_repeated_input_patterns']},ensure_ascii=True),flush=True)
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['source','x-source','target-v4','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--scan-nf',type=Path);a=p.parse_args();prepare(a.source,a.x_source,a.target_v4,a.out,a.scan_nf)
