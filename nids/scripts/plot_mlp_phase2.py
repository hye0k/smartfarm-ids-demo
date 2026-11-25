"""Static validation comparison; asterisks mark seed confirmations."""
from pathlib import Path
import json
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
frame=pd.read_csv(ROOT/'reports/b_pytorch_phase2_experiments.csv')
chosen=json.loads((ROOT/'reports/b_pytorch_phase2_selection.json').read_text(encoding='utf-8'))['selected_run']
labels=[f'{int(r["round"]):02}'+('*' if r.seed!=42 else '') for _,r in frame.iterrows()]
colors=['#218653' if r.run_id==chosen else ('#9aa1ad' if r.seed!=42 else '#517ba8') for _,r in frame.iterrows()]
fig,axes=plt.subplots(1,3,figsize=(12,9),sharey=True)
for ax,metric,title in zip(axes,['binary_macro_f1','far','type_accuracy'],
                         ['Binary Macro-F1 (higher better)','Normal FAR (lower better)','Exact-type accuracy (higher better)']):
    values=frame[metric]*100
    ax.barh(range(len(frame)),values,color=colors,height=.7)
    for i,value in enumerate(values):ax.text(value+.5,i,f'{value:.2f}',va='center',fontsize=8)
    ax.set(title=title,xlim=(0,108),xlabel='Validation (%)',xticks=range(0,101,20))
    ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
axes[0].set(yticks=range(len(frame)),yticklabels=labels,ylabel='Trial');axes[0].invert_yaxis()
fig.suptitle('B standalone PyTorch MLP: all development trials',fontsize=14)
fig.text(.5,.018,'Green: selected seed-42 model. Gray/*: seed checks excluded from selection. Same validation reused; no test/Farm.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.04,1,.96))
fig.savefig(ROOT/'reports/b_pytorch_phase2_comparison.png',dpi=160)
plt.close(fig)
print('Saved reports/b_pytorch_phase2_comparison.png')
