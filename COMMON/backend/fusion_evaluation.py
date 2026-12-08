"""Evaluate a previously selected policy; no search or refitting on test rows."""
import math
from COMMON.backend.fusion_selection import metrics
from COMMON.backend.weighted_fusion import validate_policy


def evaluate_frozen_policy(rows, provenance, model_references, selection):
    policy=validate_policy(selection['policy'])
    kind=provenance.get('kind')
    if provenance.get('split')!='test' or provenance.get('pairing_verified') is not True:
        raise ValueError('Reviewed paired test data required')
    if not provenance.get('pairing_reference') or not provenance.get('split_review_reference'):
        raise ValueError('Pairing and train/validation/test group-split review references required')
    if kind not in {'real_paired','synthetic_fixture'} or kind!=selection.get('scope'):
        raise ValueError('Do not mix real and synthetic evaluation scopes')
    if selection.get('split')!='validation' or selection.get('test_used') is not False:
        raise ValueError('Policy must have been selected on validation only')
    if kind=='real_paired':
        if policy['status']!='validation_selected_not_tested' or model_references!=policy['model_references']:
            raise ValueError('Selected policy and exact branch model references required')
    elif policy['status']!='demo_only':
        raise ValueError('Fixtures must remain demo_only')
    manifest=selection.get('selection_manifest')
    keys=['pair_id','nids_observation_id','hids_observation_id']
    if not manifest or any(not manifest.get(k) for k in keys):
        raise ValueError('Selection observation manifest missing; rerun validation selection')
    if not rows:
        raise ValueError('Empty test input')
    seen={k:set() for k in keys}
    prior={k:set(manifest[k]) for k in keys}
    for row in rows:
        if row.get('split')!='test':
            raise ValueError('Mixed or non-test rows forbidden')
        for key in keys:
            value=row.get(key)
            if not isinstance(value,str) or not value or value in seen[key] or value in prior[key]:
                raise ValueError('Missing, duplicated, or validation-overlapping ID: '+key)
            seen[key].add(value)
        if type(row.get('target_binary')) is not int or row['target_binary'] not in [0,1]:
            raise ValueError('Binary ground truth required')
        for key in ['nids_score','hids_score']:
            value=row.get(key)
            if type(value) not in [int,float] or not math.isfinite(value) or not 0<=value<=1:
                raise ValueError('Both valid attack scores required; missing is not zero')
        if any(type(row.get(k)) is not bool for k in ['nids_attack_detected','hids_attack_detected']):
            raise ValueError('Original branch decisions required')
    y=[r['target_binary'] for r in rows]
    wn=policy['weights']['nids'];wh=policy['weights']['hids'];threshold=policy['threshold']
    predicted=[wn*r['nids_score']+wh*r['hids_score']>=threshold for r in rows]
    comparisons={
        'nids_original_argmax':[r['nids_attack_detected'] for r in rows],
        'hids_original_argmax':[r['hids_attack_detected'] for r in rows],
        'or_original_decisions':[r['nids_attack_detected'] or r['hids_attack_detected'] for r in rows],
        'equal_weight_threshold_0_5':[(r['nids_score']+r['hids_score'])/2>=.5 for r in rows],
        'frozen_weighted_policy':predicted}
    conflicts=[i for i,r in enumerate(rows) if r['nids_attack_detected']!=r['hids_attack_detected']]
    return dict(scope=kind,split='test',rows=len(rows),policy=policy,
        policy_reselected=False,calibration_fitted=False,
        held_out_performance_established=kind=='real_paired',
        pairing_reference=provenance['pairing_reference'],
        split_review_reference=provenance['split_review_reference'],
        metrics={name:metrics(y,p) for name,p in comparisons.items()},
        disagreement=dict(rows=len(conflicts),share=len(conflicts)/len(rows),
            weighted_metrics=metrics([y[i] for i in conflicts],[predicted[i] for i in conflicts]) if conflicts else None),
        limitations=['Only complete paired rows are evaluated; this is not overall input coverage or abstention rate',
            'Missing/failed/unpaired inputs must be counted separately by the runtime',
            'ID checks do not prove host/time/run independence; the supplied split review must verify it',
            'Raw weighted scores are uncalibrated, and attack types remain separate',
            'Synthetic fixture metrics test software only and never establish detection performance'])
