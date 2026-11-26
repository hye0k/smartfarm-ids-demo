"""One role, one model. Reads train/model_validation only; PyTorch for MLP."""
from pathlib import Path
import argparse,copy,platform,random,time
import numpy as np
import pandas as pd
import joblib,sklearn,torch,xgboost
from torch import nn
from torch.utils.data import DataLoader,TensorDataset
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier
from nids.pytorch_mlp import BasicMLP,TorchMLPPredictor
from backend.contract_runtime import validate
from joint_ids.common import ROLES,dataset,load_view,preprocessing,probabilities,score,prediction_frame,sha,write


def train(data,role,out,model=None,smoke=False,epochs=40):
    if out.exists():raise FileExistsError('Fresh run directory required')
    modality,default=ROLES[role];model=model or default
    if model not in {'rf','xgb','mlp'}:raise ValueError('Use RF, XGBoost or MLP')
    m=dataset(data);profile=m['profiles'][modality];classes=m['class_order'];lookup={c:i for i,c in enumerate(classes)}
    x,index=load_view(data,'train',modality);v,vi=load_view(data,'model_validation',modality)
    if smoke:
        take=index.groupby('attack_fine',sort=False).head(8).index;x=x.loc[take];index=index.loc[take]
        take=vi.groupby('attack_fine',sort=False).head(8).index;v=v.loc[take];vi=vi.loc[take]
    y=index.attack_fine.map(lookup).to_numpy();yv=vi.attack_fine.map(lookup).to_numpy()
    pre=preprocessing(profile);seed=42;random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.set_num_threads(2)
    started=time.monotonic();history=[]
    weights=np.sqrt(compute_sample_weight('balanced',y));weights/=weights.mean()
    if model=='mlp':
        xt=pre.fit_transform(x).astype('float32');xv=pre.transform(v).astype('float32')
        net=BasicMLP(xt.shape[1],len(classes),hidden_dims=(128,64),dropout=.1)
        counts=np.bincount(y,minlength=len(classes));cw=np.sqrt(len(y)/(len(classes)*np.maximum(counts,1)));cw/=cw.mean()
        loss_fn=nn.CrossEntropyLoss(weight=torch.tensor(cw,dtype=torch.float32));opt=torch.optim.Adam(net.parameters(),lr=.001)
        loader=DataLoader(TensorDataset(torch.from_numpy(xt),torch.tensor(y,dtype=torch.long)),batch_size=256,shuffle=True,generator=torch.Generator().manual_seed(seed))
        best=float('inf');best_state=None;stale=0
        for epoch in range(1,(2 if smoke else epochs)+1):
            net.train();loss_sum=0.
            for xb,yb in loader:
                opt.zero_grad();loss=loss_fn(net(xb),yb);loss.backward();opt.step();loss_sum+=loss.item()*len(xb)
            net.eval()
            with torch.inference_mode():val_loss=float(nn.functional.cross_entropy(net(torch.from_numpy(xv)),torch.tensor(yv,dtype=torch.long)))
            history.append({'epoch':epoch,'train_weighted_loss':loss_sum/len(y),'model_validation_unweighted_loss':val_loss})
            if val_loss<best-1e-6:best=val_loss;best_state=copy.deepcopy(net.state_dict());stale=0
            else:stale+=1
            if stale>=6:break
        estimator=TorchMLPPredictor(xt.shape[1],len(classes),(128,64),dropout=.1).set_trained_weights(best_state)
        pipe=Pipeline([('preprocess',pre),('model',estimator)])
    else:
        estimator=(RandomForestClassifier(n_estimators=5 if smoke else 200,max_depth=5 if smoke else 20,n_jobs=2,random_state=seed)
            if model=='rf' else XGBClassifier(n_estimators=5 if smoke else 200,max_depth=3 if smoke else 6,learning_rate=.08,tree_method='hist',n_jobs=2,random_state=seed,eval_metric='mlogloss'))
        pipe=Pipeline([('preprocess',pre),('model',estimator)]);pipe.fit(x,y,model__sample_weight=weights)
    prob=probabilities(pipe,v,classes);out.mkdir(parents=True)
    joblib.dump(pipe,out/'pipeline.joblib');write(out/'feature_contract.json',profile)
    result={'role':role,'modality':modality,'algorithm':model,'technical_check_only':smoke,'train_rows':len(index),
        'model_validation_rows':len(vi),'seconds':round(time.monotonic()-started,2),'metrics':score(vi,prob,classes),
        'fusion_validation_used':False,'test_used':False,'epoch_history':history}
    write(out/'result.json',result);prediction_frame(vi,prob,classes).to_parquet(out/'model_validation_predictions.parquet',index=False)
    write(out/'training_config.json',{'role':role,'model':model,'seed':seed,'technical_check_only':smoke,
        'class_weight':'sqrt inverse frequency, mean normalized','mlp':{'hidden_dims':[128,64],'dropout':.1,'learning_rate':.001,'max_epochs':2 if smoke else epochs,'patience':6,'batch_size':256,'selection':'minimum model_validation unweighted cross entropy'},
        'tree_parameters':{'n_estimators':5 if smoke else 200,'max_depth':(5 if smoke else 20) if model=='rf' else (3 if smoke else 6),
            'n_jobs':2,'random_state':seed,'learning_rate':.08 if model=='xgb' else None,'tree_method':'hist' if model=='xgb' else None} if model!='mlp' else None})
    manifest={'contract_version':'0.1.0','model_id':f'joint-v2-{role}-{out.name}', 'model_version':'smoke-only' if smoke else '2',
        'modality':modality,'algorithm':'xgboost' if model=='xgb' else model,'artifact_sha256':sha(out/'pipeline.joblib'),
        'feature_profile_id':profile['feature_profile_id'],'feature_profile_sha256':sha(out/'feature_contract.json'),
        'label_namespace':profile['label_namespace'],'normal_label':'Normal','class_order':classes,
        'training_dataset_id':m['dataset_id'],'split_manifest_sha256':sha(data/'manifest.json'),'seed':seed,
        'runtime_versions':{'python':platform.python_version(),'sklearn':sklearn.__version__,'torch':torch.__version__,'xgboost':xgboost.__version__},
        'fault_supported':False,'fault_validation_reference':None,'score_semantics':'uncalibrated_model_probability','limitations':m['limitations']}
    validate('model_manifest',manifest);write(out/'manifest.json',manifest)
    write(out/'run_meta.json',{'role':role,'technical_check_only':smoke,'data_manifest_sha256':sha(data/'manifest.json'),
        'training_partition':'train','selection_partition':'model_validation','test_used':False,'fusion_validation_used':False,
        'training_config_sha256':sha(out/'training_config.json'),'training_source_sha256':sha(Path(__file__))})
    restored=joblib.load(out/'pipeline.joblib')
    if not np.allclose(prob,probabilities(restored,v,classes),atol=1e-6):raise ValueError('Saved model round-trip failed')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--role',choices=list(ROLES),required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--model',choices=['rf','xgb','mlp'],required=True);p.add_argument('--smoke',action='store_true');p.add_argument('--epochs',type=int,default=40)
    a=p.parse_args()
    if a.epochs<1:raise ValueError('Positive epochs required')
    r=train(a.data,a.role,a.out,a.model,a.smoke,a.epochs)
    print(f"{a.role}: {'technical only' if a.smoke else 'trained'}; {r['train_rows']} train; no fusion/test use")


if __name__=='__main__':main()
