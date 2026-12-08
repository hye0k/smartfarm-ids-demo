"""Smart-Farm-IDS: 피처 엔지니어링, 피처 선택, 모델 학습, 평가 모듈.

Notion 'Team_Project Ver.1'의 EDA·피처 선택(CS·MI·MAD·복합) 결과와, 계획만 있던 16장
'Advanced Feature Engineering'(Temporal / Relationship / Operation)을 구현한다.

원칙
- 시간 순서는 **파일의 행 순서**를 따른다. 원본 Timestamp는 첫날 00:00~01:59 구간의 날짜가 14.6으로
  잘못 찍혀 있어(실제로는 15.6), Timestamp로 정렬하면 2시간 블록이 맨 앞으로 옮겨지고 가짜 공백이 생긴다.
  행 순서로 보면 2024-06-14 02:00:00부터 48시간이 1초 간격으로 끊김 없이 이어진다.
- 모든 시계열 피처는 **현재와 과거만** 쓴다(실시간 탐지 가능).
- 정규화, 관계 회귀, 피처 선택 점수, 임계값은 **학습(Train) 구간에서만** 계산한다. 임계값은 Validation에서 고른다.
- 시간 변수(Hour·Minute·Second·Day)는 실험 일정 누수 위험이 있어 기본 입력에서 빼고, 비교 실험에서만 쓴다.
"""
import numpy as np
import pandas as pd

SEED = 42
SENSORS = ["WaterLevel", "WaterTemperature", "Ec", "Tds", "LightIntensity", "Humidity",
           "Temperature", "HeatIndex", "AirQuality", "SoilHumidity1", "SoilHumidity2"]
EQUIP = ["WaterPumpToTank", "WaterPumpFromTank", "Light"]
TIME_FEATS = ["Day", "Hour", "Minute", "Second"]
BASE = SENSORS + EQUIP                                   # 'Without Time' 14개 (Notion M08과 같음)

# 정상 상태에서 강하게 연결된 센서 관계 (Notion 4-4 다변량 분석 기반)
RELATIONS = {
    "HeatIndex": ["Temperature", "Humidity"],            # 열지수는 온도·습도로 계산되는 값 (정상 r=0.97)
    "Tds": ["Ec"],                                       # TDS ≈ k × EC (정상 r=0.9996)
    "WaterTemperature": ["Temperature"],                 # 정상 r=0.93
    "Temperature": ["WaterTemperature", "HeatIndex"],
    "SoilHumidity1": ["SoilHumidity2"],                  # r=0.96
    "WaterLevel": ["Ec", "Tds"],                         # r=0.93 (정상 r=0.97 with Tds)
}
ROLL_WINS = (10, 60)


# ============================================================ 데이터
def load(path):
    d = pd.read_csv(path)
    d["y"] = (d["Class"].astype(str).str.strip().str.lower() != "normal").astype(int)
    for c in ["WaterPumpToTank", "WaterPumpFromTank"]:
        d[c] = (d[c].astype(str).str.strip().str.lower() == "active").astype(int)
    d["Light"] = (d["Light"].astype(str).str.strip().str.lower() == "on").astype(int)
    # 행 순서 = 실제 시간 순서. 보정한 시각에서 시간 변수를 만든다(비교 실험용)
    t = pd.Timestamp("2024-06-14 02:00:00") + pd.to_timedelta(np.arange(len(d)), unit="s")
    d["t_sec"] = np.arange(len(d), dtype=float)
    d["Day"], d["Hour"], d["Minute"], d["Second"] = t.day, t.hour, t.minute, t.second
    return d.reset_index(drop=True)


def block_folds(n, n_blocks=8, gap=600, mode="lobo"):
    """블록 시계열 교차검증 fold 목록 [(fold, train_idx, test_idx)].
    - lobo: 블록 하나를 테스트로, 나머지를 학습으로. 테스트 블록 앞뒤 gap초는 학습에서 뺀다(인접 행 누수 방지).
    - forward: 블록 1..k로 학습하고 k+1 블록으로 테스트(과거로만 학습, 실제 운영과 같은 조건). 테스트 직전 gap초는 뺀다.
    """
    edges = np.linspace(0, n, n_blocks + 1).astype(int)
    idx = np.arange(n)
    out = []
    for b in range(n_blocks):
        a, e = edges[b], edges[b + 1]
        te = idx[a:e]
        if mode == "lobo":
            tr = idx[(idx < a - gap) | (idx >= e + gap)]
        else:
            if b == 0:
                continue
            tr = idx[: max(a - gap, 0)]
        out.append((b, tr, te))
    return out


