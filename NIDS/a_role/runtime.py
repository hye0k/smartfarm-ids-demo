"""A-only service runtime: unchanged XGBoost detection and attack type models."""
from pathlib import Path
import argparse, hashlib, json, zipfile
import numpy as np
import pandas as pd
import xgboost as xgb

def sha(value): return hashlib.sha256(value).hexdigest()

class RoleANIDS:
    def __init__(self, package, input_profile='nf'):
        if input_profile not in ['nf','farm']: raise ValueError('Choose nf or farm profile')
        self.profile=input_profile
        with zipfile.ZipFile(package) as archive:
            self.manifest=json.loads(archive.read('A_manifest.json'))
            if self.manifest['version']!='role-a-nids-v1': raise ValueError('Unsupported A package')
            files={name:archive.read(name) for name in self.manifest['files']}
        if any(sha(value)!=self.manifest['files'][name] for name,value in files.items()):
            raise ValueError('A model package checksum mismatch')
        self.policy=json.loads(files['A_policy.json'])
        if self.policy['binary_source']!='A' or self.policy['type_source']!='A':
            raise ValueError('Only A is allowed for service inference')
        self.threshold=self.policy['binary_threshold']
        if not isinstance(self.threshold,(int,float)) or not np.isfinite(self.threshold) or not 0<=self.threshold<=1:
            raise ValueError('Invalid frozen A threshold')
        self.spec=json.loads(files['input_spec.json']);self.features=self.spec['features']
        self.classes=json.loads(files['class_names.json'])[1:]
        names=self.policy['A_type_classes']
        if len(self.features)!=13 or len(self.classes)!=9 or len(set(names))!=9 or set(names)!=set(self.classes):
            raise ValueError('Unexpected A input/type schema')
        self.a_order=[names.index(c) for c in self.classes]
        self.a_pre=json.loads(files['A_preprocessor.json'])
        self.a_binary=xgb.Booster();self.a_binary.load_model(bytearray(files['A_binary.ubj']))
        self.a_type=xgb.Booster();self.a_type.load_model(bytearray(files['A_type.ubj']))
        for model in [self.a_binary,self.a_type]: model.set_param({'nthread':2})
        self.system_sha256=sha(json.dumps(dict(manifest=self.manifest,profile=input_profile,
            runtime_source_sha256=sha(Path(__file__).read_bytes())),sort_keys=True).encode())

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
        # Normal decisions never execute the A attack-type classifier.
        if len(attacked):
            try:
                xx=x.iloc[attacked]
                qa=self.a_type.predict(xgb.DMatrix(self.a_transform(xx,'type')))[:,self.a_order]
                self.validate_probabilities(qa,len(xx),9)
                names=np.asarray(self.classes)[qa.argmax(1)]
                result.loc[attacked,'attack_type']=names.tolist()
            except Exception:
                result.loc[attacked,'status']='error'
                result.loc[attacked,'attack_score']=None
                result.loc[attacked,'attack_type']=None
        return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['package','input','out']: parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--evaluation-id',default='role-a-preview')
    parser.add_argument('--split',choices=['demo','fusion_validation','test'],default='demo')
    parser.add_argument('--input-profile',choices=['nf','farm'],default='nf')
    parser.add_argument('--confirm-csv-units',action='store_true')
    parser.add_argument('--column-map',type=Path);parser.add_argument('--units',type=Path)
    parser.add_argument('--diagnostics-out',type=Path)
    args=parser.parse_args()
    from NIDS.b_role.input_adapter import read_input,predict_input
    from COMMON.backend.output_fusion import check_batch
    config=lambda p:json.loads(p.read_text(encoding='utf-8')) if p else None
    model=RoleANIDS(args.package,args.input_profile)
    batch,detail=predict_input(read_input(args.input),model,args.evaluation_id,args.split,
        config(args.column_map),config(args.units),args.confirm_csv_units)
    check_batch(batch)
    detail.update(binary_source='A',type_source='A',B_used=False)
    for path,value in [(args.out,batch),(args.diagnostics_out,detail)]:
        if path:
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('x',encoding='utf-8') as f: json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)

if __name__=='__main__': main()
