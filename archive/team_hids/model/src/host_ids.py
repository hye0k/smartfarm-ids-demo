"""Stage 1 호스트 IDS: TON_IoT Linux(process/memory/disk) 로딩, 지름길 점검, 피처, 분할, 모델 평가.

원칙
- PID, CMD, ts 같은 식별자는 피처에서 뺀다. 대신 이것들만으로 라벨을 맞출 수 있는지(지름길) 따로 잰다.
- 분할은 시간 블록 단위로 한다. ts를 쓸 수 없으면 층화 무작위 분할로 떨어뜨리고 결과에 '누수 위험'을 표시한다.
- 비지도 모델은 학습 블록의 정상 행만 본다. 지도 모델은 상한선이다.
"""
import glob
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.preprocessing import StandardScaler

try:
    import lightgbm as lgb
except ImportError:  # 로컬 스모크 테스트용
    lgb = None

KINDS = ("process", "memory", "disk")
LABEL_CANDS = ("label", "attack", "is_attack")
TYPE_CANDS = ("type", "attack_type", "attack_cat")
TS_CANDS = ("ts", "timestamp", "time")
ID_NAMES = {"pid", "ppid", "cmd", "command", "name", "uid", "gid", "ts", "timestamp", "time", "date"}
MAX_CAT = 20  # 이 개수 이하의 문자열 열만 원-핫으로 쓴다


# ---------------------------------------------------------------- 로딩
def find_files(data_dir):
    """파일 이름에 process/memory/disk가 들어간 CSV를 찾는다."""
    out = {}
    for p in sorted(glob.glob(os.path.join(data_dir, "**", "*.csv"), recursive=True)):
        name = os.path.basename(p).lower()
        if "linux" not in name and "linux" not in p.lower():
            continue
        for k in KINDS:
            if k in name and k not in out:
                out[k] = p
    return out


def _pick(cols, cands):
    low = {c.lower().strip(): c for c in cols}
    for c in cands:
        if c in low:
            return low[c]
    return None


def to_seconds(ts):
    ts = pd.to_numeric(ts, errors="coerce")
    med = ts.median()
    if pd.isna(med):
        return None
    if med > 1e14:
        return ts / 1e6
    if med > 1e11:
        return ts / 1e3
    return ts


