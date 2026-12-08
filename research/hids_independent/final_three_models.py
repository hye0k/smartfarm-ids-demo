"""Final user-authorized three-family selection; never tunes on test."""
import json,time
import joblib
from lightgbm import LGBMClassifier
from sklearn.pipeline import Pipeline
from experiment import OUT,load,preprocess,threshold,metrics,write,digest

assert not (OUT/'final_test.json').exists(), 'Test is already locked'
lock=json.loads((OUT/'selection_lock.json').read_text(encoding='utf-8'))
assert lock['test_scores_seen'] is False
if lock.get('allowed_families'):raise RuntimeError('Final three-family selection already completed')
write(OUT/'selection_lock_before_three_family_constraint.json',lock)
protocol={'allowed_families':['RF','XGBoost','LightGBM'],'maximum_families':3,
 'reason':'User explicitly limited final candidates to these three families before held-out scoring.',
 'prior_lr_extra_trees':'Historical exploratory fits excluded from final selection and deployment.',
 'selection':'Validation binary Macro-F1 under validation FAR <=5%; ROC-AUC tie-break. XGBoost representation selected using validation only.',
 'deployment':'Best validation model per channel regardless of accuracy80%; report true held-out metrics and limits.',
 'test_accessed':False,'lightgbm_modes':{'E1':'raw','E2':'dynamic'}}
write(OUT/'three_family_protocol.json',protocol)
allrows={}
for channel,mode in [('E1','raw'),('E2','dynamic')]:
 folder=OUT/channel;rows=json.loads((folder/'validation_results.json').read_text(encoding='utf-8'))
 name='lgbm_'+mode
 if not any(r['candidate']==name for r in rows):
  df,y,split,views=load(channel);tr=split['train'];va=split['validation'];x=views[mode]
  model=LGBMClassifier(n_estimators=300,num_leaves=15,max_depth=6,min_child_samples=40,
   class_weight='balanced',reg_lambda=10,learning_rate=.05,n_jobs=4,random_state=42,verbosity=-1)
  pipe=Pipeline([('preprocess',preprocess(x.iloc[tr])),('model',model)])
  start=time.time();pipe.fit(x.iloc[tr],y[tr]);scores=pipe.predict_proba(x.iloc[va])[:,1]
  m=metrics(y[va],scores,threshold(y[va],scores));m.update(candidate=name,mode=mode,
   fit_seconds=round(time.time()-start,3),transformed_inputs=int(pipe.named_steps['preprocess'].transform(x.iloc[va[:1]]).shape[1]))
  rows.append(m);joblib.dump(pipe,folder/(name+'.joblib'),compress=3);write(folder/'validation_results.json',rows)
  print(json.dumps({'channel':channel,'lightgbm_validation':m}),flush=True)
 candidates=[r for r in rows if r['candidate'].startswith(('rf_','xgb_','lgbm_'))]
 best=max(candidates,key=lambda r:(r['macro_f1'],r['roc_auc']))
 lock['channels'][channel]={**lock['channels'][channel],'selected':best['candidate'],'mode':best['mode'],
  'threshold':best['threshold'],'validation_metrics':best}
 write(folder/'selection.json',lock['channels'][channel]);allrows[channel]=rows
 print(channel+' final selection: '+best['candidate'],flush=True)
lock['allowed_families']=protocol['allowed_families'];lock['three_family_protocol_sha256']=digest(OUT/'three_family_protocol.json')
write(OUT/'validation_results.json',allrows);write(OUT/'selection_lock.json',lock)
