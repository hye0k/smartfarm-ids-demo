"""B-only experiments29(error analysis),30(type abstention),31(Farm diagnosis)."""
from pathlib import Path
import argparse,json,copy
import numpy as np,pandas as pd,torch,joblib
from sklearn.metrics import f1_score
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from NIDS.train_multiclass_mlp import CLASSES,sha,write
from NIDS.multiclass_common import load_source
from archive.legacy_code.independent_ids.infer import load_team
from NIDS.b_role.inference import collect_evidence,apply_policy,validate_policy
from COMMON.backend.output_fusion import metrics
from archive.legacy_code.team_ids.farm_inputs import prepare_farm_inputs


def type_metrics(labels,evidence,policy):
    truth=labels.attack_fine.to_numpy();attack=labels.target_binary.to_numpy().astype(bool)
    types,reasons,named=apply_policy(evidence,policy);flag=evidence['flagged']
    correct=named&(types==truth)
    lookup={c:i for i,c in enumerate(CLASSES)};y=np.array([lookup[t] for t in truth])
    # Unknown attack is class10, NEVER Normal/class0.
    pred=np.array([lookup[t] if t is not None else (10 if f else 0) for t,f in zip(types,flag)])
    per=[]
    for name in CLASSES:
        mask=truth==name;n=int(mask.sum());detected=mask&flag;issued=mask&named
        per.append(dict(type=name,support=n,detected_as_attack=int(detected.sum()),named=int(issued.sum()),correct_type=int((mask&correct).sum()),unknown_type=int((detected&~named).sum()),correct_type_recall=float((mask&correct).sum()/n) if n else None))
    return dict(rows=len(truth),binary=metrics(list(zip(attack.astype(int).tolist(),flag.tolist()))),flagged_alerts=int(flag.sum()),types_named=int(named.sum()),types_unknown=int((flag&~named).sum()),type_coverage_among_alerts=float(named.sum()/flag.sum()) if flag.any() else 0.,named_type_precision=float(correct.sum()/named.sum()) if named.any() else None,correct_type_count=int(correct.sum()),correct_types_among_all_true_attacks=float(correct.sum()/attack.sum()) if attack.any() else None,types_on_normal_false_alarms=int((named&~attack).sum()),unknown_on_normal_false_alarms=int((flag&~named&~attack).sum()),macro_f1_known10_with_unknown_as_error=float(f1_score(y,pred,labels=list(range(10)),average='macro',zero_division=0)),per_type=per)


def baseline_policy(run,classes):
    return dict(policy_version='B-type-abstention-v1',source_model_sha256=sha(run/'pipeline.joblib'),selection_split='model_validation',target_used_for_selection=False,attack_threshold=.42,minimum_type_score=0.,minimum_type_margin=0.,allowed_types=list(classes))