def load_one(path, kind, max_rows=None, seed=42):
    df = pd.read_csv(path, low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    lab, typ, ts = _pick(df.columns, LABEL_CANDS), _pick(df.columns, TYPE_CANDS), _pick(df.columns, TS_CANDS)
    if lab is None and typ is None:
        raise ValueError(f"{path}: 라벨 열을 찾지 못함. 열 목록: {list(df.columns)}")
    if lab is not None:
        y = pd.to_numeric(df[lab], errors="coerce").fillna(0).astype(int).clip(0, 1)
    else:
        y = (df[typ].astype(str).str.lower() != "normal").astype(int)
    out = df.drop(columns=[c for c in (lab, typ) if c is not None])
    out["_y"] = y.to_numpy()
    out["_type"] = df[typ].astype(str).str.lower().to_numpy() if typ else np.where(y == 1, "attack", "normal")
    out["_ts"] = to_seconds(df[ts]).to_numpy() if ts else np.nan
    out["_kind"] = kind
    out["_ts_col"] = ts or ""
    if max_rows and len(out) > max_rows:
        out = out.sample(max_rows, random_state=seed)
    return out.sort_values("_ts", kind="stable").reset_index(drop=True) if ts else out.reset_index(drop=True)


def describe(df):
    ts = df["_ts"]
    ok = ts.notna().mean()
    d = {"kind": df["_kind"].iat[0], "rows": len(df), "attack_rate": round(df["_y"].mean(), 4),
         "ts_col": df["_ts_col"].iat[0], "ts_valid_frac": round(ok, 4)}
    if ok > 0.99:
        d.update({"ts_min": pd.to_datetime(ts.min(), unit="s"), "ts_max": pd.to_datetime(ts.max(), unit="s"),
                  "hours": round((ts.max() - ts.min()) / 3600, 2), "unique_ts": int(ts.nunique())})
    return d


def type_timeline(df, bins=12):
    """공격 유형이 시간대별로 몰려 있는지 본다(행 = 시간 구간, 열 = 유형)."""
    if df["_ts"].notna().mean() < 0.99:
        return None
    b = pd.cut(df["_ts"], bins=bins, labels=False)
    return pd.crosstab(b, df["_type"])


# ---------------------------------------------------------------- 지름길 점검
def _auc_either(y, s):
    if len(np.unique(y)) < 2:
        return np.nan
    a = roc_auc_score(y, s)
    return max(a, 1 - a)


def shortcut_check(df, seed=42):
    """식별자 하나만으로 라벨을 맞출 수 있는지. 0.9 이상이면 그 열은 피처로 쓰면 안 되고, 분할도 그 열 기준으로 해야 한다."""
    rng = np.random.default_rng(seed)
    y = df["_y"].to_numpy()
    rows = []
    if df["_ts"].notna().mean() > 0.99:
        rows.append({"column": "ts(시각)", "auc": _auc_either(y, df["_ts"].to_numpy())})
    for c in df.columns:
        if c.startswith("_") or c.lower() not in ID_NAMES - {"ts", "timestamp", "time"}:
            continue
        v = df[c].astype(str).to_numpy()
        idx = rng.permutation(len(df))
        tr, te = idx[: len(idx) // 2], idx[len(idx) // 2:]
        rate = pd.Series(y[tr]).groupby(v[tr]).mean()
        s = pd.Series(v[te]).map(rate).fillna(y[tr].mean()).to_numpy()
        rows.append({"column": c, "auc": _auc_either(y[te], s), "n_unique": len(np.unique(v))})
    return pd.DataFrame(rows)



def feature_shortcut(df, X, seed=42):
    """피처 하나의 '값'을 외워서 라벨을 맞추는 정도(절반 학습 → 값별 공격 비율 → 나머지 절반 AUC).
    시각 없이 무작위로 나누면 같은 프로세스의 스냅숏이 양쪽에 들어가서, 메모리 크기 같은 값이 '프로그램 이름표'처럼 쓰인다.
    0.9 이상이면 그 피처가 들어간 모델 점수는 분할 방식에 따라 크게 부풀 수 있다."""
    y = df["_y"].to_numpy()
    idx = np.random.default_rng(seed).permutation(len(y))
    a, b = idx[: len(idx) // 2], idx[len(idx) // 2:]
    rows = []
    for c in X.columns:
        v = X[c].to_numpy()
        rate = pd.Series(y[a]).groupby(v[a]).mean()
        sc = pd.Series(v[b]).map(rate).fillna(y[a].mean()).to_numpy()
        rows.append({"feature": c, "n_unique": int(X[c].nunique()), "auc_value_lookup": _auc_either(y[b], sc)})
    return pd.DataFrame(rows).sort_values("auc_value_lookup", ascending=False)


def run_group_cv(X, y, groups, models, seed=42, tag="", k=5):
    """묶음 5겹: 같은 묶음(같은 프로그램 CMD, 또는 완전히 같은 행)은 학습과 시험 중 한쪽에만 둔다.
    시각이 없는 데이터에서 '같은 프로세스를 외워서 맞히는' 누수를 줄이는 대안 분할."""
    from sklearn.model_selection import GroupKFold
    X = np.asarray(X, float)
    rows = []
    for f, (tr, te) in enumerate(GroupKFold(k).split(X, y, groups)):
        for name in models:
            try:
                s = fit_score(name, X[tr], y[tr], X[te], seed)
            except ImportError:
                continue
            rows.append({"tag": tag, "fold": f, "model": name, "n_test": len(te),
                         "attack_rate": round(y[te].mean(), 4), **metrics(y[te], s)})
    return pd.DataFrame(rows)

# ---------------------------------------------------------------- 피처
def make_features(df):
    X = pd.DataFrame(index=df.index)
    for c in df.columns:
        if c.startswith("_") or c.lower() in ID_NAMES:
            continue
        num = pd.to_numeric(df[c], errors="coerce")
        if num.notna().mean() > 0.95:
            X[c] = num.fillna(num.median())
        else:
            s = df[c].astype(str)
            if s.nunique() <= MAX_CAT:
                X = X.join(pd.get_dummies(s, prefix=c, dtype=float))
    X = X.loc[:, X.std() > 0]
    return X.astype(float)


def windows(df, X, sec=60):
    """시각 기준 sec초 창으로 묶는다. 창 라벨 = 공격 행이 하나라도 있으면 1, 유형 = 가장 많은 공격 유형."""
    w = (df["_ts"] // sec).astype("int64")
    g = X.groupby(w.to_numpy())
    agg = pd.concat([g.mean().add_suffix("_mean"), g.max().add_suffix("_max"), g.std().fillna(0).add_suffix("_std")], axis=1)
    agg["n_rows"] = g.size()
    meta = pd.DataFrame({"w": w.to_numpy(), "y": df["_y"].to_numpy(), "type": df["_type"].to_numpy()})
    lab = meta.groupby("w")["y"].max()
    typ = meta[meta.y == 1].groupby("w")["type"].agg(lambda s: s.value_counts().index[0])
    out = pd.DataFrame({"t_start": agg.index * sec, "t_end": agg.index * sec + sec, "_y": lab.reindex(agg.index).to_numpy(),
                        "_type": typ.reindex(agg.index).fillna("normal").to_numpy(), "_ts": agg.index * sec})
    return out.reset_index(drop=True), agg.reset_index(drop=True)


# ---------------------------------------------------------------- 분할
def time_blocks(ts, n_blocks=6):
    """같은 시간 길이의 블록 번호. ts가 없으면 None."""
    if ts is None or pd.isna(ts).mean() > 0.01:
        return None
    edges = np.linspace(np.nanmin(ts), np.nanmax(ts) + 1e-9, n_blocks + 1)
    return np.clip(np.searchsorted(edges, ts, side="right") - 1, 0, n_blocks - 1)


def block_folds(blocks, y, gap_mask=None):
    """LOBO: 블록 하나를 테스트. 테스트 블록에 정상과 공격이 둘 다 있을 때만 낸다."""
    for b in np.unique(blocks):
        te = blocks == b
        if len(np.unique(y[te])) < 2:
            continue
        tr = ~te
        if gap_mask is not None:
            tr &= ~gap_mask(b)
        if y[tr].sum() == 0 or (y[tr] == 0).sum() == 0:
            continue
        yield int(b), np.where(tr)[0], np.where(te)[0]


def strat_folds(y, k=5, seed=42):
    from sklearn.model_selection import StratifiedKFold
    for i, (tr, te) in enumerate(StratifiedKFold(k, shuffle=True, random_state=seed).split(np.zeros(len(y)), y)):
        yield i, tr, te


# ---------------------------------------------------------------- 모델
UNSUP = ("iforest", "autoencoder")
SUP = ("lgbm", "rf", "mlp")


def fit_score(name, Xtr, ytr, Xte, seed=42):
    """점수가 클수록 공격 의심. 비지도 모델은 학습 정상 행만 쓴다."""
    sc = StandardScaler().fit(Xtr[ytr == 0] if name in UNSUP else Xtr)
    A, B = np.clip(sc.transform(Xtr), -10, 10), np.clip(sc.transform(Xte), -10, 10)
    if name == "iforest":
        m = IsolationForest(n_estimators=200, max_samples=256, random_state=seed, n_jobs=-1).fit(A[ytr == 0])
        return -m.score_samples(B)
    if name == "autoencoder":
        h = max(4, min(32, A.shape[1] // 2))
        m = MLPRegressor(hidden_layer_sizes=(h, max(2, h // 4), h), max_iter=60, early_stopping=True, random_state=seed)
        N = A[ytr == 0]
        N = N[np.random.default_rng(seed).permutation(len(N))[:100_000]]
        m.fit(N, N)
        return ((m.predict(B) - B) ** 2).mean(1)
    if name == "lgbm":
        if lgb is None:
            raise ImportError("lightgbm 없음")
        m = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.1, random_state=seed, verbose=-1).fit(A, ytr)
        return m.predict_proba(B)[:, 1]
    if name == "rf":
        m = RandomForestClassifier(n_estimators=100, max_samples=0.3, random_state=seed, n_jobs=-1).fit(A, ytr)
        return m.predict_proba(B)[:, 1]
    if name == "mlp":
        m = MLPClassifier(hidden_layer_sizes=(16,), max_iter=60, early_stopping=True, random_state=seed).fit(A, ytr)
        return m.predict_proba(B)[:, 1]
    raise ValueError(name)


def tpr_at_fpr(y, s, fpr=0.01):
    if len(np.unique(y)) < 2:
        return np.nan
    f, t, _ = roc_curve(y, s)
    return float(np.interp(fpr, f, t))


def metrics(y, s):
    if len(np.unique(y)) < 2:
        return {"roc": np.nan, "ap": np.nan, "tpr1": np.nan}
    return {"roc": roc_auc_score(y, s), "ap": average_precision_score(y, s), "tpr1": tpr_at_fpr(y, s)}


def per_type_detect(y, s, types, fpr=0.01):
    """정상 점수의 (1-fpr) 분위수를 임계값으로 놓고 유형별 탐지율."""
    thr = np.quantile(s[y == 0], 1 - fpr) if (y == 0).any() else np.inf
    return {t: float((s[types == t] > thr).mean()) for t in np.unique(types[y == 1])}


def run_cv(X, y, types, blocks, models, seed=42, tag=""):
    """blocks가 있으면 LOBO, 없으면 층화 5겹. fold별 지표와 유형별 탐지율을 낸다."""
    X = np.asarray(X, float)
    folds = list(block_folds(blocks, y)) if blocks is not None else list(strat_folds(y, 5, seed))
    split = "time_block" if blocks is not None else "stratified(누수 위험)"
    rows, det = [], []
    for name in models:
        for f, tr, te in folds:
            try:
                s = fit_score(name, X[tr], y[tr], X[te], seed)
            except ImportError:
                continue
            rows.append({"tag": tag, "split": split, "fold": f, "model": name, "n_test": len(te),
                         "attack_rate": round(y[te].mean(), 4), **metrics(y[te], s)})
            for t, r in per_type_detect(y[te], s, types[te]).items():
                det.append({"tag": tag, "fold": f, "model": name, "type": t, "detect@fpr1": r})
    return pd.DataFrame(rows), pd.DataFrame(det)


def run_loao(X, y, types, ts, models=SUP, seed=42, tag=""):
    """처음 보는 공격: 유형 t를 학습에서 통째로 뺀다. 학습 = 앞 70% 시간의 t 아닌 행, 테스트 = 뒤 30% 정상 + 모든 t 행."""
    X = np.asarray(X, float)
    order = np.argsort(ts) if ts is not None else np.random.default_rng(seed).permutation(len(y))
    cut = np.zeros(len(y), bool)
    cut[order[: int(0.7 * len(y))]] = True
    rows = []
    for t in np.unique(types[y == 1]):
        tr = cut & (types != t)
        te = (~cut & (y == 0)) | (types == t)
        if y[tr].sum() == 0:
            continue
        for name in models:
            try:
                s = fit_score(name, X[tr], y[tr], X[te], seed)
            except ImportError:
                continue
            yy = y[te]
            thr = np.quantile(s[yy == 0], 0.99)
            rows.append({"tag": tag, "held_out": t, "model": name, "n_attack": int(yy.sum()),
                         "roc": roc_auc_score(yy, s), "detect@fpr1": float((s[yy == 1] > thr).mean())})
    return pd.DataFrame(rows)


def summarize(res):
    g = res.groupby(["tag", "model"])
    return pd.DataFrame({"roc_mean": g.roc.mean(), "roc_worst": g.roc.min(), "ap_mean": g.ap.mean(),
                         "tpr1_mean": g.tpr1.mean(), "tpr1_worst": g.tpr1.min(), "folds": g.size()}).round(3).reset_index()
