"""Real NF samples only. No target labels/predictions/accuracy fabricated."""
from pathlib import Path
import json,warnings
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder,FunctionTransformer,StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from xgboost import XGBClassifier
ROOT=Path(__file__).resolve().parents[1]
def build(model,contract):
    numeric=Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),
        ('log',FunctionTransformer(np.log1p)),('scale',StandardScaler())])
    categorical=Pipeline([('impute',SimpleImputer(strategy='constant',fill_value=-1,keep_empty_features=True)),
        ('onehot',OneHotEncoder(handle_unknown='ignore',min_frequency=5,sparse_output=False))])
    prep=ColumnTransformer([('num',numeric,contract['numeric']),('cat',categorical,contract['categorical'])],remainder='drop')
    models={'rf':RandomForestClassifier(n_estimators=5,max_depth=5,random_state=42,n_jobs=2),
      'xgb':XGBClassifier(n_estimators=5,max_depth=3,random_state=42,n_jobs=2,tree_method='hist',eval_metric='mlogloss'),
      'mlp':MLPClassifier(hidden_layer_sizes=(16,),max_iter=3,random_state=42,batch_size=64,early_stopping=False)}
    return Pipeline([('preprocess',prep),('model',models[model])])
def main():
    contract=json.loads((ROOT/'config/feature_contract.json').read_text(encoding='utf-8'))
    full=pd.read_parquet(ROOT/'data/nf_train.parquet');valid=pd.read_parquet(ROOT/'data/nf_validation.parquet').head(96)
    train=full.groupby('attack_fine',group_keys=False).head(24)
    classes=['Normal']+sorted(set(train.attack_fine)-{'Normal'});lookup={v:i for i,v in enumerate(classes)}
    y=train.attack_fine.map(lookup);results=[]
    for name in ['rf','xgb','mlp']:
        pipe=build(name,contract)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always');pipe.fit(train[contract['features']],y,model__sample_weight=compute_sample_weight('balanced',y))
        prob=pipe.predict_proba(valid[contract['features']]);assert np.isfinite(prob).all() and np.allclose(prob.sum(axis=1),1)
        transformed=pipe.named_steps['preprocess'].transform(valid[contract['features']]);assert np.isfinite(transformed).all()
        results.append({'model':name,'source_fit_rows':len(train),'source_predict_rows':len(valid),'features':len(contract['features']),
            'fit_count':1,'status':'passed','warnings':[str(w.message) for w in caught]})
    report={'status':'passed','scope':'source NF-only software test; not training results or Farm external validation',
        'target_inference_tested':False,'models':results}
    (ROOT/'reports/source_smoke.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'status':'passed','source_only':True,'features':len(contract['features'])}),flush=True)
if __name__=='__main__':main()
