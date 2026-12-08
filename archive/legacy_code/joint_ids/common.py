from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer,OneHotEncoder,StandardScaler
from sklearn.metrics import f1_score,accuracy_score
from COMMON.backend.fusion_selection import metrics

ROLES={'A':('nids',None),'B':('nids',None),'C':('hids',None),'D':('hids',None)}
PARTS=['train','model_validation','fusion_validation','test']

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x):
    with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)

def dataset(data):
    m=read(Path(data)/'manifest.json')
    if m['dataset_id']!='x-joint-grouped-v2':raise ValueError('Use the v2 joint dataset')
    return m

def load_view(data,part,modality):
    if part not in PARTS or modality not in {'nids','hids'}:raise ValueError('Wrong partition or branch')
    data=Path(data);m=dataset(data);tables=[]
    for view in ['index',modality]:
        name=f'{part}_{view}.parquet';record=next(r for r in m['files'] if r['file']==name)
        if sha(data/name)!=record['sha256']:raise ValueError('Data file changed: '+name)
        frame=pd.read_parquet(data/name)
        if len(frame)!=record['rows'] or not frame.pair_id.is_unique:raise ValueError('Pair count/uniqueness')
        tables.append(frame)
    index,features=tables
    if index.pair_id.tolist()!=features.pair_id.tolist():raise ValueError('Pair order mismatch')
    cols=m['profiles'][modality]['features']
    if features.columns.tolist()!=['pair_id']+cols:raise ValueError('Input profile mismatch')
    return features[cols],index

def preprocessing(profile):
    cats=profile['categorical'];logs=profile['log1p']
    plain=[c for c in profile['features'] if c not in cats+logs]
    def num(log):
        steps=[('median',SimpleImputer(strategy='median',keep_empty_features=True))]
        if log:steps.append(('log1p',FunctionTransformer(np.log1p)))
        return Pipeline(steps+[('standardize',StandardScaler())])
    parts=[('logs',num(True),logs),('plain',num(False),plain)]
    if cats:parts.append(('categories',OneHotEncoder(handle_unknown='ignore',sparse_output=False),cats))
    return ColumnTransformer(parts)

def probabilities(pipe,x,classes):
    values=pipe.predict_proba(x);order=np.asarray(pipe.classes_,dtype=int)
    out=np.zeros((len(x),len(classes)));out[:,order]=values
    if not np.isfinite(out).all() or (out<0).any() or not np.allclose(out.sum(axis=1),1,atol=1e-6):raise ValueError('Invalid probabilities')
    return out

def score(index,prob,classes):
    lookup={c:i for i,c in enumerate(classes)};truth=index.attack_fine.map(lookup).to_numpy();pred=prob.argmax(axis=1)
    r=metrics(index.target_binary.tolist(),(pred!=0).tolist())
    r.update(rows=len(index),accuracy=float(accuracy_score(truth!=0,pred!=0)),
        type_accuracy=float(accuracy_score(truth,pred)),
        type_macro_f1_supported=float(f1_score(truth,pred,labels=np.unique(truth),average='macro',zero_division=0)),
        type_macro_f1_all_classes=float(f1_score(truth,pred,labels=np.arange(len(classes)),average='macro',zero_division=0)),
        per_type=[{'type':c,'support':int((truth==i).sum()),
            'attack_detection_recall':float((pred[truth==i]!=0).mean()) if i and (truth==i).any() else None,
            'exact_type_recall':float((pred[truth==i]==i).mean()) if (truth==i).any() else None} for i,c in enumerate(classes)])
    return r

def prediction_frame(index,prob,classes):
    out=index[['pair_id','target_binary','attack_fine']].copy()
    out['predicted_label']=[classes[i] for i in prob.argmax(axis=1)]
    for i,c in enumerate(classes):out['score_'+c]=prob[:,i]
    return out
