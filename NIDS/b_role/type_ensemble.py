"""Frozen A binary detection, then aligned A/B attack-type probabilities (80:20)."""
from pathlib import Path
import argparse,hashlib,io,json,zipfile
import numpy as np
import pandas as pd
import torch
from torch import nn
import xgboost as xgb


def sha(value):return hashlib.sha256(value).hexdigest()


class TypeMLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers=nn.Sequential(nn.Linear(17,128),nn.ReLU(),nn.Dropout(.1),
            nn.Linear(128,64),nn.ReLU(),nn.Dropout(.1),nn.Linear(64,9))
    def forward(self,x):return self.layers(x)


class TypeEnsemble:
    """Portable trusted model ZIP; no sklearn/joblib deserialization at inference."""
    def __init__(self,package,input_profile='nf',runtime_source_sha256=None):
        if input_profile not in ['nf','farm']:raise ValueError('Choose nf or farm profile')
        self.profile=input_profile
        with zipfile.ZipFile(package) as archive:
            self.manifest=json.loads(archive.read('ensemble_manifest.json'))
            files={name:archive.read(name) for name in self.manifest['files']}
        if any(sha(value)!=self.manifest['files'][name] for name,value in files.items()):
            raise ValueError('Model package checksum mismatch')
        self.policy=json.loads(files['ensemble_policy.json'])
        if self.policy['binary_source']!='A' or self.policy['type_weights']!={'A':.8,'B':.2}:
            raise ValueError('Use approved A binary / type 80:20 policy')
        self.threshold=self.policy['binary_threshold']
        if not isinstance(self.threshold,(int,float)) or not np.isfinite(self.threshold) or not 0<=self.threshold<=1:
            raise ValueError('Invalid frozen A threshold')
        self.spec=json.loads(files['input_spec.json']);self.features=self.spec['features']
        self.classes=json.loads(files['class_names.json'])[1:]
        if len(self.features)!=13 or len(self.classes)!=9 or len(set(self.classes))!=9:
            raise ValueError('Unexpected input/type schema')
        self.a_pre=json.loads(files['A_preprocessor.json']);self.b_pre=json.loads(files['preprocessor.json'])
        a_names=self.policy['A_type_classes']
        if len(a_names)!=9 or set(a_names)!=set(self.classes):raise ValueError('Type label mismatch')
        self.a_order=[a_names.index(c) for c in self.classes]
        self.a_binary=xgb.Booster();self.a_binary.load_model(bytearray(files['A_binary.ubj']));self.a_binary.set_param({'nthread':2})
        self.a_type=xgb.Booster();self.a_type.load_model(bytearray(files['A_type.ubj']));self.a_type.set_param({'nthread':2})
        self.b_type=TypeMLP()
        with np.load(io.BytesIO(files['type_weights.npz']),allow_pickle=False) as w:
            self.b_type.load_state_dict({k:torch.from_numpy(w[k].copy()) for k in w.files})
        self.b_type.eval()
        source=runtime_source_sha256 or sha(Path(__file__).read_text(encoding='utf-8').encode())
        if len(source)!=64 or any(c not in '0123456789abcdef' for c in source):raise ValueError('Invalid source fingerprint')
        self.system_sha256=sha(json.dumps(dict(manifest=self.manifest,profile=input_profile,
            runtime_source_sha256=source),sort_keys=True).encode())

    def prepare(self,frame):
        missing=set(self.features)-set(frame.columns)
        if missing:raise ValueError('Missing features: '+', '.join(sorted(missing)))
        raw=frame[self.features]
        booleans=raw.apply(lambda column:column.map(lambda v:isinstance(v,(bool,np.bool_)))).any(axis=1).to_numpy()
        x=raw.apply(pd.to_numeric,errors='coerce').astype(float)
        good=np.isfinite(x.to_numpy()).all(1)&(x.to_numpy()>=0).all(1)&~booleans
        proto=x.PROTOCOL
        categories=set(self.a_pre['binary'][0]['categories'])
        good &= proto.mod(1).eq(0).to_numpy() & proto.between(0,255).to_numpy()
        good &= proto.isin([int(c) for c in categories]).to_numpy()
        for name in ['TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS']:
            v=x[name];ok=v.between(0,511 if self.profile=='farm' else 255)&v.mod(1).eq(0)
            good &= ok.to_numpy()
            if self.profile=='farm':x[name]=(v.where(ok,0).astype('int64')&255).where(ok,np.nan)
        x.PROTOCOL=proto.where(good).map(lambda v:str(int(v)) if pd.notna(v) else None)
        return x,good

    def a_transform(self,x,kind):
        parts=[]
        for block in self.a_pre[kind]:
            if block['kind']=='onehot':
                parts.append(np.column_stack([x[block['columns'][0]].to_numpy()==c for c in block['categories']]))
            else:parts.append(x[block['columns']].to_numpy(float))
        return np.column_stack(parts)

    def b_transform(self,x):
        blocks=[]
        for name in ['logs','plain']:
            p=self.b_pre[name];v=x[p['columns']].to_numpy(float)
            if name=='logs':v=np.log1p(v)
            blocks.append((v-p['mean'])/p['scale'])
        blocks.append(np.column_stack([x.PROTOCOL.to_numpy()==c for c in self.b_pre['categories']['categories'][0]]))
        return np.column_stack(blocks).astype('float32')

    @staticmethod
    def validate_probabilities(p,n,k):
        if p.shape!=(n,k) or not np.isfinite(p).all() or (p<0).any() or (p>1).any() or not np.allclose(p.sum(1),1,atol=1e-5):
            raise ValueError('Invalid class probabilities')

    def predict_frame(self,frame):
        x,good=self.prepare(frame)
        result=pd.DataFrame({'status':np.where(good,'ok','invalid_input'),
            'attack_score':pd.Series([None]*len(x),dtype=object),'attack_type':pd.Series([None]*len(x),dtype=object)})
        ids=np.flatnonzero(good)
        if not len(ids):return result
        try:
            scores=np.asarray(self.a_binary.predict(xgb.DMatrix(self.a_transform(x.iloc[ids],'binary'))),dtype=float)
            if scores.shape!=(len(ids),) or not np.isfinite(scores).all() or (scores<0).any() or (scores>1).any():raise ValueError('Invalid A score')
            result.loc[ids,'attack_score']=scores.tolist()
        except Exception:
            result.loc[ids,'status']='error'
            return result
        attacked=ids[scores>=self.threshold]
        # Normal decisions never execute either attack-type classifier.
        if len(attacked):
            try:
                xx=x.iloc[attacked]
                qa=self.a_type.predict(xgb.DMatrix(self.a_transform(xx,'type')))[:,self.a_order]
                with torch.inference_mode():qb=self.b_type(torch.from_numpy(self.b_transform(xx))).softmax(1).numpy()
                self.validate_probabilities(qa,len(xx),9);self.validate_probabilities(qb,len(xx),9)
                names=np.asarray(self.classes)[(.8*qa.astype(float)+.2*qb.astype(float)).argmax(1)]
                result.loc[attacked,'attack_type']=names.tolist()
            except Exception:
                result.loc[attacked,'status']='error'
                result.loc[attacked,'attack_score']=None
                result.loc[attacked,'attack_type']=None
        return result


