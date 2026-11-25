"""Predeclared standalone MLP search. Does not open final test or Farm.

Run fixed trials first; then the single combination; finally seed repeats.
Every trial keeps its own logs and never overwrites an existing run folder.
"""
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO/'nids/runs'
BASE = dict(epochs=100, patience=12, batch_size=512, learning_rate=.001,
            class_weight_power=0., weight_decay=.0001, hidden_dims=[128,64],
            dropout=0., batch_norm=False, label_smoothing=0., optimizer='adam', seed=42)
CHANGES = {7:{}, 8:dict(learning_rate=.0003), 9:dict(batch_size=256),
           10:dict(dropout=.1), 11:dict(batch_norm=True), 12:dict(hidden_dims=[256,128]),
           13:dict(label_smoothing=.05), 14:dict(optimizer='adamw'),
           15:dict(class_weight_power=.25)}


def run_id(number):
    return f'b-nids-torch-20261125-{number:02}'


def result(number):
    folder=RUNS/run_id(number)
    return json.loads((folder/'result.json').read_text(encoding='utf-8'))


def rank(numbers):
    return sorted(numbers,key=lambda n:(-result(n)['metrics']['validation']['binary_macro_f1'],
                                        result(n)['metrics']['validation']['far'],n))


def execute(number, config):
    folder=RUNS/run_id(number)
    if folder.exists():
        raise FileExistsError(f'Preserved existing trial: {folder}')
    log=RUNS/(run_id(number)+'.log')
    cmd=[sys.executable,str(REPO/'nids/scripts/train_pytorch_mlp.py'),'--run-id',run_id(number)]
    for key,value in config.items():
        flag='--'+key.replace('_','-')
        if isinstance(value,bool):
            if value: cmd.append(flag)
        elif isinstance(value,list): cmd.extend([flag,*map(str,value)])
        else: cmd.extend([flag,str(value)])
    print(json.dumps(dict(start=number,config=config)),flush=True)
    with log.open('x',encoding='utf-8') as stream:
        subprocess.run(cmd,cwd=REPO,stdout=stream,stderr=subprocess.STDOUT,check=True)
    r=result(number)
    print(json.dumps(dict(done=number,metrics=r['metrics']['validation'],best_epoch=r['best_epoch'])),flush=True)
    return number


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['fixed','combine','confirm'])
    parser.add_argument('--workers',type=int,choices=[1,2],default=2)
    args=parser.parse_args()
    if args.stage=='fixed':
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(lambda n:execute(n,dict(BASE,**CHANGES[n])),range(7,16)))
    elif args.stage=='combine':
        top=rank(range(8,16))[:2]
        config=dict(BASE)
        for number in top: config.update(CHANGES[number])
        print(json.dumps(dict(combination_sources=top)),flush=True)
        execute(16,config)
    else:
        old=RUNS/'b-nids-torch-20261124-05'
        candidates=[old]+[RUNS/run_id(n) for n in range(7,17)]
        def key(folder):
            metric=json.loads((folder/'result.json').read_text(encoding='utf-8'))['metrics']['validation']
            return (-metric['binary_macro_f1'],metric['far'],folder.name)
        chosen=min(candidates,key=key)
        saved=json.loads((chosen/'training_config.json').read_text(encoding='utf-8'))
        config={k:saved.get(k,v) for k,v in BASE.items()}
        config['epochs']=saved['max_epochs']
        (RUNS/'phase2_selection.json').write_text(json.dumps(dict(selected=chosen.name,
            rule='seed42 validation binary Macro-F1 descending, FAR ascending; repeats excluded',
            test_used=False,farm_used=False),indent=2),encoding='utf-8')
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(lambda pair:execute(pair[0],dict(config,seed=pair[1])),[(17,7),(18,2026)]))


if __name__=='__main__': main()
