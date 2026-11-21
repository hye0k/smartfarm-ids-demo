"""Single multiclass model. Source-only fitting; external labels never select models."""
from pathlib import Path
import argparse,hashlib,json,warnings,time
import numpy as np
import pandas as pd
import joblib,platform,sklearn,xgboost
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder,StandardScaler,FunctionTransformer
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.metrics import confusion_matrix,f1_score,accuracy_score,recall_score
from xgboost import XGBClassifier
ROOT=Path(__file__).resolve().parents[1]

def build(name,features,smoke=False):
    logs=[c for c in features if c!='PROTOCOL' and 'FLAGS' not in c]
    flags=[c for c in features if 'FLAGS' in c]
    numerical=Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),
        ('log',FunctionTransformer(np.log1p)),('scale',StandardScaler())])
    flagpipe=Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),('scale',StandardScaler())])
    proto=Pipeline([('impute',SimpleImputer(strategy='constant',fill_value=-1)),
        ('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))])
    prep=ColumnTransformer([('magnitude',numerical,logs),('flags',flagpipe,flags),('protocol',proto,['PROTOCOL'])])
    models={'rf':RandomForestClassifier(n_estimators=5 if smoke else 120,max_depth=5 if smoke else 24,n_jobs=2,random_state=42),
        'xgb':XGBClassifier(n_estimators=5 if smoke else 220,max_depth=3 if smoke else 7,learning_rate=0.08,
            tree_method='hist',eval_metric='mlogloss',n_jobs=2,random_state=42),
        'mlp':MLPClassifier(hidden_layer_sizes=(16,) if smoke else (64,32),max_iter=3 if smoke else 150,
            batch_size=64 if smoke else 512,random_state=42,early_stopping=False)}
    return Pipeline([('preprocess',prep),('model',models[name])])

def metrics(y,p):
    tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
    both=len(set(y))==2
    return dict(rows=len(y),normal=int(tn+fp),attack=int(tp+fn),TN=int(tn),FP=int(fp),FN=int(fn),TP=int(tp),
        accuracy=float(accuracy_score(y,p)),binary_macro_f1=float(f1_score(y,p,labels=[0,1],average='macro',zero_division=0)) if both else None,
        attack_recall=float(tp/(tp+fn)) if tp+fn else None,far=float(fp/(fp+tn)) if fp+tn else None,
        limitation=None if both else 'Single-class evaluation: binary Macro-F1 unavailable')

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',choices=['rf','xgb','mlp'],required=True)
    p.add_argument('--profile',choices=['primary','no_duration'],default='primary')
    p.add_argument('--run-id',required=True);p.add_argument('--smoke',action='store_true');a=p.parse_args()
    contract=json.loads((ROOT/'config/feature_contract.json').read_text())
    if not contract['handoff_ready']:raise RuntimeError('Run final verification gate first')
    features=contract['features'] if a.profile=='primary' else contract['sensitivity_no_duration']
    dest=ROOT/'runs'/a.run_id
    if dest.exists():raise RuntimeError('Use a new run-id; never overwrite a completed result')
    dest.mkdir(parents=True)
    run_contract=dict(contract)
    run_contract['features']=features
    run_contract['numeric']=[c for c in features if c!='PROTOCOL']
    if a.profile=='no_duration':run_contract['feature_profile_id']+='-no-duration'
    (dest/'feature_contract.json').write_text(json.dumps(run_contract,indent=2,ensure_ascii=False),encoding='utf-8')
    train=pd.read_parquet(ROOT/'data/ip13/nf_train.parquet')
    if a.smoke:train=train.groupby('attack_fine',group_keys=False).head(32)
    classes=['Normal']+sorted(set(train.attack_fine)-{'Normal'});mapping={s:i for i,s in enumerate(classes)}
    y=train.attack_fine.map(mapping).to_numpy();pipe=build(a.model,features,smoke=a.smoke)
    start=time.monotonic()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');pipe.fit(train[features],y,model__sample_weight=compute_sample_weight('balanced',y))
    joblib.dump(pipe,dest/'pipeline.joblib')
    manifest=dict(contract_version='0.1.0',model_id='nids-'+a.model+'-'+a.run_id,model_version='smoke-only' if a.smoke else '1',modality='nids',
        algorithm='xgboost' if a.model=='xgb' else a.model,
        artifact_sha256=hashlib.sha256((dest/'pipeline.joblib').read_bytes()).hexdigest(),
        feature_profile_id=run_contract['feature_profile_id'],
        feature_profile_sha256=hashlib.sha256((dest/'feature_contract.json').read_bytes()).hexdigest(),
        label_namespace='nf_ton_iot_v2',normal_label='Normal',class_order=classes,training_dataset_id='NF-ToN-IoT-v2',
        split_manifest_sha256=hashlib.sha256((ROOT/'reports/ip13_preparation.json').read_bytes()).hexdigest(),seed=42,
        runtime_versions={'python':platform.python_version(),'sklearn':sklearn.__version__,'xgboost':xgboost.__version__},
        fault_supported=False,fault_validation_reference=None,score_semantics='uncalibrated_model_probability',
        limitations=contract['research_limitations'])
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    results={}
    source_train_hash=set(pd.util.hash_pandas_object(train[features].astype('float64'),index=False))
    seen=set(source_train_hash)
    for split in ['validation']:
        file='farm_external.parquet' if split=='farm_external' else f'nf_{split}.parquet'
        d=pd.read_parquet(ROOT/'data/ip13'/file)
        keys=pd.util.hash_pandas_object(d[features].astype('float64'),index=False)
        removed=0
        if split!='farm_external':
            keep=~keys.isin(seen);removed=int((~keep).sum());d=d.loc[keep].reset_index(drop=True)
            seen.update(keys.loc[keep].tolist())
        if not len(d):raise RuntimeError('No unseen source inputs remain for '+split)
        chunks=[]
        for offset in range(0,len(d),20000):chunks.append(pipe.predict_proba(d.iloc[offset:offset+20000][features]))
        prob=np.concatenate(chunks);assert np.isfinite(prob).all() and np.allclose(prob.sum(axis=1),1)
        pred=np.argmax(prob,axis=1);binary=(pred!=mapping['Normal']).astype(int)
        results[split]=metrics(d.target_binary.to_numpy(),binary)
        results[split]['removed_overlapping_profile_inputs']=removed
        if 'attack_fine' in d:
            truth=d.attack_fine.to_numpy();named=np.array(classes)[pred]
            results[split]['type_accuracy']=float(np.mean(truth==named))
            type_rows=[]
            for label in sorted(set(truth)):
                mask=truth==label
                type_rows.append(dict(type=label,support=int(mask.sum()),exact_type_recall=float(np.mean(named[mask]==label)),
                    binary_detection_recall=float(binary[mask].mean()) if label!='Normal' else None))
            pd.DataFrame(type_rows).to_csv(dest/f'{split}_type_recall.csv',index=False)
        out=d[['row_id','target_binary']].copy();out['predicted_label']=[classes[i] for i in pred]
        for i,label in enumerate(classes):out['score_'+label]=prob[:,i]
        out.to_parquet(dest/f'{split}_predictions.parquet',index=False)
        if split=='farm_external':
            views=[]
            novel=~pd.util.hash_pandas_object(d[features].astype('float64'),index=False).isin(source_train_hash).to_numpy()
            for label,mask in [('all',np.ones(len(d),dtype=bool)),('unseen_source_inputs',novel)]:
                if not mask.any():continue
                views.append({'view':label,**metrics(d.target_binary.to_numpy()[mask],binary[mask])})
            for month in sorted(d.month.unique()):
                m=d.month.eq(month).to_numpy();views.append({'view':month,**metrics(d.target_binary.to_numpy()[m],binary[m])})
            pd.DataFrame(views).to_csv(dest/'farm_views.csv',index=False)
            per=[]
            for label in sorted(d.scenario_label.unique()):
                m=d.scenario_label.eq(label).to_numpy();per.append({'scenario':label,**metrics(d.target_binary.to_numpy()[m],binary[m])})
            pd.DataFrame(per).to_csv(dest/'farm_scenarios.csv',index=False)
    info=dict(model=a.model,profile=a.profile,feature_profile_id=run_contract['feature_profile_id'],features=features,smoke_only=a.smoke,
        class_order=classes,source_fit_rows=len(train),seed=42,seconds=round(time.monotonic()-start,2),
        pipeline_sha256=hashlib.sha256((dest/'pipeline.joblib').read_bytes()).hexdigest(),
        feature_contract_sha256=hashlib.sha256((ROOT/'config/feature_contract.json').read_bytes()).hexdigest(),
        warnings=[str(w.message) for w in caught],metrics=results,
        external_label_scope='capture-scenario binary, not verified individual flow maliciousness',
        exact_nprobe_equivalence=False,external_used_for_fitting=False)
    (dest/'result.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    print(json.dumps({'run':a.run_id,'metrics':results}),flush=True)
if __name__=='__main__':main()
