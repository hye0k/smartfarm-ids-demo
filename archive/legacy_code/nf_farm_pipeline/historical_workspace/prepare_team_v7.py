from pathlib import Path
import json,hashlib,shutil
import pandas as pd,numpy as np,sys
root=Path(__file__).resolve().parents[1];repo=root/'smartfarm-ids-demo';sys.path.insert(0,str(repo))
from team_ids.network import PROFILE,FEATURES,capability_x
from cross_dataset.prepare import sha,write
out=repo/'data/team_v7'
if out.exists():raise FileExistsError(out)
out.mkdir()
source=out/'nids_development';source.mkdir()
frames={p:pd.read_parquet(repo/'nids/data/ip13'/name) for p,name in [('train','nf_train.parquet'),('model_validation','nf_validation.parquet'),('source_test','nf_test.parquet')]}
# Source-only cleaning, conflicting labels removed, identical feature vectors kept in one partition.
allrows=pd.concat([d.assign(_part=p) for p,d in frames.items()],ignore_index=True)
allrows['_hash']=pd.util.hash_pandas_object(allrows[FEATURES].astype(float),index=False).astype('uint64')
conflicts=allrows.groupby('_hash').target_binary.nunique();bad=set(conflicts[conflicts>1].index)
seen=set();files=[];splits={};audits={}
for part in frames:
    d=allrows.loc[allrows._part.eq(part)].copy();before=len(d)
    finite=np.isfinite(d[FEATURES].to_numpy(float)).all(axis=1)
    d=d.loc[finite&~d._hash.isin(bad)&~d._hash.isin(seen)].drop_duplicates('_hash').reset_index(drop=True)
    seen.update(d._hash);x=d[['row_id']+FEATURES].copy();x['PROTOCOL']=x.PROTOCOL.map(lambda v:str(int(v)))
    y=d[['row_id','target_binary','attack_fine']].copy();y['feature_hash']=d._hash
    for suffix,frame in [('inputs',x),('labels',y)]:
        name=f'{part}_{suffix}.parquet';frame.to_parquet(source/name,index=False);files.append({'file':name,'rows':len(frame),'sha256':sha(source/name)})
    splits[part]={'rows':len(d),'normal':int(d.target_binary.eq(0).sum()),'attack':int(d.target_binary.eq(1).sum())}
    audits[part]={'original_rows':before,'retained_complete_unambiguous_unique_inputs':len(d)}
limitations=['NF and NFStream exporter semantics are comparable proxies, not identical.', 'Source duplicates and conflicting binary input groups are removed; source population frequencies change.', 'Input-hash split does not guarantee host separation.', 'Farm capture-scenario labels are not verified maliciousness for every flow.', 'X CSV does not supply all required network fields.']
write(source/'manifest.json',{'protocol_id':'team-ids-v7','source_dataset':'nf-ton-iot-v2','profile':PROFILE,'target_data_used':False,'files':files,'splits':splits,'cleaning_audit':audits,'conflicting_input_groups':len(bad),'limitations':limitations})
# Restore original Farm external role without mixing it into source fitting or fusion weight selection.
farm=out/'nids_farm_external';farm.mkdir()
shutil.copy2(repo/'nids/data/ip13/farm_external.parquet',farm/'farm_external.parquet')
for name in ['feature_contract.json']:
    shutil.copy2(root/'nids_nf_farm_ready/config'/name,farm/name)
for name in ['ip13_preparation.json','farm_free_export.json','transfer_verification.json','farm_capture_audit.json','farm_capture_manifest.csv']:
    shutil.copy2(root/'nids_nf_farm_ready/reports'/name,farm/name)
write(farm/'manifest.json',{'protocol_id':'team-ids-v7','source_dataset':'farm-flow','rows':832594,'usage':'NIDS-only external evaluation; never create paired host observations','file_sha256':sha(farm/'farm_external.parquet'),'used_for_fit':False,'label_scope':'capture-scenario binary; not per-flow verified maliciousness'})
host=out/'hids_optional';shutil.copytree(repo/'data/independent_v6/source_hids',host)
m=json.loads((host/'manifest.json').read_text(encoding='utf-8'));m['protocol_id']='team-ids-v7';m['optional_reference_only']=True;write(host/'manifest.json',m)
# Keep original publisher-linked X rows before adapting to any chosen model.
rawpath=root/'스마트팜_데이터/paired_fusion_sources/X-IIoTID dataset.csv';raw=pd.read_csv(rawpath,low_memory=False)
joint=out/'integration_reserved';joint.mkdir();indices={};records=[]
for part in ['fusion_validation','test']:
    idx=pd.read_parquet(repo/'data/external_x_v5/target_x'/part/'index.parquet');indices[part]=idx
    positions=idx.source_row_number.to_numpy(int)
    if not np.array_equal(positions,idx.pair_id.str.split(':').str[-1].astype(int)):raise ValueError('Row identity changed')
    x=raw.iloc[positions].drop(columns=['class1','class2','class3']).copy();x.insert(0,'event_id',idx.pair_id.to_numpy())
    dest=joint/part;dest.mkdir();(dest/'ground_truth').mkdir()
    x.to_parquet(dest/'raw_observations.parquet',index=False);idx.to_parquet(dest/'pair_index.parquet',index=False)
    truth=json.loads((repo/'data/external_x_v5/target_x'/part/'ground_truth/truth.json').read_text(encoding='utf-8'))
    truth['pairing_kind']='observed';truth['evaluation_id']='team-v7-x-reserved:'+sha(rawpath)
    write(dest/'ground_truth/truth.json',truth)
    for name in ['raw_observations.parquet','pair_index.parquet','ground_truth/truth.json']:
        records.append({'file':part+'/'+name,'rows':len(idx),'sha256':sha(dest/name)})
if set(indices['fusion_validation'].target_group_id)&set(indices['test'].target_group_id):raise ValueError('Shared dependency group')
if set(indices['fusion_validation'].pair_id)&set(indices['test'].pair_id):raise ValueError('Shared event')
write(joint/'manifest.json',{'protocol_id':'team-ids-v7','dataset':'x-iiotid','source_sha256':sha(rawpath),'original_rows':len(raw),'reserved':True,'individual_model_fit_permitted':False,'individual_model_selection_permitted':False,'split_counts':{p:len(d) for p,d in indices.items()},'files':records,'input_columns':x.columns.tolist(),'adapter_ready':False,'weight_selection_ready':False,'nids_capability':capability_x(),'split_lineage':'Frozen publisher-linked X release rows and group-separated v5 reservations; no new split chosen from scores.','limitations':['Publisher row correlation inherited, not independently recaptured.', 'X is industrial, not smart-farm field data.', 'Target inputs still contain identifiers/alerts: each team must review and exclude inappropriate fields before inference.', 'Reserved data does not imply compatibility with arbitrary IDS.']})
write(joint/'adapter_acceptance_template.json',{'evaluation_id':truth['evaluation_id'],'model_development_used_target':False,'source_target_separation_reference':None,**{mod:{'system_sha256':None,'adapter_sha256':None,'adapter_ready':False,'review_reference':None,'required_input_coverage_reference':None,'structurally_missing_required_features':None} for mod in ['nids','hids']}})
print(json.dumps({'nids':splits,'farm':832594,'hids_optional':m['splits'],'reserved_x':{p:len(d) for p,d in indices.items()},'adapter_ready':False},ensure_ascii=True))
