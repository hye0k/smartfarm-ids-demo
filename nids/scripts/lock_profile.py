"""Freeze a comparable proxy profile, retaining explicit exporter uncertainty."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
PROFILE='nids-nf-farm-ip13-v1'
MODEL_FEATURES=['PROTOCOL','IN_BYTES','IN_PKTS','OUT_BYTES','OUT_PKTS','DURATION_IN','DURATION_OUT',
    'MAX_IP_PKT_LEN','TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS','TCP_WIN_MAX_IN','TCP_WIN_MAX_OUT']

def dump(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def fingerprints(frame):return pd.util.hash_pandas_object(frame[MODEL_FEATURES].astype('float64'),index=False).astype('uint64')

def clean(frame,features=MODEL_FEATURES):
    out=frame.copy();issues={}
    for c in features:
        if c not in out:raise ValueError('Missing column: '+c)
        v=pd.to_numeric(out[c],errors='coerce').astype('float64')
        bad=~np.isfinite(v)|(v<0);issues[c+'_invalid']=int(bad.sum());out[c]=v.mask(bad)
    for byte,pkts in [('IN_BYTES','IN_PKTS'),('OUT_BYTES','OUT_PKTS')]:
        bad=out[byte]<20*out[pkts]
        issues[byte+'_below_ipv4_header_bound']=int(bad.sum());out.loc[bad,byte]=np.nan
    return out,issues

def main():
    export=json.loads((ROOT/'reports/farm_free_export.json').read_text())
    assert export['selected_original_captures']==22
    assert export['packet_difference']==0 and export['tcp_header_parse_errors']==0
    assert json.loads((ROOT/'reports/free_extractor_fixture.json').read_text())['status']=='passed'
    dest=ROOT/'data/ip13';dest.mkdir(exist_ok=True)
    profile={'version':'2026-11-21.NF-Farm.2','feature_profile_id':PROFILE,
        'source':'NF-ToN-IoT-v2','external':'Farm original IPv4 PCAPs re-extracted with NFStream 6.6.0',
        'status':'locked_comparable_proxy_not_identical_exporter','features':MODEL_FEATURES,
        'categorical':['PROTOCOL'],'numeric':[c for c in MODEL_FEATURES if c!='PROTOCOL'],
        'sensitivity_no_duration':[c for c in MODEL_FEATURES if c not in ['DURATION_IN','DURATION_OUT']],
        'source_exporter_version_known':False,'exact_nprobe_equivalence':False,
        'target_settings':export['settings'],'direction':'first-observed packet direction in target; source client/orientation policy unverified',
        'units':{c:('ms' if c.startswith('DURATION') else 'bytes' if ('BYTES' in c or 'PKT_LEN' in c) else 'raw_16bit_window' if 'WIN' in c else 'bitmask' if 'FLAGS' in c else 'packet_count' if 'PKTS' in c else 'IP protocol number') for c in MODEL_FEATURES},
        'cleaning':'Nonfinite/negative -> null; directional bytes <20*packet_count -> null; source-train median imputation only. No absent-column padding.',
        'excluded_additionally':{'MIN_IP_PKT_LEN':'Source contains many zero minima, including multi-packet flows; NFStream true IP minimum is not zero.',
            'packet_size_bins':'Boundary semantics not certified against original exporter',
            'retransmission_rates_application_fields':'Definitions or original exporter versions not reproducible freely'},
        'label_policy':'NF 10-class training; external binary capture-scenario labels only; no fine-label mapping',
        'research_limitations':['Collector/segmentation/domain shifts are confounded','Capture-scenario labels are not verified per-flow maliciousness',
            'ARP scenarios excluded from IPv4 primary task','Normal target captures only August and September; October no Normal',
            'Full research performance not measured by the technical smoke test'],
        'models':['rf','xgb','mlp'],'handoff_ready':False}
    # Preserve the earlier commercial candidate as provenance; do not use it to train.
    old=ROOT/'config/feature_contract.json'
    archive=ROOT/'config/feature_contract_nprobe_candidate_archived.json'
    if old.exists() and not archive.exists():archive.write_bytes(old.read_bytes())
    dump(old,profile)
    quality={};overlaps={};seen=set();support=[];files=[];frames={}
    for split in ['train','validation','test']:
        raw=pd.read_parquet(ROOT/'data'/f'nf_{split}.parquet')
        d,issues=clean(raw);keys=fingerprints(d)
        overlap=keys.isin(seen)
        overlaps[split]=int(overlap.sum())
        # Earlier partition has precedence; removal is input-only, never label-conditioned.
        d=d.loc[~overlap,['row_id','target_binary','attack_fine','split']+MODEL_FEATURES].copy()
        d['feature_profile_id']=PROFILE
        d['input_hash']=fingerprints(d).to_numpy();seen.update(d.input_hash.tolist())
        frames[split]=d
        path=dest/f'nf_{split}.parquet';d.to_parquet(path,index=False)
        files.append({'path':str(path.relative_to(ROOT)).replace('\\','/'),'sha256':sha(path),'rows':len(d)})
        quality[split]={'rows_before':len(raw),'rows_after':len(d),'cleaning_counts':issues}
        s=d.groupby(['attack_fine','target_binary']).size().rename('rows').reset_index();s['split']=split;support.append(s)
    farm_parts=[]
    for report in export['captures']:
        path=ROOT/'data/farm_ip14'/report['output_file'];assert sha(path)==report['output_sha256']
        part=pd.read_parquet(path);part,issues=clean(part)
        part=part.drop(columns=['MIN_IP_PKT_LEN']);part['feature_profile_id']=PROFILE
        assert not part[MODEL_FEATURES].isna().any().any()
        farm_parts.append(part)
    farm=pd.concat(farm_parts,ignore_index=True);assert farm.row_id.is_unique
    farm['input_hash']=fingerprints(farm).to_numpy()
    path=dest/'farm_external.parquet';farm.to_parquet(path,index=False)
    files.append({'path':str(path.relative_to(ROOT)).replace('\\','/'),'sha256':sha(path),'rows':len(farm)})
    pd.concat(support).to_csv(ROOT/'reports/ip13_source_class_support.csv',index=False)
    farm.groupby(['month','scenario_label','target_binary']).agg(flows=('row_id','size'),captures=('capture_id','nunique')).reset_index().to_csv(ROOT/'reports/ip13_farm_support.csv',index=False)
    checks={}
    for name,d in {**frames,'farm':farm}.items():
        counts=d.groupby('input_hash').target_binary.nunique()
        checks[name]={'rows':len(d),'unique_inputs_64bit':d.input_hash.nunique(),
            'duplicate_input_rows':int(d.input_hash.duplicated().sum()),
            'binary_conflicting_input_groups':int((counts>1).sum()),'normal':int(d.target_binary.eq(0).sum()),
            'attack':int(d.target_binary.eq(1).sum())}
    novel=~farm.input_hash.isin(set(frames['train'].input_hash))
    farm[['row_id','capture_id','scenario_label','target_binary','input_hash']].assign(unseen_from_source_train=novel).to_parquet(dest/'farm_evaluation_groups.parquet',index=False)
    profile['handoff_ready']=False # Only the final verification gate may set true.
    dump(old,profile)
    manifest={'feature_profile_id':PROFILE,'files':files,'source_cleaning':quality,
        'removed_cross_partition_inputs':overlaps,'source_split_rule':'Reuse frozen five-feature-hash partitions, then remove new cleaned-input overlaps with train>validation>test precedence.',
        'group_hash_note':'64-bit fingerprint comparison; not a mathematical collision-free proof',
        'checks':checks,'farm_source_train_seen_rows':int((~novel).sum()),'farm_source_train_unseen_rows':int(novel.sum()),
        'source_profile_sha256':sha(old),'external_used_for_fitting':False}
    dump(ROOT/'reports/ip13_preparation.json',manifest)
    print(json.dumps(manifest),flush=True)
if __name__=='__main__':main()
