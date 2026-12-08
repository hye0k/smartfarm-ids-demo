"""Verified source partitions and plots shared by B's two-stage experiments."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from NIDS.train_multiclass_mlp import CLASSES,sha

BASE=dict(seed=42,hidden=[128,64],dropout=.1,learning_rate=.001,
          weight_power=0.,weight_cap=10.,optimizer='Adam',weight_decay=0.,
          checkpoint='cross_entropy',patience=6,max_epochs=120,batch_size=128)


def load_source(data,parts):
    manifest=json.loads((data/'manifest.json').read_text(encoding='utf-8'));tables={}
    for part in parts:
        for view in ['inputs','labels']:
            name=f'{part}_{view}.parquet'
            if sha(data/name)!=next(r['sha256'] for r in manifest['files'] if r['file']==name):raise ValueError('Changed data: '+name)
            tables[part,view]=pd.read_parquet(data/name)
        x,y=tables[part,'inputs'],tables[part,'labels']
        if not x.row_id.equals(y.row_id) or x.columns.tolist()!=['row_id']+manifest['profile']['features']:raise ValueError('Row order or input schema mismatch')
        if y.attack_fine.isna().any() or not set(y.attack_fine).issubset(CLASSES):raise ValueError('Unexpected class labels')
        if not np.array_equal(y.attack_fine.ne('Normal').astype(int),y.target_binary):raise ValueError('Conflicting binary/type targets')
    for i,a in enumerate(parts):
        for b in parts[i+1:]:
            if set(tables[a,'labels'].feature_hash)&set(tables[b,'labels'].feature_hash):raise ValueError('Overlapping feature groups')
    return manifest,tables


def plot(result,path,part):
    history=result['history'];e=result['evaluations'][part]
    fig,axes=plt.subplots(1,2,figsize=(15,6),layout='constrained')
    axes[0].plot([r['epoch'] for r in history],[r['train_loss'] for r in history],label='Train (possibly weighted)')
    axes[0].plot([r['epoch'] for r in history],[r['validation_loss'] for r in history],label='Validation (unweighted)')
    axes[0].axvline(result['config']['selected_epoch'],c='gray',ls=':');axes[0].legend();axes[0].set(xlabel='Epoch',ylabel='Cross entropy',title=f"Experiment {result['experiment']}: stage2 learning history")
    cm=np.array(e['confusion']);axes[1].imshow(np.log1p(cm),cmap='Greens');axes[1].set_xticks(range(10),CLASSES,rotation=65,ha='right');axes[1].set_yticks(range(10),CLASSES);axes[1].set(title=f'{part}: two-stage emitted class',xlabel='Predicted',ylabel='Actual')
    for i in range(10):
        for j in range(10):axes[1].text(j,i,str(cm[i,j]),ha='center',va='center',fontsize=7)
    fig.savefig(path,dpi=150);plt.close(fig)
