"""Import per-capture exports; provenance and scenario labels never come from row-number joins."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    with Path(path).open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def clean(frame,features):
    frame=frame.rename(columns=lambda c:str(c).strip().lstrip('#%').strip())
    absent=set(features)-set(frame)
    if absent:raise ValueError('Missing exported columns; never fill absent fields: '+','.join(sorted(absent)))
    out=frame[features].copy()
    for c in features:
        value=pd.to_numeric(out[c],errors='coerce').astype('float64')
        out[c]=value.where(np.isfinite(value)&(value>=0))
    if out.isna().all().any():raise ValueError('At least one exported feature is wholly nonnumeric/missing; schema compatibility not established')
    return out
def main():
    contract=json.loads((ROOT/'config/feature_contract.json').read_text(encoding='utf-8'))
    features=contract['features'];manifest=pd.read_csv(ROOT/'reports/farm_capture_manifest.csv')
    expected=manifest[manifest.status=='selected_primary'].set_index('capture_id')
    allparts=[];captures=set();rows=[]
    for jobfile in sorted((ROOT/'exports').rglob('job.json')):
        job=json.loads(jobfile.read_text(encoding='utf-8'));cid=job['capture_id']
        if not job['success'] or job['pilot']:continue
        if cid not in expected.index or cid in captures:raise ValueError('Unselected or duplicate capture job')
        source=expected.loc[cid]
        if source.sha256!=job['pcap_sha256'] or source.scenario_label!=job['scenario_label']:raise ValueError('Capture/label provenance mismatch')
        count=0
        for item in job['outputs']:
            path=jobfile.parent/item['path']
            if sha(path)!=item['sha256']:raise ValueError('Changed export file')
            # A non-CSV file is not silently interpreted as successful data.
            raw=pd.read_csv(path,sep=',');part=clean(raw,features)
            part['row_id']=[cid+':'+str(i) for i in range(count,count+len(part))];count+=len(part)
            part['capture_id']=cid;part['month']=source.month
            part['scenario_label']=source.scenario_label;part['target_binary']=int(source.target_binary)
            part['label_scope']='capture_scenario';allparts.append(part)
        if not count:raise ValueError('Selected capture has no exported IP flows; audit before accepting coverage')
        captures.add(cid);rows.append({'capture_id':cid,'scenario_label':source.scenario_label,'rows':count})
    missing=set(expected.index)-captures
    if missing:raise RuntimeError(f'Target incomplete: {len(missing)} selected captures have no accepted full export')
    if not allparts:raise RuntimeError('No real Farm exports. Do not create target data from NF or synthetic rows.')
    full=pd.concat(allparts,ignore_index=True)
    assert full.row_id.is_unique and full.target_binary.nunique()==2
    (ROOT/'data').mkdir(exist_ok=True);full.to_parquet(ROOT/'data/farm_netflow.parquet',index=False)
    pd.DataFrame(rows).to_csv(ROOT/'reports/target_flow_support.csv',index=False)
    report={'status':'real_exports_imported','rows':len(full),'capture_count':len(captures),
      'normal':int(full.target_binary.eq(0).sum()),'attack_scenario':int(full.target_binary.eq(1).sum()),
      'features':len(features),'label_scope':'capture_scenario','arp_scenario_in_primary':False,
      'original_csv_row_count_not_reused':True,'semantic_profile_review_required':True}
    (ROOT/'reports/target_import.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
if __name__=='__main__':main()
