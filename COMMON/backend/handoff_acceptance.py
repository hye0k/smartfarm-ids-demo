"""Inspect a trusted team's delivery without executing supplied code or changing models.

python -m backend.handoff_acceptance --manifest DELIVERY/manifest.json --batch DELIVERY/example_output.json --out runs/handoff_check.json
This checks files and contracts, not model accuracy, provenance or real-device compatibility.
"""
import argparse
import hashlib
import json
from pathlib import Path
from jsonschema.exceptions import ValidationError
from COMMON.backend.contract_runtime import validate
from COMMON.backend.parallel_observation import channel


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def inspect_delivery(manifest_path, batch_path=None):
    manifest_path = Path(manifest_path).resolve()
    root = manifest_path.parent
    manifest = read(manifest_path)
    validate('ids_handoff', manifest)
    if manifest['system_sha256'] == '0' * 64:
        raise ValueError('Replace placeholder system fingerprint')

    def member(name):
        path = Path(name)
        if path.is_absolute() or '..' in path.parts or ':' in name:
            raise ValueError('Delivery paths must remain inside the package')
        path = (root / path).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError('Missing or external delivery file: ' + name)
        return path

    hashes = manifest['artifacts_sha256']
    for name, expected in hashes.items():
        actual = hashlib.sha256(member(name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError('Artifact hash mismatch: ' + name)
    for key in ['input_description', 'dependency_file', 'individual_policy_reference']:
        member(manifest[key])
        if manifest[key] not in hashes:
            raise ValueError('Required delivery file must be hashed: ' + key)
    command = manifest['run_command']
    if not all(any(token in arg for arg in command) for token in ['{input}', '{output}']):
        raise ValueError('Run command requires {input} and {output}')
    if any('REPLACE_' in arg for arg in command):
        raise ValueError('Replace command placeholders before acceptance')
    policy = read(member(manifest['individual_policy_reference']))
    # Check policy even when a real example batch is not yet supplied.
    probe = {'contract_version': 'output-fusion-v1', 'evaluation_id': 'static-contract-check',
             'split': 'demo', 'modality': manifest['modality'], 'system_sha256': manifest['system_sha256'],
             'records': [{'event_id': 'check:missing', 'observation_id': 'check:missing',
                          'status': 'unavailable', 'attack_score': None, 'attack_type': None}]}
    channel(manifest['modality'], probe, policy)
    if policy['threshold'] != manifest['individual_threshold']:
        raise ValueError('Manifest and policy thresholds differ')
    examples = None
    if batch_path is not None:
        examples = channel(manifest['modality'], read(batch_path), policy)
    return {'check': 'delivery-files-and-output-contract-v1', 'release_id': manifest['release_id'],
            'modality': manifest['modality'], 'files_verified': len(hashes),
            'sample_records_verified': len(examples['observations']) if examples else 0,
            'static_checks_passed': True, 'model_executed': False,
            'real_input_compatibility_verified': False, 'accuracy_evaluated': False,
            'remaining': ['Review and run the trusted command in its documented environment',
                          'Verify real device/time binding and input compatibility',
                          'Compare actual outputs with web, JSON and PDF; test failures independently']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--batch', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Choose a new output path')
    try:
        result = inspect_delivery(args.manifest, args.batch)
    except (ValueError, OSError, KeyError, ValidationError) as exc:
        parser.exit(1, 'Delivery check failed: ' + str(exc) + '\n')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print('PASS static delivery checks; actual model execution and device compatibility remain unverified')


if __name__ == '__main__':
    main()
