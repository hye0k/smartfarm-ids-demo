"""Fresh-process reload and API verification, using validation only."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import uuid
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
sys.path.insert(0,str(ROOT/'scripts'))
import joblib
import numpy as np
import pandas as pd
import torch
from backend.contract_runtime import validate
from prediction_adapter import NIDSAdapter
from nids.pytorch_mlp import BasicMLP


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--run',required=True); args=parser.parse_args()
    folder=Path(args.run).resolve(); torch.set_num_threads(2)
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    contract=json.loads((folder/'feature_contract.json').read_text(encoding='utf-8'))
    validate('model_manifest',manifest)
    for filename,key in [('pipeline.joblib','artifact_sha256'),('feature_contract.json','feature_profile_sha256')]:
        if hashlib.sha256((folder/filename).read_bytes()).hexdigest()!=manifest[key]:raise ValueError('Artifact changed')
    pipeline=joblib.load(folder/'pipeline.joblib')
    # Check the safe PyTorch state-dict artifact too; do not load third-party models.
    weights=torch.load(folder/'model.pt',map_location='cpu',weights_only=True)
    if weights['classes']!=manifest['class_order']:raise ValueError('Class order changed')
    saved=pd.read_parquet(folder/'validation_predictions.parquet').sort_values('row_id').reset_index(drop=True)
    raw=pd.read_parquet(ROOT/'data/ip13/nf_validation.parquet').set_index('row_id').loc[saved.row_id].reset_index()
    if not raw.row_id.equals(saved.row_id):raise ValueError('Observation alignment changed')
    probabilities=pipeline.predict_proba(raw[contract['features']])
    standalone=BasicMLP(weights['input_dim'],len(weights['classes']),tuple(weights['hidden_dims']),
        dropout=weights.get('dropout',0.),batch_norm=weights.get('batch_norm',False))
    standalone.load_state_dict(weights['state_dict']); standalone.eval()
    transformed=np.asarray(pipeline.named_steps['preprocess'].transform(raw[contract['features']]),dtype=np.float32)
    with torch.inference_mode():
        portable=np.concatenate([torch.softmax(standalone(torch.from_numpy(transformed[i:i+4096])),dim=1).numpy()
            for i in range(0,len(transformed),4096)])
    np.testing.assert_allclose(probabilities,portable,atol=1e-7,rtol=1e-6)
    columns=['score_'+label for label in manifest['class_order']]
    np.testing.assert_allclose(probabilities,saved[columns].to_numpy(),atol=1e-7,rtol=1e-6)
    adapter=NIDSAdapter(pipeline,manifest,contract)
    run_id=str(uuid.uuid4()); observations=[]
    for _,row in raw.head(12).iterrows():
        observations.append(dict(run_id=run_id,event_id='validation-reload-check',observation_id=row.row_id,
            modality='nids',feature_profile_id=contract['feature_profile_id'],
            features={c:None if pd.isna(row[c]) else float(row[c]) for c in contract['features']}))
    for prediction in adapter.predict_batch(observations):
        validate('prediction',prediction)
        if prediction['status']!='ok':raise ValueError('API prediction failed')
    bad=dict(observations[0]); bad['features']=dict(bad['features']); bad['features'].pop('IN_PKTS')
    rejected=adapter.predict_batch([bad])[0]; validate('prediction',rejected)
    if rejected['status']!='invalid_input':raise ValueError('Missing feature was accepted')
    report=dict(status='passed',validation_rows_reloaded=len(raw),api_examples=12,
        missing_feature_rejected=True,fault_supported=False,test_used=False,farm_used=False,
        portable_module='nids.pytorch_mlp',runtime_torch=str(torch.__version__))
    (folder/'reload_verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
