"""Select a prototype policy from a reviewed paired-validation JSON package."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.fusion_selection import select_policy


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    package=json.loads(a.input.read_text(encoding='utf-8'))
    result=select_policy(package['rows'],package['provenance'],package.get('model_references'))
    result['input_sha256']=hashlib.sha256(a.input.read_bytes()).hexdigest()
    with a.out.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(dict(scope=result['scope'],policy=result['policy'],test_used=False)))


if __name__=='__main__':main()
