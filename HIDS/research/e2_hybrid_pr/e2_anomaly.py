"""E2 설비 IDS를 정상 기반 이상 탐지로 바꾸는 실험 모듈.

지금 E2(레포 lgbm_dynamic)는 정답을 보고 배우는 지도학습이라, 학습 구간에 없던 모양의 공격(시험 구간의
펌프 없는 긴 공격)을 놓쳤다(시험 재현율 7.2%). 여기서는 **정상 데이터만으로** 정상의 모양을 배우고,
거기서 벗어나는 정도를 점수로 쓴다.

원칙
- 분할은 레포 E2와 같다: 파일 순서 60/20/20, 앞 60행과 검증·시험 시작 60행 제외.
- 탐지기는 학습 구간의 **정상 행만** 쓴다. 정답은 학습용 정상 행을 고르는 데와 평가에만 쓴다.
- 경보 기준은 **검증 구간 정상 점수의 분위수**(오경보율 목표)로만 정한다. 공격 라벨로 기준을 고르지 않는다.
- 모든 점수는 현재와 과거 행만 쓴다(실시간으로 계산 가능).
- 행 순서 = 1초 간격(Timestamp는 첫 자정의 날짜 표기만 틀림). 창 크기는 행 개수다.
"""
import numpy as np
import pandas as pd

SEED = 42
SENSORS = ["WaterLevel", "WaterTemperature", "Ec", "Tds", "LightIntensity", "Humidity",
           "Temperature", "HeatIndex", "AirQuality", "SoilHumidity1", "SoilHumidity2"]
ACTUATORS = ["WaterPumpToTank", "WaterPumpFromTank", "Light"]

# 정상 상태에서 강하게 묶인 센서 관계 (노션 4-4 다변량 분석: 정상 상관 0.93~0.9996)
# 형식: 목표 센서 -> (설명 센서, 식 모양)
RELATIONS = {
    "HeatIndex": (["Temperature", "Humidity"], "poly2"),   # 열지수는 온도·습도로 계산되는 값
    "Tds": (["Ec"], "lin"),                                # TDS ≈ k × EC
    "SoilHumidity1": (["SoilHumidity2"], "lin"),           # 두 토양습도 센서
    "WaterTemperature": (["Temperature"], "lin"),          # 수온과 기온
    "Ec": (["WaterLevel"], "lin"),                          # 수위와 양액 농도
}


# ============================================================ 데이터·분할
def load(path):
    df = pd.read_csv(path, encoding="utf-8-sig")
    y = (df["Class"].astype(str).str.strip() == "Attack").astype(int).to_numpy()
    for c in ["WaterPumpToTank", "WaterPumpFromTank"]:
        df[c] = (df[c].astype(str).str.strip() == "Active").astype(int)
    df["Light"] = (df["Light"].astype(str).str.strip() == "On").astype(int)
    for c in SENSORS:
        df[c] = df[c].astype(float)
    return df.reset_index(drop=True), y


def split_indices(n):
    """레포 E2(experiment.py)와 같은 분할."""
    b1, b2 = int(n * .6), int(n * .8)
    return {"train": np.arange(60, b1), "validation": np.arange(b1 + 60, b2), "test": np.arange(b2 + 60, n)}


def dynamic_features(df):
    """레포 E2의 dynamic 입력: 센서 1·5·30행 전 차이, 직전 30행 중앙값과의 차이, 구동기 30행 내 전환 수, 구동기 상태."""
    out = {}
    for c in SENSORS:
        x = df[c]
        for lag in (1, 5, 30):
            out[f"{c}__diff{lag}"] = x - x.shift(lag)
        out[f"{c}__past30deviation"] = x - x.shift(1).rolling(30, min_periods=30).median()
    for c in ACTUATORS:
        out[f"{c}__changes30"] = df[c].ne(df[c].shift(1)).astype(float).rolling(30, min_periods=30).sum()
        out[c] = df[c].astype(float)
    return pd.DataFrame(out, index=df.index)


def past_mean(s, w):
    """과거·현재만 쓰는 이동 평균 (점수를 몇 초 동안 부드럽게)."""
    return pd.Series(s).rolling(w, min_periods=1).mean().to_numpy()


# ============================================================ 탐지기 A: 정상 관계 위반 (선형 회귀, numpy만 사용)
def _design(df, src, kind):
    X = df[src].to_numpy(float)
    if kind == "poly2":
        a, b = X[:, 0], X[:, 1]
        X = np.column_stack([a, b, a * b, a * a, b * b])
    return np.column_stack([np.ones(len(X)), X])