def tpr_at_fpr(y, p, fpr=0.01):
    """정상 점수의 (1-fpr) 분위수를 임계값으로 할 때의 공격 탐지율 (임계값에 의존하지 않는 곡선 위 한 점)."""
    y = np.asarray(y).astype(int)
    if y.sum() == 0 or (y == 0).sum() == 0:
        return np.nan
    thr = np.quantile(p[y == 0], 1 - fpr)
    return float((p[y == 1] > thr).mean())


def chrono_split(n, ratios=(0.70, 0.15, 0.15)):
    a = int(round(n * ratios[0]))
    b = a + int(round(n * ratios[1]))
    idx = np.arange(n)
    return idx[:a], idx[a:b], idx[b:]


# ============================================================ 피처 엔지니어링
def temporal_features(d, wins=ROLL_WINS):
    """시간적 변화: 1초 변화량, 이동 표준편차, 이동 중앙값과의 차이, 0값 표시 (현재·과거만 사용)."""
    out = {}
    for c in SENSORS:
        x = d[c].astype(float)
        out[f"tmp_{c}_absdiff1"] = x.diff().abs()
        for w in wins:
            r = x.rolling(w, min_periods=2)
            out[f"tmp_{c}_rstd{w}"] = r.std()
            out[f"tmp_{c}_dmed{w}"] = x - r.median()
        out[f"tmp_{c}_zero"] = (x == 0).astype(float)
    # 짧은 구간에서 0값이 반복되는지 (센서 끊김·조작 신호)
    zero_any = (d[SENSORS] == 0).any(axis=1).astype(float)
    out["tmp_anyzero_r60"] = zero_any.rolling(60, min_periods=1).mean()
    return pd.DataFrame(out, index=d.index)


def fit_relations(d_train_normal, relations=RELATIONS):
    """정상 학습 데이터로 '짝 센서로 이 센서를 예측'하는 선형 회귀를 학습한다."""
    from sklearn.linear_model import Ridge
    models = {}
    for tgt, src in relations.items():
        X = _rel_design(d_train_normal, src)
        y = d_train_normal[tgt].astype(float).to_numpy()
        m = Ridge(alpha=1.0).fit(X, y)
        res = y - m.predict(X)
        med = np.median(res)
        mad = np.median(np.abs(res - med)) * 1.4826
        scale = mad if mad > 1e-6 else (res.std() if res.std() > 1e-6 else 1.0)
        models[tgt] = (src, m, med, scale)
    return models


def _rel_design(d, src):
    X = d[src].astype(float).to_numpy()
    if len(src) == 2:   # 두 센서의 곱(열지수처럼 비선형 관계용)
        X = np.column_stack([X, X[:, 0] * X[:, 1]])
    return X


def relation_features(d, models, wins=(10, 60)):
    """정상 관계에서 벗어난 정도: robust z 잔차와 그 이동 평균(절댓값)."""
    out = {}
    for tgt, (src, m, med, scale) in models.items():
        z = (d[tgt].astype(float).to_numpy() - m.predict(_rel_design(d, src)) - med) / scale
        z = pd.Series(np.clip(z, -50, 50), index=d.index)
        out[f"rel_{tgt}_z"] = z
        for w in wins:
            out[f"rel_{tgt}_absz_r{w}"] = z.abs().rolling(w, min_periods=1).mean()
    return pd.DataFrame(out, index=d.index)


def fit_operation(d_train_normal):
    """조명이 켜졌을 때/꺼졌을 때의 정상 조도 분포 (조명 상태에 맞는 조도인지 보는 기준)."""
    ref = {}
    for s in (0, 1):
        x = d_train_normal.loc[d_train_normal["Light"] == s, "LightIntensity"].astype(float)
        if len(x) < 10:
            x = d_train_normal["LightIntensity"].astype(float)
        med = x.median()
        mad = (x - med).abs().median() * 1.4826
        ref[s] = (med, mad if mad > 1e-6 else max(x.std(), 1.0))
    return ref


