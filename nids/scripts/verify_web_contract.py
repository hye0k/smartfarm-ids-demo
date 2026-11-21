"""Real-data small fit -> actual JSON -> shared website schema validation."""
from pathlib import Path
import copy,hashlib,json,sys,tempfile
import joblib,pandas as pd
from sklearn.utils.class_weight import compute_sample_weight
from train_ip13 import build
from prediction_adapter import NIDSAdapter
ROOT=Path(__file__).resolve().parents[1]
REPO=next(p for p in [ROOT.parent,ROOT.parent/'smartfarm-ids-demo'] if (p/'backend/contract_runtime.py').exists())
sys.path.insert(0,str(REPO))
from backend.contract_runtime import validate

def main():
    c=json.loads((ROOT/'config/feature_contract.json').read_text())
    train=pd.read_parquet(ROOT/'data/ip13/nf_train.parquet').groupby('attack_fine',group_keys=False).head(32)
    classes=['Normal']+sorted(set(train.attack_fine)-{'Normal'});lookup={v:i for i,v in enumerate(classes)}
    y=train.attack_fine.map(lookup);pipe=build('rf',c['features'],smoke=True)
    pipe.fit(train[c['features']],y,model__sample_weight=compute_sample_weight('balanced',y))
    with tempfile.TemporaryDirectory(prefix='adapter_probe_') as tmp:
        artifact=Path(tmp)/'probe.joblib';joblib.dump(pipe,artifact)
        manifest=dict(model_id='technical-probe-not-final',model_version='smoke-only',algorithm='rf',
            artifact_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),feature_profile_id=c['feature_profile_id'],class_order=classes)
        adapter=NIDSAdapter(pipe,manifest,c)
        farm=pd.read_parquet(ROOT/'data/ip13/farm_external.parquet')
        rows=farm.groupby('scenario_label',group_keys=False).head(1)
        observations=[]
        for i,(_,row) in enumerate(rows.iterrows()):
            obs=dict(contract_version='0.1.0',run_id='00000000-0000-4000-8000-000000000002',
                event_id=f'probe-{i}',observation_id=row.row_id,modality='nids',asset_ids=['gateway-01'],asset_mapping='virtual',
                feature_profile_id=c['feature_profile_id'],window_start=pd.to_datetime(row.first_seen_ms,unit='ms',utc=True).isoformat().replace('+00:00','Z'),
                window_end=pd.to_datetime(row.last_seen_ms,unit='ms',utc=True).isoformat().replace('+00:00','Z'),replay_offset_ms=i*1000,
                provenance=dict(dataset_id='Farm-Flow',capture_id=row.capture_id,record_ids=[row.row_id],extractor_id='NFStream-6.6.0-ip14'),
                features={f:float(row[f]) for f in c['features']})
            validate('observation',obs);observations.append(obs)
        output=adapter.predict_batch(observations)
        for p in output:validate('prediction',p);assert p['status']=='ok'
        # Missing input must remain a failure, never Normal or silently zero-padded.
        bad=copy.deepcopy(observations[0]);bad['features'].pop(c['features'][0])
        rejected=adapter.predict_batch([bad])[0];validate('prediction',rejected)
        assert rejected['status']=='invalid_input' and rejected['predicted_label'] is None
    result=dict(status='passed',real_scenarios=len(observations),real_schema_valid_outputs=len(output),
        rejected_missing_feature=True,model_scope='RF technical probe fitted on 320 NF rows; not final demo/research model',
        fault_claimed=False,source_truth_passed_to_model=False)
    (ROOT/'reports/web_contract_verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result),flush=True)
if __name__=='__main__':main()
