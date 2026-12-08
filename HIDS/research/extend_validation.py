"""Validation-only amendment prompted by observed E2 validation shift; no test scores."""
import json,time
from pathlib import Path
import joblib
from sklearn.pipeline import Pipeline
from sklearn.utils.class_weight import compute_sample_weight
from experiment import OUT,load,preprocess,classifier,threshold,metrics,write,digest

if (OUT/'final_test.json').exists():raise RuntimeError('Test already accessed; cannot extend selection')
lock=json.loads((OUT/'selection_lock.json').read_text(encoding='utf-8'))
assert lock['test_scores_seen'] is False
backup=OUT/'selection_lock_before_dynamic_extension.json'
if not backup.exists():write(backup,lock)
if lock.get('validation_amendment_sha256'):raise RuntimeError('Extension already completed')
write(OUT/'validation_amendment_dynamic.json',{'reason':'Raw E2 validation shows distribution shift; adding absolute history did not help. Compare change-only representations without absolute sensor levels. Decision made before test scores.','new_candidates':['lr_dynamic','xgb_dynamic','et_dynamic'],'split':'unchanged','selection':'unchanged Macro-F1 with validation FAR<=5%','not_fully_preregistered':True})
df,y,split,views=load('E2');tr=split['train'];va=split['validation'];x=views['dynamic'];folder=OUT/'E2'
rows=json.loads((folder/'validation_results.json').read_text(encoding='utf-8'))
for name in ['lr_dynamic','xgb_dynamic','et_dynamic']:
 if any(r['candidate']==name for r in rows):continue
 pipe=Pipeline([('preprocess',preprocess(x.iloc[tr])),('model',classifier(name))])
 kw={'model__sample_weight':compute_sample_weight('balanced',y[tr])} if name.startswith('xgb') else {}
 start=time.time();pipe.fit(x.iloc[tr],y[tr],**kw);scores=pipe.predict_proba(x.iloc[va])[:,1];t=threshold(y[va],scores);m=metrics(y[va],scores,t);m.update(candidate=name,mode='dynamic',fit_seconds=round(time.time()-start,3),transformed_inputs=int(pipe.named_steps['preprocess'].transform(x.iloc[va[:1]]).shape[1]))
 try:m['validation_far1_operating_point']=metrics(y[va],scores,threshold(y[va],scores,.01))
 except ValueError:m['validation_far1_operating_point']=None;m['far1_note']='No supported threshold in0..1 meets1% validation FAR'
 rows.append(m);joblib.dump(pipe,folder/(name+'.joblib'),compress=3);write(folder/'validation_results.json',rows);print(json.dumps(m,ensure_ascii=False),flush=True)
best=max(rows,key=lambda m:(m['macro_f1'],m['roc_auc']));old=lock['channels']['E2']
lock['channels']['E2']={**old,'selected':best['candidate'],'mode':best['mode'],'threshold':best['threshold'],'validation_metrics':best}
lock['validation_amendment_sha256']=digest(OUT/'validation_amendment_dynamic.json')
write(folder/'selection.json',lock['channels']['E2']);write(OUT/'selection_lock.json',lock)
allrows=json.loads((OUT/'validation_results.json').read_text(encoding='utf-8'));allrows['E2']=rows;write(OUT/'validation_results.json',allrows)
print('EXTENDED SELECTION LOCKED; test not computed',flush=True)
