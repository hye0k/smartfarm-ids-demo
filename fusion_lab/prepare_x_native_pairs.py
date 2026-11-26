"""Recover two views from the same released X row, never join by attack label."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
EXPECTED_SHA='7b9290057ee42e784da3c0d84b781815502c9205c74175c96374e71a5ffd98a0'
NETWORK=['Protocol','Service','Duration','Scr_bytes','Des_bytes','Conn_state','missed_bytes',
    'is_syn_only','Is_SYN_ACK','is_pure_ack','is_with_payload','FIN or RST','Bad_checksum','is_SYN_with_RST',
    'Scr_pkts','Scr_ip_bytes','Des_pkts','Des_ip_bytes','total_bytes','total_packet','paket_rate',
    'byte_rate','Scr_packts_ratio','Des_pkts_ratio','Scr_bytes_ratio','Des_bytes_ratio']
CATEGORICAL=['Protocol','Service','Conn_state']
BOOLEAN=['is_syn_only','Is_SYN_ACK','is_pure_ack','is_with_payload','FIN or RST','Bad_checksum','is_SYN_with_RST']


def clean_network(raw):
    out=raw[NETWORK].copy()
    for col in NETWORK:
        if col in CATEGORICAL:
            out[col]=out[col].astype('string').fillna('__MISSING__')
        else:
            value=out[col]
            if col in BOOLEAN:
                value=value.astype('string').str.lower().replace({'true':'1','false':'0'})
            value=pd.to_numeric(value,errors='coerce').astype(float)
            out[col]=value.mask(~np.isfinite(value)|(value<0))
    return out


def choose_independent_rows(ids, signatures, seen, one_per_group):
    """Fixed label-blind filtering. Do not inspect performance to adjust these rules."""
    ids=np.array(sorted(ids),dtype=np.int64)
    valid=signatures.loc[ids].notna().all(axis=1)
    for key in signatures:
        valid &= ~signatures.loc[ids,key].isin(seen[key])
    selected=ids[valid.to_numpy()]
    if one_per_group:
        # Keep the lowest source row number, independent of its label/scores.
        keep=pd.Series(True,index=selected)
        for key in signatures:
            keep &= ~signatures.loc[selected,key].duplicated()
        selected=selected[keep.to_numpy()]
    return selected


def prepare(source,out):
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    if digest!=EXPECTED_SHA:raise ValueError('Unreviewed CSV version')
    if out.exists():raise FileExistsError('Use a fresh output directory')
    raw=pd.read_csv(source,low_memory=False)
    host_contract=json.loads((ROOT/'hids/config/feature_contract.json').read_text())
    host_cols=host_contract['features'];host=raw[host_cols].apply(pd.to_numeric,errors='coerce').astype(float)
    host=host.mask(~np.isfinite(host)|(host<0));net=clean_network(raw)
    assert not set(NETWORK)&set(host_cols)
    signatures=pd.DataFrame({
        'nominal_10s_bucket':np.floor(pd.to_numeric(raw.Timestamp,errors='coerce')/10),
        'resource24_hash':pd.util.hash_pandas_object(host[host_cols[:24]],index=False),
        'network26_hash':pd.util.hash_pandas_object(net,index=False)})
    seen={k:set() for k in signatures};parts={};audit={};all_pool=set()
    mapping={'train':'train','model_validation':'validation','fusion_validation':'integration_check','test':'test'}
    # Existing HIDS train data are preserved exactly. Later splits purge reuse from
    # all earlier ORIGINAL pools, even observations not retained in the new set.
    for name,old_name in mapping.items():
        old=pd.read_parquet(ROOT/f'hids/data/x_{old_name}.parquet')
        ids=old.row_id.str.removeprefix('xiiotid:').astype(int).to_numpy()
        if len(set(ids))!=len(ids) or all_pool.intersection(ids):raise ValueError('Source ID overlap')
        if raw.loc[ids,'class1'].tolist()!=old.attack_fine.tolist():raise ValueError('Source row/label mismatch')
        if not np.allclose(host.iloc[ids].to_numpy(),old[host_cols].to_numpy(float),equal_nan=True):raise ValueError('Host profile mismatch')
        chosen=choose_independent_rows(ids,signatures,seen,name!='train')
        if name=='train' and len(chosen)!=len(ids):raise ValueError('Original train has invalid pairing time')
        parts[name]=chosen;all_pool.update(ids)
        for k in signatures:seen[k].update(signatures.loc[ids,k].dropna())
        audit[name]={'source_split':old_name,'source_pool_rows':len(ids),'retained_rows':len(chosen),
            'normal':int(raw.loc[chosen,'class3'].eq('Normal').sum()),
            'attack':int(raw.loc[chosen,'class3'].eq('Attack').sum()),
            'classes':{str(k):int(v) for k,v in raw.loc[chosen,'class1'].value_counts().items()}}
    if any(a['normal']==0 or a['attack']==0 for a in audit.values()):raise ValueError('A split lacks binary support')
    overlap={}
    names=list(parts)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            counts={key:len(set(signatures.loc[parts[a],key])&set(signatures.loc[parts[b],key])) for key in signatures}
            if any(counts.values()):raise ValueError('Group leakage survived purge')
            overlap[a+'__'+b]=counts
    out.mkdir(parents=True)
    files=[]
    def save(frame,filename):
        path=out/filename;frame.to_parquet(path,index=False)
        files.append({'file':filename,'rows':len(frame),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    for name,ids in parts.items():
        row_ids=['xiiotid:'+str(i) for i in ids]
        index=pd.DataFrame({'pair_id':row_ids,'source_row_number':ids,
            'nids_observation_id':['x-network:'+str(i) for i in ids],
            'hids_observation_id':['x-host:'+str(i) for i in ids],
            'partition':name,'target_binary':raw.loc[ids,'class3'].eq('Attack').astype(int).to_numpy(),
            'attack_fine':raw.loc[ids,'class1'].to_numpy(),
            **{k:signatures.loc[ids,k].to_numpy() for k in signatures}})
        save(index,name+'_index.parquet')
        for view,frame in [('network',net),('host',host)]:
            d=frame.loc[ids].reset_index(drop=True);d.insert(0,'pair_id',row_ids)
            save(d,name+'_'+view+'.parquet')
    record={'dataset_id':'x-native-two-view-purged-v1','source_sha256':digest,'source_rows':len(raw),
        'source_kind':'author_named_kaggle_csv_matches_prior_mirror_sha256',
        'pairing_basis':'two feature views of the identical publisher-correlated CSV row',
        'pairing_reference':'https://github.com/Alhawawreh/X-IIoTID/blob/main/X-IIoTID_A_Connectivity-and_Device-agnostic_Intrusion_Dataset_for_Industrial_Internet_of_Things.pdf#page=10',
        'paper_section':'III.E, Algorithm 2; resources joined in ten-second windows',
        'raw_host_and_pcap_alignment_independently_reverified':False,
        'nids_profile':{'id':'nids-x-network26-v1','features':NETWORK,'categorical':CATEGORICAL,
            'compatible_with_current_nf13_model':False,'requires_separate_model_training':True},
        'hids_profile':{'id':host_contract['feature_profile_id'],'features':host_cols,
            'cleaned_values_match_existing_prepared_data':True,
            'existing_model_must_prove_training_and_selection_data_use_before_reuse':True},
        'excluded_model_inputs':['Date','Timestamp','Scr_IP','Des_IP','Scr_port','Des_port',
            'anomaly_alert','OSSEC_alert','OSSEC_alert_level','class1','class2','class3'],
        'selection_rule':'label-blind lowest source row; purge reuse from all earlier original split pools',
        'splits':audit,'cross_split_group_overlap':overlap,'files':files,
        'ready_for_auxiliary_within_release_two_view_model_development':True,
        'current_nf_hids_models_joint_validation_ready':False,'model_performance_evaluated':False,
        'limitations':['Not smart-farm field data; industrial gateway benchmark only',
            'The publisher correlation is inherited; no raw-log independent verification',
            'Ten-second buckets are approximate and use known imperfect release timestamps',
            'Exact resource-vector exclusion reduces repeated windows but cannot prove independent attack runs',
            'One row per held-out bucket/resource/network vector changes flow weighting and class support',
            'Some attack types may be absent; do not claim coverage for absent classes',
            'No fault labels; no fault/attack-plus-fault validation',
            'Existing NF13 model cannot consume these network features; no missing-feature fabrication']}
    (out/'manifest.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();record=prepare(a.source,a.out)
    print(json.dumps({'dataset_id':record['dataset_id'],'splits':record['splits'],'model_performance_evaluated':False},ensure_ascii=True))


if __name__=='__main__':main()
