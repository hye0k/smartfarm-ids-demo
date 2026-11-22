"""Freeze four trusted team artifacts and policy before held-out scoring."""
from pathlib import Path
import argparse,hashlib,json
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.contract_runtime import validate
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--runs',nargs=4,required=True);p.add_argument('--out',required=True);a=p.parse_args()
    out=Path(a.out)
    if out.exists():raise RuntimeError('Existing lock cannot be overwritten')
    entries=[]
    for run in a.runs:
        folder=Path(run).resolve();m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'));validate('model_manifest',m)
        if m['model_version'].startswith('smoke'):raise ValueError('Technical smoke models cannot enter final evaluation')
        if m['algorithm'] not in {'rf','xgboost','mlp'}:raise ValueError('Freeze individual trained models, not a precombined model')
        assert sha(folder/'pipeline.joblib')==m['artifact_sha256']
        assert sha(folder/'feature_contract.json')==m['feature_profile_sha256']
        entries.append(dict(run_path=str(folder),model_id=m['model_id'],modality=m['modality'],algorithm=m['algorithm'],
            artifact_sha256=m['artifact_sha256'],manifest_sha256=sha(folder/'manifest.json'),feature_profile_sha256=m['feature_profile_sha256'],
            label_namespace=m['label_namespace'],class_order=m['class_order'],feature_profile_id=m['feature_profile_id']))
    assert len({x['model_id'] for x in entries})==4
    for branch in ['nids','hids']:
        group=[x for x in entries if x['modality']==branch]
        assert len(group)==2 and len({x['algorithm'] for x in group})==2
        assert len({x['feature_profile_sha256'] for x in group})==1
        assert len({x['label_namespace'] for x in group})==1 and len({tuple(x['class_order']) for x in group})==1
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(contract_version='0.1.0',policy='equal-within-branch-or-v1',weights=[.5,.5],models=entries),indent=2),encoding='utf-8')
    print('Frozen four model artifacts; do not tune against test/Farm results.')
if __name__=='__main__':main()
