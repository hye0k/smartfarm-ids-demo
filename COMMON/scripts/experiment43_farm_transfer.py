"""Prespecified exploratory Farm-only vs NF transfer comparison; never changes deployed models."""
from pathlib import Path
import hashlib,json,time,sys
import numpy as np
import pandas as pd
import xgboost as xgb
import torch
from sklearn.metrics import confusion_matrix,f1_score,roc_auc_score,average_precision_score

ROOT=Path.cwd()
if not (ROOT/'smartfarm-ids-demo').is_dir():
    ROOT=Path(__file__).resolve().parents[3]
REPO=ROOT/'smartfarm-ids-demo'
sys.path.insert(0,str(REPO))
from NIDS.b_role.type_ensemble import TypeEnsemble
OUT=ROOT/'output/modeling/43_farm_transfer_20261202'

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def threshold(y,s,floor):
    order=np.argsort(-s,kind='stable');v=s[order];yy=y[order]
    ends=np.r_[np.flatnonzero(v[:-1]!=v[1:]),len(v)-1]
    tp=np.cumsum(yy)[ends];fp=ends+1-tp
    feasible=np.flatnonzero(tp/yy.sum()>=floor-1e-12)
    i=min(feasible,key=lambda j:(int(fp[j]),-int(tp[j]),-float(v[ends[j]])))
    return float(v[ends[i]])

def metrics(y,s,t):
    ok=np.isfinite(s);yy=y[ok];ss=s[ok];pred=ss>=t
    tn,fp,fn,tp=map(int,confusion_matrix(yy,pred,labels=[0,1]).ravel())
    both=len(np.unique(yy))==2
    return dict(total_rows=len(y),scored_rows=int(ok.sum()),unscored_rows=int((~ok).sum()),
        coverage=float(ok.mean()),normal_rows=int((y==0).sum()),attack_rows=int((y==1).sum()),
        TN=tn,FP=fp,FN=fn,TP=tp,FAR=fp/(tn+fp) if tn+fp else None,
        attack_recall=tp/(tp+fn) if tp+fn else None,
        accuracy=(tn+tp)/len(yy),macro_f1=float(f1_score(yy,pred,labels=[0,1],average='macro',zero_division=0)) if both else None,
        roc_auc=float(roc_auc_score(yy,ss)) if both else None,
        attack_average_precision=float(average_precision_score(yy,ss)) if both else None,
        threshold=float(t))

