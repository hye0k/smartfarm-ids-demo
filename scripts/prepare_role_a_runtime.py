"""Package unchanged A artifacts for A-only service inference. No fitting."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    sha = lambda b: hashlib.sha256(b).hexdigest()
    with zipfile.ZipFile(args.source) as source:
        old = json.loads(source.read('ensemble_manifest.json'))
        names = ['A_binary.ubj', 'A_type.ubj', 'A_preprocessor.json',
                 'input_spec.json', 'class_names.json']
        files = {name: source.read(name) for name in names}
        for name, value in files.items():
            if sha(value) != old['files'][name]:
                raise ValueError('A source checksum mismatch: ' + name)
        policy_bytes = source.read('ensemble_policy.json')
        if sha(policy_bytes) != old['files']['ensemble_policy.json']:
            raise ValueError('Source policy checksum mismatch')
        policy = json.loads(policy_bytes)
    files['A_policy.json'] = json.dumps(dict(
        binary_source='A', type_source='A',
        binary_threshold=policy['binary_threshold'],
        A_type_classes=policy['A_type_classes']), sort_keys=True).encode()
    manifest = dict(version='role-a-nids-v1',
        source_package_sha256=sha(args.source.read_bytes()),
        files={name: sha(value) for name, value in files.items()},
        note='A weights/preprocessing/threshold unchanged; B excluded, not retrained.')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, 'w', zipfile.ZIP_DEFLATED) as target:
        for name, value in files.items():
            target.writestr(name, value)
        target.writestr('A_manifest.json', json.dumps(manifest, indent=2))
    print(json.dumps(dict(package=str(args.out), sha256=sha(args.out.read_bytes()),
                         copied_A_files=len(names), B_included=False)))


if __name__ == '__main__':
    main()
