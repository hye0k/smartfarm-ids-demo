"""Validate distributed schemas, fixtures and API references."""
from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator
from COMMON.backend.contract_runtime import validate

def main():
    for path in (ROOT/'COMMON/contracts').glob('*.schema.json'):
        Draft202012Validator.check_schema(json.loads(path.read_text(encoding='utf-8')))
    for name in ['observation','prediction','fusion','report']:
        validate(name,json.loads((ROOT/'archive/examples'/f'{name}.json').read_text(encoding='utf-8')))
    api=json.loads((ROOT/'COMMON/contracts/openapi.json').read_text(encoding='utf-8'))
    assert api['openapi']=='3.1.0'
    def walk(x):
        if isinstance(x,dict):
            ref=x.get('$ref','')
            if ref.startswith('#/'):
                node=api
                for key in ref[2:].split('/'): node=node[key]
            for v in x.values():walk(v)
        elif isinstance(x,list):
            for v in x:walk(v)
    walk(api)
    print('PASS: schemas, fictional fixtures, API references')

if __name__=='__main__':main()
