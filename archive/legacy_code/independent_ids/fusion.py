"""Output-only weighted fusion, gated by actual per-team adapter acceptance evidence."""
from pathlib import Path
import argparse,json
from archive.legacy_code.independent_ids import PROTOCOL
from archive.legacy_code.cross_dataset.prepare import sha,write
from COMMON.backend.output_fusion import select,evaluate

def validate_handoff(provenance,spec,adapter_report,batch):
    from archive.legacy_code.independent_ids.inputs import validate_spec
    validate_spec(spec)
    if provenance.get('protocol_id')!=PROTOCOL or provenance.get('modality')!=batch['modality'] or spec['modality']!=batch['modality']:raise ValueError('Wrong independent handoff')
    if provenance.get('technical_check_only') is not False:raise ValueError('Completed model required')
    if provenance.get('model_input_features')!=spec['features']:raise ValueError('Team input definition mismatch')
    if adapter_report.get('evaluation_id')!=batch['evaluation_id'] or adapter_report.get('pairing_kind')!='observed' or not adapter_report.get('pairing_verification_reference'):raise ValueError('Observed pairing approval required')
    if adapter_report.get('input_adapter_ready') is not True or adapter_report.get('structurally_missing_fields')!=[] or adapter_report.get('all_missing_features')!=[]:raise ValueError('Target input adapter is not approved')
    if adapter_report.get('model_development_used_target') is not False:raise ValueError('Target may not develop individual models')
    if not adapter_report.get('target_datasets'):raise ValueError('Actual target dataset lineage required')
    for name in ['training_datasets','preprocessing_fit_datasets','individual_model_selection_datasets']:
        if not provenance.get(name):raise ValueError('Model source lineage required')
        if set(provenance[name])&set(adapter_report.get('target_datasets',[])):raise ValueError('Training/target source overlap requires a separately reviewed protocol')
    if provenance.get('target_used_for_model_fit') is not False or provenance.get('target_used_for_model_selection') is not False:raise ValueError('Target model-development use forbidden')

def run(stage,nids,hids,truth,nrun,hrun,nreport,hreport,out,policy=None):
    batches=[json.loads(p.read_text(encoding='utf-8')) for p in [nids,hids]]
    for batch,folder,report_file in zip(batches,[nrun,hrun],[nreport,hreport]):
        pr=json.loads((folder/'system_provenance.json').read_text(encoding='utf-8'));spec=json.loads((folder/'input_spec.json').read_text(encoding='utf-8'));report=json.loads(report_file.read_text(encoding='utf-8'))
        if batch['system_sha256']!=sha(folder/'system_provenance.json') or pr.get('input_spec_sha256')!=sha(folder/'input_spec.json'):raise ValueError('Changed model/input-spec handoff')
        if report.get('input_spec_sha256')!=sha(folder/'input_spec.json') or report.get('adapter_sha256')!=pr.get('adapter_sha256'):raise ValueError('Adapter report version mismatch')
        validate_handoff(pr,spec,report,batch)
    t=json.loads(truth.read_text(encoding='utf-8'))
    if t.get('pairing_kind')!='observed':raise ValueError('Synthetic pairing cannot select or test quantitative fusion policy')
    result=select(*batches,t) if stage=='select' else evaluate(*batches,t,json.loads(policy.read_text(encoding='utf-8')))
    result['experiment_protocol']=PROTOCOL;result['adapter_report_sha256']={'nids':sha(nreport),'hids':sha(hreport)};write(out,result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['select','test'])
    for name in ['nids','hids','truth','nids-run','hids-run','nids-adapter-report','hids-adapter-report','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--policy',type=Path);a=p.parse_args()
    if a.stage=='test' and a.policy is None:p.error('--policy required')
    run(a.stage,a.nids,a.hids,a.truth,a.nids_run,a.hids_run,a.nids_adapter_report,a.hids_adapter_report,a.out,a.policy)
