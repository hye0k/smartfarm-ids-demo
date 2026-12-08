"""Model-independent IDS output fusion. One final binary verdict, no OR decision.

python -m backend.output_fusion select --nids N.json --hids H.json --truth T.json --out policy.json
python -m backend.output_fusion test --nids N.json --hids H.json --truth T.json --policy policy.json --out result.json
"""
from pathlib import Path
import argparse,hashlib,json,math
from COMMON.backend.contract_runtime import validate


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def check_batch(batch):
    validate('ids_output',batch)
    ids=[r['event_id'] for r in batch['records']]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate event ID')
    if batch['system_sha256']=='0'*64:raise ValueError('Replace placeholder system fingerprint')
    if any(r['status']=='ok' and not math.isfinite(r['attack_score']) for r in batch['records']):
        raise ValueError('Non-finite score')
    return {r['event_id']:r for r in batch['records']}


def paired(nids,hids,truth,split):
    n=check_batch(nids);h=check_batch(hids)
    if nids['modality']!='nids' or hids['modality']!='hids':raise ValueError('Wrong modality')
    if any(x['split']!=split for x in [nids,hids,truth]):raise ValueError('Wrong evaluation split')
    if len({x['evaluation_id'] for x in [nids,hids,truth]})!=1:raise ValueError('Evaluation identity mismatch')
    rows=truth['records'];ids=[r['event_id'] for r in rows]
    if not rows or len(ids)!=len(set(ids)) or set(ids)!=set(n) or set(ids)!=set(h):
        raise ValueError('Exact paired coverage required; report missing input explicitly')
    if not truth.get('pairing_reference'):raise ValueError('Pairing provenance required')
    for r in rows:
        if type(r['y_true']) is not int or r['y_true'] not in [0,1]:raise ValueError('Binary truth required')
        if r['nids_observation_id']!=n[r['event_id']]['observation_id'] or r['hids_observation_id']!=h[r['event_id']]['observation_id']:
            raise ValueError('Observation linkage mismatch')
    return [(r,n[r['event_id']],h[r['event_id']]) for r in rows]


def final_result(n,h,weight,threshold):
    if not 0<=weight<=1 or not 0<=threshold<=1:raise ValueError('Invalid weight/threshold')
    if n['event_id']!=h['event_id']:raise ValueError('Cross-event fusion forbidden')
    base={'event_id':n['event_id'],'final_label':'insufficient_evidence','attack_detected':None,
          'combined_score':None,'weights':{'nids':weight,'hids':1-weight},'threshold':threshold}
    if n['status']!='ok' or h['status']!='ok':return base
    if any(not isinstance(r['attack_score'],(int,float)) or not math.isfinite(r['attack_score']) or not 0<=r['attack_score']<=1 for r in [n,h]):
        raise ValueError('Invalid branch score')
    score=weight*n['attack_score']+(1-weight)*h['attack_score']
    return dict(base,combined_score=score,attack_detected=score>=threshold,
                final_label='attack_suspected' if score>=threshold else 'no_attack_alarm')


def metrics(rows):
    # rows = (truth, bool or None); show abstention coverage, never fill with Normal.
    scored=[(y,p) for y,p in rows if p is not None]
    tp=sum(y==1 and p for y,p in scored);tn=sum(y==0 and not p for y,p in scored)
    fp=sum(y==0 and p for y,p in scored);fn=sum(y==1 and not p for y,p in scored)
    f1=lambda a,b,c:2*a/(2*a+b+c) if 2*a+b+c else 0.
    normal_total=sum(y==0 for y,p in rows);attack_total=sum(y==1 for y,p in rows)
    return {'total':len(rows),'scored':len(scored),'abstained':len(rows)-len(scored),
            'coverage':len(scored)/len(rows) if rows else 0.,
            'macro_f1_scored':(f1(tp,fp,fn)+f1(tn,fp,fn))/2 if scored else None,
            'far_scored':fp/(fp+tn) if fp+tn else None,
            'attack_recall_scored':tp/(tp+fn) if tp+fn else None,
            'normal_support_total':normal_total,'attack_support_total':attack_total,
            'normal_abstained':normal_total-tn-fp,'attack_abstained':attack_total-tp-fn,
            'normal_coverage':(tn+fp)/normal_total if normal_total else None,
            'attack_coverage':(tp+fn)/attack_total if attack_total else None,
            'confusion_scored':{'tp':tp,'tn':tn,'fp':fp,'fn':fn}}


