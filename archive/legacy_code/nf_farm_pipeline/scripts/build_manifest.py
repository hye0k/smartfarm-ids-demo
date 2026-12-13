"""Audit existing Farm originals. This reads packets; it does NOT imitate NetFlow extraction."""
from pathlib import Path
from collections import Counter
import hashlib,json,sys
import dpkt
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent
CAPTURES=WORK/'스마트팜_데이터/Farm-Flow/source/Captures'
def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def inspect(path):
    counts=Counter();first=last=None
    with path.open('rb') as h:
        magic=h.read(4);h.seek(0)
        reader=dpkt.pcapng.Reader(h) if magic==b'\x0a\x0d\x0d\x0a' else dpkt.pcap.Reader(h)
        link=reader.datalink()
        for stamp,buf in reader:
            stamp=float(stamp);first=stamp if first is None else min(first,stamp);last=stamp if last is None else max(last,stamp)
            counts['frames']+=1
            try:
                if link==1:packet=dpkt.ethernet.Ethernet(buf).data
                elif link==113:packet=dpkt.sll.SLL(buf).data
                elif link in [101,228]:packet=dpkt.ip.IP(buf)
                else:counts['unsupported_link_frames']+=1;continue
                if isinstance(packet,dpkt.ip.IP):
                    counts['ipv4_frames']+=1;counts[f'ip_protocol_{packet.p}']+=1
                    if packet.off & (dpkt.ip.IP_MF|dpkt.ip.IP_OFFMASK):counts['fragmented_ipv4_frames']+=1
                elif isinstance(packet,dpkt.arp.ARP):counts['arp_frames']+=1
                elif isinstance(packet,dpkt.ip6.IP6):counts['ipv6_frames']+=1
                else:counts['other_frames']+=1
            except (dpkt.UnpackError,ValueError,IndexError):counts['decode_errors']+=1
    return {'datalink':link,'first_epoch':first,'last_epoch':last,**dict(counts)}

def main():
    report=ROOT/'reports';report.mkdir(parents=True,exist_ok=True)
    allfiles=sorted(CAPTURES.rglob('*.pcap'))
    originals=[p for p in allfiles if 'original' in p.stem.lower()]
    inventory=[];seen={}
    for i,p in enumerate(originals):
        rel=p.relative_to(CAPTURES);month,label=rel.parts[:2]
        with p.open('rb') as h:digest=hashlib.file_digest(h,'sha256').hexdigest()
        row={'capture_id':f'farm:{month}:{label}:{p.stem}','relative_path':rel.as_posix(),
             'scenario_label':label,'target_binary':int(label!='Normal'),'label_scope':'capture_scenario_not_verified_per_flow',
             'bytes':p.stat().st_size,'sha256':digest,'month':month}
        try:row.update(inspect(p));row['parse_ok']=True
        except Exception as e:row.update(parse_ok=False,parse_error=type(e).__name__+': '+str(e))
        if digest in seen:row.update(status='excluded_duplicate_original',duplicate_of=seen[digest])
        elif label=='Arp_Spoofing':row['status']='excluded_primary_arp_scenario'
        elif not row['parse_ok'] or row.get('ipv4_frames',0)==0:row['status']='excluded_no_valid_ipv4'
        else:row['status']='selected_primary'
        seen[digest]=row['capture_id'];inventory.append(row)
        print(f'capture audit {i+1}/{len(originals)}: {label}',flush=True)
    frame=pd.DataFrame(inventory);frame.to_csv(report/'farm_capture_manifest.csv',index=False)
    for c in ['frames','ipv4_frames','arp_frames','ipv6_frames','decode_errors']:
        if c not in frame:frame[c]=0
    summary={'all_pcap_files':len(allfiles),'original_pcap_files':len(originals),
        'excluded_segment_files':len(allfiles)-len(originals),'selected_originals':int(frame.status.eq('selected_primary').sum()),
        'selected_scenarios':sorted(frame.loc[frame.status.eq('selected_primary'),'scenario_label'].unique()),
        'by_status':{str(k):int(v) for k,v in frame.status.value_counts().items()},
        'frame_counts':{c:int(frame[c].fillna(0).sum()) for c in ['frames','ipv4_frames','arp_frames','ipv6_frames','decode_errors']},
        'label_policy_evidence':'Publisher add_labels.py assigns traffic from parent folder, is_attack=0 only for Normal. Preserved scenario-level labels, not verified per-flow maliciousness.',
        'selection_policy':'Original files only; never mix originals and 5-second segments. SHA256 duplicate originals excluded. ARP scenarios excluded from primary IPv4 NetFlow evaluation; never call this full Farm-Flow coverage.',
        'csv_warning':'Publisher combine_logs.py concatenates Zeek and flowmeter lines with zip, without a flow-key join. Do not transfer CSV labels by row number to re-extracted flows.',
        'nprobe_export_completed':False,'handoff_ready':False}
    dump(report/'farm_capture_audit.json',summary)
    dump(ROOT/'config/label_policy.json',{'method':'publisher_capture_scenario','normal_folder':'Normal',
        'primary_excluded_scenarios':['Arp_Spoofing'],'unsupported':'non-IPv4 packets are outside primary NF-v2 schema; report skipped counts',
        'do_not':'Do not label by predicted type or by CSV row number; do not map ARP directly to NF MITM.'})
    print(json.dumps(summary,ensure_ascii=True),flush=True)

if __name__=='__main__':main()
