"""Export deterministic public NF examples through the frozen NIDS, without fitting."""
from pathlib import Path
import argparse, hashlib, json, sys
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nids.b_role.type_ensemble import TypeEnsemble

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    torch.set_num_threads(2)
    model = TypeEnsemble(args.package)
    folder = ROOT / 'data/team_v7/nids_development'
    inputs = pd.read_parquet(folder / 'source_test_inputs.parquet')
    labels = pd.read_parquet(folder / 'source_test_labels.parquet')
    joined = inputs.merge(labels[['row_id', 'attack_fine']], on='row_id', validate='one_to_one')
    # Selection uses source ID/label/protocol only, before examining model predictions.
    chosen = joined.sort_values('row_id').groupby(['attack_fine', 'PROTOCOL'], sort=True).head(1).reset_index(drop=True)
    predictions = model.predict_frame(chosen[model.features])
    rows = []
    for i, row in chosen.iterrows():
        prediction = predictions.iloc[i]
        score = float(prediction.attack_score) if prediction.attack_score is not None else None
        rows.append(dict(sample_id=row.row_id, source_label=row.attack_fine,
            inputs={k:float(row[k]) for k in model.features}, status=prediction.status,
            attack_score=score, attack_type=prediction.attack_type,
            predicted_label=(prediction.attack_type if score >= model.threshold else 'benign') if score is not None else None))
    result = dict(version='nids-public-replay-v1', source='NF-ToN-IoT-v2', split='source_test',
        selection='First lexicographic row_id in each ground-truth label/protocol group; no selection by prediction.',
        inference='Frozen model executed offline; browser replays saved results, no browser inference.',
        package_sha256=hashlib.sha256(args.package.read_bytes()).hexdigest(), system_sha256=model.system_sha256,
        threshold=model.threshold, binary_source='A', type_weights={'A':.8,'B':.2}, features=model.features,
        source_hashes={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ['source_test_inputs.parquet','source_test_labels.parquet']}, samples=rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text('export const NIDS_REPLAY = '+json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+';\n',encoding='utf-8')
    print(json.dumps(dict(samples=len(rows), outcomes=[{k:r[k] for k in ['source_label','sample_id','predicted_label']} for r in rows])))

if __name__ == '__main__':
    main()
