"""Turn binary or explicitly declared multiclass probabilities into IDS evidence."""
import json
import hashlib
from pathlib import Path
import numpy as np


def verify_runtime_sources(provenance):
    """Optional new-release source fingerprints, independent of checkout line endings."""
    root=Path(__file__).resolve().parents[3]
    for relative,wanted in provenance.get('runtime_source_text_sha256',{}).items():
        source=(root/relative).resolve()
        if not source.is_relative_to(root) or not source.is_file():raise ValueError('Invalid runtime source path')
        actual=hashlib.sha256(source.read_text(encoding='utf-8').encode('utf-8')).hexdigest()
        if actual!=wanted:raise ValueError('Changed inference source: '+relative)


def model_output(pipe, frame, run):
    run = Path(run)
    declaration = run / 'class_mapping.json'
    config = json.loads(declaration.read_text(encoding='utf-8')) if declaration.exists() else None
    if config and config.get('output_mode') == 'two_stage_frozen_binary_v1':
        names=config['classes']
        if names[0]!='Normal' or len(names)!=len(set(names)) or list(pipe.classes_)!=list(range(len(names))):
            raise ValueError('Invalid two-stage class declaration')
        policy=json.loads((run/'individual_decision_policy.json').read_text(encoding='utf-8'))
        threshold=policy['threshold']
        if isinstance(threshold,bool) or not isinstance(threshold,(int,float)) or not np.isfinite(threshold) or not 0<=threshold<=1:
            raise ValueError('Invalid decision threshold')
        scores,types=pipe.predict_attack_evidence(frame,threshold)
        scores=np.asarray(scores,dtype=float)
        if scores.shape!=(len(frame),) or len(types)!=len(frame) or not np.isfinite(scores).all() or (scores<0).any() or (scores>1).any():
            raise ValueError('Invalid two-stage output')
        if any((t is not None if s<threshold else t not in names[1:]) for s,t in zip(scores,types)):
            raise ValueError('Invalid gated attack type')
        return scores,types
    p = np.asarray(pipe.predict_proba(frame), dtype=float)
    order = list(pipe.classes_)
    if p.shape != (len(frame), len(order)) or not np.isfinite(p).all() or (p < 0).any() or (p > 1).any() or not np.allclose(p.sum(1), 1, atol=1e-5):
        raise ValueError('Invalid model probabilities')
    if not declaration.exists():
        if set(order) != {0, 1}:
            raise ValueError('Multiclass model requires class_mapping.json')
        return p[:, order.index(1)], [None] * len(frame)
    names = config['classes']
    if order != list(range(len(names))) or len(set(names)) != len(names) or names[0] != 'Normal':
        raise ValueError('Invalid class declaration')
    policy = json.loads((run / 'individual_decision_policy.json').read_text(encoding='utf-8'))
    threshold = policy['threshold']
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not 0 <= threshold <= 1:
        raise ValueError('Invalid decision threshold')
    # Bound floating-point rounding only, after validating the full distribution.
    scores = np.clip(p[:, 1:].sum(1), 0., 1.)
    candidates = p[:, 1:].argmax(1) + 1
    types = [names[k] if s >= threshold else None for k, s in zip(candidates, scores)]
    return scores, types
