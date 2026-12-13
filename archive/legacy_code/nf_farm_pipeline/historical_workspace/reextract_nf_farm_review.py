"""Read-only full original-PCAP re-extraction verification against frozen Farm data."""
from pathlib import Path
import sys,tempfile,shutil,json,time
import pandas as pd,numpy as np

root=Path(__file__).resolve().parents[1];repo=root/'smartfarm-ids-demo'
sys.path.insert(0,str(root/'nids_nf_farm_ready/scripts'))
sys.path.insert(0,str(repo))
from free_extractor import streamer,record,SETTINGS
from team_ids.network import FEATURES
from cross_dataset.prepare import sha
out=root/'output/audit/nids_full_review_20261129';out.mkdir(parents=True,exist_ok=True)
def main():
 farm=pd.read_parquet(repo/'data/team_v7/nids_farm_external/farm_external.parquet')
 manifest=pd.read_csv(repo/'data/team_v7/nids_farm_external/farm_capture_manifest.csv').set_index('capture_id')
 captures=root/'스마트팜_데이터/Farm-Flow/source/Captures'
 reports=[]
 for capture_id,expected in farm.groupby('capture_id',sort=False):
  started=time.monotonic();m=manifest.loc[capture_id];path=captures/m.relative_path
  print('checking',capture_id,len(expected),flush=True)
  source_hash=sha(path);assert source_hash==m.sha256
  actual=[];parse_errors=0
  with tempfile.TemporaryDirectory(prefix='nf_farm_review_') as tmp:
   local=Path(tmp)/'source.pcap';shutil.copyfile(path,local)
   for flow in streamer(local):
    values=record(flow);parse_errors+=flow.udps.tcp_parse_errors
    actual.append([values[c] for c in FEATURES]+[flow.bidirectional_first_seen_ms,flow.bidirectional_last_seen_ms])
  columns=FEATURES+['first_seen_ms','last_seen_ms']
  mismatch={};rows_same=len(actual)==len(expected)
  if rows_same:
   a=np.asarray(actual,dtype=np.float64);e=expected[columns].to_numpy(dtype=np.float64)
   mismatch={c:int((a[:,i]!=e[:,i]).sum()) for i,c in enumerate(columns)}
  result={'capture_id':capture_id,'source_hash_verified':True,'rows_original':len(expected),'rows_reextracted':len(actual),'row_count_match':rows_same,'mismatches':mismatch,'tcp_parse_errors':parse_errors,'seconds':round(time.monotonic()-started,2)}
  reports.append(result);(out/'reextraction_progress.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
  print(json.dumps(result),flush=True)
 report={'settings':SETTINGS,'selected_captures':len(reports),'total_rows_reextracted':sum(r['rows_reextracted'] for r in reports),'all_equal':all(r['row_count_match'] and not any(r['mismatches'].values()) for r in reports),'tcp_parse_errors':sum(r['tcp_parse_errors'] for r in reports),'captures':reports,'scope':'Checks reproducibility of our NFStream export from original PCAP; does not certify equality to the unavailable historical nProbe exporter.'}
 (out/'full_reextraction.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print('DONE',report['all_equal'],flush=True)

if __name__=='__main__':main()
