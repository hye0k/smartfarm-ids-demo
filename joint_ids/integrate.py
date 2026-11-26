"""Frozen four models -> same-IDS averages -> paired calibration/test -> replay."""
from pathlib import Path
import argparse,hashlib,json,uuid
from datetime import datetime,timezone
import numpy as np
import joblib
from joint_ids.common import ROLES,dataset,load_view,read,write,sha,probabilities,score,prediction_frame
from backend.fusion_selection import select_policy
from backend.fusion_evaluation import evaluate_frozen_policy
from backend.weighted_fusion import weighted_fuse
from backend.contract_runtime import validate


def locked_models(data,lock_path,technical):
    lock=read(lock_path);m=dataset(data)
    if lock['protocol_version']!='joint-v2' or lock['technical_check_only']!=technical:raise ValueError('Wrong final/technical lock')
    if lock['data_manifest_sha256']!=sha(data/'manifest.json'):raise ValueError('Dataset differs from lock')
    pipes={}
    for e in lock['models']:
        path=Path(e['run_path'])
        for filename,key in [('pipeline.joblib','artifact_sha256'),('feature_contract.json','profile_sha256'),('manifest.json','manifest_sha256'),('run_meta.json','run_meta_sha256'),('training_config.json','training_config_sha256')]:
            if sha(path/filename)!=e[key]:raise ValueError('Locked artifact changed: '+filename)
        pipes[e['role']]=joblib.load(path/'pipeline.joblib')
    if set(pipes)!=set(ROLES):raise ValueError('Four role models required')
    return lock,m,pipes


def stage(data,lock_path,stage_name,out,selection_path=None,technical=False):
    if out.exists():raise FileExistsError('Fresh stage output required')
    lock,m,pipes=locked_models(data,lock_path,technical);classes=m['class_order']
    if stage_name=='test' and not selection_path:raise ValueError('Test requires saved calibration selection')
    selected=read(selection_path) if selection_path else None
    if selected and (selected.get('joint_lock_sha256')!=sha(lock_path) or selected.get('joint_data_manifest_sha256')!=sha(data/'manifest.json')):raise ValueError('Selection is not bound to these models and data')
    part='model_validation' if technical else ('fusion_validation' if stage_name=='calibrate' else 'test')
    individual={};branch={};references={};index=None;view_data={}
    for modality in ['nids','hids']:
        x,i=load_view(data,part,modality)
        if technical:
            # Exercise end-to-end plumbing on model-validation examples ONLY.
            take=np.arange(len(i))%2==(0 if stage_name=='calibrate' else 1);x=x.loc[take];i=i.loc[take]
        if index is not None and index.pair_id.tolist()!=i.pair_id.tolist():raise ValueError('Cross-view ID mismatch')
        index=i.reset_index(drop=True);view_data[modality]=x.reset_index(drop=True)
        roles=[r for r in ROLES if ROLES[r][0]==modality]
        for role in roles:individual[role]=probabilities(pipes[role],x,classes)
        branch[modality]=sum(individual[r] for r in roles)/2
        fingerprints=[{k:e[k] for k in ['role','model_id','artifact_sha256']} for e in lock['models'] if e['role'] in roles]
        digest=hashlib.sha256(json.dumps(fingerprints,sort_keys=True).encode()).hexdigest()
        references[modality]={'model_id':'joint-v2-'+modality+'-soft-vote-'+digest[:12],'model_sha256':digest}
    split='validation' if stage_name=='calibrate' else 'test';rows=[]
    for pos,row in index.iterrows():
        rows.append({'pair_id':row.pair_id,'nids_observation_id':row.nids_observation_id,'hids_observation_id':row.hids_observation_id,
            'split':split,'target_binary':int(row.target_binary),
            'nids_score':float(1-branch['nids'][pos,0]),'hids_score':float(1-branch['hids'][pos,0]),
            'nids_attack_detected':bool(branch['nids'][pos].argmax()!=0),'hids_attack_detected':bool(branch['hids'][pos].argmax()!=0)})
    provenance={'kind':'synthetic_fixture' if technical else 'real_paired','split':split,'pairing_verified':True,
        'pairing_reference':'joint-v2 publisher-correlated identical source rows; manifest SHA256 '+sha(data/'manifest.json'),
        'split_review_reference':'joint-v2 connected nominal-time/resource groups, network purge; not host/run-independent proof',
        'benchmark_scope':'publisher-correlated release benchmark, not raw independently reverified field events'}
    package={'rows':rows,'provenance':provenance,'model_references':references}
    if stage_name=='calibrate':
        result=select_policy(rows,provenance,references)
        result.update(joint_lock_sha256=sha(lock_path),joint_data_manifest_sha256=sha(data/'manifest.json'),
            technical_check_only=technical,pairing_scope=provenance['benchmark_scope'])
    else:
        result=evaluate_frozen_policy(rows,provenance,references,selected)
        result.update(technical_check_only=technical,selection_sha256=sha(selection_path),
            joint_lock_sha256=sha(lock_path),joint_data_manifest_sha256=sha(data/'manifest.json'),
            pairing_scope=provenance['benchmark_scope'])
    out.mkdir(parents=True);write(out/'paired_scores.json',package);write(out/'selection.json' if stage_name=='calibrate' else out/'evaluation.json',result)
    comparisons={r:score(index,p,classes) for r,p in individual.items()}
    comparisons.update({k+'_average':score(index,p,classes) for k,p in branch.items()})
    write(out/'branch_metrics.json',{'technical_check_only':technical,'partition':part,'results':comparisons,'test_used':not technical and stage_name=='test'})
    for modality,prob in branch.items():prediction_frame(index,prob,classes).to_parquet(out/(modality+'_predictions.parquet'),index=False)
    if stage_name=='test':
        replay=web_replay(index,view_data,branch,classes,references,selected['policy'],m,lock_path,selection_path,technical)
        write(out/'web_replay.json',replay)
    return result


