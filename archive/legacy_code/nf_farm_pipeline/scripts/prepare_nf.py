"""Recover rich NF features for the existing frozen row IDs; no fitting or target tuning."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];WORK=ROOT.parent
EXCLUDE={
 'IPV4_SRC_ADDR':'host identifier','IPV4_DST_ADDR':'host identifier',
 'L4_SRC_PORT':'connection/service identifier, excluded for primary transfer',
 'L4_DST_PORT':'service shortcut, excluded for primary transfer',
 'L7_PROTO':'nDPI version-specific IDs; source exporter version not reproduced',
 'FLOW_DURATION_MILLISECONDS':'known anomalous source field; not repaired into truth',
 'MIN_TTL':'environment-dependent TTL shortcut','MAX_TTL':'environment-dependent TTL shortcut',
 'LONGEST_FLOW_PKT':'source duplicate of MAX_IP_PKT_LEN',
 'SRC_TO_DST_SECOND_BYTES':'rate definition/source duration concern',
 'DST_TO_SRC_SECOND_BYTES':'rate definition/source duration concern',
 'DNS_QUERY_ID':'transaction identifier'}

def main():
    for p in ['data','config','reports']:(ROOT/p).mkdir(exist_ok=True)
    raw=next((WORK/'주제2').rglob('NF-ToN-IoT-v2.csv'))
    allcols=list(pd.read_csv(raw,nrows=0).columns);export=[c for c in allcols if c not in ['Label','Attack']]
    features=[c for c in export if c not in EXCLUDE]
    assert len(export)==43 and len(features)==31
    categorical=['PROTOCOL','DNS_QUERY_TYPE','FTP_COMMAND_RET_CODE']
    contract={'version':'2026-11-21.NF-Farm.1','source':'NF-ToN-IoT-v2','external':'Farm original PCAPs re-extracted by nProbe',
      'status':'candidate_pending_real_target_export','features':features,'categorical':categorical,
      'numeric':[c for c in features if c not in categorical],
      'export_fields':export,'excluded':EXCLUDE,'original_exporter_version_known':False,
      'invariant':'Same selected feature names required in source and target. Do not impute absent target columns.',
      'models':['rf','xgb','mlp'],'task':'one multiclass classifier; Normal vs NF attack types',
      'external_type_evaluation':'binary attack-scenario detection only; no guessed Farm-to-NF fine-label mapping',
      'handoff_ready':False}
    (ROOT/'config/feature_contract.json').write_text(json.dumps(contract,indent=2),encoding='utf-8')
    pd.DataFrame([{'field':c,'role':'excluded' if c in EXCLUDE else 'candidate_model_input','reason':EXCLUDE.get(c,'retained, target export not yet validated')} for c in export]).to_csv(ROOT/'reports/nf_field_decisions.csv',index=False)
    ids={};expected={}
    for split in ['train','validation','test']:
        d=pd.read_parquet(WORK/'smartfarm_team_ready/data'/f'nf_{split}.parquet',columns=['row_id','target_binary','network_hash'])
        expected[split]=d;ids[split]=set(d.row_id.str.split(':').str[-1].astype(int))
    wanted=set.union(*ids.values());parts={k:[] for k in ids};offset=0
    for chunk in pd.read_csv(raw,chunksize=200000):
        index=np.arange(offset,offset+len(chunk));offset+=len(chunk)
        mask=np.isin(index,list(wanted))
        if mask.any():
            selected=chunk.loc[mask].copy();selected['_raw_index']=index[mask]
            for split,indices in ids.items():
                p=selected[selected._raw_index.isin(indices)].copy()
                if not len(p):continue
                p['row_id']='nf:'+p._raw_index.astype(str);p['target_binary']=pd.to_numeric(p.Label).astype('int8')
                p['attack_fine']=p.Attack.astype(str).where(p.target_binary==1,'Normal')
                expected_binary=(~p.Attack.str.lower().isin(['benign','normal'])).astype(int)
                assert np.array_equal(expected_binary,p.target_binary)
                for c in features:
                    v=pd.to_numeric(p[c],errors='coerce').astype('float64');p[c]=v.where(np.isfinite(v)&(v>=0))
                p['split']=split
                parts[split].append(p[['row_id','target_binary','attack_fine','split']+features])
        if offset%2000000==0:print('NF rows scanned',offset,flush=True)
    summary=[]
    for split,items in parts.items():
        out=pd.concat(items,ignore_index=True).sort_values('row_id')
        check=out[['row_id','target_binary']].merge(expected[split],on='row_id',validate='one_to_one',suffixes=('','_old'))
        assert len(out)==len(expected[split]) and (check.target_binary==check.target_binary_old).all()
        out.to_parquet(ROOT/'data'/f'nf_{split}.parquet',index=False)
        summary.append({'split':split,'rows':len(out),'normal':int(out.target_binary.eq(0).sum()),'attack':int(out.target_binary.eq(1).sum()),'features':len(features)})
        out.groupby(['attack_fine','target_binary']).size().rename('rows').reset_index().to_csv(ROOT/'reports'/f'nf_{split}_class_support.csv',index=False)
    pd.DataFrame(summary).to_csv(ROOT/'reports/nf_split_summary.csv',index=False)
    (ROOT/'reports/nf_preparation.json').write_text(json.dumps({'raw_rows_scanned':offset,'raw_file_bytes':raw.stat().st_size,
        'features':len(features),'split_policy':'Reuse pre-existing fixed NF common-input-hash partition and row sample. No target labels used.',
        'status':'source_ready_target_pending','target_export_verified':False},indent=2),encoding='utf-8')
    print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
