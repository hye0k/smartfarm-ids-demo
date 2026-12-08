"""Export selected LightGBM pipelines and honest, independently sourced demo batches."""
import json
import joblib
import numpy as np
import pandas as pd
from experiment import OUT,ROOT,load,write,digest

WEB=ROOT/'smartfarm-ids-demo/frontend/demo/dist'
manifest={'version':'independent-hids-20261208','channels':{}}
for channel in ['E1','E2']:
 folder=OUT/channel;policy=json.loads((folder/'policy.json').read_text(encoding='utf-8'))
 pipe=joblib.load(folder/'selected_model.joblib');pre=pipe.named_steps['preprocess'];model=pipe.named_steps['model']
 assert model.__class__.__name__=='LGBMClassifier', 'Implement the actual selected family export before changing this assertion'
 num=pre.transformers_[0][2];cat=pre.transformers_[1][2]
 scale=pre.named_transformers_['number'].named_steps['scale']
 enc=pre.named_transformers_['category'].named_steps['encode']
 artifact={'policy':policy,'numeric':list(num),'median':pre.named_transformers_['number'].named_steps['missing'].statistics_.tolist(),
  'mean':scale.mean_.tolist(),'scale':scale.scale_.tolist(),'categorical':list(cat),
  'categories':[list(map(str,c)) for c in enc.categories_],
  'trees':[t['tree_structure'] for t in model.booster_.dump_model()['tree_info']]}
 path=WEB/'hids-models'/f'{channel}.json';write(path,artifact)
 test=json.loads((folder/'final_test.json').read_text(encoding='utf-8'))
 manifest['channels'][channel]={'file':f'{channel}.json','sha256':digest(path),'model':policy['model'],
  'threshold':policy['threshold'],'required_fields':policy['raw_required_fields'],'history_rows':policy['history_rows_required'],
  'test':test['selected'],'source':policy['source'],'limitations':'Dataset-heldout research only; no real farm deployment or causal fault diagnosis.'}
 # Contiguous source rows, never selected by scores/labels. E2 needs preceding30 rows.
 df,y,split,views=load(channel);start=int(split['test'][0]);idx=np.arange(start-30,start+70) if channel=='E2' else split['test'][:50]
 assert set(idx[30:] if channel=='E2' else idx).issubset(set(split['test']))
 observations=[]
 for n,i in enumerate(idx):
  raw=df.iloc[int(i)][policy['raw_required_fields']].to_dict()
  raw={k:v.item() if isinstance(v,np.generic) else v for k,v in raw.items()}
  observations.append({'input_contract':'single-observation-v1','observation_id':f'{channel}:source-row:{i}',
   'device_id':'SF-GW-01','observed_at':(pd.Timestamp('2026-12-08T00:00:00Z')+pd.Timedelta(seconds=n)).isoformat(),
   'synthetic':True,'time_source':'illustrative_index_not_source_time','nids':None,
   'hids':raw if channel=='E1' else None,'equipment':raw if channel=='E2' else None,
   'source':{'dataset':policy['source'],'row_id':int(i),'sequence_id':channel+':demo-contiguous-source',
     'original_timestamp':str(df.iloc[int(i)].get('Timestamp','not available'))},
   'display_binding_note':'Real source measurements; display device and clock are illustrative. Independent channels are not simultaneous events.'})
 write(WEB/'record-examples'/f'{channel.lower()}-heldout.json',{'input_contract':'observation-batch-v1','observations':observations})
 write(folder/'demo_reference_labels.json',{'note':'Labels are separate from model inputs; E2 first30 are context only.',
  'rows':[{'original_row':int(i),'truth':int(y[int(i)]),'context_only':channel=='E2' and n<30} for n,i in enumerate(idx)]})
 # Parity fixture: all heldout rows are evaluated once in final_test; this checks execution only.
 expected=pipe.predict_proba(views[policy['feature_mode']].iloc[idx])[:,1]
 write(OUT/f'{channel}_web_parity.json',{'observations':observations,'expected':expected.tolist()})
write(WEB/'hids-models/manifest.json',manifest)