def run_source(run,data,out):
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);torch.set_num_threads(2)
    spec,pipe,_=load_team(run,'nids');manifest,tables=load_source(data,['train','model_validation']);features=spec['features']
    reference=baseline_policy(run,pipe.class_names)
    evidence={part:collect_evidence(pipe,tables[part,'inputs'][features],.42) for part in ['train','model_validation']}
    errors={}
    for part in ['train','model_validation']:
        labels=tables[part,'labels'];e=evidence[part];truth=labels.attack_fine.to_numpy();attack=labels.target_binary.to_numpy().astype(bool);flag=e['flagged']
        r=type_metrics(labels,e,reference)
        r['error_partition']=dict(normal_correct=int((~attack&~flag).sum()),normal_false_alarm=int((~attack&flag).sum()),attack_missed_stage1=int((attack&~flag).sum()),attack_wrong_type_stage2=int((attack&flag&(e['candidate']!=truth)).sum()),attack_correct_type=int((attack&flag&(e['candidate']==truth)).sum()))
        pairs=pd.DataFrame(dict(actual=truth[attack&flag],predicted=e['candidate'][attack&flag]))
        errors_df=pairs[pairs.actual!=pairs.predicted].groupby(['actual','predicted']).size().sort_values(ascending=False)
        r['largest_type_confusions']=[dict(actual=a,predicted=b,rows=int(n)) for (a,b),n in errors_df.head(12).items()]
        r['type_supports']=labels.attack_fine.value_counts().to_dict();errors[part]=r
    write(out/'29_error_analysis.json',dict(experiment=29,scope='train/model_validation only',model_sha256=sha(run/'pipeline.joblib'),partitions=errors))
    # These rules are fixed before the threshold grid is evaluated.
    plan=dict(experiment=30,target_empirical_named_precision=.95,minimum_type_coverage_among_alerts=.5,minimum_validation_support=20,minimum_train_support=20,score_grid='0.50..0.99 step0.01',margin_grid='0..0.50 step0.05',selection='maximum named coverage meeting precision95% and coverage50%; ties higher precision then simpler lower margin and lower score',selection_split='model_validation',source_test_or_farm_used_for_selection=False,warning='Empirical validation target only, not a precision guarantee')
    write(out/'30_selection_plan.json',plan)
    train_counts=tables['train','labels'].attack_fine.value_counts();val_counts=tables['model_validation','labels'].attack_fine.value_counts()
    allowed=[c for c in pipe.class_names if train_counts.get(c,0)>=20 and val_counts.get(c,0)>=20]
    e=evidence['model_validation'];truth=tables['model_validation','labels'].attack_fine.to_numpy();flag=e['flagged'];correct=e['candidate']==truth
    sweep=[]
    for method in ['score_only','score_margin_supported']:
        supported=np.ones(len(flag),bool) if method=='score_only' else np.isin(e['candidate'],allowed)
        margins=[0.] if method=='score_only' else np.arange(0,51,5)/100
        for score in np.arange(50,100)/100:
            for margin in margins:
                keep=flag&supported&(e['maximum']>=score)&(e['margin']>=margin)
                count=int(keep.sum());precision=float(correct[keep].mean()) if count else None;coverage=float(count/flag.sum())
                sweep.append(dict(method=method,minimum_type_score=float(score),minimum_type_margin=float(margin),named=count,precision=precision,coverage=coverage))
    eligible=[r for r in sweep if r['method']=='score_margin_supported' and r['precision'] is not None and r['precision']>=.95 and r['coverage']>=.5]
    if not eligible:raise RuntimeError('No policy satisfies the declared requirements; keep original reporting')
    best=max(eligible,key=lambda r:(r['coverage'],r['precision'],-r['minimum_type_margin'],-r['minimum_type_score']))
    policy={**reference,'minimum_type_score':best['minimum_type_score'],'minimum_type_margin':best['minimum_type_margin'],'allowed_types':allowed,'minimum_validation_support':20,'minimum_train_support':20,'selection_objective':plan['selection'],'empirical_precision_target':.95,'minimum_alert_type_coverage':.5,'selection_plan_sha256':sha(out/'30_selection_plan.json')}
    validate_policy(policy,run,pipe.class_names);write(out/'type_policy.json',policy)
    selected={part:type_metrics(tables[part,'labels'],evidence[part],policy) for part in ['train','model_validation']}
    write(out/'30_validation_report.json',dict(experiment=30,baseline=errors['model_validation'],selected=selected['model_validation'],train_selected=selected['train'],grid_best=best,excluded_due_to_small_support=[c for c in pipe.class_names if c not in allowed],policy_sha256=sha(out/'type_policy.json'),limitations=['Same source validation is reused; no independent guarantee.','Unknown type remains an attack alarm; no binary detection improvement.','Validation support20 is a conservative project rule, not a statistical guarantee.']))
    write(out/'30_threshold_grid.json',sweep)
    # Policy is now frozen. Existing source_test is a post-selection diagnostic.
    _,test_tables=load_source(data,['train','model_validation','source_test']);labels=test_tables['source_test','labels'];x=test_tables['source_test','inputs'][features]
    e=collect_evidence(pipe,x,.42)
    test=dict(baseline=type_metrics(labels,e,reference),selected=type_metrics(labels,e,policy),scope='Previously exposed NF source-test split; policy frozen before reading this split',used_for_selection=False)
    write(out/'30_source_test_report.json',test)
    fig,axes=plt.subplots(1,2,figsize=(12,4),layout='constrained')
    for method in ['score_only','score_margin_supported']:
        subset=[r for r in sweep if r['method']==method and r['precision'] is not None]
        axes[0].scatter([r['coverage']*100 for r in subset],[r['precision']*100 for r in subset],s=9,alpha=.5,label=method)
    axes[0].scatter(best['coverage']*100,best['precision']*100,c='red',s=45,label='selected');axes[0].axhline(95,ls=':',c='gray');axes[0].set(xlim=(0,100),ylim=(0,100),xlabel='Types issued / attack alarms (%)',ylabel='Exact type correctness among issued names (%)',title='Validation coverage vs correctness');axes[0].legend(fontsize=7)
    p=errors['model_validation']['error_partition'];axes[1].barh(list(p),list(p.values()),color='#52785e');axes[1].set(title='Validation error partition',xlabel='Rows')
    fig.savefig(out/'29_30_results.png',dpi=160);plt.close(fig)
    print(json.dumps(dict(policy=policy,validation=selected['model_validation'],source_test=test['selected']),ensure_ascii=True),flush=True)


