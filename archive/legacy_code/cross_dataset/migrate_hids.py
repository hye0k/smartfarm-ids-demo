"""Revalidate a completed v4 SAR18 model on byte-identical source files; no retraining."""
from pathlib import Path
import argparse,json,shutil
import joblib,numpy as np,pandas as pd
from archive.legacy_code.cross_dataset.prepare import PROTOCOL,sha,write
from archive.legacy_code.cross_dataset.host import HOST_SOURCE,HOST_PROFILE

def migrate(data,run,out):
    p=json.loads((run/'system_provenance.json').read_text(encoding='utf-8'))
    if p.get('protocol_id')!='external-train-x-eval-v4' or p.get('modality')!='hids' or p.get('technical_check_only') is not False:raise ValueError('Completed v4 HIDS model required')
    for k in ['training_datasets','preprocessing_fit_datasets','individual_model_selection_datasets']:
        if p.get(k)!=[HOST_SOURCE]:raise ValueError('Only reviewed CIC source reuse supported')
    if p.get('target_used_for_model_fit') is not False or p.get('target_used_for_model_selection') is not False:raise ValueError('X model-development use forbidden')
    if p.get('feature_profile_id')!=HOST_PROFILE['feature_profile_id'] or p.get('feature_mapping_sha256')!=sha(Path(__file__).with_name('host.py')):raise ValueError('Changed HIDS mapping')
    legacy=data/'legacy_v4_manifest.json';old=json.loads(legacy.read_text(encoding='utf-8'));new=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    if p.get('source_manifest_sha256')!=sha(legacy) or old.get('source_dataset')!=HOST_SOURCE or old['files']!=new['files'] or old['profile']!=HOST_PROFILE or new['profile']!=HOST_PROFILE or new['protocol_id']!=PROTOCOL:raise ValueError('Source lineage not byte-identical')
    for f in new['files']:
        if sha(data/f['file'])!=f['sha256']:raise ValueError('Changed source observations')
    if p.get('artifact_sha256')!=sha(run/'pipeline.joblib') or p.get('training_config_sha256')!=sha(run/'training_config.json'):raise ValueError('Changed model/configuration')
    x=pd.read_parquet(data/'model_validation_inputs.parquet')[HOST_PROFILE['features']].head(8)
    pipe=joblib.load(run/'pipeline.joblib');scores=pipe.predict_proba(x)
    if not np.isfinite(scores).all() or not np.allclose(scores.sum(axis=1),1):raise ValueError('Invalid restored source predictions')
    if out.exists():raise FileExistsError('Fresh output required')
    out.mkdir(parents=True)
    for name in ['pipeline.joblib','training_config.json','result.json','system_provenance.json']:
        if (run/name).exists():shutil.copyfile(run/name,out/('prior_provenance_v4.json' if name=='system_provenance.json' else name))
    p.update(protocol_id=PROTOCOL,model_input_features=HOST_PROFILE['features'],
        compatible_current_source_manifest_sha256=sha(data/'manifest.json'),prior_provenance_sha256=sha(run/'system_provenance.json'),
        version_migration='v4 HIDS reused after exact source file, mapping, model and configuration checks; weights unchanged')
    write(out/'system_provenance.json',p)
    return out

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for name in ['data','run','out']:a.add_argument('--'+name,type=Path,required=True)
    p=a.parse_args();print(migrate(p.data,p.run,p.out))
