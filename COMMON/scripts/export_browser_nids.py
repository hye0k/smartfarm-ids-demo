"""Export frozen A trees, optionally with traceable CSV examples; never fit models."""
import argparse, hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from NIDS.a_role.runtime import RoleANIDS

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def booster(b):
    learner=json.loads(b.save_raw(raw_format='json'))['learner']
    raw=learner['gradient_booster']['model']
    if any(any(t['split_type']) for t in raw['trees']):raise ValueError('Categorical trees require a different evaluator')
    return dict(objective=learner['objective']['name'],base=json.loads(learner['learner_model_param']['base_score']),
        groups=raw['tree_info'],trees=[{k:t[k] for k in ['left_children','right_children','split_indices','split_conditions','default_left']} for t in raw['trees']])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,required=True)
    p.add_argument('--model-only',action='store_true',help='Build browser model without reading original training/test data or replacing examples')
    args=p.parse_args()
    m=RoleANIDS(args.package)
    target=ROOT/'WEB/dist';assets=target/'model';assets.mkdir(exist_ok=True)
    artifact=dict(version='browser-nids-a-v1',package_sha256=digest(args.package),python_system_sha256=m.system_sha256,
        threshold=m.threshold,features=m.features,classes=m.classes,a_order=m.a_order,a_pre=m.a_pre,
        a_binary=booster(m.a_binary),a_type=booster(m.a_type),
        binary_source='A',type_source='A')
    artifact_path=assets/'frozen-nids.json';artifact_path.write_text(json.dumps(artifact,separators=(',',':'),allow_nan=False),encoding='utf-8')
    manifest=dict(version='browser-nids-a-v1',artifact_sha256=digest(artifact_path),artifact='model/frozen-nids.json',package_sha256=artifact['package_sha256'],python_system_sha256=m.system_sha256,features=m.features,threshold=m.threshold,binary_source='A',type_source='A',B_included=False)
    (assets/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    if args.model_only:
        print(json.dumps(dict(artifact_bytes=artifact_path.stat().st_size,artifact_sha256=manifest['artifact_sha256'],model_only=True,data_read=False)))
        return
    folder=ROOT/'COMMON/data/team_v7';farm_path=folder/'nids_farm_external/farm_external.parquet';farm=pd.read_parquet(farm_path)
    # Source metadata alone chooses examples. No inspection of predictions during selection.
    normal=farm[farm.target_binary.eq(0)].sample(n=40,random_state=42)
    attacks=farm[farm.target_binary.eq(1)].groupby('scenario_label',group_keys=False).sample(n=10,random_state=42)
    mixed=pd.concat([normal,attacks]).sample(frac=1,random_state=42).reset_index(drop=True)
    examples=target/'examples';examples.mkdir(exist_ok=True)
    entries=[]
    for name,frame in [('nids_example',mixed),('farm_normal',normal),('farm_attack',attacks)]:
        csv_path=examples/(name+'.csv');frame[['row_id']+m.features].to_csv(csv_path,index=False)
        entries.append(dict(id=name,path='archive/examples/'+csv_path.name,rows=len(frame),sha256=digest(csv_path),
            scenario_counts=frame.scenario_label.value_counts().to_dict()))
    truth=mixed[['row_id','target_binary','scenario_label','label_scope']]
    truth.to_csv(examples/'farm_scenario_reference.csv',index=False)
    source_info=dict(source='Farm-Flow',source_url='https://zenodo.org/records/10964648',
        prepared_source='COMMON/data/team_v7/nids_farm_external/farm_external.parquet',prepared_sha256=digest(farm_path),
        selection='40 Normal rows and 10 per attack scenario, pandas sample random_state=42; no selection by prediction.',
        label_scope='Capture scenario metadata; not verified per-flow ground truth.',
        limitation='NFStream reconstruction and nProbe training data have different direction/flow segmentation.',
        inputs='13 observed features only; row_id is metadata, reference labels are not model inputs.',entries=entries,
        reference=truth.to_dict('records'))
    (examples/'manifest.json').write_text(json.dumps(source_info,ensure_ascii=False,indent=2),encoding='utf-8')
    # A separate full NF test + stratified Farm subset supports runtime parity, not tuning.
    nf=pd.read_parquet(folder/'nids_development/source_test_inputs.parquet')
    ff=farm.groupby('scenario_label',group_keys=False).sample(n=100,replace=True,random_state=13).drop_duplicates('row_id')
    vectors=[]
    for profile,frame in [('nf',nf),('farm',ff)]:
        model=m if profile=='nf' else RoleANIDS(args.package,'farm')
        output=model.predict_frame(frame[m.features].reset_index(drop=True))
        for row,pred in zip(frame.to_dict('records'),output.to_dict('records')):
            vectors.append(dict(profile=profile,inputs={k:float(row[k]) for k in m.features},expected=pred))
    qa=ROOT.parent/'output/browser_nids_qa';qa.mkdir(exist_ok=True)
    (qa/'parity_vectors.json').write_text(json.dumps(vectors,allow_nan=False,separators=(',',':')),encoding='utf-8')
    print(json.dumps(dict(artifact_bytes=artifact_path.stat().st_size,examples=entries,parity_vectors=len(vectors))))

if __name__=='__main__':main()
