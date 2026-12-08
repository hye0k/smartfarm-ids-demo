"""Reuse a completed v5 SAR18 model after checking byte-identical source observations."""
from pathlib import Path
import argparse,json,shutil
import joblib,numpy as np,pandas as pd
from archive.legacy_code.independent_ids import PROTOCOL
from archive.legacy_code.independent_ids.inputs import build_spec,validate_spec
from archive.legacy_code.cross_dataset.host import HOST_SOURCE,HOST_PROFILE
from archive.legacy_code.cross_dataset.prepare import sha,write

def reuse(data,run,out):
    p=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'))
    if p.get('protocol_id')!='external-train-x-eval-v5' or p.get('modality')!='hids' or p.get('technical_check_only') is not False:raise ValueError('Completed v5 HIDS required')
    for key in ['training_datasets','preprocessing_fit_datasets','individual_model_selection_datasets']:
        if p.get(key)!=[HOST_SOURCE]:raise ValueError('Reviewed CIC source required')
    if p.get('target_used_for_model_fit') is not False or p.get('target_used_for_model_selection') is not False:raise ValueError('Target model-development use forbidden')
    old=data/'previous_source_manifest_v5.json';a=json.loads(old.read_text(encoding='utf-8'));b=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    proofs=[old]+([data/'legacy_v4_manifest.json'] if (data/'legacy_v4_manifest.json').exists() else [])
    matching=[f for f in proofs if sha(f)==p.get('source_manifest_sha256')]
    if not matching or json.loads(matching[0].read_text(encoding='utf-8'))['files']!=b['files'] or a['files']!=b['files'] or a.get('source_dataset')!=HOST_SOURCE or b.get('source_dataset')!=HOST_SOURCE or b.get('protocol_id')!=PROTOCOL or a['profile']!=HOST_PROFILE or b['profile']!=HOST_PROFILE or p.get('feature_profile_id')!=HOST_PROFILE['feature_profile_id']:raise ValueError('Source COMMON/data/input lineage changed')
    for f in b['files']:
        if sha(data/f['file'])!=f['sha256']:raise ValueError('Changed source observations')
    if p.get('artifact_sha256')!=sha(run/'pipeline.joblib') or p.get('training_config_sha256')!=sha(run/'training_config.json'):raise ValueError('Changed model artifact/config')
    if out.exists():raise FileExistsError('Fresh output required')
    x=pd.read_parquet(data/'model_validation_inputs.parquet')[HOST_PROFILE['features']].head(8);scores=joblib.load(run/'pipeline.joblib').predict_proba(x)
    if not np.isfinite(scores).all() or not np.allclose(scores.sum(axis=1),1):raise ValueError('Invalid restored source scores')
    out.mkdir(parents=True)
    for name in ['pipeline.joblib','training_config.json','result.json','system_provenance.json']:
        if (run/name).exists():shutil.copyfile(run/name,out/('prior_provenance_v5.json' if name=='system_provenance.json' else name))
    spec=build_spec(HOST_PROFILE,'hids');validate_spec(spec);write(out/'input_spec.json',spec)
    p.update(protocol_id=PROTOCOL,input_spec_sha256=sha(out/'input_spec.json'),adapter_sha256=sha(Path(__file__).with_name('inputs.py')),
        model_input_features=HOST_PROFILE['features'],feature_alignment_status='source_validated_target_pending',joint_evaluation_ready=False,
        prior_provenance_sha256=sha(run/'system_provenance.json'),reuse_note='Weights unchanged; source input rows and profile verified; rich-model joint evaluation remains pending')
    write(out/'system_provenance.json',p);return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['data','run','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(reuse(a.data,a.run,a.out))
