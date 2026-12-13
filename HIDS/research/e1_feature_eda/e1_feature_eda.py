"""E1 호스트 HIDS: EDA와 피처 줄이기.

팀 E1(LightGBM, CMD 묶음 분할)과 같은 데이터·분할·모델·기준 규칙을 그대로 쓰고,
피처 선택은 학습·검증 구간만 보고 미리 정한 규칙으로 한다. 시험은 마지막에 한 번만 본다.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

FEATURES = ['TRUN', 'TSLPI', 'TSLPU', 'POLI', 'NICE', 'PRI', 'RTPR', 'CPUNR', 'Status', 'EXC', 'State', 'CPU']
CATEGORICAL = ['POLI', 'Status', 'State']
NUMERIC = [f for f in FEATURES if f not in CATEGORICAL]
DATA_SHA256 = '63a878f944bea1d3347da7335833738d3e616fe3db41157330d3bb0dc3f23f7e'
SPLIT_ROWS = {'train': 60137, 'validation': 16563, 'test': 13412}
SPLIT_SHA256 = {
    'train': 'f44bc2c028fc92c25446a9e94ef695c9895eb90b0a07b6a14fc988f756818563',
    'validation': '0baf8101a88b5935c15459f6f1481392d188b9263a4566edc2e24073233e0011',
    'test': 'ad93289c9eb52680ff9bb9202a3c48d35d28e45eede640b74bdae2ffafad001a',
}
# 팀 저장소 E1 시험 결과 (HIDS/reports/20261208_independent/E1)
TEAM_TEST = {'TP': 5990, 'FN': 3341, 'FP': 23, 'TN': 4058}

# 미리 정한 피처 줄이기 규칙 (결과를 보고 바꾸지 않음)
RULE = {
    'near_constant_top_share': 0.995,   # 학습 구간에서 한 값이 99.5% 이상이면 제거
    'min_mutual_information_bits': 0.001,  # 학습 구간 라벨과의 정보량이 이보다 작으면 제거
    'redundant_abs_spearman': 0.95,     # 숫자 피처끼리 |순위상관| 이상이면 정보량이 작은 쪽 제거
    'backward_tolerance_macro_f1': 0.005,  # 검증 Macro-F1이 최고값보다 이만큼 이내인 가장 작은 조합 선택
    'threshold_rule': 'validation max Macro-F1 subject to validation FAR <= 5% (team E1 rule)',
}
COLORS = {'green': '#2E7D32', 'orange': '#FF3300', 'navy': '#323992', 'gray': '#9E9E9E', 'light': '#E0E0E0'}


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    for c in CATEGORICAL:
        df[c] = df[c].astype(str)
    return df, df.label.to_numpy(dtype=int)


def team_split(df):
    """팀 experiment.py와 같은 CMD 묶음 분할 (GSS seed 42, 43)."""
    from sklearn.model_selection import GroupShuffleSplit
    trainval, test = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42).split(df, groups=df.CMD))
    a, b = next(GroupShuffleSplit(n_splits=1, test_size=.25, random_state=43).split(df.iloc[trainval], groups=df.iloc[trainval].CMD))
    split = {'train': trainval[a], 'validation': trainval[b], 'test': test}
    check = {k: hashlib.sha256(np.asarray(v, dtype='<i8').tobytes()).hexdigest() for k, v in split.items()}
    return split, {k: (len(split[k]) == SPLIT_ROWS[k], check[k] == SPLIT_SHA256[k]) for k in split}


# ---------------------------------------------------------------- EDA (학습 구간 기준)
def _discretize(s: pd.Series, bins=20) -> pd.Series:
    if s.dtype == object or s.nunique() <= 50:
        return s.astype(str)
    # 같은 값은 같은 구간에 둔다 (순위로 동점을 쪼개면 파일 순서가 정보처럼 보임)
    return pd.qcut(s, bins, labels=False, duplicates='drop').astype(str)


def mutual_information_bits(x: pd.Series, y) -> float:
    t = pd.crosstab(_discretize(x), np.asarray(y)).to_numpy(dtype=float)
    p = t / t.sum()
    px = p.sum(1, keepdims=True)
    py = p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log2(p[nz] / (px @ py)[nz])).sum())


def single_feature_auc(x: pd.Series, y) -> float:
    """숫자 피처 하나만으로 정상/공격을 가르는 힘 (0.5=못 가름, 1=완벽). 방향은 무시."""
    y = np.asarray(y)
    r = x.rank().to_numpy()
    n1 = y.sum(); n0 = len(y) - n1
    auc = (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n0 * n1)
    return float(max(auc, 1 - auc))


def profile(df_train, y_train) -> pd.DataFrame:
    rows = []
    for f in FEATURES:
        s = df_train[f]
        vc = s.astype(str).value_counts(normalize=True)
        rows.append({
            'feature': f, 'kind': 'categorical' if f in CATEGORICAL else 'numeric',
            'n_unique': int(s.nunique()), 'top_value': vc.index[0], 'top_share': float(vc.iloc[0]),
            'missing': int(s.isna().sum()),
            'normal_median': None if f in CATEGORICAL else float(s[y_train == 0].median()),
            'attack_median': None if f in CATEGORICAL else float(s[y_train == 1].median()),
            'mutual_info_bits': mutual_information_bits(s, y_train),
            'single_auc': None if f in CATEGORICAL else single_feature_auc(s, y_train),
        })
    return pd.DataFrame(rows)


def cramers_v(a: pd.Series, b: pd.Series) -> float:
    t = pd.crosstab(a.astype(str), b.astype(str)).to_numpy(dtype=float)
    n = t.sum()
    e = t.sum(1, keepdims=True) @ t.sum(0, keepdims=True) / n
    chi2 = ((t - e) ** 2 / np.where(e > 0, e, 1)).sum()
    k = min(t.shape) - 1
    return float(np.sqrt(chi2 / n / k)) if k > 0 else 0.0


def associations(df_train) -> pd.DataFrame:
    """숫자끼리는 |Spearman|, 범주가 끼면 Cramér's V (숫자는 구간으로 나눔)."""
    m = pd.DataFrame(np.eye(len(FEATURES)), index=FEATURES, columns=FEATURES)
    num = df_train[NUMERIC].rank().corr().abs()
    for i, a in enumerate(FEATURES):
        for b in FEATURES[i + 1:]:
            if a in NUMERIC and b in NUMERIC:
                v = num.loc[a, b]
            else:
                v = cramers_v(_discretize(df_train[a]), _discretize(df_train[b]))
            m.loc[a, b] = m.loc[b, a] = 0.0 if pd.isna(v) else float(v)
    return m


