"""Source-only binary baseline. X-IIoTID is never used for fitting or selection."""
from pathlib import Path
import argparse,copy,json,random,time,platform
import joblib,numpy as np,pandas as pd,torch
from torch import nn
from torch.utils.data import DataLoader,TensorDataset
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from archive.legacy_code.joint_ids.common import preprocessing
from NIDS.pytorch_mlp import BasicMLP,TorchMLPPredictor
from COMMON.backend.output_fusion import metrics
from archive.legacy_code.cross_dataset.prepare import sha,write,PROTOCOL

def train(data,role,model,out,epochs=40,smoke=False):
    if role not in ['A','B','C','D']:raise ValueError('Unknown role')
    modality='nids' if role in ['A','B'] else 'hids'
    from archive.legacy_code.cross_dataset.host import HOST_SOURCE,HOST_PROFILE
    from archive.legacy_code.cross_dataset.network import TON_SOURCE,PROFILE as NETWORK_PROFILE
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    team=m.get('protocol_id')=='team-ids-v7'
    independent=m.get('protocol_id')=='independent-ids-v6' or team
    if independent:
        from archive.legacy_code.independent_ids.nf import SOURCE as NF_SOURCE,PROFILE as NF_PROFILE
        if team:
            from archive.legacy_code.team_ids.network import SOURCE as NF_SOURCE,PROFILE as NF_PROFILE
    expected_source=(NF_SOURCE if independent else TON_SOURCE) if modality=='nids' else HOST_SOURCE
    expected_profile=(NF_PROFILE if independent else NETWORK_PROFILE) if modality=='nids' else HOST_PROFILE
    protocol='team-ids-v7' if team else 'independent-ids-v6' if independent else PROTOCOL
    if m.get('protocol_id')!=protocol or m.get('source_dataset')!=expected_source or m.get('target_data_used') is not False:
        raise ValueError('Reviewed role-specific external source-only development data required')
    if m['profile']!=expected_profile:raise ValueError('Reviewed role-specific input profile required')
    if out.exists():raise FileExistsError('Use a fresh run directory')
    tables={}
    for part in ['train','model_validation']:
        for view in ['inputs','labels']:
            name=f'{part}_{view}.parquet';r=next(v for v in m['files'] if v['file']==name)
            if sha(data/name)!=r['sha256']:raise ValueError('Changed source file')
            tables[part,view]=pd.read_parquet(data/name)
        if not tables[part,'inputs'].row_id.equals(tables[part,'labels'].row_id):raise ValueError('Source row linkage mismatch')
    def get(part):
        x=tables[part,'inputs'][m['profile']['features']];y=tables[part,'labels'].target_binary
        if smoke:
            take=y.groupby(y).head(16).index;x=x.loc[take];y=y.loc[take]
        return x,y.to_numpy(dtype=int)
    x,y=get('train');v,yv=get('model_validation');pre=preprocessing(m['profile']);random.seed(42);np.random.seed(42);torch.manual_seed(42);torch.set_num_threads(2)
    started=time.monotonic();history=[]
    if model=='mlp':
        a=pre.fit_transform(x).astype('float32');b=pre.transform(v).astype('float32')
        net=BasicMLP(a.shape[1],2,hidden_dims=(128,64),dropout=.1);opt=torch.optim.Adam(net.parameters(),lr=.001)
        loader=DataLoader(TensorDataset(torch.from_numpy(a),torch.tensor(y,dtype=torch.long)),batch_size=256,shuffle=True,generator=torch.Generator().manual_seed(42))
        best=float('inf');state=None;stale=0
        for epoch in range(1,(2 if smoke else epochs)+1):
            net.train();loss_sum=0.
            for xb,yb in loader:
                opt.zero_grad();loss=nn.functional.cross_entropy(net(xb),yb);loss.backward();opt.step();loss_sum+=loss.item()*len(xb)
            net.eval()
            with torch.inference_mode():val_loss=float(nn.functional.cross_entropy(net(torch.from_numpy(b)),torch.tensor(yv,dtype=torch.long)))
            history.append({'epoch':epoch,'train_loss':loss_sum/len(y),'source_model_validation_loss':val_loss})
            if val_loss<best-1e-6:best=val_loss;state=copy.deepcopy(net.state_dict());stale=0
            else:stale+=1
            if stale>=6:break
        estimator=TorchMLPPredictor(a.shape[1],2,(128,64),dropout=.1).set_trained_weights(state)
        pipe=Pipeline([('preprocess',pre),('model',estimator)])
    else:
        est=RandomForestClassifier(n_estimators=5 if smoke else 200,max_depth=5 if smoke else 20,random_state=42,n_jobs=2) if model=='rf' else XGBClassifier(n_estimators=5 if smoke else 200,max_depth=3 if smoke else 6,learning_rate=.08,random_state=42,n_jobs=2,tree_method='hist',eval_metric='logloss')
        pipe=Pipeline([('preprocess',pre),('model',est)]);pipe.fit(x,y)
    scores=pipe.predict_proba(v)[:,list(pipe.classes_).index(1)]
    out.mkdir(parents=True);joblib.dump(pipe,out/'pipeline.joblib')
    restored=joblib.load(out/'pipeline.joblib')
    if not np.allclose(scores,restored.predict_proba(v)[:,list(restored.classes_).index(1)]):raise ValueError('Restored source model differs')
    write(out/'result.json',{'protocol_id':protocol,'technical_check_only':smoke,'source_model_validation':metrics(list(zip(yv.tolist(),(scores>=.5).tolist()))),
          'target_data_used':False,'source_train_rows':len(y),'source_validation_rows':len(yv),'seconds':time.monotonic()-started,'epoch_history':history})
    config={'model':model,'role':role,'modality':modality,'seed':42,'source_manifest_sha256':sha(data/'manifest.json'),
        'preprocess':'train-only median, specified log1p, standardization, optional one-hot',
        'mlp':{'hidden':[128,64],'dropout':.1,'optimizer':'Adam','learning_rate':.001,'batch_size':256,'max_epochs':2 if smoke else epochs,'patience':6,'selection':'source validation cross entropy'},
        'tree':{'n_estimators':5 if smoke else 200,'max_depth':(5 if smoke else 20) if model=='rf' else (3 if smoke else 6),'n_jobs':2,'learning_rate':.08 if model=='xgb' else None}}
    write(out/'training_config.json',config)
    provenance={'protocol_id':protocol,'modality':modality,'role':role,'algorithm':model,
        'training_datasets':[expected_source],'preprocessing_fit_datasets':[expected_source],
        'individual_model_selection_datasets':[expected_source],'target_used_for_model_fit':False,'target_used_for_model_selection':False,
        'source_manifest_sha256':sha(data/'manifest.json'),'artifact_sha256':sha(out/'pipeline.joblib'),
        'training_config_sha256':sha(out/'training_config.json'),'training_source_sha256':sha(Path(__file__)),
        'runtime_versions':{'python':platform.python_version(),'pandas':pd.__version__,'torch':torch.__version__},
        'feature_profile_id':m['profile']['feature_profile_id'],'model_input_features':m['profile']['features'],
        'feature_mapping_sha256':sha(Path(__file__).with_name('network.py' if modality=='nids' else 'host.py')),
        'feature_alignment_status':'approved_with_exporter_caveat','technical_check_only':smoke,
        'limitations':m['limitations']+['Binary source baseline; attack_type is not produced']}
    if independent:
        from archive.legacy_code.independent_ids.inputs import build_spec,validate_spec
        spec=build_spec(m['profile'],modality);validate_spec(spec);write(out/'input_spec.json',spec)
        provenance.update(input_spec_sha256=sha(out/'input_spec.json'),
            adapter_sha256=sha(Path(__file__).parents[3]/'archive/legacy_code/independent_ids/inputs.py'),
            feature_alignment_status='source_validated_target_pending',joint_evaluation_ready=False)
        if modality=='nids':provenance['feature_mapping_sha256']=sha(Path(__file__).parents[3]/('archive/legacy_code/team_ids/network.py' if team else 'archive/legacy_code/independent_ids/nf.py'))
    write(out/'system_provenance.json',provenance)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--role',choices=['A','B','C','D'],required=True);p.add_argument('--model',choices=['rf','xgb','mlp'],required=True);p.add_argument('--epochs',type=int,default=40);p.add_argument('--smoke',action='store_true');a=p.parse_args()
    if a.epochs<1:raise ValueError('Positive epochs required')
    print(train(a.data,a.role,a.model,a.out,a.epochs,a.smoke))
