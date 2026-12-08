"""ToN-IoT Zeek -> X common network profile, with explicit observation requirements."""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd
from archive.legacy_code.cross_dataset.prepare import sha,write

BASE=['ip_protocol','dst_port_service','duration_seconds','src_payload_bytes','dst_payload_bytes',
      'missed_payload_bytes','src_packets','dst_packets','src_ip_bytes','dst_ip_bytes']
DERIVED=['packets_per_second','ip_bytes_per_second','mean_ip_packet_bytes']
FEATURES=BASE+DERIVED
PROFILE={'feature_profile_id':'ton-x-zeek13-v1','features':FEATURES,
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

TON_SOURCE='ton-iot-zeek-network'

def observable(frame):
    required=['duration_seconds','src_packets','dst_packets','src_ip_bytes','dst_ip_bytes']
    v=frame[required].apply(pd.to_numeric,errors='coerce')
    good=np.isfinite(v).all(axis=1)&v.ge(0).all(axis=1)&frame.ip_protocol.isin(['tcp','udp','icmp'])
    for f in required[1:]:good&=v[f].mod(1).eq(0)
    good&=(v.src_packets+v.dst_packets).gt(0)
    good&=v.src_ip_bytes.ge(20*v.src_packets)&v.dst_ip_bytes.ge(20*v.dst_packets)
    return good

def prepare_source(source,out):
    from archive.legacy_code.cross_dataset.prepare import PROTOCOL
    if out.exists():raise FileExistsError(out)
    raw=pd.read_csv(source,low_memory=False);x=transform(raw,'ton')
    y=pd.to_numeric(raw.label,errors='raise').astype(int)
    if not set(y).issubset({0,1}) or not y.eq(raw.type.astype(str).str.lower().ne('normal').astype(int)).all():raise ValueError('Invalid source labels')
    present=observable(x);h=hashes(x)
    conflicts=y[present].groupby(h[present]).nunique();bad=set(conflicts[conflicts>1].index)
    endpoints=raw[['src_ip','dst_ip']].astype(str).apply(lambda r:'|'.join(sorted(r)),axis=1)
    group=pd.util.hash_pandas_object(endpoints,index=False).astype('uint64')
    part=pd.Series(np.where(group%100<80,'train','model_validation'),index=raw.index)
    allowed=present&~h.isin(bad);duplicate=allowed&h.duplicated(keep='first');allowed&=~duplicate
    repeated=allowed&(part=='model_validation')&h.isin(set(h[(part=='train')&allowed]));allowed&=~repeated
    out.mkdir(parents=True);stats={};files=[]
    for split in ['train','model_validation']:
        take=(part==split)&allowed;rows=np.flatnonzero(take)
        inputs=x.loc[take].reset_index(drop=True);inputs.insert(0,'row_id',['ton-zeek:'+str(n) for n in rows])
        labels=pd.DataFrame({'row_id':inputs.row_id,'target_binary':y.loc[take].to_numpy(),'attack_fine':raw.loc[take,'type'].to_numpy(),
                            'feature_hash':h.loc[take].to_numpy(),'endpoint_group':group.loc[take].to_numpy()})
        if set(labels.target_binary)!={0,1}:raise ValueError('Both source classes required')
        for view,table in [('inputs',inputs),('labels',labels)]:
            p=out/f'{split}_{view}.parquet';table.to_parquet(p,index=False);files.append({'file':p.name,'sha256':sha(p),'rows':len(table)})
        stats[split]={'rows':len(inputs),'normal':int(labels.target_binary.eq(0).sum()),'attack':int(labels.target_binary.eq(1).sum()),
            'endpoint_groups':int(labels.endpoint_group.nunique()),'classes':labels.attack_fine.value_counts().to_dict()}
    manifest={'protocol_id':PROTOCOL,'dataset_id':'ton-zeek-source-development-v5','source_dataset':TON_SOURCE,
        'source_csv_sha256':sha(source),'source_rows_scanned':len(raw),'profile':PROFILE,'splits':stats,'files':files,'target_data_used':False,
        'quality':{'insufficient_or_inconsistent_counter_rows_excluded':int((~present).sum()),'conflicting_feature_groups_excluded':len(bad),
            'conflicting_feature_rows_excluded':int((present&h.isin(bad)).sum()),'duplicate_rows_excluded':int(duplicate.sum()),'validation_repeated_rows_excluded':int(repeated.sum())},
        'limitations':['Public researcher mirror; official byte hash not independently authenticated',
            'No source timestamp/run identity in mirror; endpoint-pair separation is not host/session independence',
            'No Ransomware validation support can result from grouped split; rare classes must report actual support',
            'X missing required duration/counters becomes invalid_input rather than a median-filled network observation',
            'Optional missing payload fields and zero-duration rates use source-train-only imputation',
            'Zeek versions/flow boundaries and target workloads differ; common field meaning is not field performance proof',
            'Destination port service can encourage shortcuts; compare removing it using source validation only']}
    write(out/'manifest.json',manifest);print(json.dumps({'nids_source':stats,'quality':manifest['quality']}),flush=True)
    return manifest
