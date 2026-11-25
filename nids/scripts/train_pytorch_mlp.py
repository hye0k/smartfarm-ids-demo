"""B's beginner MLP: fit train, select epoch on validation, never open test/Farm.

Example (from project root):
python nids/scripts/train_pytorch_mlp.py --run-id b-nids-torch-20261124-01
"""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import random
import sys
import time
import warnings

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO))

import joblib
import numpy as np
import pandas as pd
import sklearn
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, log_loss
from sklearn.pipeline import Pipeline

from backend.contract_runtime import validate
from backend.data_integrity import verify_recorded_files
from nids.pytorch_mlp import BasicMLP, TorchMLPPredictor, make_preprocessor


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(y_binary, y_type, probabilities):
    selected = probabilities.argmax(axis=1)
    binary = (selected != 0).astype(int)  # Normal is always class zero.
    tn, fp, fn, tp = confusion_matrix(y_binary, binary, labels=[0, 1]).ravel()
    return dict(
        rows=len(y_binary), normal=int(tn+fp), attack=int(tp+fn),
        TN=int(tn), FP=int(fp), FN=int(fn), TP=int(tp),
        accuracy=float(accuracy_score(y_binary, binary)),
        binary_macro_f1=float(f1_score(y_binary, binary, labels=[0,1], average='macro', zero_division=0)),
        attack_recall=float(tp/(tp+fn)) if tp+fn else None,
        far=float(fp/(tn+fp)) if tn+fp else None,
        type_accuracy=float(accuracy_score(y_type, selected)),
        type_macro_f1=float(f1_score(y_type, selected, labels=list(range(probabilities.shape[1])), average='macro', zero_division=0)),
        type_macro_f1_supported=float(f1_score(y_type, selected, labels=np.unique(y_type), average='macro', zero_division=0)),
        type_macro_f1_scope='all model classes; absent validation classes contribute zero; supported version excludes them',
    )


def predict_array(model, x, device, batch_size=4096):
    model.eval()
    chunks = []
    with torch.inference_mode():
        for offset in range(0, len(x), batch_size):
            logits = model(torch.from_numpy(x[offset:offset+batch_size]).to(device))
            chunks.append(torch.softmax(logits, dim=1).cpu().numpy())
    return np.concatenate(chunks)