def run_batch(cases,model,evaluation_id,split='demo'):
    from archive.legacy_code.independent_ids.inputs import adapt
    from COMMON.backend.output_fusion import check_batch
    if split not in ['demo','fusion_validation','test']:raise ValueError('Invalid split')
    ids=[c.get('event_id') for c in cases]
    if not ids or any(not isinstance(i,str) or not i for i in ids) or len(set(ids))!=len(ids):
        raise ValueError('Unique nonempty event IDs required')
    records=[];frames=[];positions=[];diagnostics=[]
    for i,case in enumerate(cases):
        a=adapt(case,model.spec)
        raw=case.get('observations',{}).get('nids',{}).get('values',{})
        if a['status']=='ok' and any(isinstance(raw.get(f),(bool,np.bool_)) for f in model.features):
            a.update(status='invalid_input',frame=None,diagnostics={'reason':'boolean_is_not_a_measurement'})
        records.append(dict(event_id=case['event_id'],observation_id=a['observation_id'] or 'nids:unavailable:'+case['event_id'],
            status=a['status'],attack_score=None,attack_type=None))
        diagnostics.append(dict(event_id=case['event_id'],**a['diagnostics']))
        if a['status']=='ok':frames.append(a['frame']);positions.append(i)
    if frames:
        predictions=model.predict_frame(pd.concat(frames,ignore_index=True))
        for i,row in zip(positions,predictions.to_dict('records')):
            records[i].update(row)
            diagnostics[i].update(binary_source='A',type_weights={'A':.8,'B':.2},
                type_state='estimated' if row['attack_type'] else 'no_attack_alarm' if row['status']=='ok' else 'prediction_unavailable')
    batch=dict(contract_version='output-fusion-v1',evaluation_id=evaluation_id,split=split,modality='nids',system_sha256=model.system_sha256,records=records)
    check_batch(batch)
    return batch,dict(records=diagnostics,note='Type weights apply only to type scores; attack_score is unchanged A output.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['package','out']:p.add_argument('--'+key,type=Path,required=True)
    inputs=p.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--cases',type=Path);inputs.add_argument('--input',type=Path)
    p.add_argument('--column-map',type=Path);p.add_argument('--units',type=Path);p.add_argument('--confirm-csv-units',action='store_true')
    p.add_argument('--evaluation-id',required=True);p.add_argument('--split',choices=['demo','fusion_validation','test'],default='demo')
    p.add_argument('--input-profile',choices=['nf','farm'],default='nf');p.add_argument('--diagnostics-out',type=Path)
    args=p.parse_args();torch.set_num_threads(2)
    model=TypeEnsemble(args.package,args.input_profile)
    if args.input:
        from NIDS.b_role.input_adapter import read_input,predict_input
        config=lambda path:json.loads(path.read_text(encoding='utf-8')) if path else None
        batch,detail=predict_input(read_input(args.input),model,args.evaluation_id,args.split,
            config(args.column_map),config(args.units),args.confirm_csv_units)
        from COMMON.backend.output_fusion import check_batch
        check_batch(batch)
    else:
        cases=[json.loads(s) for s in args.cases.read_text(encoding='utf-8').splitlines() if s.strip()]
        batch,detail=run_batch(cases,model,args.evaluation_id,args.split)
    for path,value in [(args.out,batch),(args.diagnostics_out,detail)]:
        if path:
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
