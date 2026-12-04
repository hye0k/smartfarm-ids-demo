"""Build explicit MOCK outputs for import/report checks. No model or dataset used."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.parallel_observation import channel, report, validate_report


def make_channel(modality, score=.8, status='ok'):
    fingerprint = ('a' if modality == 'nids' else 'b') * 64
    batch = {'contract_version': 'output-fusion-v1', 'evaluation_id': 'MOCK:' + modality,
             'split': 'demo', 'modality': modality, 'system_sha256': fingerprint,
             'records': [{'event_id': 'MOCK:' + modality + ':1', 'observation_id': 'MOCK:' + modality + ':obs',
                          'status': status, 'attack_score': score,
                          'attack_type': None}]}
    policy = {'threshold': .5, 'threshold_reference': 'MOCK threshold; no tuning or accuracy claim',
              'system_sha256': fingerprint, 'source': 'MOCK generated output, no actual model',
              'target': 'unconfirmed', 'window': 'unconfirmed'}
    return channel(modality, batch, policy)


def build(folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    alternatives = {'different_verdicts': make_channel('hids', .2),
                    'hids_held': make_channel('hids', None, 'invalid_input'),
                    'hids_missing': channel('hids'),
                    'hids_error': channel('hids', state='error', message='MOCK inference failed')}
    paths = []
    for name, hids in alternatives.items():
        value = report([make_channel('nids'), hids], demo_only=True, mode='illustrative')
        validate_report(value)
        path = folder / (name + '.json')
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
        paths.append(str(path))
    return paths


if __name__ == '__main__':
    print(json.dumps({'mock_only': True, 'paths': build(ROOT / 'frontend/demo/dist/handoff-examples')}))
