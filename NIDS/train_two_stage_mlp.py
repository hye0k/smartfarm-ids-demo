"""Train stage2 using attack-only train rows; stage1/threshold remain frozen."""
from pathlib import Path
import argparse,copy,json,random,time,shutil
import joblib,numpy as np,pandas as pd,torch
from torch import nn
from torch.utils.data import DataLoader,TensorDataset
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report,confusion_matrix,f1_score
from NIDS.pytorch_mlp import BasicMLP,TorchMLPPredictor
from NIDS.two_stage_mlp import TwoStageMLP,FlagBitsPreprocessor
from NIDS.train_multiclass_mlp import CLASSES,sha,write
from NIDS.multiclass_common import BASE,load_source,plot
from archive.legacy_code.independent_ids.model_output import model_output
from COMMON.backend.output_fusion import metrics


def select_source_only(results):
    """Select a seed42 stage2 candidate without opening any external/test output."""
    if not results:raise ValueError('Candidates required')
    reference=results[0]['config']['binary_sha256'];threshold=results[0]['threshold']
    for r in results:
        if r['config']['seed']!=42 or r.get('source_test_opened') or r.get('farm_opened'):
            raise ValueError('Only seed42 source-only candidates may select the model')
        if r['config']['binary_sha256']!=reference or r['threshold']!=threshold:
            raise ValueError('Frozen stage1 must be identical across candidates')
        if not r['evaluations']['model_validation'].get('binary_scores_bitwise_identical'):
            raise ValueError('Stage1 score preservation evidence required')
    def key(r):
        loss=next(h['validation_loss'] for h in r['history'] if h['epoch']==r['config']['selected_epoch'])
        return (r['evaluations']['model_validation']['type_macro_f1_all10'],-loss,-r['experiment'])
    return max(results,key=key)


def evaluate(labels,scores,types):
    lookup={c:i for i,c in enumerate(CLASSES)};y=labels.attack_fine.map(lookup).to_numpy(int)
    pred=np.array([lookup[t] if t else 0 for t in types])
    return dict(binary=metrics(list(zip((y!=0).astype(int).tolist(),(pred!=0).tolist()))),
                type_macro_f1_all10=float(f1_score(y,pred,labels=list(range(10)),average='macro',zero_division=0)),
                type_report=classification_report(y,pred,labels=list(range(10)),target_names=CLASSES,zero_division=0,output_dict=True),
                confusion=confusion_matrix(y,pred,labels=list(range(10))).tolist())


