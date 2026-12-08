"""Optional RF/XGBoost/PyTorch MLP starter. Teams may supply any output-compatible IDS."""
from pathlib import Path
import argparse,json
from archive.legacy_code.cross_dataset.train import train
from archive.legacy_code.team_ids import PROTOCOL

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--role',choices=list('ABCD'),required=True)
    p.add_argument('--model',choices=['rf','xgb','mlp'],required=True)
    p.add_argument('--epochs',type=int,default=40);p.add_argument('--smoke',action='store_true');a=p.parse_args()
    if json.loads((a.data/'manifest.json').read_text(encoding='utf-8')).get('protocol_id')!=PROTOCOL:raise ValueError('Use current v7 source development package')
    if a.epochs<1:raise ValueError('Positive epochs required')
    print(train(a.data,a.role,a.model,a.out,a.epochs,a.smoke))
