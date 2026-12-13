"""Licensed nProbe export orchestration. No license bypass and no silent fallback extractor."""
from pathlib import Path
import argparse,hashlib,json,os,re,subprocess
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent
CAPTURES=WORK/'스마트팜_데이터/Farm-Flow/source/Captures'
def sha(path):
    with Path(path).open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def dump(path,obj):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
def command(exe,pcap,out,fields):
    return [str(exe),'/c','-i',str(pcap),'-n','none','-V','9','-T',' '.join('%'+c for c in fields+['FIRST_SWITCHED','LAST_SWITCHED']),
            '-P',str(out),'-D','t','--csv-separator',',','--dont-nest-dump-dirs','-t','120','-d','60','-N','0','-W','-b','1']
def environment(exe):
    env=os.environ.copy();env['PATH']='C:/Windows/System32/Npcap;'+env.get('PATH','')
    result=subprocess.run([str(exe),'/c','--version'],env=env,cwd=exe.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
    text=result.stdout.decode('utf-8',errors='replace')
    # Do not publish host-bound system identifiers or license paths.
    clean='\n'.join(line for line in text.splitlines() if not re.search(r'SystemID|License file:',line,re.I))
    invalid=bool(re.search(r'invalid.*license|missing.*license|license.*invalid',text,re.I))
    state={'executable_exists':True,'binary_sha256':sha(exe),'version_exit_code':result.returncode,
           'license_appears_invalid':invalid,'redacted_version_output':clean,
           'source_exporter_version_reproduced':False,
           'timeout_note':'120-second active, 60-second idle are explicit current-tool defaults; original NF release settings are not proven identical.'}
    dump(ROOT/'reports/extractor_environment.json',state)
    return env,state
def run(exe,pilot=False):
    contract=json.loads((ROOT/'config/feature_contract.json').read_text(encoding='utf-8'))
    manifest=pd.read_csv(ROOT/'reports/farm_capture_manifest.csv')
    selected=manifest[manifest.status=='selected_primary']
    if pilot:selected=selected[selected.scenario_label=='Normal'].head(1)
    env,state=environment(exe)
    if state['license_appears_invalid']:
        raise RuntimeError('No valid nProbe license. PCAP export is not complete. No empty-column or alternate-extractor fallback is permitted.')
    for row in selected.itertuples():
        source=(CAPTURES/row.relative_path).resolve();assert sha(source)==row.sha256
        dest=ROOT/'exports'/row.sha256[:16];dest.mkdir(parents=True,exist_ok=True)
        if (dest/'job.json').exists():raise RuntimeError(f'Existing job: preserve it rather than mixing extraction runs: {dest}')
        args=command(exe,source,dest,contract['export_fields'])
        result=subprocess.run(args,env=env,cwd=exe.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=1800)
        log=result.stdout.decode('utf-8',errors='replace');(dest/'export.log').write_text(log,encoding='utf-8')
        output=[p for p in dest.rglob('*') if p.is_file() and p.name not in ['job.json','export.log']]
        successful=result.returncode==0 and not re.search(r'license.*(?:invalid|missing)|invalid.*license|demo.*limit|limited to.*flows',log,re.I) and bool(output)
        job={'capture_id':row.capture_id,'relative_path':row.relative_path,'pcap_sha256':row.sha256,
             'scenario_label':row.scenario_label,'target_binary':int(row.target_binary),'label_scope':row.label_scope,
             'binary_sha256':state['binary_sha256'],'arguments':args,'exit_code':result.returncode,
             'success':successful,'pilot':pilot,'outputs':[{'path':p.relative_to(dest).as_posix(),'sha256':sha(p)} for p in output]}
        dump(dest/'job.json',job)
        if not successful:raise RuntimeError('Extraction failed or was limited. Inspect job; do not restart to evade a license limit.')
        print('Exported capture',row.capture_id,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--nprobe',type=Path,default=ROOT/'tools/nprobe_portable/app/nprobe.exe');p.add_argument('--pilot',action='store_true');a=p.parse_args();run(a.nprobe.resolve(),a.pilot)
