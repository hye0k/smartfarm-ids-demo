"""HIDS source-only multiclass fit, validation only. Never evaluates test by default."""
from pathlib import Path
import argparse,hashlib,json,platform,time,warnings
import numpy as np
import pandas as pd
import joblib,sklearn,xgboost
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import FunctionTransformer,StandardScaler,OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.metrics import confusion_matrix,f1_score,accuracy_score
from xgboost import XGBClassifier
ROOT=Path(__file__).resolve().parents[1]

def clean(frame,cols):
    if not set(cols)<=set(frame):raise ValueError('Missing host feature columns')
    out=frame.copy()
    for col in cols:
        x=pd.to_numeric(out[col],errors='coerce').astype('float64');out[col]=x.mask(~np.isfinite(x)|(x<0))
    return out

def build(model,c,smoke=False):
    cat=c['categorical'];logs=[s for s in c['log1p'] if s not in cat];plain=[s for s in c['features'] if s not in logs+cat]
    def numerical(log=False):
        steps=[('impute',SimpleImputer(strategy='median',keep_empty_features=True))]
        if log:steps.append(('log',FunctionTransformer(np.log1p)))
        return Pipeline(steps+[('scale',StandardScaler())])
    parts=[('logs',numerical(True),logs),('plain',numerical(),plain)]
    if cat:parts.append(('categories',Pipeline([('impute',SimpleImputer(strategy='constant',fill_value=-1)),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),cat))
    estimators={'rf':RandomForestClassifier(n_estimators=5 if smoke else 200,max_depth=6 if smoke else 24,n_jobs=2,random_state=42),
        'xgb':XGBClassifier(n_estimators=5 if smoke else 250,max_depth=3 if smoke else 6,learning_rate=.08,tree_method='hist',eval_metric='mlogloss',n_jobs=2,random_state=42),
        'mlp':MLPClassifier(hidden_layer_sizes=(16,) if smoke else (128,64),max_iter=3 if smoke else 150,batch_size=64 if smoke else 512,early_stopping=False,random_state=42)}
    return Pipeline([('preprocess',ColumnTransformer(parts)),('model',estimators[model])])

def metrics(y,p):
    tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
    return dict(rows=len(y),normal=int(tn+fp),attack=int(tp+fn),accuracy=float(accuracy_score(y,p)),
        binary_macro_f1=float(f1_score(y,p,labels=[0,1],average='macro',zero_division=0)) if len(set(y))==2 else None,
        attack_recall=float(tp/(tp+fn)) if tp+fn else None,far=float(fp/(fp+tn)) if tn+fp else None,TN=int(tn),FP=int(fp),FN=int(fn),TP=int(tp))

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',choices=['rf','xgb','mlp'],required=True);p.add_argument('--run-id',required=True);p.add_argument('--smoke',action='store_true');a=p.parse_args()
    c=json.loads((ROOT/'config/feature_contract.json').read_text());assert c['handoff_ready']
    dest=ROOT/'runs'/a.run_id
    if dest.exists():raise RuntimeError('Use a fresh run-id')
    dest.mkdir(parents=True);t=pd.read_parquet(ROOT/'data/x_train.parquet');v=pd.read_parquet(ROOT/'data/x_validation.parquet')
    if a.smoke:t=t.groupby('attack_fine',group_keys=False).head(32)
    labels=c['class_order'];lookup={s:i for i,s in enumerate(labels)};y=t.attack_fine.map(lookup).to_numpy()
    pipe=build(a.model,c,smoke=a.smoke);started=time.monotonic()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');pipe.fit(t[c['features']],y,model__sample_weight=compute_sample_weight('balanced',y))
    joblib.dump(pipe,dest/'pipeline.joblib');(dest/'feature_contract.json').write_text(json.dumps(c,indent=2),encoding='utf-8')
    prob=pipe.predict_proba(v[c['features']]);assert np.isfinite(prob).all() and np.allclose(prob.sum(axis=1),1)
    prediction=np.argmax(prob,axis=1);out=v[['row_id','target_binary']].copy();out['predicted_label']=[labels[i] for i in prediction]
    for i,label in enumerate(labels):out['score_'+label]=prob[:,i]
    out.to_parquet(dest/'validation_predictions.parquet',index=False)
    result=dict(model=a.model,features=c['features'],class_order=labels,fit_rows=len(t),smoke_only=a.smoke,seconds=round(time.monotonic()-started,2),
        warnings=[str(w.message) for w in caught],metrics={'validation':metrics(v.target_binary.to_numpy(),(prediction!=0).astype(int))})
    named=np.array(labels)[prediction];truth=v.attack_fine.to_numpy();binary=(prediction!=0).astype(int)
    result['metrics']['validation']['type_accuracy']=float(np.mean(named==truth))
    pd.DataFrame([dict(type=label,support=int((truth==label).sum()),exact_type_recall=float(np.mean(named[truth==label]==label)),
        binary_detection_recall=float(binary[truth==label].mean()) if label!='Normal' else None) for label in sorted(set(truth))]).to_csv(dest/'validation_type_recall.csv',index=False)
    (dest/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    manifest=dict(contract_version='0.1.0',model_id='hids-'+a.model+'-'+a.run_id,model_version='smoke-only' if a.smoke else '1',modality='hids',algorithm='xgboost' if a.model=='xgb' else a.model,
        artifact_sha256=hashlib.sha256((dest/'pipeline.joblib').read_bytes()).hexdigest(),feature_profile_id=c['feature_profile_id'],
        feature_profile_sha256=hashlib.sha256((dest/'feature_contract.json').read_bytes()).hexdigest(),label_namespace='x_iiotid',normal_label='Normal',class_order=labels,
        training_dataset_id='X-IIoTID',split_manifest_sha256=hashlib.sha256((ROOT/'reports/preparation.json').read_bytes()).hexdigest(),seed=42,
        runtime_versions={'python':platform.python_version(),'sklearn':sklearn.__version__,'xgboost':xgboost.__version__},fault_supported=False,fault_validation_reference=None,
        score_semantics='uncalibrated_model_probability',limitations=c['limitations'])
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
