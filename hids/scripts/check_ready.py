from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def main():
    c=json.loads((ROOT/'config/feature_contract.json').read_text());assert c['handoff_ready'] and not c['fault_supported'] and len(c['features'])==30
    p=json.loads((ROOT/'reports/preparation.json').read_text())
    for f in p['files']:
        path=ROOT/f['path'];assert path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256']
    assert json.loads((ROOT/'reports/verification.json').read_text())['status']=='passed'
    assert json.loads((ROOT/'reports/web_contract_verification.json').read_text())['status']=='passed'
    print('PASS: HIDS host-attack modeling ready; fault detection unsupported.')
if __name__=='__main__':main()
