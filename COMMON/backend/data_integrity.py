"""Check held-out bytes against the model's frozen preparation manifest."""
import hashlib

def verify_recorded_files(root,manifest,paths):
    expected={f['path']:f['sha256'] for f in manifest['files']}
    for path in paths:
        relative=path.relative_to(root).as_posix()
        if relative not in expected or hashlib.sha256(path.read_bytes()).hexdigest()!=expected[relative]:
            raise ValueError('Data differs from frozen preparation: '+relative)
