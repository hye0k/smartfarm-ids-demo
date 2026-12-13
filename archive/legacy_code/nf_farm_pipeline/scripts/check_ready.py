"""Read-only handoff verification. Does not train or evaluate a model."""
from pathlib import Path
import hashlib,json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]

def main():
    profile=json.loads((ROOT/'config/feature_contract.json').read_text(encoding='utf-8'))
    manifest=json.loads((ROOT/'reports/ip13_preparation.json').read_text(encoding='utf-8'))
    assert profile['handoff_ready'] and len(profile['features'])==13
    assert hashlib.sha256((ROOT/'config/feature_contract.json').read_bytes()).hexdigest()==manifest['source_profile_sha256']
    for f in manifest['files']:
        p=ROOT/f['path'];assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'],f['path']
        d=pd.read_parquet(p);assert len(d)==f['rows'] and set(profile['features'])<=set(d)
    assert json.loads((ROOT/'reports/transfer_verification.json').read_text())['status']=='passed'
    assert json.loads((ROOT/'reports/web_contract_verification.json').read_text())['status']=='passed'
    print('PASS: NF/Farm comparable-proxy technical handoff. Final model performance is not yet evaluated.')
if __name__=='__main__':main()
