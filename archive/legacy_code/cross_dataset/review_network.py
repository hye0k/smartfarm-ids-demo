"""Fixed RF profile comparison on external SOURCE validation only; not final IDS selection."""
from pathlib import Path
import argparse,json,time
import numpy as np,pandas as pd,joblib
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from archive.legacy_code.joint_ids.common import preprocessing
from COMMON.backend.output_fusion import metrics
from archive.legacy_code.cross_dataset.network import PROFILE,FEATURES,TON_SOURCE
from archive.legacy_code.cross_dataset.prepare import PROTOCOL,write,sha

def five(d):
    p=d.src_packets+d.dst_packets;b=d.src_ip_bytes+d.dst_ip_bytes
    return pd.DataFrame({'ip_protocol':d.ip_protocol,'packets_total':p,'packet_imbalance':(d.src_packets-d.dst_packets).abs()/p.where(p>0),
        'ip_bytes_total':b,'ip_byte_imbalance':(d.src_ip_bytes-d.dst_ip_bytes).abs()/b.where(b>0)})

def compare(data,out):
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    if m['protocol_id']!=PROTOCOL or m['source_dataset']!=TON_SOURCE or m['target_data_used'] is not False:raise ValueError('External ToN source only')
    for f in m['files']:
        if sha(data/f['file'])!=f['sha256']:raise ValueError('Changed source file')
    out.mkdir(exist_ok=False,parents=True)
    a=pd.read_parquet(data/'train_inputs.parquet');b=pd.read_parquet(data/'model_validation_inputs.parquet')
    y=pd.read_parquet(data/'train_labels.parquet');v=pd.read_parquet(data/'model_validation_labels.parquet')
    if not a.row_id.equals(y.row_id) or not b.row_id.equals(v.row_id):raise ValueError('Source labels not aligned')
    baseline={'features':['ip_protocol','packets_total','packet_imbalance','ip_bytes_total','ip_byte_imbalance'],
        'categorical':['ip_protocol'],'log1p':['packets_total','ip_bytes_total']}
    trials=[('five_reference',baseline,five(a),five(b)),('zeek13',PROFILE,a[FEATURES],b[FEATURES]),
        ('zeek12_no_service',{**PROFILE,'features':[f for f in FEATURES if f!='dst_port_service'],'categorical':['ip_protocol']},a,b)]
    result={'technical_check_only':True,'target_used':False,'source_manifest_sha256':sha(data/'manifest.json'),
        'source_validation_classes':v.attack_fine.value_counts().to_dict(),'runs':[]}
    masks={};scores={}
    for name,profile,x,z in trials:
        columns=profile['features'];x=x[columns];z=z[columns];started=time.monotonic()
        pipe=Pipeline([('preprocess',preprocessing(profile)),('model',RandomForestClassifier(n_estimators=100,max_depth=20,random_state=42,n_jobs=2))])
        pipe.fit(x,y.target_binary);p=pipe.predict_proba(z)[:,list(pipe.classes_).index(1)];joblib.dump(pipe,out/(name+'.joblib'))
        if not np.allclose(p,joblib.load(out/(name+'.joblib')).predict_proba(z)[:,list(pipe.classes_).index(1)]):raise ValueError('Restore mismatch')
        masks[name]=~pd.util.hash_pandas_object(z,index=False).isin(set(pd.util.hash_pandas_object(x,index=False)))
        scores[name]=p
        result['runs'].append({'profile':name,'logical_inputs':len(columns),'seconds':time.monotonic()-started,
            'source_validation':metrics(list(zip(v.target_binary.tolist(),(p>=.5).tolist()))),
            'source_validation_repeated_input_rows':int((~masks[name]).sum())})
    common=np.logical_and.reduce([m.to_numpy() for m in masks.values()]);result['common_unseen_source_validation_rows']=int(common.sum())
    result['common_unseen_classes']=v.loc[common,'attack_fine'].value_counts().to_dict()
    result['common_unseen_comparison']={name:metrics(list(zip(v.loc[common,'target_binary'].tolist(),(p[common]>=.5).tolist()))) for name,p in scores.items()}
    write(out/'source_comparison.json',result);print(json.dumps(result),flush=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();compare(a.data,a.out)
