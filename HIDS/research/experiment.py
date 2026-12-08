"""Independent E1/E2 experiments. Never changes team models or the NIDS service."""
from __future__ import annotations
import argparse, hashlib, json, platform, time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, confusion_matrix,
    f1_score, precision_score, recall_score, roc_auc_score, roc_curve, accuracy_score)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

ROOT=Path(__file__).resolve().parents[3]
DATA=ROOT/'output/hids_sources_20261208'
OUT=ROOT/'output/hids_independent_20261208'
HOST_FILE='Train_Test_Linux_process.mirror.csv'
EQUIPMENT_FILE='Smart-Farm-IDS.csv'
HOST_FIELDS=['TRUN','TSLPI','TSLPU','POLI','NICE','PRI','RTPR','CPUNR','Status','EXC','State','CPU']
EQUIPMENT_FIELDS=['WaterLevel','WaterPumpToTank','WaterPumpFromTank','WaterTemperature','Ec','Tds','LightIntensity','Humidity','Temperature','HeatIndex','AirQuality','SoilHumidity1','SoilHumidity2','Light']
ACTUATORS=['WaterPumpToTank','WaterPumpFromTank','Light']
PLAN={
 'version':'independent-hids-v2','seed':42,'test_access':'only after selection_lock.json exists',
 'host_split':'CMD-group disjoint 60/20/20 group proportions; GSS seed42 then43; unequal row counts retained',
 'equipment_split':'original file-order 60/20/20 row blocks; remove first60rows and purge60rows at validation/test starts; absolute timestamp has2discontinuities, no repair',
 'equipment_features':'raw14 versus raw14 plus past-only differences1/5/30observations, previous30observations median/deviation and actuator changes; seconds not assumed',
 'amendment':'Before E2 model fitting, raw timestamp audit found a backward date jump and a forward jump. Preserve original order and explicitly weaken chronological interpretation; E1 selection unchanged.',
 'selection':'validation maximum binary Macro-F1 subject to validation FAR<=5%; tie prefers higher threshold',
 'threshold_diagnostic':'1% and5% validation FAR targets; achieved test FAR is reported, never readjusted',
 'features_excluded':['PID','CMD as input','label','type','Class','Timestamp as input','row index'],
 'host_candidates':['lr_raw','rf_raw','et_raw','xgb_raw','xgb_group'],
 'equipment_candidates':['lr_raw','rf_raw','xgb_raw','xgb_temporal','et_temporal'],
 'test_baselines':['train_majority','rf_raw'],
 'target':'binary normal/attack for both; attack_type null; no fault cause classification',
 'boundaries':'new independent research; team originals/NIDS unchanged; no unrelated-row pairing',
 'source_caution':'host is third-party mirror; identity with team source unverified; previously inspected public data, not an external new farm',
}

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def temporal_features(frame):
 x=frame[EQUIPMENT_FIELDS].copy()
 numeric=[c for c in EQUIPMENT_FIELDS if c not in ACTUATORS]
 for c in numeric:
  for lag in [1,5,30]: x[c+'__diff'+str(lag)]=frame[c]-frame[c].shift(lag)
  past=frame[c].shift(1).rolling(30,min_periods=30).median()
  x[c+'__past30median']=past
  x[c+'__past30deviation']=frame[c]-past
 for c in ACTUATORS:
  changes=frame[c].ne(frame[c].shift(1)).astype(float)
  x[c+'__changes30']=changes.rolling(30,min_periods=30).sum()
 return x

def dynamic_features(frame):
 x=temporal_features(frame)
 return x[[c for c in x if '__diff' in c or '__past30deviation' in c or '__changes30' in c or c in ACTUATORS]]