def label_conflicts(df, y) -> dict:
    key = df[FEATURES].astype(str).agg('|'.join, axis=1)
    g = pd.DataFrame({'k': key, 'y': y}).groupby('k').y.agg(['mean', 'size'])
    amb = g[(g['mean'] > 0) & (g['mean'] < 1)]
    maj = pd.Series(y).groupby(key.values).transform(lambda s: round(s.mean()))
    normal_keys = set(key[y == 0])
    per_type = {t: float(key[(df.type == t).to_numpy()].isin(normal_keys).mean())
                for t in sorted(df.type.unique()) if t != 'normal'}
    return {'distinct_vectors': int(g.shape[0]), 'ambiguous_vectors': int(len(amb)),
            'rows_in_ambiguous': int(amb['size'].sum()), 'oracle_accuracy': float((maj.to_numpy() == y).mean()),
            'attack_rows_identical_to_normal': per_type}


def filter_steps(prof: pd.DataFrame, assoc: pd.DataFrame) -> dict:
    """규칙 A(거의 상수·정보량 없음), B(중복) 적용. 학습 구간 통계만 사용."""
    removed = {}
    for _, r in prof.iterrows():
        if r.top_share >= RULE['near_constant_top_share']:
            removed[r.feature] = f"near-constant (top value '{r.top_value}' = {r.top_share:.2%})"
        elif r.mutual_info_bits < RULE['min_mutual_information_bits']:
            removed[r.feature] = f"no label information (MI {r.mutual_info_bits:.4f} bits)"
    mi = prof.set_index('feature').mutual_info_bits
    keep = [f for f in FEATURES if f not in removed]
    for i, a in enumerate(NUMERIC):
        for b in NUMERIC[i + 1:]:
            if a in keep and b in keep and assoc.loc[a, b] >= RULE['redundant_abs_spearman']:
                drop = a if mi[a] < mi[b] else b
                other = b if drop == a else a
                removed[drop] = f"redundant with {other} (|rho| {assoc.loc[a, b]:.2f})"
                keep.remove(drop)
    return {'removed': removed, 'kept': keep}


