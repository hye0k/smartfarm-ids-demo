"""Opt-in weighted binary-score fusion. Existing OR-v1 stays unchanged.

This is a research prototype, not a calibrated incident probability or a
replacement for each branch's argmax/type decision. No model fitting here.
"""
import math
from COMMON.backend.contract_runtime import validate


def validate_policy(policy):
    validate('weighted_fusion_policy', policy)
    weights = policy['weights']
    if not math.isclose(sum(weights.values()), 1., abs_tol=1e-9, rel_tol=0.):
        raise ValueError('Weights must sum to one')
    if policy['status'] == 'validation_selected_not_tested':
        if not policy['selection_reference'] or not policy['model_references']:
            raise ValueError('Selected policy needs selection evidence and locked models')
    return policy


def weighted_fuse(predictions, linkage, policy, pairing=None):
    """Require both valid branches; never treat missing data as normal.

    pairing is a caller-reviewed provenance record, not an inferred match.
    Its IDs must match both observations. An arbitrary matching event_id
    alone is insufficient. A composed demo needs no real-pair assertion.
    """
    validate_policy(policy)
    if not predictions:
        raise ValueError('At least one branch result required')
    if linkage not in {'same_event', 'scenario_composition', 'unpaired'}:
        raise ValueError('Unknown linkage')
    for prediction in predictions:
        validate('prediction', prediction)
    first = predictions[0]
    if any((p['run_id'], p['event_id']) != (first['run_id'], first['event_id']) for p in predictions):
        raise ValueError('Cross-event fusion forbidden')
    branches = {p['modality']: p for p in predictions}
    if len(branches) != len(predictions):
        raise ValueError('Pass one final result per modality')
    valid = {k:p for k,p in branches.items() if p['status'] == 'ok'}
    disagreement = (valid['nids']['attack_detected'] != valid['hids']['attack_detected']) if len(valid) == 2 else None
    result = dict(contract_version='0.2.0-experimental', policy_version='weighted-binary-v1',
        policy_id=policy['policy_id'], policy_status=policy['status'],
        run_id=first['run_id'], event_id=first['event_id'], linkage=linkage,
        status='abstained', abstention_reason=None, attack_detected=None, combined_score=None,
        weights=policy['weights'].copy(), threshold=policy['threshold'],
        score_semantics='experimental_uncalibrated_weighted_attack_score',
        binary_disagreement=disagreement, branch_predictions=predictions,
        pairing_reference=None, selection_reference=policy['selection_reference'],
        limitations=['Experimental score; not a calibrated real-world incident probability',
                     'Attack type decisions remain separate by branch/namespace',
                     'No fault diagnosis is inferred'])
    reason = None
    if linkage == 'unpaired':
        reason = 'unpaired_records'
    elif len(valid) != 2:
        reason = 'missing_or_failed_branch'
    elif linkage == 'same_event':
        expected = {k:p['observation_id'] for k,p in valid.items()}
        if not (pairing and pairing.get('verified') is True and
                pairing.get('verification_reference') and
                pairing.get('event_id') == first['event_id'] and
                pairing.get('observation_ids') == expected):
            reason = 'pairing_not_verified'
        else:
            result['pairing_reference'] = pairing['verification_reference']
    elif policy['status'] != 'demo_only':
        reason = 'selected_policy_requires_real_pair'
    if reason is None and policy['model_references']:
        for modality, prediction in valid.items():
            reference = policy['model_references'][modality]
            if any(prediction[k] != reference[k] for k in ['model_id','model_sha256']):
                reason = 'model_reference_mismatch'
    if reason is not None:
        result['abstention_reason'] = reason
        result['limitations'].append('Both branch results are retained; abstention is not a normal verdict')
    else:
        score = sum(policy['weights'][k] * valid[k]['attack_score'] for k in ['nids','hids'])
        result.update(status='scored', attack_detected=score >= policy['threshold'], combined_score=score)
    if linkage == 'scenario_composition':
        result['limitations'].append('FICTIONAL COMPOSITION: not matched real-event evaluation')
    if policy['status'] == 'demo_only':
        result['limitations'].append('Demo weights/threshold were not selected from paired validation')
    return validate('weighted_fusion', result)
