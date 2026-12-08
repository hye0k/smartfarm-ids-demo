"""Reference RF/XGBoost/MLP training; team-owned models may implement the same handoff contract."""
from pathlib import Path
import argparse,json
from archive.legacy_code.cross_dataset.train import train
from archive.legacy_code.independent_ids import PROTOCOL

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--role',choices=list('ABCD'),required=True);p.add_argument('--model',choices=['rf','xgb','mlp'],required=True)
    p.add_argument('--epochs',type=int,default=40);p.add_argument('--smoke',action='store_true');a=p.parse_args()
    if json.loads((a.data/'manifest.json').read_text(encoding='utf-8')).get('protocol_id')!=PROTOCOL:raise ValueError('Independent v6 source data required')
    if a.epochs<1:raise ValueError('Positive epoch count required')
    print(train(a.data,a.role,a.model,a.out,a.epochs,a.smoke))
