"""Small real-PCAP compatibility probe; not a semantic-equivalence certificate."""
import os
from pathlib import Path
import json, shutil, tempfile

DLL_HANDLE = os.add_dll_directory(r'C:\Windows\System32\Npcap') if os.name == 'nt' else None
from nfstream import NFStreamer
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

def main():
    manifest = pd.read_csv(ROOT / 'reports/farm_capture_manifest.csv')
    captures = ROOT.parent / '스마트팜_데이터/Farm-Flow/source/Captures'
    results = []
    for label in ['Normal', 'BotNet_DDOS']:
        row = manifest[(manifest.scenario_label == label) & (manifest.status == 'selected_primary')].iloc[0]
        with tempfile.TemporaryDirectory(prefix='farm_nfstream_') as tmp:
            local = Path(tmp) / 'capture.pcap'
            shutil.copyfile(captures / row.relative_path, local)
            flows = NFStreamer(source=str(local), accounting_mode=1,
                idle_timeout=60, active_timeout=120, statistical_analysis=True,
                n_dissections=0, n_meters=1, max_nflows=100, bpf_filter='ip').to_pandas()
            fields = ['protocol', 'src2dst_packets', 'dst2src_packets', 'src2dst_bytes',
                'dst2src_bytes', 'src2dst_duration_ms', 'dst2src_duration_ms',
                'bidirectional_min_ps', 'bidirectional_max_ps']
            results.append({'capture_id': row.capture_id, 'scenario_label':label,
                'pilot_flow_limit':100, 'flows_read':len(flows),
                'missing_required_fields':[f for f in fields if f not in flows],
                'required_fields_nonmissing': bool(flows[fields].notna().all().all()),
                'sample':flows[fields].head(3).to_dict(orient='records')})
    report = {'extractor':'NFStream 6.6.0', 'accounting_mode':'IP bytes',
        'status':'real_pcap_read_passed', 'nf_nprobe_semantic_equivalence_verified':False,
        'handoff_ready':False, 'captures':results}
    (ROOT/'reports/nfstream_pilot.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))

if __name__ == '__main__':
    main()
