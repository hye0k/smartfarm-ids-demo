"""Export one team's scores from shared cases without learning weights or reading labels."""
from pathlib import Path
import argparse,json
import pandas as pd,numpy as np
from archive.legacy_code.independent_ids.infer import load_team
from archive.legacy_code.independent_ids.inputs import adapt
from archive.legacy_code.cross_dataset.prepare import write
from COMMON.backend.output_fusion import check_batch
from archive.legacy_code.independent_ids.model_output import model_output

def export(cases,run,evaluation_id,part,out,diagnostics_out,demo=False):
    pr=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'));mod=pr['modality'];spec,pipe,fingerprint=load_team(run,mod,demo)
    if not cases or len({c['event_id'] for c in cases})!=len(cases):raise ValueError('Nonempty unique shared cases required')
    if part not in ['fusion_validation','test','demo'] or demo!=(part=='demo'):raise ValueError('Demo must be separated from evaluation')
    if any(c.get('pairing_kind')!=('synthetic' if demo else 'observed') for c in cases):raise ValueError('Observed and synthetic cases must not be mixed')
    results=[adapt(c,spec) for c in cases];valid=[i for i,r in enumerate(results) if r['status']=='ok'];pred={};types={}
    if valid:
        x=pd.concat([results[i]['frame'] for i in valid],ignore_index=True)
        p,type_values=model_output(pipe,x,run)
        if not np.isfinite(p).all() or ((p<0)|(p>1)).any():raise ValueError('Invalid scores')
        pred=dict(zip(valid,map(float,p)))
        types=dict(zip(valid,type_values))
    batch={'contract_version':'output-fusion-v1','evaluation_id':evaluation_id,'split':part,'modality':mod,'system_sha256':fingerprint,'records':[]}
    for i,(case,result) in enumerate(zip(cases,results)):
        batch['records'].append({'event_id':case['event_id'],'observation_id':result['observation_id'] or mod+':unavailable:'+case['event_id'],
            'status':result['status'],'attack_score':pred.get(i),'attack_type':types.get(i)})
    check_batch(batch);write(out,batch)
    write(diagnostics_out,{'mode':'synthetic_connection_demo' if demo else 'observed_case_export','records':[{'event_id':c['event_id'],**r['diagnostics']} for c,r in zip(cases,results)],
                          'note':'Scores alone do not approve pairing or input compatibility for fusion evaluation'})
    return batch

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['cases','run','out','diagnostics-out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--evaluation-id',required=True);p.add_argument('--split',choices=['fusion_validation','test','demo'],required=True);p.add_argument('--demo',action='store_true');a=p.parse_args()
    cases=[json.loads(s) for s in a.cases.read_text(encoding='utf-8').splitlines() if s.strip()];export(cases,a.run,a.evaluation_id,a.split,a.out,a.diagnostics_out,a.demo)
