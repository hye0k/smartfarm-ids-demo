"""Restore approved data packages from the independent Notion transport ZIPs.

Download all parts for your branch into this script's folder, then run it.
No network access, model fitting, or deletion is performed.
"""
from pathlib import Path
import hashlib,json,tempfile,zipfile

def digest(data):return hashlib.sha256(data).hexdigest()

def restore(directory):
    directory=Path(directory).resolve()
    manifests={}
    for archive in directory.glob('smartfarm_*_part*of*.zip'):
        with zipfile.ZipFile(archive) as z:
            manifest=json.loads(z.read('transfer_manifest.json'))
        name=manifest['original_filename']
        if Path(name).name!=name or not name.startswith('smartfarm_') or not name.endswith('.zip'):
            raise ValueError('Unexpected original archive name')
        if name in manifests and manifests[name]!=manifest:raise ValueError('Mixed transport versions')
        manifests[name]=manifest
    if not manifests:raise FileNotFoundError('No transport ZIPs found beside this script')
    outputs=[]
    for name,m in manifests.items():
        missing=[p['transport_filename'] for p in m['parts'] if not (directory/p['transport_filename']).is_file()]
        if missing:raise FileNotFoundError('Download missing parts: '+', '.join(missing))
        target=directory/name
        if target.exists():
            if digest(target.read_bytes())!=m['original_sha256']:raise ValueError('Existing original differs; preserve it and choose another folder')
            outputs.append(target);continue
        content=[]
        for part in m['parts']:
            filename=part['transport_filename'];entry=part['entry']
            if Path(filename).name!=filename:raise ValueError('Unsafe transport filename')
            with zipfile.ZipFile(directory/filename) as z:piece=z.read(entry)
            if len(piece)!=part['bytes'] or digest(piece)!=part['sha256']:raise ValueError('Corrupt part: '+filename)
            content.append(piece)
        data=b''.join(content)
        if len(data)!=m['original_bytes'] or digest(data)!=m['original_sha256']:raise ValueError('Reassembled package checksum mismatch')
        with tempfile.NamedTemporaryFile(dir=directory,prefix='restore_',suffix='.tmp',delete=False) as f:
            temp=Path(f.name);f.write(data)
        temp.replace(target);outputs.append(target)
    return outputs

if __name__=='__main__':
    for path in restore(Path(__file__).resolve().parent):
        print('RESTORED AND VERIFIED:',path.name)
    print('Unzip the restored original(s) into the GitHub project root, then run each branch check_ready.py.')