def main():
    started=time.time();OUT.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(2)
    folder=REPO/'COMMON/data/team_v7/nids_farm_external'
    path=folder/'farm_external.parquet';manifest=json.loads((folder/'manifest.json').read_text())
    assert sha(path)==manifest['file_sha256']
    package=ROOT/'NIDS_B_실험/B_MLP_data.zip'
    a_dir=ROOT/'output/modeling/A_B_ensemble_20261130/A_github_7c1e7fe/NIDS/models/modelA'
    config=json.loads((a_dir/'models/training_config.json').read_text())
    policy=json.loads((a_dir/'models/individual_decision_policy.json').read_text())
    source=TypeEnsemble(package,input_profile='farm');features=source.features
    source_before=hashlib.sha256(source.a_binary.save_raw(raw_format='ubj')).hexdigest()
    assert sha(a_dir/'models/model_A_final.joblib')==config['model_sha256']
    # Split assignment uses capture identity and timestamps, never target labels or scores.
    data=pd.read_parquet(path).reset_index(drop=True)
    split=np.full(len(data),'unused',dtype=object);cuts={}
    for capture,rows in data[data.month.eq('08_2022')].groupby('capture_id'):
        cut=int(np.quantile(rows.first_seen_ms,.7));cuts[capture]=cut
        split[rows.index[rows.last_seen_ms.lt(cut)]]='train'
        split[rows.index[rows.first_seen_ms.ge(cut)]]='validation'
        cross=rows.first_seen_ms.lt(cut)&rows.last_seen_ms.ge(cut)
        split[rows.index[cross]]='purged_crossing_cut'
    split[data.month.eq('09_2022')]='test_september'
    split[data.month.eq('10_2022')]='attack_only_october'
    assert not (split=='unused').any()
    counts={k:dict(rows=int((split==k).sum()),normal=int(((split==k)&data.target_binary.eq(0)).sum()),
                   attack=int(((split==k)&data.target_binary.eq(1)).sum())) for k in sorted(set(split))}
    for k in ['train','validation','test_september']:assert counts[k]['normal']>0 and counts[k]['attack']>0
    assert data.loc[split=='validation','last_seen_ms'].max()<data.loc[split=='test_september','first_seen_ms'].min()
    train_captures=set(data.loc[split=='train','capture_id']);test_captures=set(data.loc[split=='test_september','capture_id'])
    assert not train_captures&test_captures
    params={k:v for k,v in config['hyperparameters'].items() if v is not None and k not in ['n_estimators','n_jobs','enable_categorical','random_state']}
    params.update(nthread=2,seed=42,verbosity=0)
    floor=float(policy['minimum_validation_recall'])
    plan=dict(experiment=43,date='2026-12-02',purpose='Farm-only vs NF transfer; optional Farm adaptation selected on validation only',
        data_sha256=manifest['file_sha256'],package_sha256=sha(package),A_snapshot='7c1e7fe',
        A_model_sha256=config['model_sha256'],features=features,
        split_rule='08 folder: per-capture70th percentile first_seen cut; training last_seen<cut, validation first_seen>=cut; crossing flows purged. 09 whole captures common test. 10 attack-only challenge.',
        folder_month_is_not_verified_calendar_month=True,cut_timestamps_ms=cuts,split_counts=counts,
        split_assignment_uses_labels=False,conflicting_label_filter=False,deduplication=False,
        representation='shared frozen13-feature schema/A column ordering, protocol one-hot and numeric passthrough; no fitted numeric statistics',
        farm_normalization='existing reviewed Farm low8 TCP flags adapter; no raw file modification',
        baseline='Farm classifier from scratch; same XGBoost A hyperparameters, initial500trees',
        adaptation='NF pretrained A500trees plus0/100/300Farm trees at learning_rate0.03; original unchanged',
        matched_baseline_candidates='Farm500trees plus0/100/300Farm trees at learning_rate0.03',
        candidate_selection='each family independently minimizes validation FP subject to attack recall floor; ties lowerFN then fewer extra trees',
        validation_recall_floor=floor,base_params=params,base_rounds=int(config['hyperparameters']['n_estimators']),extra_rounds=[0,100,300],
        trials_per_family=3,seed=42,test_repeated_for_selection=False,
        limitations=['Farm previously evaluated; not a fresh independent holdout.','Only2normal captures. October has no normal examples.',
        'Same greenhouse/testbed; capture separation does not prove different-farm/host generalization.',
        'Validation comes from later portions of training captures; repeated patterns may remain.',
        'Farm labels are capture-scenario labels, not verified per-flow maliciousness.',
        'NF pretrained model retains previously documented source label-conditioned-cleaning limitations.',
        'Farm-adapted model uses Farm labels; cannot be called zero-shot transfer or NF-only training.',
        'Binary comparison only; Farm scenario names do not match the NF nine-type taxonomy.'])
    save('plan.json',plan)
    pd.DataFrame(dict(row_id=data.row_id,capture_id=data.capture_id,split=split)).to_parquet(OUT/'split_assignment.parquet',index=False)
    print('PLAN LOCKED',json.dumps(counts),flush=True)
    # Labels first influence model fitting/threshold selection after the split/plan is fixed.
    xx,valid=source.prepare(data[features]);assert valid.all(),'Unexpected invalid observed inputs: report before training'
    x=source.a_transform(xx,'binary').astype('float32');y=data.target_binary.to_numpy(int)
    dm={k:xgb.DMatrix(x[split==k],label=y[split==k]) for k in ['train','validation']}
    train_hash=pd.util.hash_pandas_object(xx[features],index=False).to_numpy()
    seen=set(train_hash[split=='train'])
    save('input_overlap.json',{k:float(np.isin(train_hash[split==k],list(seen)).mean()) for k in ['validation','test_september','attack_only_october']})
    base=xgb.train(params,dm['train'],num_boost_round=int(config['hyperparameters']['n_estimators']))
    base.save_model(OUT/'farm_initial500.ubj')
    selected={};validation=[]
    for family,initial in [('farm_only',base),('nf_then_farm',source.a_binary)]:
        for extra in [0,100,300]:
            model=initial
            if extra:
                clone=xgb.Booster();clone.load_model(initial.save_raw(raw_format='ubj'))
                model=xgb.train({**params,'learning_rate':.03},dm['train'],num_boost_round=extra,xgb_model=clone)
            scores=model.predict(dm['validation']);t=threshold(y[split=='validation'],scores,floor)
            row=dict(family=family,extra_rounds=extra,**metrics(y[split=='validation'],scores,t))
            validation.append(row);model.save_model(OUT/f'{family}_{extra}.ubj')
            print('VALIDATION',json.dumps(row),flush=True)
        winner=min([r for r in validation if r['family']==family],key=lambda r:(r['FP'],r['FN'],r['extra_rounds']))
        selected[family]=winner
    save('validation_candidates.json',validation);save('selection_lock.json',dict(selected=selected,plan_sha256=sha(OUT/'plan.json'),test_metrics_read=False))
    print('SELECTION LOCKED',json.dumps(selected),flush=True)
    # The same held-out rows are scored by every final system. No winner changes after this point.
    results={};scenario_rows=[]
    systems=[('NF_A_frozen',source.a_binary,source.threshold)]
    for family,w in selected.items():
        m=xgb.Booster();m.load_model(OUT/f"{family}_{w['extra_rounds']}.ubj");m.set_param({'nthread':2})
        systems.append((family,m,w['threshold']))
    for part in ['test_september','attack_only_october']:
        mask=split==part;dtest=xgb.DMatrix(x[mask]);truth=y[mask];results[part]={};pred=pd.DataFrame({'row_id':data.loc[mask,'row_id'],'target_binary':truth})
        for name,model,t in systems:
            scores=model.predict(dtest).astype(float);results[part][name]=metrics(truth,scores,t)
            pred[name+'_score']=scores;pred[name+'_prediction']=(scores>=t).astype(int)
            for scenario in data.loc[mask,'scenario_label'].unique():
                group=data.loc[mask,'scenario_label'].to_numpy()==scenario
                scenario_rows.append(dict(part=part,system=name,scenario=scenario,**metrics(truth[group],scores[group],t)))
        # Current deployed ensemble must retain A binary decisions. Type accuracy is not evaluated here.
        probe=source.predict_frame(data.loc[mask,features].iloc[:2048].reset_index(drop=True))
        np.testing.assert_allclose(probe.attack_score.astype(float),pred['NF_A_frozen_score'].iloc[:len(probe)],rtol=0,atol=1e-7)
        results[part]['current_NIDS_binary_same_as_A']=True
        pred.to_parquet(OUT/f'{part}_predictions.parquet',index=False)
    assert hashlib.sha256(source.a_binary.save_raw(raw_format='ubj')).hexdigest()==source_before
    assert sha(path)==manifest['file_sha256'] and sha(a_dir/'models/model_A_final.joblib')==config['model_sha256']
    save('results.json',dict(results=results,selected=selected,elapsed_seconds=time.time()-started,
        A_model_and_raw_data_unchanged=True,models_replaced=False,selection_lock_sha256=sha(OUT/'selection_lock.json')))
    pd.DataFrame(scenario_rows).to_csv(OUT/'scenario_results.csv',index=False)
    print('RESULTS',json.dumps(results),flush=True)
    print('OUTPUT',OUT,flush=True)

if __name__=='__main__':main()