def load(channel):
 if channel=='E1':
  df=pd.read_csv(DATA/HOST_FILE); y=df.label.to_numpy(dtype=int)
  trainval,test=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(df,groups=df.CMD))
  a,b=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=43).split(df.iloc[trainval],groups=df.iloc[trainval].CMD))
  split={'train':trainval[a],'validation':trainval[b],'test':test}
  assert not any(set(df.iloc[split[a]].CMD)&set(df.iloc[split[b]].CMD) for a,b in [('train','validation'),('train','test'),('validation','test')])
  views={'raw':df[HOST_FIELDS].copy()}
 else:
  df=pd.read_csv(DATA/EQUIPMENT_FILE)
  ts=pd.to_datetime(df.Timestamp,format='%d.%m.%Y %H:%M:%S')
  assert ts.is_unique
  write(OUT/'E2'/'timestamp_audit.json',{'monotonic':bool(ts.is_monotonic_increasing),'unique_rows':int(ts.nunique()),'delta_counts':{str(k):int(v) for k,v in ts.diff().dt.total_seconds().value_counts().items()},'handling':'Original file order retained; no timestamp repair. Past features use observation counts, not verified elapsed seconds.'})
  assert set(df.Class.unique())=={'Normal','Attack'}
  y=df.Class.eq('Attack').to_numpy(dtype=int)
  n=len(df);b1=int(n*.6);b2=int(n*.8)
  split={'train':np.arange(60,b1),'validation':np.arange(b1+60,b2),'test':np.arange(b2+60,n)}
  views={'raw':df[EQUIPMENT_FIELDS].copy(),'temporal':temporal_features(df),'dynamic':dynamic_features(df)}
 for name,idx in split.items(): assert set(np.unique(y[idx]))=={0,1},name+' must contain both classes'
 return df,y,split,views

