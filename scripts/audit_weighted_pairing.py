"""Inspect raw X-IIoTID schema/provenance, not held-out model scores or labels."""
import argparse,csv,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--provenance',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    provenance=json.loads(args.provenance.read_text(encoding='utf-8'))
    with args.raw.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    if digest!=provenance['csv_sha256']:raise ValueError('Source checksum mismatch')
    with args.raw.open(encoding='utf-8-sig',newline='') as stream:columns=next(csv.reader(stream))
    nids=json.loads((ROOT/'nids/config/feature_contract.json').read_text(encoding='utf-8'))
    hids=json.loads((ROOT/'hids/config/feature_contract.json').read_text(encoding='utf-8'))
    candidates={'PROTOCOL':'Protocol','IN_BYTES':'Scr_ip_bytes','OUT_BYTES':'Des_ip_bytes',
                'IN_PKTS':'Scr_pkts','OUT_PKTS':'Des_pkts'}
    mappings=[dict(nids_feature=f,source_column=candidates.get(f),
        status='candidate_requires_definition_direction_and_missingness_review' if f in candidates and candidates[f] in columns else 'unavailable_from_released_columns') for f in nids['features']]
    missing=[r['nids_feature'] for r in mappings if r['status']=='unavailable_from_released_columns']
    result=dict(source_file=args.raw.name,source_sha256=digest,source_columns=len(columns),
        provenance=provenance['provenance'],nids_profile=nids['feature_profile_id'],
        hids_profile=hids['feature_profile_id'],nids_feature_audit=mappings,
        unavailable_nids_features=missing,host_features_present=sum(f in columns for f in hids['features']),
        host_features_required=len(hids['features']),
        alignment_metadata_present=[c for c in ['Date','Timestamp','Scr_IP','Des_IP','Duration'] if c in columns],
        existing_current_models_joint_evaluation_ready=False,pairing_verified=False,
        time_quality_review_required=True,performance_evaluated=False,
        conclusion='Current NF/Farm NIDS cannot consume this CSV without missing-feature fabrication. Do not pad missing features or replace directional duration with connection duration.',
        next_options=['Obtain matched network PCAP plus host logs and re-extract all 13 NIDS features, then verify host/time alignment',
                      'Or develop a separately named X-network model/profile using observed features and the same blocked splits as X-HIDS',
                      'Keep current NF/Farm and X-HIDS as independent baselines; no invented real-event pairing'])
    with args.out.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(dict(nids_candidates=len(mappings)-len(missing),unavailable=missing,
        host_features_present=result['host_features_present'],ready=False)))


if __name__=='__main__':main()
