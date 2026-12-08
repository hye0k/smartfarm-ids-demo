"""Input capability audit only. Does not learn models, weights or missing-value statistics."""
from archive.legacy_code.independent_ids.inputs import adapt,validate_spec

def assess(cases,spec):
    validate_spec(spec)
    rows=[adapt(case,spec) for case in cases]
    all_missing=[]
    for f in spec['features']:
        # Whole-feature unavailability must not masquerade as occasional missing values.
        usable=any(r['status']=='ok' and not r['frame'][f].isna().all() for r in rows)
        if not usable:all_missing.append(f)
    observed=bool(cases) and all(c.get('pairing_kind')=='observed' and c.get('pairing_reference') for c in cases)
    return {'modality':spec['modality'],'cases':len(cases),'ok':sum(r['status']=='ok' for r in rows),
        'failed':sum(r['status']!='ok' for r in rows),'features_with_no_usable_observation':all_missing,
        'all_missing_features':all_missing,'structurally_missing_fields':sorted({f for r in rows if r['diagnostics'].get('reason')=='structurally_unavailable_fields' for f in r['diagnostics']['fields']}),
        'observed_pairing_declared':observed,'pairing_kind':'observed' if observed else 'synthetic_or_unverified',
        'pairing_verification_reference':None,'input_adapter_ready':observed and not all_missing and any(r['status']=='ok' for r in rows),
        'note':'Pairing declarations require source evidence review. This is not a performance or weight-selection result.'}

if __name__=='__main__':
    from pathlib import Path
    import argparse,json
    from archive.legacy_code.cross_dataset.prepare import sha,write
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['cases','input-spec','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--evaluation-id',required=True);p.add_argument('--target-dataset',action='append',default=[]);a=p.parse_args()
    cases=[json.loads(s) for s in a.cases.read_text(encoding='utf-8').splitlines() if s.strip()]
    r=assess(cases,json.loads(a.input_spec.read_text(encoding='utf-8')))
    r.update(evaluation_id=a.evaluation_id,input_spec_sha256=sha(a.input_spec),adapter_sha256=sha(Path(__file__).with_name('inputs.py')),
        target_datasets=a.target_dataset,model_development_used_target=False)
    write(a.out,r)
