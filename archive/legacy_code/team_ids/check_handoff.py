"""Check delivered files and two saved fixture outputs; never execute a model or install packages."""
from pathlib import Path
import argparse,hashlib,json,math
from COMMON.backend.contract_runtime import validate
from COMMON.backend.output_fusion import check_batch

REQUIRED_CASES={'valid','missing_required','invalid_unit','nonfinite','inference_error','observation_absent'}

def check(root,manifest,output,repeat_output,expectations):
    root=Path(root).resolve();validate('ids_handoff',manifest)
    def local(name):
        if Path(name).is_absolute():raise ValueError('Handoff paths must be package-relative')
        p=(root/name).resolve()
        if not p.is_relative_to(root) or not p.is_file():raise ValueError('Missing file or path outside handoff package: '+name)
        return p
    for name,wanted in manifest['artifacts_sha256'].items():
        if hashlib.sha256(local(name).read_bytes()).hexdigest()!=wanted:raise ValueError('Artifact hash mismatch: '+name)
    for key in ['input_description','dependency_file','individual_policy_reference']:
        if manifest[key] not in manifest['artifacts_sha256']:raise ValueError('Required document must be fingerprinted: '+key)
        local(manifest[key])
    command=' '.join(manifest['run_command'])
    if '{input}' not in command or '{output}' not in command:raise ValueError('One inference command with {input} and {output} required')
    a=check_batch(output);b=check_batch(repeat_output)
    if output['system_sha256']!=manifest['system_sha256']:raise ValueError('Output does not match delivered system fingerprint')
    if output['modality']!=manifest['modality'] or output['contract_version']!=manifest['output_contract']:raise ValueError('Wrong delivered output contract/modality')
    for key in ['evaluation_id','split','modality','system_sha256']:
        if output[key]!=repeat_output[key]:raise ValueError('Repeat output system/evaluation changed')
    if output['split']!='demo':raise ValueError('Handoff smoke tests must be marked demo')
    expected={r['event_id']:r for r in expectations}
    if len(expected)!=len(expectations) or set(expected)!=set(a) or set(a)!=set(b):raise ValueError('Missing, duplicate or dropped fixture events')
    if not REQUIRED_CASES.issubset({r['kind'] for r in expectations}):raise ValueError('Required smoke test cases missing')
    kind_status={'valid':'ok','missing_required':'invalid_input','invalid_unit':'invalid_input','nonfinite':'invalid_input','inference_error':'error','observation_absent':'unavailable'}
    for event,e in expected.items():
        if e['kind'] not in kind_status or e['expected_status']!=kind_status[e['kind']]:raise ValueError('Invalid fixture expectation')
        x,y=a[event],b[event]
        if x['status']!=e['expected_status'] or y['status']!=e['expected_status']:raise ValueError('Wrong fixture status: '+event)
        if x['observation_id']!=y['observation_id'] or x['attack_type']!=y['attack_type']:raise ValueError('Repeat observation/type changed')
        if x['status']=='ok' and not math.isclose(x['attack_score'],y['attack_score'],rel_tol=0.,abs_tol=1e-6):raise ValueError('Repeat score changed beyond 1e-6')
    return {'accepted_checks':True,'release_id':manifest['release_id'],'events':len(a),'inference_command_executed_by_checker':False,
            'limits':['Outputs are submitted evidence; this check does not prove a clean environment, model accuracy or real cross-modal input compatibility.']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    for key in ['manifest','output','repeat-output','expectations']:p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args();read=lambda path:json.loads(path.read_text(encoding='utf-8'))
    print(json.dumps(check(args.root,read(args.manifest),read(args.output),read(args.repeat_output),read(args.expectations)),ensure_ascii=False,indent=2))