# ---------------------------------------------------------------- 모델 (팀 E1과 같은 설정)
def make_pipeline(features, x_train, family='lgbm'):
    from lightgbm import LGBMClassifier
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    cat = [f for f in features if f in CATEGORICAL]
    num = [f for f in features if f not in CATEGORICAL]
    parts = []
    if num:
        parts.append(('number', Pipeline([('missing', SimpleImputer(strategy='median')), ('scale', StandardScaler())]), num))
    if cat:
        parts.append(('category', Pipeline([('missing', SimpleImputer(strategy='most_frequent')),
                                            ('encode', OneHotEncoder(handle_unknown='ignore', sparse_output=False))]), cat))
    if family == 'rf':  # 팀 experiment.py의 rf_raw 기준선과 같은 설정
        from sklearn.ensemble import RandomForestClassifier
        model = RandomForestClassifier(n_estimators=200, max_depth=14, min_samples_leaf=10, max_features=.8,
                                       class_weight='balanced_subsample', n_jobs=4, random_state=42)
    else:
        model = LGBMClassifier(n_estimators=300, num_leaves=15, max_depth=6, min_child_samples=40, class_weight='balanced',
                               reg_lambda=10, learning_rate=.05, n_jobs=4, random_state=42, verbosity=-1)
    return Pipeline([('preprocess', ColumnTransformer(parts, verbose_feature_names_out=False)), ('model', model)])


def threshold(y, s, budget=.05):
    from sklearn.metrics import roc_curve
    fpr, tpr, ts = roc_curve(y, s, drop_intermediate=False)
    n0 = (y == 0).sum(); n1 = (y == 1).sum(); tp = tpr * n1; fp = fpr * n0; tn = n0 - fp; fn = n1 - tp
    macro = (np.divide(2 * tp, 2 * tp + fp + fn, out=np.zeros_like(tp), where=(2 * tp + fp + fn) > 0)
             + np.divide(2 * tn, 2 * tn + fp + fn, out=np.zeros_like(tn), where=(2 * tn + fp + fn) > 0)) / 2
    valid = np.flatnonzero((fpr <= budget + 1e-12) & np.isfinite(ts) & (ts >= 0) & (ts <= 1))
    return float(ts[valid[np.argmax(macro[valid])]])


def metrics(y, s, t):
    from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
    p = np.asarray(s) >= t
    tn, fp, fn, tp = confusion_matrix(y, p, labels=[0, 1]).ravel()
    return {'TP': int(tp), 'FN': int(fn), 'FP': int(fp), 'TN': int(tn),
            'accuracy': float((tp + tn) / len(y)), 'recall': float(tp / (tp + fn)), 'far': float(fp / (fp + tn)),
            'precision': float(tp / (tp + fp)) if tp + fp else 0.0,
            'macro_f1': float(f1_score(y, p, average='macro')), 'roc_auc': float(roc_auc_score(y, s)), 'threshold': float(t)}


def fit_eval_validation(df, y, split, features, family='lgbm'):
    tr, va = split['train'], split['validation']
    pipe = make_pipeline(features, df.iloc[tr], family)
    pipe.fit(df.iloc[tr][features], y[tr])
    s = pipe.predict_proba(df.iloc[va][features])[:, 1]
    t = threshold(y[va], s)
    return pipe, metrics(y[va], s, t)


def backward_elimination(df, y, split, start):
    """검증 Macro-F1 기준으로 하나씩 빼 보기. 매 단계 '빼도 가장 덜 아픈' 피처를 제거."""
    current = list(start)
    _, m = fit_eval_validation(df, y, split, current)
    path = [{'n': len(current), 'features': list(current), 'removed': None, **m}]
    while len(current) > 1:
        trials = []
        for f in current:
            cand = [c for c in current if c != f]
            _, mm = fit_eval_validation(df, y, split, cand)
            trials.append((mm['macro_f1'], mm['roc_auc'], f, cand, mm))
        trials.sort(key=lambda r: (r[0], r[1]), reverse=True)
        _, _, f, current, mm = trials[0]
        path.append({'n': len(current), 'features': list(current), 'removed': f, **mm})
    return path


def choose(path, full_validation_macro_f1):
    best = max([full_validation_macro_f1] + [p['macro_f1'] for p in path])
    ok = [p for p in path if p['macro_f1'] >= best - RULE['backward_tolerance_macro_f1']]
    return min(ok, key=lambda p: (p['n'], -p['macro_f1'])), best


def per_type_recall(df, y, idx, scores, t):
    types = df.iloc[idx].type.to_numpy()
    return {tt: float(np.mean(scores[types == tt] >= t)) for tt in sorted(set(types)) if tt != 'normal'}


# ---------------------------------------------------------------- 그림 (영어 라벨, 발표 색)
def _plt():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
    return plt