def fit_relations(df, normal_idx, relations=RELATIONS, ridge=1e-6):
    """정상 행으로 '설명 센서 -> 목표 센서' 회귀를 맞추고, 정상 잔차의 강건한 크기(MAD)를 저장한다."""
    models = {}
    for tgt, (src, kind) in relations.items():
        X = _design(df.iloc[normal_idx], src, kind)
        yv = df[tgt].to_numpy(float)[normal_idx]
        mu, sd = X.mean(0), X.std(0)
        sd[0] = 1.0; mu[0] = 0.0; sd[sd < 1e-12] = 1.0
        Z = (X - mu) / sd
        w = np.linalg.solve(Z.T @ Z + ridge * np.eye(Z.shape[1]), Z.T @ yv)
        res = yv - Z @ w
        mad = 1.4826 * np.median(np.abs(res - np.median(res)))
        models[tgt] = dict(src=src, kind=kind, mu=mu, sd=sd, w=w, center=float(np.median(res)),
                           scale=float(max(mad, res.std() * 0.1, 1e-6)))
    return models


def relation_scores(df, models, adaptive_window=None, smooth=10):
    """관계별 |z| 점수. adaptive_window가 있으면 잔차의 기준점을 '직전 N행 잔차 중앙값'으로 계속 옮긴다.
    (농장 운전 상태가 바뀌어 관계식 절편이 밀리는 것을 따라가기 위함. 중앙값이라 N의 절반 미만인 공격에는 덜 끌려간다.)"""
    out = {}
    for tgt, m in models.items():
        Z = (_design(df, m["src"], m["kind"]) - m["mu"]) / m["sd"]
        res = df[tgt].to_numpy(float) - Z @ m["w"]
        if adaptive_window:
            center = pd.Series(res).shift(1).rolling(adaptive_window, min_periods=adaptive_window // 4).median()
            center = center.fillna(m["center"]).to_numpy()
        else:
            center = m["center"]
        z = np.abs(res - center) / m["scale"]
        out[f"rel_{tgt}"] = past_mean(np.clip(z, 0, 1e3), smooth)
    return pd.DataFrame(out, index=df.index)


def combine_max(S, ref_idx, q=0.99):
    """관계별 점수를 기준 구간(학습 정상)의 q 분위수로 나눠 같은 눈금으로 만든 뒤 최댓값을 취한다."""
    ref = np.nanquantile(S.to_numpy()[ref_idx], q, axis=0)
    ref[~np.isfinite(ref) | (ref <= 0)] = 1.0
    return np.nanmax(S.to_numpy() / ref, axis=1)


# ============================================================ 탐지기 B·C: Isolation Forest, 오토인코더 (Colab, sklearn)
def fit_iforest(X, seed=SEED):
    from sklearn.pipeline import make_pipeline
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import IsolationForest
    m = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                      IsolationForest(n_estimators=300, max_samples=4096, random_state=seed, n_jobs=-1))
    return m.fit(X)


def score_iforest(m, X, smooth=10):
    return past_mean(-m.decision_function(X), smooth)


class Autoencoder:
    """정상 입력을 32-8-32로 압축·복원하도록 배우고, 복원 오차를 이상 점수로 쓴다."""

    def __init__(self, seed=SEED, max_rows=60000):
        self.seed, self.max_rows = seed, max_rows

    def fit(self, X):
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import StandardScaler
        from sklearn.neural_network import MLPRegressor
        X = np.asarray(X, float)
        self.imp = SimpleImputer(strategy="median").fit(X)
        self.sc = StandardScaler().fit(self.imp.transform(X))
        Z = self._z(X)
        rng = np.random.RandomState(self.seed)
        if len(Z) > self.max_rows:
            Z = Z[rng.choice(len(Z), self.max_rows, replace=False)]
        self.net = MLPRegressor(hidden_layer_sizes=(32, 8, 32), activation="relu", alpha=1e-4, batch_size=512,
                                learning_rate_init=1e-3, max_iter=80, early_stopping=True, n_iter_no_change=8,
                                random_state=self.seed).fit(Z, Z)
        return self

    def _z(self, X):
        return np.clip(self.sc.transform(self.imp.transform(np.asarray(X, float))), -10, 10)

    def score(self, X, smooth=10):
        Z = self._z(X)
        return past_mean(((self.net.predict(Z) - Z) ** 2).mean(1), smooth)


# ============================================================ 비교용: 레포 E2 지도학습 재현
def fit_supervised(X, y, seed=SEED):
    from sklearn.pipeline import make_pipeline
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import StandardScaler
    from lightgbm import LGBMClassifier
    m = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                      LGBMClassifier(n_estimators=300, num_leaves=15, max_depth=6, min_child_samples=40,
                                     learning_rate=0.05, reg_lambda=10, class_weight="balanced",
                                     random_state=seed, verbose=-1))
    return m.fit(X, y)


