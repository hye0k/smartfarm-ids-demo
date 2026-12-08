"""Offline CSV inference for independently trained HIDS models; no fitting."""
import argparse, hashlib, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from experiment import OUT, temporal_features, dynamic_features, digest, write

def predict(channel,input_path,model_folder=None):
 folder=Path(model_folder) if model_folder else OUT/channel
 policy=json.loads((folder/'policy.json').read_text(encoding='utf-8'))
 if digest(folder/'selected_model.joblib')!=policy['model_sha256']:raise ValueError('Model hash mismatch')
 model=joblib.load(folder/'selected_model.joblib')
 frame=pd.read_csv(input_path)
 if frame.empty:raise ValueError('Input CSV is empty')
 fields=policy['raw_required_fields'];missing=[c for c in fields if c not in frame]
 status=np.repeat('ok',len(frame)).astype(object);reasons={}
 if missing:
  status[:]='invalid_input';reasons['missing_fields']=missing;scores=np.full(len(frame),np.nan)
 else:
  x=frame[fields].copy()
  numeric=model.named_steps['preprocess'].transformers_[0][2]
  raw_numeric=([c for c in fields if c not in ['WaterPumpToTank','WaterPumpFromTank','Light']]
   if channel=='E2' else [c for c in numeric if c in fields])
  for c in raw_numeric:x[c]=pd.to_numeric(x[c],errors='coerce')
  valid=x.notna().all(axis=1)&np.isfinite(x[raw_numeric]).all(axis=1)
  status[~valid.to_numpy()]='invalid_input'
  if policy['feature_mode'] in ['temporal','dynamic']:
   # The model uses past observation counts. No timestamps are fabricated or corrected.
   work=frame.copy()
   for c in fields:work[c]=x[c]
   x=dynamic_features(work) if policy['feature_mode']=='dynamic' else temporal_features(work)
   history=valid.rolling(31,min_periods=31).sum().eq(31)
   status[(valid&~history).to_numpy()]='unavailable'
   valid=history
   reasons['history_policy']='First30 observations, or incomplete31-row contexts, have no score'
  scores=np.full(len(frame),np.nan)
  if valid.any():scores[valid.to_numpy()]=model.predict_proba(x.loc[valid])[:,1]
  reasons['invalid_rows']=int((status=='invalid_input').sum())
 system=hashlib.sha256((policy['model_sha256']+digest(folder/'policy.json')+digest(__file__)).encode()).hexdigest()
 records=[]
 for i in range(len(frame)):
  row_id=str(frame.iloc[i]['observation_id']) if 'observation_id' in frame else channel+':'+Path(input_path).stem+':'+str(i)
  records.append({'event_id':row_id,'observation_id':row_id,'status':str(status[i]),'attack_score':float(scores[i]) if status[i]=='ok' else None,'attack_type':None})
 result={'contract_version':'output-fusion-v1','evaluation_id':channel+':'+Path(input_path).stem,'split':'demo','modality':'hids','system_sha256':system,'records':records}
 return result,{**reasons,'channel':channel,'threshold':policy['threshold'],'target':'source binary label; no fault/attack cause inference','scores_are_probabilities_of_incident':False}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--channel',choices=['E1','E2'],required=True);a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--model-folder',type=Path);args=a.parse_args()
 result,diagnostics=predict(args.channel,args.input,args.model_folder);write(args.output,result);write(args.output.with_suffix('.diagnostics.json'),diagnostics)
 print(json.dumps({'channel':args.channel,'records':len(result['records']),'scored':sum(r['status']=='ok' for r in result['records']),'output':str(args.output)},ensure_ascii=False))