def evaluation_specification(value):
    if value is None:raise ValueError('Explicit evaluation specification and individual thresholds required; no implicit 0.5')
    validate('fusion_evaluation_spec',value)
    return json.loads(json.dumps(value,allow_nan=False))


def baseline_comparison(rows,thresholds,common_only=False):
    if common_only:rows=[row for row in rows if row[1]['status']==row[2]['status']=='ok']
    return {branch:metrics([(r['y_true'],p['attack_score']>=thresholds[branch] if p['status']=='ok' else None)
                           for r,n,h in rows for p in [n if branch=='nids' else h]]) for branch in ['nids','hids']}


def operating_goal(selected,reference,tolerance):
    if any(m.get(k) is None for m in [selected,reference] for k in ['far_scored','attack_recall_scored']):return None
    return (selected['far_scored']<reference['far_scored']-1e-12 and
            selected['attack_recall_scored']>=reference['attack_recall_scored']-tolerance-1e-12)


def select(nids,hids,truth,evaluation_spec=None):
    spec=evaluation_specification(evaluation_spec if evaluation_spec is not None else truth.get('evaluation_spec'))
    rows=paired(nids,hids,truth,'fusion_validation')
    valid=[r for r,n,h in rows if n['status']==h['status']=='ok']
    if {r['y_true'] for r in valid}!={0,1}:raise ValueError('Both binary classes required among scored validation pairs')
    coverage=len(valid)/len(rows)
    if coverage<spec['minimum_common_coverage']:raise ValueError('Common input coverage below the predeclared minimum')
    baseline=baseline_comparison(rows,spec['individual_thresholds'],common_only=True)
    reference=baseline[spec['reference_modality']]
    recall_floor=max(0.,reference['attack_recall_scored']-spec['recall_drop_tolerance'])
    trials=[]
    # Include each declared standalone cutoff, so the unchanged reference remains a candidate.
    thresholds=sorted(set([.3,.5,.7,*spec['individual_thresholds'].values()]))
    for w in [0.,.25,.5,.75,1.]:
        for t in thresholds:
            m=metrics([(r['y_true'],final_result(n,h,w,t)['attack_detected']) for r,n,h in rows])
            trials.append({'weight_nids':w,'threshold':t,'metrics':m,
                           'satisfies_recall_constraint':m['attack_recall_scored']>=recall_floor-1e-12})
    eligible=[c for c in trials if c['satisfies_recall_constraint']]
    if not eligible:raise ValueError('No candidate satisfies the declared recall constraint; do not silently relax it')
    best=min(eligible,key=lambda c:(c['metrics']['far_scored'],-c['metrics']['attack_recall_scored'],
              -c['metrics']['macro_f1_scored'],abs(c['weight_nids']-.5),abs(c['threshold']-.5)))
    improvement=operating_goal(best['metrics'],reference,spec['recall_drop_tolerance'])
    return {'contract_version':'output-fusion-v1','evaluation_id':truth['evaluation_id'],
            'nids_system_sha256':nids['system_sha256'],'hids_system_sha256':hids['system_sha256'],
            'weight_nids':best['weight_nids'],'threshold':best['threshold'],
            'selection_split':'fusion_validation','validation_event_ids':sorted(r['event_id'] for r,n,h in rows),
            'selection_data_sha256':digest([nids,hids,truth]),'candidates':trials,
            'selection_rule_version':'far-at-reference-recall-v1','evaluation_spec':spec,
            'evaluation_spec_sha256':digest(spec),'reference_metrics_common':reference,
            'individual_baselines_common':baseline,'validation_recall_floor':recall_floor,
            'common_coverage':coverage,'validation_operating_goal_met':improvement,
            'uses_both_modalities':0<best['weight_nids']<1,
            'weighted_fusion_improvement_supported':bool(improvement and 0<best['weight_nids']<1),
            'score_semantics':'uncalibrated_weighted_attack_score','test_used_for_selection':False}