def threshold_macro_f1(y, s, far_budget=0.05):
    """레포 E2 기준 선택 규칙: 검증 오경보율 ≤ 5%에서 Macro-F1 최대."""
    from sklearn.metrics import roc_curve
    fpr, tpr, ts = roc_curve(y, s, drop_intermediate=False)
    n0, n1 = (y == 0).sum(), (y == 1).sum()
    tp, fp = tpr * n1, fpr * n0
    tn, fn = n0 - fp, n1 - tp
    f1a = np.divide(2 * tp, 2 * tp + fp + fn, out=np.zeros_like(tp), where=(2 * tp + fp + fn) > 0)
    f1n = np.divide(2 * tn, 2 * tn + fp + fn, out=np.zeros_like(tn), where=(2 * tn + fp + fn) > 0)
    ok = np.flatnonzero((fpr <= far_budget + 1e-12) & np.isfinite(ts))
    return float(ts[ok[np.argmax(((f1a + f1n) / 2)[ok])]])


# ============================================================ 기준·평가
def threshold_at_far(normal_scores, far):
    """정상 점수의 (1 - far) 분위수. 정답 라벨 중 '정상'만 쓰고 공격 라벨은 쓰지 않는다."""
    return float(np.nanquantile(normal_scores, 1 - far))


def episodes(y):
    y = np.asarray(y).astype(int)
    e = np.diff(np.concatenate([[0], y, [0]]))
    return list(zip(np.flatnonzero(e == 1), np.flatnonzero(e == -1)))   # [시작, 끝)


def evaluate(y, s, thr, min_ep=10):
    """행 단위 + 구간 단위 지표. 구간 = 연속된 공격 행(평가 때만 정답으로 묶음)."""
    from sklearn.metrics import average_precision_score, roc_auc_score
    y = np.asarray(y).astype(int); s = np.nan_to_num(np.asarray(s, float), nan=-np.inf)
    p = s >= thr
    tp, fp = int((p & (y == 1)).sum()), int((p & (y == 0)).sum())
    fn, tn = int((~p & (y == 1)).sum()), int((~p & (y == 0)).sum())
    eps = [(a, b) for a, b in episodes(y) if b - a >= min_ep]
    hits = [p[a:b].any() for a, b in eps]
    delays = [int(np.argmax(p[a:b])) for a, b in eps if p[a:b].any()]
    fa = (p & (y == 0)).astype(int)
    finite = np.isfinite(s)
    return {"ROC_AUC": roc_auc_score(y[finite], s[finite]) if 0 < y.mean() < 1 else np.nan,
            "AP": average_precision_score(y[finite], s[finite]) if y.any() else np.nan,
            "thr": thr, "recall": tp / max(tp + fn, 1), "FAR": fp / max(fp + tn, 1),
            "precision": tp / max(tp + fp, 1), "TP": tp, "FP": fp, "FN": fn, "TN": tn,
            f"episodes_ge{min_ep}": len(eps), "episodes_hit": int(sum(hits)),
            "delay_median_s": float(np.median(delays)) if delays else np.nan,
            "false_alarm_bursts": int((np.diff(np.concatenate([[0], fa])) == 1).sum())}


def episode_table(y, scores, thrs, offset=0, min_ep=10):
    """구간별로 탐지기마다 '잡았나, 몇 초 만에, 구간 중 몇 %'를 표로."""
    rows = []
    for a, b in episodes(y):
        if b - a < min_ep:
            continue
        r = {"start_row": offset + a, "length_s": b - a}
        for k, s in scores.items():
            p = np.nan_to_num(np.asarray(s, float)[a:b], nan=-np.inf) >= thrs[k]
            r[f"{k}_hit%"] = round(100 * p.mean(), 1)
            r[f"{k}_first_s"] = int(np.argmax(p)) if p.any() else None
        rows.append(r)
    return pd.DataFrame(rows)


def tpr_at_far(y, s, far=0.01):
    """임계값과 무관한 비교용: 그 구간 정상 점수의 (1-far) 분위수에서의 공격 탐지율."""
    y = np.asarray(y).astype(int); s = np.nan_to_num(np.asarray(s, float), nan=-np.inf)
    if y.sum() == 0 or (y == 0).sum() == 0:
        return np.nan
    return float((s[y == 1] > np.quantile(s[y == 0], 1 - far)).mean())


def forward_folds(dev_end, start=60, block=21600, gap=60):
    """개발 구간(학습+검증) 안에서만 하는 전진 검증: 6시간 블록 b를 시험, 그 이전 행으로만 학습."""
    edges = list(range(start, dev_end, block))
    if dev_end - edges[-1] < block // 2:
        edges = edges[:-1]
    edges.append(dev_end)
    return [(b, np.arange(start, edges[b] - gap), np.arange(edges[b], edges[b + 1])) for b in range(1, len(edges) - 1)]