def run_farm(run,data,source_data,out):
    if (out/'31_farm_report.json').exists():raise FileExistsError('Farm report already exists')
    torch.set_num_threads(2);spec,pipe,_=load_team(run,'nids');policy=json.loads((out/'type_policy.json').read_text(encoding='utf-8'));validate_policy(policy,run,pipe.class_names)
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    if sha(data/'farm_external.parquet')!=m['file_sha256']:raise ValueError('Changed Farm data')
    d=pd.read_parquet(data/'farm_external.parquet');features=spec['features'];x,valid,audit=prepare_farm_inputs(d)
    scores=np.full(len(d),np.nan);names=np.full(len(d),None,dtype=object);maximum=np.full(len(d),np.nan);margins=np.full(len(d),np.nan)
    for start in range(0,len(d),20000):
        ids=np.flatnonzero(valid.iloc[start:start+20000].to_numpy())+start
        if not len(ids):continue
        e=collect_evidence(pipe,x.iloc[ids],.42);types,_,_=apply_policy(e,policy)
        scores[ids]=e['attack_score'];names[ids]=types;maximum[ids]=e['maximum'];margins[ids]=e['margin']
    old=pd.read_parquet(run/'farm_evaluation/outputs.parquet')
    if not d.row_id.equals(old.row_id) or not np.array_equal(scores,old.attack_score.to_numpy()):raise ValueError('Frozen Farm attack scores changed')
    flag=scores>=.42;named=pd.notna(names);truth=d.target_binary.to_numpy(int)
    grouped=[]
    for field in ['scenario_label','month','capture_id']:
        for key,index in d.groupby(field).groups.items():
            ids=np.array(list(index));ys=truth[ids];pred=flag[ids];a=ys==1;n=ys==0
            grouped.append(dict(grouping=field,group=str(key),rows=len(ids),attack_recall=float(pred[a].mean()) if a.any() else None,far=float(pred[n].mean()) if n.any() else None,types_named=int(named[ids].sum()),typed_fraction_among_alerts=float(named[ids].sum()/pred.sum()) if pred.any() else None))
    _,source=load_source(source_data,['train']);train=source['train','inputs'][features];shifts=[]
    for feature in features:
        if feature=='PROTOCOL':continue
        t=pd.to_numeric(train[feature]).to_numpy(float);f=pd.to_numeric(x[feature]).to_numpy(float);outside=(f<t.min())|(f>t.max());miss=flag==False
        shifts.append(dict(feature=feature,train_min=float(t.min()),train_median=float(np.median(t)),train_p99=float(np.quantile(t,.99)),train_max=float(t.max()),farm_median=float(np.median(f)),farm_p99=float(np.quantile(f,.99)),outside_train_range_pct=float(outside.mean()*100),outside_train_range_among_missed_pct=float(outside[miss].mean()*100)))
    protocols=[]
    for (scenario,protocol),index in d.groupby(['scenario_label','PROTOCOL']).groups.items():
        ids=np.array(list(index));protocols.append(dict(scenario=str(scenario),protocol=str(protocol),flows=len(ids),flagged=int(flag[ids].sum())))
    report=dict(experiment=31,scope='Farm diagnostic only; no training or policy selection',rows=len(d),captures=int(d.capture_id.nunique()),binary=metrics(list(zip(truth.tolist(),flag.tolist()))),binary_scores_bitwise_identical=True,type_alarms=int(flag.sum()),types_named=int(named.sum()),type_unknown=int((flag&~named).sum()),type_coverage_among_alerts=float(named.sum()/flag.sum()),predicted_type_counts=pd.Series(names,dtype='object').value_counts().to_dict(),type_accuracy=None,type_accuracy_reason='Farm has capture-scenario labels, not verified NF nine-type per-flow truth',input_adapter=audit,source_data_sha256=m['file_sha256'],policy_sha256=sha(out/'type_policy.json'),group_metrics=grouped,feature_shifts=shifts,scenario_protocol_flows=protocols,limitations=['Feature distribution differences are observed associations, not proven causes.','NF and Farm exporter direction/flow-splitting equivalence remains unverified.','Scenario labels may include background flows; these metrics are not verified flow-level attack detection.','Type abstention cannot recover stage1 false negatives.'])
    write(out/'31_farm_report.json',report)
    pd.DataFrame(dict(row_id=d.row_id,attack_score=scores,attack_type=names,type_max_score=maximum,type_margin=margins)).to_parquet(out/'31_farm_outputs.parquet',index=False)
    scenarios=[r for r in grouped if r['grouping']=='scenario_label' and r['attack_recall'] is not None]
    fig,axes=plt.subplots(1,2,figsize=(12,4),layout='constrained')
    axes[0].barh([r['group'] for r in scenarios],[r['attack_recall']*100 for r in scenarios],color='#52785e');axes[0].set(xlim=(0,100),xlabel='Flagged as attack (%)',title='Farm capture-scenario labels')
    top=sorted(shifts,key=lambda r:r['outside_train_range_pct'],reverse=True)[:6]
    axes[1].barh([r['feature'] for r in top],[r['outside_train_range_pct'] for r in top],color='#8ba6bb');axes[1].set(xlim=(0,100),xlabel='Outside observed NF train min/max (%)',title='Observed input range differences')
    fig.savefig(out/'31_farm_results.png',dpi=160);plt.close(fig)
    print(json.dumps(dict(binary=report['binary'],type_coverage=report['type_coverage_among_alerts'],top_range_shifts=top,scenario_metrics=scenarios),ensure_ascii=True),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['source','farm']);p.add_argument('--run',type=Path,required=True);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-data',type=Path);a=p.parse_args()
    if a.stage=='source':run_source(a.run,a.data,a.out)
    else:run_farm(a.run,a.data,a.source_data,a.out)
