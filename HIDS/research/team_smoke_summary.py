"""Supplied-model execution check. NOT heldout evidence or selection input."""
import json
import pandas as pd
from sklearn.metrics import accuracy_score,precision_score,recall_score,roc_auc_score,confusion_matrix
from experiment import OUT,load,write
result={'source_commit':'a395155','scope':'Full-source execution only; supplied weights saw these sources during development. NOT fair heldout comparison.',
 'selection_use':False,'channels':{}}
for channel,kind in [('E1','host'),('E2','farm')]:
 df,y,split,views=load(channel);pred=pd.read_csv(OUT/f'team_{kind}_supplied_outputs.csv');assert len(pred)==len(df)
 tn,fp,fn,tp=confusion_matrix(y,pred.alert,labels=[0,1]).ravel()
 result['channels'][channel]={'source_rows':len(df),'accuracy_resubstitution':accuracy_score(y,pred.alert),
  'precision_resubstitution':precision_score(y,pred.alert,zero_division=0),'recall_resubstitution':recall_score(y,pred.alert,zero_division=0),
  'far_resubstitution':float(fp/(fp+tn)),'alerts':int(pred.alert.sum()),'auc_resubstitution':roc_auc_score(y,pred.score),
  'warning':'Not comparable to LightGBM heldout metrics; no superiority claim.'}
write(OUT/'team_supplied_smoke.json',result);print(json.dumps(result,ensure_ascii=False))