def train(data,binary_run,out,config):
    if out.exists():raise FileExistsError(out)
    cfg={**BASE,**config};torch.set_num_threads(2);random.seed(cfg['seed']);np.random.seed(cfg['seed']);torch.manual_seed(cfg['seed'])
    oldlock=json.loads((binary_run/'FINAL_MODEL_LOCK.json').read_text(encoding='utf-8'))
    if not all(sha(binary_run/n)==v for n,v in oldlock['sha256'].items()):raise ValueError('Frozen binary release changed')
    detector=joblib.load(binary_run/'pipeline.joblib');oldpolicy=json.loads((binary_run/'individual_decision_policy.json').read_text(encoding='utf-8'));threshold=oldpolicy['threshold']
    manifest,tables=load_source(data,['train','model_validation']);features=manifest['profile']['features']
    if json.loads((binary_run/'training_config.json').read_text(encoding='utf-8'))['source_manifest_sha256']!=sha(data/'manifest.json'):raise ValueError('Stage1 data differs')
    attacks=CLASSES[1:];lookup={c:i for i,c in enumerate(attacks)}
    train_labels=tables['train','labels'];val_labels=tables['model_validation','labels']
    train_attack=train_labels.target_binary.eq(1).to_numpy();val_attack=val_labels.target_binary.eq(1).to_numpy()
    x=tables['train','inputs'][features];v=tables['model_validation','inputs'][features]
    y=train_labels.loc[train_attack,'attack_fine'].map(lookup).to_numpy(dtype=np.int64,copy=True)
    yv=val_labels.loc[val_attack,'attack_fine'].map(lookup).to_numpy(dtype=np.int64,copy=True)
    pre=copy.deepcopy(detector.named_steps['preprocess'])
    if cfg.get('flag_bits',False):pre=FlagBitsPreprocessor(pre)
    # Use the saved train-only stage1 transformation without fitting it again.
    a=pre.transform(x.loc[train_attack]).astype('float32');b=pre.transform(v.loc[val_attack]).astype('float32')
    counts=np.bincount(y,minlength=9)
    if (counts==0).any():raise ValueError('Every attack type required in stage2 train')
    raw=np.minimum((counts.max()/counts)**cfg['weight_power'],cfg['weight_cap']);weights=raw/(raw*counts/len(y)).sum()
    weight=torch.tensor(weights,dtype=torch.float32) if cfg['weight_power'] else None
    net=BasicMLP(a.shape[1],9,tuple(cfg['hidden']),dropout=cfg['dropout'])
    opt=getattr(torch.optim,cfg['optimizer'])(net.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay'])
    loader=DataLoader(TensorDataset(torch.from_numpy(a),torch.from_numpy(y)),batch_size=cfg['batch_size'],shuffle=True,generator=torch.Generator().manual_seed(cfg['seed']))
    detector_scores=np.asarray(detector.predict_proba(v)[:,list(detector.classes_).index(1)],dtype=float)
    gated_ids=np.flatnonzero(detector_scores>=threshold);gated_x=torch.from_numpy(pre.transform(v.iloc[gated_ids]).astype('float32'))
    all_val_truth=val_labels.attack_fine.map({c:i for i,c in enumerate(CLASSES)}).to_numpy(int)
    best=None;stale=0;history=[];started=time.monotonic();vt=torch.from_numpy(b);yt=torch.from_numpy(yv)
    for epoch in range(1,cfg['max_epochs']+1):
        net.train();total=0.
        for xb,yb in loader:
            opt.zero_grad();loss=nn.functional.cross_entropy(net(xb),yb,weight=weight);loss.backward();opt.step();total+=float(loss.detach())*len(xb)
        net.eval()
        with torch.inference_mode():
            logits=net(vt);ce=float(nn.functional.cross_entropy(logits,yt))
            gp=net(gated_x).argmax(1).numpy()+1
        emitted=np.zeros(len(v),dtype=int);emitted[gated_ids]=gp
        macro=float(f1_score(all_val_truth,emitted,labels=list(range(10)),average='macro',zero_division=0))
        objective=(-ce,) if cfg['checkpoint']=='cross_entropy' else (macro,-ce)
        history.append(dict(epoch=epoch,train_loss=total/len(y),validation_loss=ce,validation_gated_type_macro_f1=macro))
        improved=best is None or objective[0]>best[0]+1e-6 or (cfg['checkpoint']=='type_macro_f1' and abs(objective[0]-best[0])<=1e-6 and objective[1]>best[1]+1e-6)
        if improved:best=objective;state=copy.deepcopy(net.state_dict());selected=epoch;stale=0
        else:stale+=1
        if epoch==1 or epoch%20==0:print(f"exp={cfg['experiment']} epoch={epoch} attack_val_CE={ce:.5f} gated_type_MacroF1={macro:.5f}",flush=True)
        if stale>=cfg['patience']:break
    type_model=Pipeline([('preprocess',pre),('model',TorchMLPPredictor(a.shape[1],9,tuple(cfg['hidden']),dropout=cfg['dropout']).set_trained_weights(state))])
    pipe=TwoStageMLP(detector,type_model,attacks);out.mkdir(parents=True);joblib.dump(pipe,out/'pipeline.joblib');joblib.dump(type_model,out/'type_pipeline.joblib')
    shutil.copy2(binary_run/'pipeline.joblib',out/'binary_pipeline.joblib');shutil.copy2(binary_run/'input_spec.json',out/'input_spec.json')
    torch.save(dict(state_dict=state,input_dim=a.shape[1],num_classes=9,hidden=cfg['hidden'],dropout=cfg['dropout']),out/'type_model_state.pt')
    cfg.update(architecture=[a.shape[1],*cfg['hidden'],9],binary_release=oldlock['release_id'],binary_sha256=sha(binary_run/'pipeline.joblib'),binary_threshold=threshold,class_weights=weights.tolist() if weight is not None else None,train_counts=counts.tolist(),selected_epoch=selected,epochs_completed=len(history),type_train_rows=len(y),type_validation_attack_rows=len(yv),source_manifest_sha256=sha(data/'manifest.json'),training_logic_sha256=sha(__file__),preprocessing='frozen stage1 train-only transform; append24 observed flag bits only if flag_bits=true')
    write(out/'training_config.json',cfg)
    write(out/'class_mapping.json',dict(output_mode='two_stage_frozen_binary_v1',classes=CLASSES,normal_index=0,attack_score='exact frozen binary stage1 attack score; no rescaling',attack_type='stage2 argmax among nine attacks only when stage1 score >=0.42'))
    write(out/'individual_decision_policy.json',dict(threshold=threshold,selection_split='model_validation',objective='unchanged experiment10 binary threshold; no stage2 threshold tuning',model_sha256=sha(out/'pipeline.joblib'),original_binary_model_sha256=sha(binary_run/'pipeline.joblib')))
    write(out/'system_provenance.json',dict(protocol_id='team-ids-v7',modality='nids',role='B',algorithm='pytorch_two_stage_mlp',technical_check_only=False,model_input_features=features,artifact_sha256=sha(out/'pipeline.joblib'),training_config_sha256=sha(out/'training_config.json'),input_spec_sha256=sha(out/'input_spec.json'),class_mapping_sha256=sha(out/'class_mapping.json'),decision_policy_sha256=sha(out/'individual_decision_policy.json'),adapter_sha256=sha(Path('archive/legacy_code/independent_ids/inputs.py')),binary_artifact_sha256=sha(binary_run/'pipeline.joblib'),training_datasets=['nf-ton-iot-v2'],target_used_for_model_fit=False,target_used_for_model_selection=False,joint_evaluation_ready=False))
    result=dict(experiment=cfg['experiment'],config=cfg,classes=CLASSES,threshold=threshold,history=history,seconds=time.monotonic()-started,evaluations={},evaluated_splits=['train','model_validation'],source_test_opened=False,farm_opened=False)
    restored=joblib.load(out/'pipeline.joblib')
    for part,xx in [('train',x),('model_validation',v)]:
        scores,types=model_output(restored,xx,out)
        original=np.asarray(detector.predict_proba(xx)[:,1],dtype=float)
        if not np.array_equal(scores,original):raise ValueError('Stage1 scores changed')
        result['evaluations'][part]=evaluate(tables[part,'labels'],scores,types)
        result['evaluations'][part]['binary_scores_bitwise_identical']=True
        pd.DataFrame(dict(row_id=tables[part,'inputs'].row_id,attack_score=scores,attack_type=types)).to_parquet(out/f'{part}_outputs.parquet',index=False)
    conditional=type_model.predict_proba(v.loc[val_attack]).argmax(1)
    result['stage2_on_true_attacks_before_gate']=classification_report(yv,conditional,labels=list(range(9)),target_names=attacks,zero_division=0,output_dict=True)
    write(out/'result.json',result);plot(result,out/'results.png','model_validation')
    print(json.dumps(dict(experiment=cfg['experiment'],epochs=len(history),selected_epoch=selected,type_macro=result['evaluations']['model_validation']['type_macro_f1_all10'],binary=result['evaluations']['model_validation']['binary']),ensure_ascii=True),flush=True)
    return result


def evaluate_frozen(data,out):
    lock=json.loads((out/'SELECTION_LOCK.json').read_text(encoding='utf-8'))
    if lock['model_sha256']!=sha(out/'pipeline.joblib'):raise ValueError('Frozen selection changed')
    manifest,tables=load_source(data,['train','model_validation','source_test']);features=manifest['profile']['features']
    pipe=joblib.load(out/'pipeline.joblib');x=tables['source_test','inputs'][features]
    scores,types=model_output(pipe,x,out);original=pipe.detector.predict_proba(x)[:,1]
    if not np.array_equal(scores,original):raise ValueError('Binary source-test scores changed')
    report=evaluate(tables['source_test','labels'],scores,types)
    report.update(binary_scores_bitwise_identical=True,scope='Previously exposed NF source-test split; post-selection diagnosis',used_for_model_selection=False)
    write(out/'source_test_report.json',report)
    pd.DataFrame(dict(row_id=tables['source_test','inputs'].row_id,attack_score=scores,attack_type=types)).to_parquet(out/'source_test_outputs.parquet',index=False)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['data','binary-run','out','config']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();train(a.data,a.binary_run,a.out,json.loads(a.config.read_text(encoding='utf-8')))
