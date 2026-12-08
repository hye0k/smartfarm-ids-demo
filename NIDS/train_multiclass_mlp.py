"""Experiment 16: train a ten-class MLP; select only on source validation."""
from pathlib import Path
import argparse, copy, hashlib, json, random, time
import joblib
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, confusion_matrix, f1_score
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from archive.legacy_code.joint_ids.common import preprocessing
from archive.legacy_code.independent_ids.inputs import build_spec
from archive.legacy_code.independent_ids.model_output import model_output
from NIDS.pytorch_mlp import BasicMLP, TorchMLPPredictor
from COMMON.backend.output_fusion import metrics

CLASSES = ['Normal', 'backdoor', 'ddos', 'dos', 'injection', 'mitm', 'password', 'ransomware', 'scanning', 'xss']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p, value): Path(p).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')

def run(data, out):
    if out.exists(): raise FileExistsError(out)
    torch.set_num_threads(2)
    random.seed(42); np.random.seed(42); torch.manual_seed(42)
    manifest = json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    profile = manifest['profile']; features = profile['features']; tables = {}
    # Only these two partitions are opened before model/threshold freezing.
    for part in ['train', 'model_validation']:
        for view in ['inputs', 'labels']:
            name = f'{part}_{view}.parquet'
            assert sha(data/name) == next(r['sha256'] for r in manifest['files'] if r['file'] == name)
            tables[part,view] = pd.read_parquet(data/name)
        assert tables[part,'inputs'].row_id.equals(tables[part,'labels'].row_id)
    assert not set(tables['train','labels'].feature_hash) & set(tables['model_validation','labels'].feature_hash)
    lookup = {name: i for i, name in enumerate(CLASSES)}
    x = tables['train','inputs'][features]; v = tables['model_validation','inputs'][features]
    y = tables['train','labels'].attack_fine.map(lookup).to_numpy(dtype=np.int64)
    yv = tables['model_validation','labels'].attack_fine.map(lookup).to_numpy(dtype=np.int64)
    assert set(y) == set(range(10))
    pre = preprocessing(profile)
    a = pre.fit_transform(x).astype('float32'); b = pre.transform(v).astype('float32')
    net = BasicMLP(a.shape[1], 10, (128,64), dropout=.1)
    opt = torch.optim.Adam(net.parameters(), lr=.001)
    loader = DataLoader(TensorDataset(torch.from_numpy(a),torch.from_numpy(y)),batch_size=128,shuffle=True,generator=torch.Generator().manual_seed(42))
    best = float('inf'); stale = 0; history = []; started = time.monotonic()
    for epoch in range(1,121):
        net.train(); total = 0.
        for xb, yb in loader:
            opt.zero_grad(); loss = nn.functional.cross_entropy(net(xb),yb)
            loss.backward(); opt.step(); total += float(loss.detach())*len(xb)
        net.eval()
        with torch.inference_mode():
            logits = net(torch.from_numpy(b)); vl = float(nn.functional.cross_entropy(logits,torch.from_numpy(yv)))
        history.append({'epoch':epoch,'train_loss':total/len(y),'validation_loss':vl})
        if vl < best-1e-6:
            best = vl; state = copy.deepcopy(net.state_dict()); selected = epoch; stale = 0
        else: stale += 1
        if epoch == 1 or epoch % 10 == 0: print(f'epoch={epoch} validation_loss={vl:.5f}', flush=True)
        if stale >= 6: break
    wrapper = TorchMLPPredictor(a.shape[1],10,(128,64),dropout=.1).set_trained_weights(state)
    pipe = Pipeline([('preprocess',pre),('model',wrapper)])
    vp = pipe.predict_proba(v); vs = vp[:,1:].sum(1); binary = (yv != 0).astype(int)
    # A predeclared grid; tie goes to threshold closest to 0.5, then lower value.
    grid = np.arange(5,96)/100
    threshold = float(max(grid,key=lambda t:(f1_score(binary,vs>=t,average='macro'),-abs(t-.5),-t)))
    out.mkdir(parents=True)
    joblib.dump(pipe,out/'pipeline.joblib')
    torch.save({'state_dict':state,'input_dim':a.shape[1],'num_classes':10,'hidden':[128,64],'dropout':.1},out/'model_state.pt')
    write(out/'class_mapping.json',{'classes':CLASSES,'normal_index':0,'attack_score':'sum of class probabilities at indices 1 through 9','attack_type':'highest-scoring attack category when score >= frozen individual threshold; otherwise null'})
    write(out/'individual_decision_policy.json',{'threshold':threshold,'selection_split':'model_validation','objective':'binary Macro-F1; grid 0.05..0.95 step 0.01','model_sha256':sha(out/'pipeline.joblib')})
    write(out/'input_spec.json',build_spec(profile,'nids'))
    write(out/'training_config.json',{'experiment':16,'seed':42,'architecture':[a.shape[1],128,64,10],'dropout':.1,'batch_size':128,'optimizer':'Adam','learning_rate':.001,'class_weights':None,'max_epochs':120,'patience':6,'selected_epoch':selected,'epochs_completed':len(history),'checkpoint':'unweighted model_validation cross entropy','source_manifest_sha256':sha(data/'manifest.json'),'training_logic_sha256':sha(__file__)})
    write(out/'system_provenance.json',{'protocol_id':'team-ids-v7','modality':'nids','role':'B','algorithm':'pytorch_multiclass_mlp','technical_check_only':False,'model_input_features':features,'artifact_sha256':sha(out/'pipeline.joblib'),'training_config_sha256':sha(out/'training_config.json'),'input_spec_sha256':sha(out/'input_spec.json'),'class_mapping_sha256':sha(out/'class_mapping.json'),'decision_policy_sha256':sha(out/'individual_decision_policy.json'),'adapter_sha256':sha(Path('archive/legacy_code/independent_ids/inputs.py')),'training_datasets':['nf-ton-iot-v2'],'target_used_for_model_fit':False,'target_used_for_model_selection':False,'joint_evaluation_ready':False})
    restored = joblib.load(out/'pipeline.joblib')
    assert np.array_equal(vp,restored.predict_proba(v))
    report = {'experiment':16,'classes':CLASSES,'seconds':time.monotonic()-started,'selected_epoch':selected,'epochs_completed':len(history),'threshold':threshold,'history':history,'supports':{},'evaluations':{},'limitations':['Existing source test and Farm results were exposed during earlier binary model development; these are not newly untouched tests.','Backdoor has only 3 training examples; validation has no Backdoor examples.','Farm labels describe capture scenarios, not verified flow-level attack types.','NF and Farm exporter direction and splitting equivalence is unverified.','Scores are model outputs, not calibrated incident probabilities.','No same-event NIDS/HIDS integration validation has been completed.']}
    for part in ['train','model_validation','source_test']:
        if part == 'source_test':
            for view in ['inputs','labels']:
                name = f'{part}_{view}.parquet'
                assert sha(data/name) == next(r['sha256'] for r in manifest['files'] if r['file']==name)
                tables[part,view] = pd.read_parquet(data/name)
            assert tables[part,'inputs'].row_id.equals(tables[part,'labels'].row_id)
            for earlier in ['train','model_validation']:
                assert not set(tables[part,'labels'].feature_hash)&set(tables[earlier,'labels'].feature_hash)
        labels = tables[part,'labels']; xx = tables[part,'inputs'][features]
        yy = labels.attack_fine.map(lookup).to_numpy(dtype=int)
        prob = restored.predict_proba(xx); pred = prob.argmax(1)
        scores, types = model_output(restored,xx,out)
        emitted = np.array([lookup[t] if t else 0 for t in types])
        report['supports'][part] = {c:int((yy==i).sum()) for i,c in enumerate(CLASSES)}
        report['evaluations'][part] = {'binary':metrics(list(zip((yy!=0).astype(int).tolist(),(scores>=threshold).tolist()))),'multiclass_argmax':classification_report(yy,pred,labels=range(10),target_names=CLASSES,zero_division=0,output_dict=True),'report_emitted_class':classification_report(yy,emitted,labels=range(10),target_names=CLASSES,zero_division=0,output_dict=True),'confusion_argmax':confusion_matrix(yy,pred,labels=range(10)).tolist(),'confusion_report_emitted':confusion_matrix(yy,emitted,labels=range(10)).tolist()}
        pd.DataFrame({'row_id':labels.row_id,'attack_score':scores,'attack_type':types,'predicted_class':[CLASSES[i] for i in pred]}).to_parquet(out/f'{part}_outputs.parquet',index=False)
    write(out/'result.json',report)
    fig,axes = plt.subplots(1,2,figsize=(15,6),layout='constrained')
    axes[0].plot([r['epoch'] for r in history],[r['train_loss'] for r in history],label='Train')
    axes[0].plot([r['epoch'] for r in history],[r['validation_loss'] for r in history],label='Validation');axes[0].axvline(selected,ls=':',c='gray');axes[0].legend();axes[0].set(xlabel='Epoch',ylabel='Cross entropy',title='Experiment 16: 17 -> 128 -> 64 -> 10')
    cm = np.array(report['evaluations']['source_test']['confusion_report_emitted'])
    axes[1].imshow(np.log1p(cm),cmap='Greens');axes[1].set_xticks(range(10),CLASSES,rotation=65,ha='right');axes[1].set_yticks(range(10),CLASSES);axes[1].set(title='Existing source test: report-emitted class',xlabel='Predicted',ylabel='Actual')
    for i in range(10):
        for j in range(10): axes[1].text(j,i,str(cm[i,j]),ha='center',va='center',fontsize=7)
    fig.savefig(out/'results.png',dpi=150);plt.close(fig)
    print(json.dumps({'out':str(out),'selected_epoch':selected,'epochs':len(history),'threshold':threshold,'source_test_binary':report['evaluations']['source_test']['binary'],'source_test_type_macro_f1':report['evaluations']['source_test']['report_emitted_class']['macro avg']['f1-score']},ensure_ascii=False),flush=True)
    return report

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args();run(args.data,args.out)
