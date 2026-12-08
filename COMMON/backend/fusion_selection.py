"""Bounded raw-score selection on explicitly paired validation records only.

No dataset joining, calibration fitting, model fitting or test evaluation.
The pairing reference must describe a human-reviewed alignment procedure.
"""
import math
from COMMON.backend.weighted_fusion import validate_policy


def metrics(y, predicted):
    tn=sum(a==0 and not p for a,p in zip(y,predicted))
    fp=sum(a==0 and p for a,p in zip(y,predicted))
    fn=sum(a==1 and not p for a,p in zip(y,predicted))
    tp=sum(a==1 and p for a,p in zip(y,predicted))
    f1=lambda correct:2*correct/(2*correct+fp+fn) if 2*correct+fp+fn else 0.
    return dict(TN=tn,FP=fp,FN=fn,TP=tp,binary_macro_f1=(f1(tn)+f1(tp))/2,
                far=fp/(tn+fp) if tn+fp else None,
                attack_recall=tp/(tp+fn) if tp+fn else None,
                normal_support=tn+fp,attack_support=tp+fn)


def select_policy(rows, provenance, model_references):
    if provenance.get('split')!='validation' or provenance.get('pairing_verified') is not True:
        raise ValueError('Only reviewed paired validation is accepted')
    if provenance.get('kind') not in {'real_paired','synthetic_fixture'} or not provenance.get('pairing_reference'):
        raise ValueError('Explicit data kind and pairing review reference required')
    if not rows:raise ValueError('No paired observations')
    seen={k:set() for k in ['pair_id','nids_observation_id','hids_observation_id']}
    for row in rows:
        if row.get('split')!='validation':raise ValueError('Mixed/non-validation partitions forbidden')
        for key,values in seen.items():
            value=row[key]
            if not isinstance(value,str) or not value or value in values:
                raise ValueError('Missing/repeated observation: '+key)
            values.add(value)
        if type(row['target_binary']) is not int or row['target_binary'] not in [0,1]:
            raise ValueError('Expected binary target')
        for key in ['nids_score','hids_score']:
            value=row[key]
            if type(value) not in [int,float] or not math.isfinite(value) or not 0<=value<=1:
                raise ValueError('Invalid attack score')
        for key in ['nids_attack_detected','hids_attack_detected']:
            if type(row[key]) is not bool:raise ValueError('Original branch decisions required')
    y=[r['target_binary'] for r in rows]
    if set(y)!={0,1}:raise ValueError('Both normal and attack support required for selection')
    trials=[]
    for wn in [0.,.25,.5,.75,1.]:
        for threshold in [.3,.5,.7]:
            pred=[wn*r['nids_score']+(1-wn)*r['hids_score']>=threshold for r in rows]
            trials.append(dict(nids_weight=wn,hids_weight=1-wn,threshold=threshold,**metrics(y,pred)))
    best=min(trials,key=lambda r:(-r['binary_macro_f1'],r['far'],-r['attack_recall'],
                                  abs(r['nids_weight']-.5),abs(r['threshold']-.5),r['nids_weight'],r['threshold']))
    real=provenance['kind']=='real_paired'
    policy=dict(policy_id='paired-validation-raw-score-selection' if real else 'synthetic-selection-demo',
        status='validation_selected_not_tested' if real else 'demo_only',
        weights=dict(nids=best['nids_weight'],hids=best['hids_weight']),threshold=best['threshold'],
        score_transform='identity_uncalibrated',selection_reference=provenance['pairing_reference'] if real else None,
        model_references=model_references if real else None)
    validate_policy(policy)
    baselines={k:metrics(y,p) for k,p in {
        'nids_original_argmax':[r['nids_attack_detected'] for r in rows],
        'hids_original_argmax':[r['hids_attack_detected'] for r in rows],
        'or_original_decisions':[r['nids_attack_detected'] or r['hids_attack_detected'] for r in rows],
        'equal_weight_threshold_0_5':[(r['nids_score']+r['hids_score'])/2>=.5 for r in rows]}.items()}
    return dict(scope=provenance['kind'],split='validation',rows=len(rows),policy=policy,
        selection_rule='max binary Macro-F1, min FAR, max attack recall, closest equal weights/threshold 0.5',
        selected=best,baselines=baselines,trials=trials,calibration_fitted=False,test_used=False,
        selection_manifest={key:[r[key] for r in rows] for key in seen},
        held_out_performance_established=False,
        limitations=['Weights and threshold selected on these records; results are optimistic development estimates',
                     'Raw 1-P(Normal) scores are uncalibrated; branch decisions use original argmax',
                     'Pairing provenance is caller-reviewed, not proven by matching labels or IDs',
                     'Synthetic fixtures demonstrate software only, never detection performance'])