def operation_features(d, light_ref, cap=600):
    """장비 운영 맥락: 상태 지속 시간, 상태 조합, 펌프 작동 중 수위 변화, 조명 상태 대비 조도."""
    out = {}
    for c in EQUIP:
        s = d[c].astype(int)
        grp = (s != s.shift()).cumsum()
        dur = s.groupby(grp).cumcount().astype(float) + 1           # 현재 상태가 이어진 시간(초)
        out[f"op_{c}_dur"] = dur.clip(upper=cap)
        out[f"op_{c}_on_r300"] = s.rolling(300, min_periods=1).mean()  # 최근 5분 동안 켜져 있던 비율
        out[f"op_{c}_switch_r300"] = (s.diff().abs() > 0).astype(float).rolling(300, min_periods=1).sum()
    pump_any = ((d["WaterPumpToTank"] == 1) | (d["WaterPumpFromTank"] == 1)).astype(int)
    out["op_npump"] = (d["WaterPumpToTank"] + d["WaterPumpFromTank"]).astype(float)
    out["op_pump_and_light"] = (pump_any & d["Light"].astype(int)).astype(float)
    wl = d["WaterLevel"].astype(float)
    slope30 = wl - wl.shift(30)
    out["op_wl_slope30"] = slope30
    out["op_wl_slope30_x_fill"] = slope30 * d["WaterPumpToTank"]       # 급수 중에는 수위가 올라야 정상
    out["op_wl_slope30_x_irrig"] = slope30 * d["WaterPumpFromTank"]    # 관수 중에는 수위가 내려야 정상
    li = d["LightIntensity"].astype(float).to_numpy()
    light = d["Light"].astype(int).to_numpy()
    med = np.where(light == 1, light_ref[1][0], light_ref[0][0])
    sc = np.where(light == 1, light_ref[1][1], light_ref[0][1])
    out["op_light_lux_z"] = np.clip((li - med) / sc, -50, 50)
    return pd.DataFrame(out, index=d.index)


def build_features(d, tr_idx):
    """학습 구간 정상 데이터로 관계 모델과 조도 기준을 맞춘 뒤 전체 피처 표를 만든다."""
    trn = d.iloc[tr_idx]
    trn = trn[trn["y"] == 0]
    rel = fit_relations(trn)
    lref = fit_operation(trn)
    F = pd.concat([d[BASE + TIME_FEATS].astype(float), temporal_features(d),
                   relation_features(d, rel), operation_features(d, lref)], axis=1)
    return F.replace([np.inf, -np.inf], np.nan)


def groups_of(cols):
    g = {"base": [c for c in cols if c in BASE], "time": [c for c in cols if c in TIME_FEATS],
         "temporal": [c for c in cols if c.startswith("tmp_")],
         "relation": [c for c in cols if c.startswith("rel_")],
         "operation": [c for c in cols if c.startswith("op_")]}
    return g


# ============================================================ 피처 선택 (Notion 7·8장 방식, 학습 구간에서만)
def selection_scores(X, y, bins=10, mi_sample=40000, seed=SEED):
    from sklearn.feature_selection import mutual_info_classif
    from scipy.stats import chi2_contingency
    X = X.fillna(X.median())
    cs, mad = {}, {}
    for c in X.columns:
        v = X[c].to_numpy()
        if np.unique(v).size <= bins:
            b = v
        else:
            b = pd.qcut(v, q=bins, labels=False, duplicates="drop")
        tab = pd.crosstab(b, y)
        cs[c] = chi2_contingency(tab)[0] if tab.shape[0] > 1 and tab.shape[1] > 1 else 0.0
        s = v.std()
        mad[c] = np.mean(np.abs((v - v.mean()) / s)) if s > 0 else 0.0
    rng = np.random.RandomState(seed)
    idx = rng.choice(len(X), size=min(mi_sample, len(X)), replace=False)
    mi = mutual_info_classif(X.iloc[idx], np.asarray(y)[idx], random_state=seed)
    S = pd.DataFrame({"CS": pd.Series(cs), "MI": pd.Series(mi, index=X.columns), "MAD": pd.Series(mad)})
    N = (S - S.min()) / (S.max() - S.min()).replace(0, 1)
    eps = 1e-9
    S["Max"] = N.max(axis=1)
    S["Median"] = N.median(axis=1)
    S["Mean"] = N.mean(axis=1)
    S["Gmean"] = np.cbrt((N + eps).prod(axis=1))
    S["Hmean"] = 3 / (1 / (N + eps)).sum(axis=1)
    S["Weighted"] = 0.4 * N["CS"] + 0.4 * N["MI"] + 0.2 * N["MAD"]
    S["Supervised"] = 0.5 * N["CS"] + 0.5 * N["MI"]
    return S


def top_k(S, method, k):
    return S[method].sort_values(ascending=False).index[:k].tolist()


