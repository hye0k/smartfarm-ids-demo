"""Apply a saved validation selection to independent paired test; never tune here."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.fusion_evaluation import evaluate_frozen_policy


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--selection',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    package=json.loads(a.input.read_text(encoding='utf-8'))
    selection=json.loads(a.selection.read_text(encoding='utf-8'))
    result=evaluate_frozen_policy(package['rows'],package['provenance'],package.get('model_references'),selection)
    result['input_sha256']=hashlib.sha256(a.input.read_bytes()).hexdigest()
    result['selection_sha256']=hashlib.sha256(a.selection.read_bytes()).hexdigest()
    with a.out.open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(scope=result['scope'],policy_reselected=False,
        held_out_performance_established=result['held_out_performance_established'])))


if __name__=='__main__':main()
