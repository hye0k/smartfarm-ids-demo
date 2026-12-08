"""Reference validation and fusion. No model inference or simulated attacks here."""
from pathlib import Path
from datetime import datetime
import json, math
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]

def validate(name, payload):
    schema = json.loads((ROOT/'COMMON/contracts'/f'{name}.schema.json').read_text(encoding='utf-8'))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)
    def finite(value):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError('Non-finite JSON number')
        if isinstance(value, dict):
            for v in value.values(): finite(v)
        if isinstance(value, list):
            for v in value: finite(v)
    finite(payload)
    if name == 'observation':
        start = datetime.fromisoformat(payload['window_start'].replace('Z', '+00:00'))
        end = datetime.fromisoformat(payload['window_end'].replace('Z', '+00:00'))
        if end < start: raise ValueError('Reversed observation window')
        for key in payload['features']:
            if key.lower() in {'label', 'attack', 'target', 'target_binary', 'scenario_id', 'scenario_label'} or key.startswith(('fault_code', 'true_temp', 'sensor_true_dev')):
                raise ValueError('Forbidden target-derived feature')
    if name == 'prediction' and payload['status'] == 'ok':
        scores = payload['class_probabilities']
        normal = payload['normal_label']
        if normal not in scores: raise ValueError('Normal class missing')
        if abs(sum(scores.values())-1) > 1e-6: raise ValueError('Scores must sum to one')
        label = payload['predicted_label']
        if label not in scores or scores[label] != max(scores.values()):
            raise ValueError('Prediction must be an argmax class')
        if payload['attack_detected'] != (label != normal):
            raise ValueError('Attack decision inconsistent with multiclass label')
        if abs(payload['attack_score']-(1-scores[normal])) > 1e-6:
            raise ValueError('Attack score must equal 1-P(Normal)')
        if payload['modality'] == 'nids' and payload['fault_detected'] is not None:
            raise ValueError('NIDS does not provide fault evidence')
        if (payload['fault_detected'] is None) != (payload['fault_score'] is None):
            raise ValueError('Fault score and decision must be available together')
    if name == 'model_manifest':
        if payload['normal_label'] not in payload['class_order']:
            raise ValueError('Missing Normal class')
        if payload['fault_supported'] and not payload['fault_validation_reference']:
            raise ValueError('Fault validation evidence required')
    if name == 'report':
        if payload['failed_events'] > payload['processed_events']:
            raise ValueError('Failed events exceed processed events')
        if payload['mode'] == 'mock' and payload['metrics'] is not None:
            raise ValueError('Mock fixture is not performance evidence')
    return payload

def state_for(attack, fault):
    if attack is True:
        return 'attack_and_fault_suspected' if fault is True else ('attack_suspected' if fault is False else 'attack_suspected_fault_unknown')
    if fault is True:
        return 'fault_suspected' if attack is False else 'fault_suspected_attack_unknown'
    if attack is False and fault is False: return 'normal_candidate'
    return 'insufficient_evidence'

def fuse(predictions, linkage):
    if not predictions: raise ValueError('At least one branch result required')
    if linkage not in {'same_event','scenario_composition','unpaired'}:
        raise ValueError('Unknown linkage')
    for p in predictions: validate('prediction', p)
    first = predictions[0]
    if any((p['run_id'],p['event_id']) != (first['run_id'],first['event_id']) for p in predictions):
        raise ValueError('Cross-event fusion forbidden')
    if len({p['modality'] for p in predictions}) != len(predictions):
        raise ValueError('Pass one ensembled result per modality')
    valid = [p for p in predictions if p['status'] == 'ok']
    limitations = []
    if linkage == 'unpaired':
        attack = fault = None
        limitations.append('Unpaired records displayed separately; no joint state inferred')
    else:
        attack = True if any(p['attack_detected'] is True for p in valid) else (False if len(valid)==2 else None)
        fault_values = [p['fault_detected'] for p in valid if p['modality']=='hids' and p['fault_detected'] is not None]
        fault = fault_values[0] if fault_values else None
    if linkage == 'scenario_composition': limitations.append('Composed demo; not matched real-event evaluation')
    if len(valid)<2: limitations.append('Missing or failed branch; incomplete coverage')
    if fault is None: limitations.append('Fault evidence unavailable')
    attack_types = {(p['label_namespace'],p['predicted_label']) for p in valid if p['attack_detected']}
    result = dict(contract_version='0.1.0',run_id=first['run_id'],event_id=first['event_id'],
        policy_version='or-v1',linkage=linkage,
        integration_scope={'same_event':'same_event_evidence','scenario_composition':'composed_demo','unpaired':'separate_results_only'}[linkage],
        fused=linkage!='unpaired',state=state_for(attack,fault),attack_detected=attack,fault_detected=fault,
        type_disagreement=len(attack_types)>1,branch_predictions=predictions,limitations=limitations)
    return validate('fusion',result)

def soft_vote(first, second, class_order):
    """Return only scores; adapter constructs/validates the full ensemble record."""
    for p in [first,second]: validate('prediction',p)
    keys = ['run_id','event_id','observation_id','modality','feature_profile_id','label_namespace','normal_label','score_semantics']
    if any(first[k]!=second[k] for k in keys): raise ValueError('Incompatible ensemble members')
    if any(p['status']!='ok' for p in [first,second]): raise ValueError('Use explicit degraded adapter for failed members')
    if first['algorithm']==second['algorithm']: raise ValueError('Choose two different algorithms')
    if len(set(class_order))!=len(class_order) or set(first['class_probabilities'])!=set(class_order) or set(second['class_probabilities'])!=set(class_order):
        raise ValueError('Class order mismatch')
    scores = {k:(first['class_probabilities'][k]+second['class_probabilities'][k])/2 for k in class_order}
    return {'predicted_label':max(class_order,key=lambda k:scores[k]),'class_probabilities':scores}