def plot_results(dest, history, y_type, probabilities, classes):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from sklearn.metrics import ConfusionMatrixDisplay

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(history.epoch, history.train_weighted_loss, label='Train objective (see class weights)')
    axes[0].plot(history.epoch, history.validation_loss, label='Validation unweighted loss')
    axes[0].set(xlabel='Epoch', ylabel='Cross entropy', title='Loss (check weighting in config)')
    axes[1].plot(history.epoch, history.train_binary_macro_f1, label='Train')
    axes[1].plot(history.epoch, history.validation_binary_macro_f1, label='Validation')
    axes[1].set(xlabel='Epoch', ylabel='Binary Macro-F1', title='Normal vs attack')
    for ax in axes:
        ax.legend(); ax.grid(alpha=.2)
    fig.tight_layout(); fig.savefig(dest/'learning_curves.png', dpi=180); plt.close(fig)

    pred = probabilities.argmax(axis=1)
    fig, ax = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay.from_predictions(y_type != 0, pred != 0, labels=[False,True],
        display_labels=['Normal','Attack'], colorbar=False, ax=ax, values_format='d')
    ax.set_title('Validation: normal vs attack')
    fig.tight_layout(); fig.savefig(dest/'validation_confusion_binary.png', dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 9))
    ConfusionMatrixDisplay.from_predictions(y_type, pred, labels=list(range(len(classes))),
        display_labels=classes, colorbar=False, ax=ax, xticks_rotation=65, values_format='d')
    ax.set_title('Validation: exact attack type')
    fig.tight_layout(); fig.savefig(dest/'validation_confusion_types.png', dpi=180); plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--patience', type=int, default=7)
    parser.add_argument('--batch-size', type=int, default=512)
    parser.add_argument('--learning-rate', type=float, default=.001)
    parser.add_argument('--class-weight-power', type=float, choices=[0., .25, .5, 1.], default=1.,
        help='0=equal loss, 0.5=sqrt inverse frequency, 1=original inverse frequency')
    parser.add_argument('--weight-decay', type=float, default=0.)
    parser.add_argument('--dropout', type=float, default=0.)
    parser.add_argument('--batch-norm', action='store_true')
    parser.add_argument('--label-smoothing', type=float, default=0.)
    parser.add_argument('--optimizer', choices=['adam', 'adamw'], default='adam')
    parser.add_argument('--hidden-dims', type=int, nargs=2, default=[64,32])
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--threads', type=int, default=2)
    parser.add_argument('--device', choices=['cpu','cuda'], default='cpu')
    parser.add_argument('--smoke', action='store_true', help='Technical check only; rejected by final lock')
    args = parser.parse_args()
    if min(args.epochs, args.patience, args.batch_size, args.threads, *args.hidden_dims) < 1 or args.learning_rate <= 0 or args.weight_decay < 0:
        parser.error('Epochs/patience/batch/threads/lr must be positive')
    if Path(args.run_id).name != args.run_id or args.run_id in {'.','..'}:
        parser.error('Use a single folder name as run-id')
    if not 0 <= args.dropout < 1 or not 0 <= args.label_smoothing < 1:
        parser.error('Dropout and label smoothing must be in [0, 1)')
    if args.device == 'cuda' and not torch.cuda.is_available():
        parser.error('CUDA is unavailable; use --device cpu')
    seed = args.seed
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available(): torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(args.threads)
    torch.use_deterministic_algorithms(True)
    device = torch.device(args.device)

    # 1. Only the two development partitions are opened. No test/Farm scoring.
    contract_file = ROOT/'config/feature_contract.json'
    prepared_file = ROOT/'reports/ip13_preparation.json'
    contract = json.loads(contract_file.read_text(encoding='utf-8'))
    prepared = json.loads(prepared_file.read_text(encoding='utf-8'))
    if not contract['handoff_ready'] or sha(contract_file) != prepared['source_profile_sha256']:
        raise ValueError('Feature contract is not the verified source contract')
    paths = [ROOT/'data/ip13/nf_train.parquet', ROOT/'data/ip13/nf_validation.parquet']
    verify_recorded_files(ROOT, prepared, paths)
    train, valid = [pd.read_parquet(path) for path in paths]
    features = contract['features']
    if args.smoke:
        train = train.groupby('attack_fine', group_keys=False).head(32).copy()
        valid = valid.groupby('attack_fine', group_keys=False).head(16).copy()
    classes = ['Normal'] + sorted(set(train.attack_fine) - {'Normal'})
    if len(classes) != 10 or set(valid.attack_fine) - set(classes):
        raise ValueError('Expected the complete NF class vocabulary')
    if ((train.attack_fine != 'Normal').astype(int) != train.target_binary).any() or ((valid.attack_fine != 'Normal').astype(int) != valid.target_binary).any():
        raise ValueError('Binary and fine labels disagree')
    train_keys = set(pd.util.hash_pandas_object(train[features].astype('float64'), index=False))
    valid_keys = pd.util.hash_pandas_object(valid[features].astype('float64'), index=False)
    if valid_keys.isin(train_keys).any():
        raise ValueError('Prepared train and validation input hashes overlap')
    dest = ROOT/'runs'/args.run_id
    dest.mkdir(parents=True, exist_ok=False)  # Never overwrite a completed run.
    started = time.monotonic()
    mapping = {label: index for index, label in enumerate(classes)}
    # pandas 3 can expose read-only arrays; give PyTorch an owned copy.
    y_train = train.attack_fine.map(mapping).to_numpy(dtype=np.int64, copy=True)
    y_valid = valid.attack_fine.map(mapping).to_numpy(dtype=np.int64, copy=True)

    # 2. Fit preprocessing on train only, then transform validation unchanged.
    preprocessor = make_preprocessor(features)
    x_train = np.asarray(preprocessor.fit_transform(train[features]), dtype=np.float32)
    x_valid = np.asarray(preprocessor.transform(valid[features]), dtype=np.float32)
    if not np.isfinite(x_train).all() or not np.isfinite(x_valid).all():
        raise ValueError('Preprocessing must produce finite numbers')
    train_dataset = TensorDataset(torch.from_numpy(x_train), torch.from_numpy(y_train))
    if args.batch_norm and (args.batch_size < 2 or len(train_dataset) % args.batch_size == 1):
        raise ValueError('BatchNorm needs at least two training rows per batch; choose another batch size')
    loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True, num_workers=0,
        generator=torch.Generator().manual_seed(seed))

    # 3. A small network; optional regularization is recorded in the config.
    hidden_dims = tuple(args.hidden_dims)
    model = BasicMLP(x_train.shape[1], len(classes), hidden_dims,
                     args.dropout, args.batch_norm).to(device)
    counts = np.bincount(y_train, minlength=len(classes))
    weights = torch.tensor((len(train)/(len(classes)*counts))**args.class_weight_power,
        dtype=torch.float32, device=device)
    criterion = nn.CrossEntropyLoss(weight=weights, label_smoothing=args.label_smoothing)
    optimizer_class = torch.optim.AdamW if args.optimizer == 'adamw' else torch.optim.Adam
    optimizer = optimizer_class(model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay)
    config = dict(framework='pytorch', hidden_dims=list(hidden_dims), input_dim=x_train.shape[1],
        output_dim=len(classes), learning_rate=args.learning_rate, batch_size=args.batch_size,
        max_epochs=args.epochs, patience=args.patience, device=str(device), seed=seed,
        class_weight_power=args.class_weight_power, weight_decay=args.weight_decay,
        dropout=args.dropout, batch_norm=args.batch_norm,
        label_smoothing=args.label_smoothing, optimizer=args.optimizer,
        class_counts=dict(zip(classes, counts.tolist())), class_weights=dict(zip(classes, weights.cpu().tolist())),
        selection='validation binary Macro-F1; tie -> lower unweighted validation loss',
        train_rows=len(train), validation_rows=len(valid), final_test_used=False, farm_used=False,
        smoke_only=args.smoke)
    write_json(dest/'training_config.json', config)
    write_json(dest/'feature_contract.json', contract)
    best_score, best_loss, best_epoch = -1., float('inf'), 0
    best_state = None
    stale = 0
    history = []
    max_epochs = min(args.epochs, 3) if args.smoke else args.epochs

    # 4. Forward -> loss -> clear old gradients -> backward -> update.
    for epoch in range(1, max_epochs+1):
        model.train()
        loss_sum, weight_sum = 0., 0.
        for batch_x, batch_y in loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            logits = model(batch_x)  # 순전파: 현재 가중치로 원점수 계산
            loss = criterion(logits, batch_y)  # 정답과 비교한 손실
            if not torch.isfinite(loss): raise RuntimeError('Nonfinite training loss')
            optimizer.zero_grad()  # 이전 batch의 기울기 지우기
            loss.backward()        # 역전파: 기울기 계산
            optimizer.step()       # 선택한 Adam/AdamW로 가중치 갱신
            denominator = float(weights[batch_y].sum())
            loss_sum += float(loss.detach()) * denominator
            weight_sum += denominator

        # eval/no_grad also ensures evaluation never updates weights.
        train_prob = predict_array(model, x_train, device)
        valid_prob = predict_array(model, x_valid, device)
        train_metrics = score(train.target_binary.to_numpy(), y_train, train_prob)
        valid_metrics = score(valid.target_binary.to_numpy(), y_valid, valid_prob)
        val_loss = float(log_loss(y_valid, valid_prob, labels=list(range(len(classes)))))
        row = dict(epoch=epoch, train_weighted_loss=loss_sum/weight_sum, validation_loss=val_loss,
            train_binary_macro_f1=train_metrics['binary_macro_f1'], validation_binary_macro_f1=valid_metrics['binary_macro_f1'],
            train_accuracy=train_metrics['accuracy'], validation_accuracy=valid_metrics['accuracy'])
        history.append(row)
        pd.DataFrame(history).to_csv(dest/'history.csv', index=False)
        print(json.dumps(row), flush=True)
        improved = (row['validation_binary_macro_f1'] > best_score+1e-6 or
            (abs(row['validation_binary_macro_f1']-best_score) <= 1e-6 and val_loss < best_loss-1e-6))
        if improved:
            best_score, best_loss, best_epoch = row['validation_binary_macro_f1'], val_loss, epoch
            best_state = {k: value.detach().cpu().clone() for k, value in model.state_dict().items()}
            stale = 0
        else:
            stale += 1
        if stale >= args.patience:
            print('Early stopping: no validation improvement.', flush=True)
            break

    # 5. Restore the chosen weights and save both PyTorch and team formats.
    predictor = TorchMLPPredictor(x_train.shape[1], len(classes), hidden_dims,
        dropout=args.dropout, batch_norm=args.batch_norm).set_trained_weights(best_state)
    pipeline = Pipeline([('preprocess', preprocessor), ('model', predictor)])
    probabilities = pipeline.predict_proba(valid[features])
    selected = probabilities.argmax(axis=1)
    joblib.dump(pipeline, dest/'pipeline.joblib')
    joblib.dump(preprocessor, dest/'preprocessor.joblib')
    torch.save(dict(state_dict=best_state, input_dim=x_train.shape[1], hidden_dims=list(hidden_dims),
        dropout=args.dropout, batch_norm=args.batch_norm, classes=classes), dest/'model.pt')
    manifest = dict(contract_version='0.1.0', model_id='nids-pytorch-mlp-'+args.run_id,
        model_version='smoke-only' if args.smoke else '1', modality='nids', algorithm='mlp',
        artifact_sha256=sha(dest/'pipeline.joblib'), feature_profile_id=contract['feature_profile_id'],
        feature_profile_sha256=sha(dest/'feature_contract.json'), label_namespace='nf_ton_iot_v2',
        normal_label='Normal', class_order=classes, training_dataset_id='NF-ToN-IoT-v2',
        split_manifest_sha256=sha(prepared_file), seed=seed,
        runtime_versions=dict(python=platform.python_version(), sklearn=sklearn.__version__, torch=str(torch.__version__)),
        fault_supported=False, fault_validation_reference=None, score_semantics='uncalibrated_model_probability',
        limitations=contract['research_limitations'])
    validate('model_manifest', manifest)
    write_json(dest/'manifest.json', manifest)
    output = valid[['row_id','target_binary']].copy()
    output['predicted_label'] = np.array(classes)[selected]
    for index, label in enumerate(classes): output['score_'+label] = probabilities[:,index]
    output.to_parquet(dest/'validation_predictions.parquet', index=False)
    by_type = []
    for label in classes:
        mask = valid.attack_fine.eq(label).to_numpy()
        by_type.append(dict(type=label, support=int(mask.sum()),
            exact_type_recall=float(np.mean(selected[mask] == mapping[label])) if mask.any() else None,
            binary_detection_recall=float(np.mean(selected[mask] != 0)) if label != 'Normal' and mask.any() else None))
    pd.DataFrame(by_type).to_csv(dest/'validation_type_recall.csv', index=False)
    result = dict(model='mlp', framework='pytorch', run_id=args.run_id,
        feature_profile_id=contract['feature_profile_id'], class_order=classes,
        source_fit_rows=len(train), validation_rows=len(valid), smoke_only=args.smoke,
        best_epoch=best_epoch, epochs_completed=len(history), seed=seed,
        seconds=round(time.monotonic()-started, 2), warnings=[],
        metrics={'validation':score(valid.target_binary.to_numpy(), y_valid, probabilities)},
        final_test_used=False, external_used_for_fitting=False, external_evaluated=False,
        artifact_hashes={name:sha(dest/name) for name in ['pipeline.joblib','preprocessor.joblib','model.pt']})
    write_json(dest/'result.json', result)
    plot_results(dest, pd.DataFrame(history), y_valid, probabilities, classes)
    print(json.dumps(dict(run=args.run_id, best_epoch=best_epoch, metrics=result['metrics'])), flush=True)
    return dest


if __name__ == '__main__':
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        destination = main()
    if captured:
        result_path = destination/'result.json'
        completed = json.loads(result_path.read_text(encoding='utf-8'))
        completed['warnings'] = sorted(set(str(item.message) for item in captured))
        write_json(result_path, completed)
        for message in completed['warnings']:
            print('WARNING:', message, flush=True)
