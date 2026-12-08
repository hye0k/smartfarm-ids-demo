"""Run two independent IDS commands concurrently and retain separate observations.

python -m backend.parallel_observation --config config.json --out observation.json
Saved output import: --nids N.json --nids-policy NP.json --hids H.json --hids-policy HP.json.
No weights, cross-event pairing or final attack verdict is computed.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import math
import subprocess
import tempfile
import uuid
from COMMON.backend.output_fusion import check_batch

VERSION = 'parallel-observation-v1'


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def channel(modality, batch=None, policy=None, state='unavailable', message='No observation supplied'):
    if batch is None:
        if state not in {'unavailable', 'error'}:
            raise ValueError('Invalid channel state')
        return {'modality': modality, 'state': state, 'message': message, 'policy': None,
                'batch': None, 'observations': []}
    if batch['modality'] != modality:
        raise ValueError('Modality mismatch')
    check_batch(batch)
    if not isinstance(policy, dict):
        raise ValueError('Individual policy required')
    threshold = policy.get('threshold')
    if type(threshold) not in (int, float) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError('Invalid individual threshold')
    for key in ['source', 'target', 'window', 'threshold_reference']:
        if not isinstance(policy.get(key), str) or not policy[key].strip():
            raise ValueError('Missing policy metadata: ' + key)
    if policy.get('system_sha256') != batch['system_sha256']:
        raise ValueError('Policy/system fingerprint mismatch')
    rows = []
    for row in batch['records']:
        verdict = ('attack_suspected' if row['attack_score'] >= threshold else 'no_attack_alarm') if row['status'] == 'ok' else 'no_judgment'
        if verdict == 'no_attack_alarm' and row['attack_type'] is not None:
            raise ValueError('Normal observation must not carry an attack type')
        rows.append({**row, 'individual_verdict': verdict})
    return {'modality': modality, 'state': 'completed', 'message': 'Individual inference output',
            'policy': policy, 'batch': batch, 'observations': rows}


def report(channels, demo_only=False, mode='saved_outputs'):
    if {c['modality'] for c in channels} != {'nids', 'hids'} or len(channels) != 2:
        raise ValueError('Exactly one channel of each modality required')
    return {'contract_version': VERSION, 'run_id': str(uuid.uuid4()),
            'created_at': datetime.now(timezone.utc).isoformat(), 'execution_mode': mode,
            'demo_only': demo_only, 'pairing': 'not_asserted',
            'scope': 'Separate IDS observations; no combined attack verdict or probability.',
            'channels': channels}


def validate_report(value):
    if value.get('contract_version') != VERSION or value.get('pairing') != 'not_asserted' or type(value.get('demo_only')) is not bool:
        raise ValueError('Wrong parallel observation contract')
    if any(k in value for k in ['combined_score', 'weights', 'final_results', 'final_label', 'attack_detected']):
        raise ValueError('Combined attack verdict is not supported')
    channels = value.get('channels', [])
    if len(channels) != 2 or {c.get('modality') for c in channels} != {'nids', 'hids'}:
        raise ValueError('Exactly one NIDS and one HIDS channel required')
    for c in channels:
        if c.get('batch') is None and (c.get('policy') is not None or c.get('observations')):
            raise ValueError('Missing channel cannot contain policy or observations')
        rebuilt = channel(c['modality'], c.get('batch'), c.get('policy'), c['state'], c['message'])
        if c['state'] != rebuilt['state'] or c['observations'] != rebuilt['observations']:
            raise ValueError('Saved observations do not match individual outputs')
    return value


def execute(modality, spec, base):
    if spec is None:
        return channel(modality)
    try:
        command = spec['command']
        if not isinstance(command, list) or not command or not all(isinstance(v, str) for v in command):
            raise ValueError('Command must be a nonempty argument array')
        if not any('{input}' in v for v in command) or not any('{output}' in v for v in command):
            raise ValueError('Command must contain {input} and {output}')
        cwd = (base / spec.get('cwd', '.')).resolve()
        input_path = (base / spec['input']).resolve()
        if not input_path.is_file():
            raise ValueError('Input file missing')
        timeout = spec.get('timeout_seconds', 120)
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 3600:
            raise ValueError('Invalid inference timeout')
        with tempfile.TemporaryDirectory(prefix='smartfarm-ids-') as folder:
            output = Path(folder) / 'output.json'
            args = [v.replace('{input}', str(input_path)).replace('{output}', str(output)) for v in command]
            result = subprocess.run(args, cwd=cwd, shell=False, capture_output=True, timeout=timeout)
            if result.returncode:
                raise ValueError('Inference process returned exit code ' + str(result.returncode))
            if not output.is_file():
                raise ValueError('Inference did not create output')
            return channel(modality, load(output), spec['policy'])
    except subprocess.TimeoutExpired:
        return channel(modality, state='error', message='Inference timed out')
    except Exception as exc:
        return channel(modality, state='error', message=str(exc))


def run(config, base):
    if not isinstance(config, dict) or set(config) - {'nids', 'hids'}:
        raise ValueError('Configuration supports only nids and hids')
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(execute, m, config.get(m), Path(base)) for m in ['nids', 'hids']]
        channels = [f.result() for f in futures]
    return report(channels, mode='parallel_commands')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path)
    for m in ['nids', 'hids']:
        p.add_argument('--' + m, type=Path)
        p.add_argument('--' + m + '-policy', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        p.error('Output exists; choose a new result path')
    if a.config and any(getattr(a, m) or getattr(a, m + '_policy') for m in ['nids', 'hids']):
        p.error('Use config or saved outputs, not both')
    if a.config:
        value = run(load(a.config), a.config.resolve().parent)
    else:
        channels = []
        for m in ['nids', 'hids']:
            file, policy = getattr(a, m), getattr(a, m + '_policy')
            if bool(file) != bool(policy):
                p.error(m + ' requires both output and policy')
            channels.append(channel(m, load(file), load(policy)) if file else channel(m))
        value = report(channels)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({'contract': VERSION, 'states': {c['modality']: c['state'] for c in value['channels']}}))


if __name__ == '__main__':
    main()