def evaluate(nids,hids,truth,policy):
    rows=paired(nids,hids,truth,'test')
    if policy.get('contract_version')!='output-fusion-v1' or policy.get('selection_split')!='fusion_validation' or policy.get('test_used_for_selection') is not False:
        raise ValueError('Frozen validation policy required')
    spec=evaluation_specification(policy.get('evaluation_spec'))
    if policy.get('selection_rule_version')!='far-at-reference-recall-v1' or policy.get('evaluation_spec_sha256')!=digest(spec):
        raise ValueError('Frozen evaluation specification changed or legacy policy requires validation reselection')
    if any([policy['evaluation_id']!=truth['evaluation_id'],policy['nids_system_sha256']!=nids['system_sha256'],policy['hids_system_sha256']!=hids['system_sha256']]):
        raise ValueError('Frozen system/evaluation mismatch')
    if set(policy['validation_event_ids'])&{r['event_id'] for r,n,h in rows}:raise ValueError('Validation/test event overlap')
    out=[dict(final_result(n,h,policy['weight_nids'],policy['threshold']),evidence={'nids':n,'hids':h}) for r,n,h in rows]
    # OR is an offline baseline only, never a second final verdict.
    preds={'selected':[(r['y_true'],f['attack_detected']) for (r,n,h),f in zip(rows,out)],
           'equal_weight':[(r['y_true'],final_result(n,h,.5,.5)['attack_detected']) for r,n,h in rows],
           'or_reference':[(r['y_true'],None if n['status']!=h['status'] or n['status']!='ok' else n['attack_score']>=spec['individual_thresholds']['nids'] or h['attack_score']>=spec['individual_thresholds']['hids']) for r,n,h in rows]}
    for branch,i in [('nids',1),('hids',2)]:
        preds[branch]=[(row[0]['y_true'],row[i]['attack_score']>=spec['individual_thresholds'][branch] if row[i]['status']=='ok' else None) for row in rows]
    common_ids={r['event_id'] for r,n,h in rows if n['status']==h['status']=='ok'}
    common_comparison={k:metrics([v for v,row in zip(values,rows) if row[0]['event_id'] in common_ids]) for k,values in preds.items()}
    goal=operating_goal(common_comparison['selected'],common_comparison[spec['reference_modality']],spec['recall_drop_tolerance'])
    coverage=len(common_ids)/len(rows)
    return {'contract_version':'output-fusion-v1','evaluation_id':truth['evaluation_id'],
            'policy_sha256':digest(policy),'final_results':out,
            'comparison':{k:metrics(v) for k,v in preds.items()},
            'comparison_common_coverage':common_comparison,
            'individual_thresholds':spec['individual_thresholds'],'reference_modality':spec['reference_modality'],
            'common_coverage':{'total':len(rows),'scored':len(common_ids),'coverage':coverage},
            'coverage_requirement_met':coverage>=spec['minimum_common_coverage'],
            'operating_goal_met_on_common_test':goal,
            'weighted_fusion_improvement_supported':bool(goal and coverage>=spec['minimum_common_coverage'] and 0<policy['weight_nids']<1),
            'limitations':['Scores are not calibrated incident probabilities','Pair provenance is supplied and must be reviewed','No fault diagnosis or final attack-type mapping is inferred']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['select','test'])
    for key in ['nids','hids','truth','out']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--policy',type=Path);a=p.parse_args()
    n,h,t=map(load,[a.nids,a.hids,a.truth])
    if a.stage=='test' and not a.policy:p.error('--policy required for test')
    result=select(n,h,t) if a.stage=='select' else evaluate(n,h,t,load(a.policy))
    with a.out.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('Saved '+str(a.out)+'; no model training or real attack execution')


if __name__=='__main__':main()
