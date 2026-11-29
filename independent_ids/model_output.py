"""Turn binary or explicitly declared multiclass probabilities into IDS evidence."""
import json
from pathlib import Path
import numpy as np


def model_output(pipe, frame, run):
    run = Path(run)
    p = np.asarray(pipe.predict_proba(frame), dtype=float)
    order = list(pipe.classes_)
    if p.shape != (len(frame), len(order)) or not np.isfinite(p).all() or (p < 0).any() or (p > 1).any() or not np.allclose(p.sum(1), 1, atol=1e-5):
        raise ValueError('Invalid model probabilities')
    declaration = run / 'class_mapping.json'
    if not declaration.exists():
        if set(order) != {0, 1}:
            raise ValueError('Multiclass model requires class_mapping.json')
        return p[:, order.index(1)], [None] * len(frame)
    config = json.loads(declaration.read_text(encoding='utf-8'))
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
