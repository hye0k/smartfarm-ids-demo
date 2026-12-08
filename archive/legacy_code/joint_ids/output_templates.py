"""Export shared pairing/truth and empty output templates; no model inference."""
from pathlib import Path
import argparse,json
import pandas as pd
from archive.legacy_code.joint_ids.common import dataset,sha,write


def export(data,out):
    m=dataset(data);out.mkdir(exist_ok=False,parents=True);evaluation_id='x-joint:'+sha(data/'manifest.json')
    for part in ['fusion_validation','test']:
        name=f'{part}_index.parquet';record=next(r for r in m['files'] if r['file']==name)
        if sha(data/name)!=record['sha256']:raise ValueError('Index hash mismatch')
        frame=pd.read_parquet(data/name)
        rows=[{'event_id':str(r.pair_id),'y_true':int(r.target_binary),
               'nids_observation_id':r.nids_observation_id,'hids_observation_id':r.hids_observation_id} for r in frame.itertuples()]
        write(out/f'{part}_truth.json',{'evaluation_id':evaluation_id,'split':part,
              'pairing_reference':'same published X-IIoTID row; original log alignment not independently verified; '+sha(data/'manifest.json'),'records':rows})
        for modality in ['nids','hids']:
            write(out/f'{part}_{modality}_template.json',{'contract_version':'output-fusion-v1','evaluation_id':evaluation_id,
                  'split':part,'modality':modality,'system_sha256':'0'*64,
                  'records':[{'event_id':r['event_id'],'observation_id':r[modality+'_observation_id'],
                              'status':'unavailable','attack_score':None,'attack_type':None} for r in rows]})
    print('Exported empty templates; replace placeholder system hash and produce real IDS scores before evaluation')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();export(a.data,a.out)