def web_replay(index,views,probs,classes,refs,policy,m,lock_path,selection_path,technical):
    run_id=str(uuid.uuid4());normal=np.where(index.target_binary.eq(0))[0];attack=np.where(index.target_binary.eq(1))[0]
    positions=list(normal[:4])+list(attack[:4]);events=[]
    for seq,pos in enumerate(positions,1):
        row=index.iloc[pos];predictions=[]
        for modality in ['nids','hids']:
            values=probs[modality][pos];label=classes[int(values.argmax())]
            prediction={'contract_version':'0.1.0','run_id':run_id,'event_id':row.pair_id,
                'observation_id':row[modality+'_observation_id'],'modality':modality,'status':'ok',
                **refs[modality],'model_version':'smoke-only' if technical else 'joint-v2','algorithm':'soft_vote',
                'feature_profile_id':m['profiles'][modality]['feature_profile_id'],'label_namespace':'x_iiotid_joint_v2',
                'normal_label':'Normal','predicted_label':label,'class_probabilities':{c:float(v) for c,v in zip(classes,values)},
                'attack_detected':label!='Normal','attack_score':float(1-values[0]),'fault_detected':None,'fault_score':None,
                'score_semantics':'uncalibrated_model_probability','evidence':[],'latency_ms':0,
                'limitations':m['limitations']+['Eight selected benchmark examples, not chronological traffic or detection latency'], 'error_code':None}
            validate('prediction',prediction);predictions.append(prediction)
        pairing={'verified':True,'event_id':row.pair_id,'observation_ids':{p['modality']:p['observation_id'] for p in predictions},
            'verification_reference':'publisher row correlation; '+m['source_sha256']}
        w=weighted_fuse(predictions,'same_event',policy,pairing)
        alarm=any(p['attack_detected'] for p in predictions)
        legacy={'contract_version':'0.1.0','run_id':run_id,'event_id':row.pair_id,'policy_version':'or-v1','linkage':'same_event',
            'integration_scope':'same_event_evidence','fused':True,'state':'attack_suspected_fault_unknown' if alarm else 'insufficient_evidence',
            'attack_detected':alarm,'fault_detected':None,'type_disagreement':predictions[0]['predicted_label']!=predictions[1]['predicted_label'],
            'branch_predictions':predictions,'limitations':m['limitations']}
        validate('fusion',legacy)
        packets=views['nids'].iloc[pos]['total_packet'];packets=float(packets) if np.isfinite(packets) else None
        events.append({'seq':seq,'replay_offset_ms':seq*3000,'asset_ids':['gateway-01','server-01'] if w['attack_detected'] else [],
            'result':legacy,'weighted_result':w,'packets':packets,'assumedFault':False,'scenarioId':'recorded',
            'source_mode':'technical_fixture' if technical else 'benchmark_model'})
    report={'contract_version':'0.1.0','run_id':run_id,'mode':'mock' if technical else 'model',
        'generated_at':datetime.now(timezone.utc).isoformat(),'scenario_id':'recorded','integration_scope':'same_event_evidence',
        'provenance_summary':['Publisher-correlated X-IIoTID rows; raw alignment not independently reverified; not smart-farm field data'],
        'model_versions':[r['model_id'] for r in refs.values()],'processed_events':len(events),'failed_events':0,
        'results':[e['result'] for e in events], 'recommendations':[{'code':'HUMAN_REVIEW','target_asset_ids':['gateway-01','server-01'],
            'text':'개별 경고와 원본 통신·호스트 기록을 대조하세요. 고장·감염 위치·농장 피해는 확정하지 않습니다.','human_review_required':True}],
        'auto_action_executed':False,'metrics':None,'limitations':m['limitations']+['Selected examples; full evaluation metrics are in evaluation.json, not this example report']}
    validate('report',report)
    return {'protocol_version':'joint-v2','dataset_id':m['dataset_id'],'technical_check_only':technical,
        'data_manifest_sha256':read(lock_path)['data_manifest_sha256'],
        'model_lock_sha256':sha(lock_path),'selection_sha256':sha(selection_path),'policy':policy,'events':events,
        'report':{'contract_version':'0.2.0-experimental','report_kind':'weighted_benchmark','legacy_report':report,
            'weighted_results':[e['weighted_result'] for e in events],'metrics':None,'auto_action_executed':False}}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--lock',type=Path,required=True)
    p.add_argument('--stage',choices=['calibrate','test'],required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--selection',type=Path);p.add_argument('--technical-check',action='store_true');a=p.parse_args()
    r=stage(a.data,a.lock,a.stage,a.out,a.selection,a.technical_check)
    print('Technical plumbing only' if a.technical_check else 'Frozen paired benchmark stage completed')


if __name__=='__main__':main()
