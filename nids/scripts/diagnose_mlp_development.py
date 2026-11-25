"""Input/label checks on train and validation only; never change the data."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def main():
    features=json.loads((ROOT/'config/feature_contract.json').read_text(encoding='utf-8'))['features']
    reports={}
    for split in ['train','validation']:
        frame=pd.read_parquet(ROOT/f'data/ip13/nf_{split}.parquet')
        # Actual feature grouping, rather than treating a hash match as proof.
        grouped=frame.groupby(features,dropna=False,sort=False)
        sizes=grouped.size()
        types=grouped.attack_fine.nunique()
        binary=grouped.target_binary.nunique()
        reports[split]=dict(rows=len(frame),unique_inputs=len(sizes),
            duplicate_excess_rows=int((sizes-1).sum()),
            rows_in_repeated_groups=int(sizes[sizes>1].sum()),
            exact_type_conflict_groups=int((types>1).sum()),
            binary_conflict_groups=int((binary>1).sum()),
            class_counts=frame.attack_fine.value_counts().to_dict(),
            normal_share=float(frame.target_binary.eq(0).mean()))
    report=dict(scope='development partitions only; descriptive, not a predictor',
        splits=reports,test_used=False,farm_used=False,
        interpretation='Class proportions differ between train and validation; this alone does not prove model overfitting or label errors. No rows removed/relabelled.')
    (ROOT/'reports/b_pytorch_development_diagnostic.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