def preprocess(x):
 cat=[c for c in x if not pd.api.types.is_numeric_dtype(x[c])]
 num=[c for c in x if c not in cat]
 return ColumnTransformer([
  ('number',Pipeline([('missing',SimpleImputer(strategy='median')),('scale',StandardScaler())]),num),
  ('category',Pipeline([('missing',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),cat)
 ],verbose_feature_names_out=False)

def classifier(name):
 if name.startswith('lr'): return LogisticRegression(C=.3,class_weight='balanced',max_iter=500,solver='liblinear',random_state=42)
 if name.startswith('rf'): return RandomForestClassifier(n_estimators=200,max_depth=14,min_samples_leaf=10,max_features=.8,class_weight='balanced_subsample',n_jobs=4,random_state=42)
 if name.startswith('et'): return ExtraTreesClassifier(n_estimators=100 if name.endswith(('temporal','dynamic')) else 220,max_depth=18,min_samples_leaf=12 if name.endswith(('temporal','dynamic')) else 8,max_features=.5 if name.endswith(('temporal','dynamic')) else .9,class_weight='balanced',n_jobs=4,random_state=42)
 return XGBClassifier(n_estimators=300,max_depth=3 if name.endswith('group') else 4,learning_rate=.06,
  min_child_weight=30 if name.endswith('group') else 20,reg_lambda=20 if name.endswith('group') else 8,
  subsample=.9,colsample_bytree=.9,objective='binary:logistic',eval_metric='logloss',tree_method='hist',n_jobs=4,random_state=42)

def metrics(y,s,t):
 p=np.asarray(s)>=t;tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
 return {'rows':len(y),'TN':int(tn),'FP':int(fp),'FN':int(fn),'TP':int(tp),
  'accuracy':float(accuracy_score(y,p)),'balanced_accuracy':float(balanced_accuracy_score(y,p)),
  'precision':float(precision_score(y,p,zero_division=0)),'recall':float(recall_score(y,p,zero_division=0)),
  'far':float(fp/(fp+tn)),'macro_f1':float(f1_score(y,p,average='macro',zero_division=0)),
  'attack_f1':float(f1_score(y,p,zero_division=0)),'roc_auc':float(roc_auc_score(y,s)),
  'average_precision':float(average_precision_score(y,s)),'threshold':float(t)}

def threshold(y,s,budget=.05):
 fpr,tpr,ts=roc_curve(y,s,drop_intermediate=False)
 n0=(y==0).sum();n1=(y==1).sum();tp=tpr*n1;fp=fpr*n0;tn=n0-fp;fn=n1-tp
 macro=(np.divide(2*tp,2*tp+fp+fn,out=np.zeros_like(tp),where=(2*tp+fp+fn)>0)+np.divide(2*tn,2*tn+fp+fn,out=np.zeros_like(tn),where=(2*tn+fp+fn)>0))/2
 valid=np.flatnonzero((fpr<=budget+1e-12)&np.isfinite(ts)&(ts>=0)&(ts<=1))
 if not len(valid): raise ValueError('No finite threshold in0..1 satisfies validation FAR budget')
 return float(ts[valid[np.argmax(macro[valid])]])

def validate():
 if (OUT/'selection_lock.json').exists(): raise RuntimeError('Selection is already locked. Do not tune against the completed test.')
 OUT.mkdir(parents=True,exist_ok=True)
 plan={**PLAN,'source_sha256':{'E1':digest(DATA/HOST_FILE),'E2':digest(DATA/EQUIPMENT_FILE)},'python':platform.python_version()}
 if (OUT/'plan.json').exists(): assert json.loads((OUT/'plan.json').read_text(encoding='utf-8'))==plan
 else: write(OUT/'plan.json',plan)
 results={};locks={}
 for channel in ['E1','E2']:
  if (OUT/channel/'selection.json').exists():
   results[channel]=json.loads((OUT/channel/'validation_results.json').read_text(encoding='utf-8'))
   locks[channel]=json.loads((OUT/channel/'selection.json').read_text(encoding='utf-8'))
   print('Resumed completed validation selection: '+channel,flush=True);continue
  df,y,split,views=load(channel);folder=OUT/channel;folder.mkdir(exist_ok=True)
  audit={'split_rows':{k:len(v) for k,v in split.items()},'split_classes':{k:np.bincount(y[v],minlength=2).tolist() for k,v in split.items()},
    'split_sha256':{k:hashlib.sha256(np.asarray(v,dtype='<i8').tobytes()).hexdigest() for k,v in split.items()},
    'source_fields':list(df.columns),'raw_inputs':list(views['raw'].columns),'temporal_inputs':list(views.get('temporal',views['raw']).columns)}
  if channel=='E1':
   audit['group_counts']={k:df.iloc[v].CMD.nunique() for k,v in split.items()}
   train=df.iloc[split['train']];g=train.groupby(HOST_FIELDS,dropna=False).label.agg(['min','max','size','sum'])
   audit['train_conflicting_feature_groups']=int((g['min']!=g['max']).sum())
   audit['train_row_oracle_accuracy_bound']=float(np.maximum(g['sum'],g['size']-g['sum']).sum()/len(train))
  write(folder/'split_audit.json',audit)
  np.savez_compressed(folder/'split_indices.npz',**split)
  tr=split['train'];va=split['validation'];rows=json.loads((folder/'validation_results.json').read_text(encoding='utf-8')) if (folder/'validation_results.json').exists() else [];best=max(rows,key=lambda r:(r['macro_f1'],r['roc_auc'])) if rows else None
  for name in PLAN['host_candidates' if channel=='E1' else 'equipment_candidates']:
   if any(r['candidate']==name for r in rows):continue
   mode='temporal' if name.endswith('temporal') else 'raw';x=views[mode]
   pipe=Pipeline([('preprocess',preprocess(x.iloc[tr])),('model',classifier(name))])
   kwargs={}
   if name.startswith('xgb'):
    weights=compute_sample_weight('balanced',y[tr])
    if name.endswith('group'):
     counts=df.iloc[tr].CMD.value_counts();weights=weights/df.iloc[tr].CMD.map(counts).to_numpy()
     weights*=len(weights)/weights.sum()
    kwargs['model__sample_weight']=weights
   start=time.time();pipe.fit(x.iloc[tr],y[tr],**kwargs);scores=pipe.predict_proba(x.iloc[va])[:,1]
   t=threshold(y[va],scores);m=metrics(y[va],scores,t);m.update(candidate=name,mode=mode,fit_seconds=round(time.time()-start,3),transformed_inputs=int(pipe.named_steps['preprocess'].transform(x.iloc[va[:1]]).shape[1]))
   t1=threshold(y[va],scores,.01);m['validation_far1_operating_point']=metrics(y[va],scores,t1)
   joblib.dump(pipe,folder/(name+'.joblib'),compress=3)
   rows.append(m);write(folder/'validation_results.json',rows)
   print(json.dumps({'channel':channel,'candidate':name,'validation':m},ensure_ascii=False),flush=True)
   if best is None or (m['macro_f1'],m['roc_auc'])>(best['macro_f1'],best['roc_auc']):best=m
  results[channel]=rows
  locks[channel]={'selected':best['candidate'],'mode':best['mode'],'threshold':best['threshold'],
    'validation_metrics':best,'baseline':'rf_raw','baseline_threshold':next(r['threshold'] for r in rows if r['candidate']=='rf_raw')}
  write(folder/'selection.json',locks[channel])
 write(OUT/'validation_results.json',results)
 write(OUT/'selection_lock.json',{'plan_sha256':digest(OUT/'plan.json'),'channels':locks,'test_scores_seen':False})
 print('SELECTION LOCKED. Test scores not computed.',flush=True)

def final_test():
 lock=json.loads((OUT/'selection_lock.json').read_text(encoding='utf-8'))
 if (OUT/'final_test.json').exists():raise RuntimeError('Final test already completed. Inspect saved results; do not tune.')
 assert lock['plan_sha256']==digest(OUT/'plan.json')
 result={}
 for channel,choice in lock['channels'].items():
  df,y,split,views=load(channel);te=split['test'];tr=split['train'];folder=OUT/channel
  selected=joblib.load(folder/(choice['selected']+'.joblib'))
  baseline=joblib.load(folder/'rf_raw.joblib')
  scores=selected.predict_proba(views[choice['mode']].iloc[te])[:,1]
  base=baseline.predict_proba(views['raw'].iloc[te])[:,1]
  prior=np.repeat(float(y[tr].mean()),len(te))
  result[channel]={'selected_name':choice['selected'],'selected':metrics(y[te],scores,choice['threshold']),
    'rf_raw_baseline':metrics(y[te],base,choice['baseline_threshold']),'train_majority':metrics(y[te],prior,.5),
    'notes':'Test evaluated after validation lock. No threshold/model changes based on these results.'}
  if channel=='E1':
   result[channel]['attack_type_recall']={str(t):float(np.mean(scores[df.iloc[te].type.to_numpy()==t]>=choice['threshold'])) for t in sorted(df.iloc[te].type.unique()) if t!='normal'}
  else:
   yt=y[te];pred=scores>=choice['threshold'];groups=np.cumsum(np.r_[True,yt[1:]!=yt[:-1]]);events=[]
   for g in np.unique(groups[yt==1]):
    idx=np.flatnonzero(groups==g)
    if len(idx)>=10: events.append(bool(pred[idx].any()))
   result[channel]['attack_runs_10observations_or_longer']={'runs':len(events),'detected':int(sum(events)),'recall':float(np.mean(events)) if events else None}
  trainkeys=pd.util.hash_pandas_object(views[choice['mode']].iloc[tr],index=False)
  testkeys=pd.util.hash_pandas_object(views[choice['mode']].iloc[te],index=False)
  result[channel]['test_input_seen_in_train_fraction']=float(testkeys.isin(set(trainkeys)).mean())
  pd.DataFrame({'original_row':te,'truth':y[te],'score':scores,'prediction':scores>=choice['threshold'],'raw_rf_score':base}).to_csv(folder/'test_predictions.csv.gz',index=False)
  joblib.dump(selected,folder/'selected_model.joblib',compress=3)
  replay=joblib.load(folder/'selected_model.joblib').predict_proba(views[choice['mode']].iloc[te[:100]])[:,1]
  assert np.allclose(replay,scores[:100],rtol=0,atol=1e-12)
  policy={'channel':channel,'model':choice['selected'],'feature_mode':choice['mode'],'threshold':choice['threshold'],
    'validation_target_far':.05,'threshold_reference':'selection_lock.json before final test',
    'score_meaning':'classifier score, not calibrated incident probability','attack_type':None,
    'raw_required_fields':HOST_FIELDS if channel=='E1' else EQUIPMENT_FIELDS,
    'history_rows_required':31 if choice['mode'] in ['temporal','dynamic'] else 1,
    'source':HOST_FILE if channel=='E1' else EQUIPMENT_FILE,'model_sha256':digest(folder/'selected_model.joblib')}
  write(folder/'policy.json',policy)
  write(folder/'final_test.json',result[channel])
  print(json.dumps({'channel':channel,'test':result[channel]},ensure_ascii=False),flush=True)
 write(OUT/'final_test.json',result)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['validation','test'],required=True);args=parser.parse_args()
 validate() if args.stage=='validation' else final_test()