def fig_profile(prof, filt, out):
    plt = _plt()
    p = prof.set_index('feature').loc[FEATURES]
    colors = [COLORS['gray'] if f in filt['removed'] else COLORS['navy'] for f in FEATURES]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    ax[0].barh(FEATURES, p.top_share * 100, color=colors)
    ax[0].axvline(RULE['near_constant_top_share'] * 100, color=COLORS['orange'], ls='--', lw=1.2)
    ax[0].set_xlabel('Share of most common value (%)'); ax[0].set_xlim(0, 100); ax[0].invert_yaxis()
    ax[0].set_title('How constant is each feature? (train)')
    ax[1].barh(FEATURES, p.mutual_info_bits, color=colors)
    ax[1].set_xlabel('Mutual information with label (bits)')
    ax[1].set_title('How much label information? (train)')
    for i, f in enumerate(FEATURES):
        ax[1].text(p.mutual_info_bits[f] + 0.005, i, f"{p.mutual_info_bits[f]:.3f}", va='center', fontsize=9)
    fig.text(0.01, 0.01, 'Gray = removed by filter rules (near-constant or no label information)', fontsize=9, color='#555')
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(out, dpi=200); plt.close(fig)


def fig_category_by_type(df, out):
    plt = _plt()
    order = ['normal', 'ddos', 'dos', 'injection', 'scanning', 'xss', 'password', 'mitm']
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    for ax, f in zip(axes, ['Status', 'State']):
        t = pd.crosstab(df.type, df[f], normalize='index').reindex(order).fillna(0) * 100
        cols = t.sum().sort_values(ascending=False).index[:6]
        left = np.zeros(len(t))
        palette = [COLORS['navy'], COLORS['orange'], COLORS['green'], '#8E99F3', '#FFAB91', COLORS['gray']]
        for c, col in zip(cols, palette):
            ax.barh(order, t[c], left=left, color=col, label=f"{f} = {c}")
            left += t[c].to_numpy()
        ax.set_xlim(0, 100); ax.invert_yaxis(); ax.set_xlabel('Share of rows (%)'); ax.set_title(f'{f} value by traffic type')
        ax.legend(fontsize=8, loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    fig.tight_layout(); fig.savefig(out, dpi=200, bbox_inches='tight'); plt.close(fig)


def fig_assoc(assoc, out):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    im = ax.imshow(assoc.to_numpy(), cmap='Blues', vmin=0, vmax=1)
    ax.set_xticks(range(len(FEATURES)), FEATURES, rotation=60, ha='right'); ax.set_yticks(range(len(FEATURES)), FEATURES)
    for i in range(len(FEATURES)):
        for j in range(len(FEATURES)):
            v = assoc.iat[i, j]
            if i != j and v >= 0.5:
                ax.text(j, i, f"{v:.2f}", ha='center', va='center', fontsize=7, color='white' if v > 0.75 else 'black')
    ax.set_title("Feature association (|Spearman| / Cramér's V, train)")
    fig.colorbar(im, ax=ax, fraction=0.046); fig.tight_layout(); fig.savefig(out, dpi=200); plt.close(fig)


def fig_backward(path, chosen, full_m, out):
    plt = _plt()
    ns = [p['n'] for p in path]; f1 = [p['macro_f1'] for p in path]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(ns, f1, marker='o', color=COLORS['navy'])
    ax.axhline(full_m['macro_f1'], color=COLORS['gray'], ls=':', lw=1)
    ax.text(ns[-1], full_m['macro_f1'], 'all 12 features ', va='bottom', ha='right', fontsize=9, color='#555')
    ax.scatter([chosen['n']], [chosen['macro_f1']], s=160, facecolors='none', edgecolors=COLORS['orange'], lw=2, zorder=3)
    for p in path[1:]:
        ax.annotate(f"-{p['removed']}", (p['n'], p['macro_f1']), textcoords='offset points', xytext=(0, 8), ha='center', fontsize=8)
    ax.set_xlabel('Number of features'); ax.set_ylabel('Validation Macro-F1'); ax.invert_xaxis()
    ax.set_title('Backward elimination on validation (orange = selected)')
    fig.tight_layout(); fig.savefig(out, dpi=200); plt.close(fig)


def fig_indistinguishable(conf, recall, out):
    plt = _plt()
    types = [t for t in ['injection', 'dos', 'ddos', 'scanning', 'xss', 'mitm', 'password'] if t in conf['attack_rows_identical_to_normal']]
    x = np.arange(len(types))
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(x - 0.2, [conf['attack_rows_identical_to_normal'][t] * 100 for t in types], 0.4, color=COLORS['gray'], label='Rows identical to a normal row (%)')
    ax.bar(x + 0.2, [recall.get(t, np.nan) * 100 for t in types], 0.4, color=COLORS['orange'], label='Test recall, 12 features (%)')
    ax.set_xticks(x, [t.upper() if t in ('xss', 'dos', 'ddos', 'mitm') else t.capitalize() for t in types])
    ax.set_ylim(0, 105); ax.legend(frameon=False, fontsize=9); ax.set_title('Attacks that look identical to normal are the ones missed')
    fig.tight_layout(); fig.savefig(out, dpi=200); plt.close(fig)


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=float), encoding='utf-8')
