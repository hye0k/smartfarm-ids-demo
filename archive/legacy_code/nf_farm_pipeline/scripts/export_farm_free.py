"""All selected original captures, provenance intact; scenario labels are weak labels."""
from pathlib import Path
import hashlib,json,tempfile,shutil,time
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from free_extractor import streamer,record,FEATURES,PROFILE,SETTINGS
ROOT=Path(__file__).resolve().parents[1]
CAPTURES=ROOT.parent/'스마트팜_데이터/Farm-Flow/source/Captures'

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    frame=pd.read_csv(ROOT/'reports/farm_capture_manifest.csv')
    selected=frame[frame.status.eq('selected_primary')]
    destination=ROOT/'data/farm_ip14';destination.mkdir(exist_ok=True)
    reports=[]
    for index,row in selected.iterrows():
        stem=hashlib.sha256(row.capture_id.encode()).hexdigest()[:16]
        out=destination/(stem+'.parquet');meta=destination/(stem+'.json')
        source=CAPTURES/row.relative_path
        assert sha(source)==row.sha256
        code_hash=sha(Path(__file__).with_name('free_extractor.py'))
        if meta.exists() and out.exists():
            old=json.loads(meta.read_text())
            if old.get('extractor_code_sha256')==code_hash and old.get('output_sha256')==sha(out) and old['source_sha256']==row.sha256:
                reports.append(old);print('cached',row.capture_id,old['flows'],flush=True);continue
        started=time.monotonic();buffer=[];writer=None;n=packets=ipbytes=errors=0
        try:
            with tempfile.TemporaryDirectory(prefix='farm_export_') as tmp:
                local=Path(tmp)/'capture.pcap';shutil.copyfile(source,local)
                for flow in streamer(local):
                    r=record(flow);errors+=flow.udps.tcp_parse_errors
                    r.update(row_id=f'{row.capture_id}:flow:{n}',capture_id=row.capture_id,
                        target_binary=int(row.target_binary),scenario_label=row.scenario_label,
                        month=row.month,label_scope=row.label_scope,feature_profile_id=PROFILE,
                        first_seen_ms=flow.bidirectional_first_seen_ms,last_seen_ms=flow.bidirectional_last_seen_ms)
                    n+=1;packets+=r['IN_PKTS']+r['OUT_PKTS'];ipbytes+=r['IN_BYTES']+r['OUT_BYTES'];buffer.append(r)
                    if len(buffer)>=10000:
                        table=pa.Table.from_pylist(buffer)
                        if writer is None:writer=pq.ParquetWriter(out,table.schema,compression='zstd')
                        writer.write_table(table);buffer=[]
                if buffer:
                    table=pa.Table.from_pylist(buffer)
                    if writer is None:writer=pq.ParquetWriter(out,table.schema,compression='zstd')
                    writer.write_table(table)
        finally:
            if writer is not None:writer.close()
        if n==0:raise RuntimeError('No flows: '+row.capture_id)
        report=dict(capture_id=row.capture_id,source_sha256=row.sha256,extractor_code_sha256=code_hash,
            output_file=out.name,output_sha256=sha(out),flows=n,flow_packet_total=packets,
            audited_ipv4_frames=int(row.ipv4_frames),packet_difference=int(row.ipv4_frames)-packets,
            ip_bytes=ipbytes,tcp_header_parse_errors=errors,scenario_label=row.scenario_label,
            target_binary=int(row.target_binary),seconds=round(time.monotonic()-started,2))
        meta.write_text(json.dumps(report,indent=2),encoding='utf-8');reports.append(report)
        print(json.dumps(report),flush=True)
    result=dict(status='exported_pending_accounting_review',feature_profile_id=PROFILE,
        extractor='NFStream 6.6.0 + TCPFields',settings=SETTINGS,captures=reports,
        total_flows=sum(r['flows'] for r in reports),selected_original_captures=len(reports),
        features=FEATURES,tcp_header_parse_errors=sum(r['tcp_header_parse_errors'] for r in reports),
        packet_difference=sum(r['packet_difference'] for r in reports),
        label_scope='capture scenario, not individually verified malicious flow',
        exact_nprobe_equivalence=False)
    (ROOT/'reports/farm_free_export.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('EXPORT_FINISHED',result['total_flows'],flush=True)
if __name__=='__main__':main()