# ============================================================ 모델
def make_model(name, seed=SEED):
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.impute import SimpleImputer
    if name == "lr":
        from sklearn.linear_model import LogisticRegression
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             LogisticRegression(max_iter=2000, class_weight="balanced"))
    if name == "mlp":   # Notion의 Shallow ANN과 같은 규모(은닉 16)
        from sklearn.neural_network import MLPClassifier
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             MLPClassifier(hidden_layer_sizes=(16,), alpha=1e-3, early_stopping=True,
                                           max_iter=200, random_state=seed))
    if name == "mlp_fast":   # 블록 CV용: 최대 60 epoch, 배치 512
        from sklearn.neural_network import MLPClassifier
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             MLPClassifier(hidden_layer_sizes=(16,), alpha=1e-3, early_stopping=True, batch_size=512,
                                           max_iter=60, random_state=seed))
    if name == "rf_fast":   # 블록 CV용: 트리 100개, 트리마다 30% 표본
        from sklearn.ensemble import RandomForestClassifier
        return make_pipeline(SimpleImputer(strategy="median"),
                             RandomForestClassifier(n_estimators=100, max_samples=0.3, min_samples_leaf=10, n_jobs=-1,
                                                    class_weight="balanced_subsample", random_state=seed))
    if name == "lgbm_fast":   # 블록 CV용: 트리 200개, 학습률 0.1
        from lightgbm import LGBMClassifier
        return LGBMClassifier(n_estimators=200, learning_rate=0.1, num_leaves=31, subsample=0.8, subsample_freq=1,
                              colsample_bytree=0.8, class_weight="balanced", random_state=seed, verbose=-1, n_jobs=-1)
    if name in ("rf", "rf150"):
        from sklearn.ensemble import RandomForestClassifier
        return make_pipeline(SimpleImputer(strategy="median"),
                             RandomForestClassifier(n_estimators=300 if name == "rf" else 150,
                                                    min_samples_leaf=5, n_jobs=-1,
                                                    class_weight="balanced_subsample", random_state=seed))
    if name == "lgbm":
        from lightgbm import LGBMClassifier
        return LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.8, class_weight="balanced",
                              random_state=seed, verbose=-1)
    if name == "xgb":
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=400, max_depth=6, learning_rate=0.05, subsample=0.8,
                             colsample_bytree=0.8, eval_metric="logloss", random_state=seed, n_jobs=-1)
    raise ValueError(name)


def fit_score(name, Xtr, ytr, Xev_list, seed=SEED):
    m = make_model(name, seed)
    if name == "xgb":
        w = np.where(ytr == 1, (ytr == 0).sum() / max((ytr == 1).sum(), 1), 1.0)
        m.fit(Xtr, ytr, sample_weight=w)
    else:
        m.fit(Xtr, ytr)
    return m, [m.predict_proba(X)[:, 1] for X in Xev_list]


# ============================================================ 평가
def best_threshold(y, p, mode="f1", max_fpr=0.001):
    from sklearn.metrics import precision_recall_curve
    if mode == "fpr":   # 정상 오탐률 상한을 지키는 가장 낮은 임계값
        neg = np.sort(p[y == 0])
        k = int(np.floor(max_fpr * len(neg)))
        return float(neg[-k - 1]) + 1e-12 if k < len(neg) else 0.5
    pr, rc, th = precision_recall_curve(y, p)
    f1 = 2 * pr * rc / np.clip(pr + rc, 1e-12, None)
    i = int(np.nanargmax(f1[:-1])) if len(th) else 0
    return float(th[i]) if len(th) else 0.5


def episodes(y):
    """연속된 Attack 구간 (시작, 끝) 목록. 행 순서 = 1초."""
    y = np.asarray(y).astype(int)
    edges = np.diff(np.concatenate([[0], y, [0]]))
    return list(zip(np.where(edges == 1)[0], np.where(edges == -1)[0] - 1))


def evaluate(y, p, thr):
    from sklearn.metrics import average_precision_score, roc_auc_score
    y = np.asarray(y).astype(int)
    pred = (p >= thr).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
    eps_ = episodes(y)
    hit, delays = [], []
    for a, b in eps_:
        idx = np.where(pred[a:b + 1] == 1)[0]
        hit.append(len(idx) > 0)
        if len(idx):
            delays.append(int(idx[0]))
    long_ = [(a, b) for a, b in eps_ if b - a + 1 >= 10]
    hit_long = [h for (a, b), h in zip(eps_, hit) if b - a + 1 >= 10]
    # 정상 구간에서 새로 시작된 오경보 묶음 수 (시간당)
    fa = ((pred == 1) & (y == 0)).astype(int)
    fa_starts = int(((np.diff(np.concatenate([[0], fa])) == 1)).sum())
    hours_normal = (y == 0).sum() / 3600
    return {"AP": average_precision_score(y, p) if y.any() else np.nan,
            "ROC_AUC": roc_auc_score(y, p) if 0 < y.mean() < 1 else np.nan,
            "thr": thr, "Precision": prec, "Recall": rec, "F1": 2 * prec * rec / max(prec + rec, 1e-12),
            "FPR": fp / max(fp + tn, 1), "TP": tp, "FP": fp, "FN": fn,
            "episodes": len(eps_), "ep_detect": float(np.mean(hit)) if hit else np.nan,
            "ep_detect_long10s": float(np.mean(hit_long)) if hit_long else np.nan,
            "n_long_episodes": len(long_),
            "delay_med_s": float(np.median(delays)) if delays else np.nan,
            "false_alarms_per_h": fa_starts / max(hours_normal, 1e-9)}
