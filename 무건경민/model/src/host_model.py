"""호스트 IDS 최종 모델 (저장·배포용).

실험(host_ids.fit_score, host_ens)과 같은 설정을 객체로 묶어 joblib로 저장할 수 있게 한다.
- 입력: TON_IoT Linux process 형식의 표(CMD·PID 같은 식별자는 피처로 쓰지 않는다).
- 점수: 오토인코더 재구성 오차와 랜덤포레스트 공격 확률을 검증 정상 백분위로 바꿔 섞는다.
  - ens_mean: 두 백분위의 평균
  - ens_lr: 두 백분위의 logit을 로지스틱 회귀로 합침
- 임계값: 검증 데이터만으로 정한다(규칙 vF1p1 = 공격 1% 가정 F1 최대).
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

ID_NAMES = {"pid", "ppid", "cmd", "command", "name", "uid", "gid", "ts", "timestamp", "time", "date"}
LABEL_NAMES = {"label", "attack", "is_attack", "type", "attack_type", "attack_cat"}
MAX_CAT = 20
PREV = 0.01


def _ecdf(ref_sorted, x):
    lo = np.searchsorted(ref_sorted, x, "left")
    hi = np.searchsorted(ref_sorted, x, "right")
    return (lo + hi) / (2.0 * len(ref_sorted))


def _logit(u, n):
    e = 0.5 / (n + 1)
    u = np.clip(u, e, 1 - e)
    return np.log(u / (1 - u))


class FeatureSpec:
    """host_ids.make_features와 같은 변환을 학습 데이터에서 기억해 새 데이터에 그대로 적용한다."""

    def fit(self, df):
        self.num, self.cat = {}, {}
        cols = []
        for c in df.columns:
            if c.startswith("_") or c.lower() in ID_NAMES or c.lower() in LABEL_NAMES:
                continue
            num = pd.to_numeric(df[c], errors="coerce")
            if num.notna().mean() > 0.95:
                self.num[c] = float(num.median())
                cols.append(c)
            else:
                s = df[c].astype(str)
                if s.nunique() <= MAX_CAT:
                    cats = sorted(s.unique())
                    self.cat[c] = cats
                    cols += [f"{c}_{v}" for v in cats]
        X = self._raw(df)
        self.columns = [c for c in X.columns if X[c].std() > 0]
        return self

    def _raw(self, df):
        parts = {}
        for c, med in self.num.items():
            if c not in df.columns:
                raise KeyError(f"입력에 '{c}' 열이 없다")
            parts[c] = pd.to_numeric(df[c], errors="coerce").fillna(med).astype(float)
        X = pd.DataFrame(parts, index=df.index)
        for c, cats in self.cat.items():
            if c not in df.columns:
                raise KeyError(f"입력에 '{c}' 열이 없다")
            s = df[c].astype(str)
            for v in cats:   # 학습 때 없던 값은 어느 칸에도 1이 서지 않는다(원-핫의 뜻 그대로)
                X[f"{c}_{v}"] = (s == v).astype(float)
        return X

    def transform(self, df):
        return self._raw(df)[self.columns].to_numpy(float)


class HostIDS:
    def __init__(self, combine="ens_mean", rule="vF1p1", seed=501):
        assert combine in ("ens_mean", "ens_lr")
        self.combine, self.rule, self.seed = combine, rule, seed

    # ---- 기본 모델 (host_ids.fit_score와 같은 설정)
    def _fit_ae(self, A0):
        self.sc_ae = StandardScaler().fit(A0)
        A = np.clip(self.sc_ae.transform(A0), -10, 10)
        h = max(4, min(32, A.shape[1] // 2))
        self.ae = MLPRegressor(hidden_layer_sizes=(h, max(2, h // 4), h), max_iter=60, early_stopping=True,
                               random_state=self.seed)
        N = A[np.random.default_rng(self.seed).permutation(len(A))[:100_000]]
        self.ae.fit(N, N)

    def _fit_rf(self, X, y):
        self.sc_rf = StandardScaler().fit(X)
        self.rf = RandomForestClassifier(n_estimators=100, max_samples=0.3, random_state=self.seed, n_jobs=-1)
        self.rf.fit(np.clip(self.sc_rf.transform(X), -10, 10), y)

    def base_scores(self, X):
        A = np.clip(self.sc_ae.transform(X), -10, 10)
        ae = ((self.ae.predict(A) - A) ** 2).mean(1)
        rf = self.rf.predict_proba(np.clip(self.sc_rf.transform(X), -10, 10))[:, 1]
        # 병렬 합산 순서 때문에 1e-16 수준으로 흔들리는 값이 백분위 동점 처리에서 한 칸씩 튀지 않게 반올림한다
        return np.round(ae, 10), np.round(rf, 10)

    def _combine(self, ae, rf):
        ua, ur = _ecdf(self.ref_ae, ae), _ecdf(self.ref_rf, rf)
        if self.combine == "ens_mean":
            return (ua + ur) / 2
        F = np.column_stack([_logit(ua, self.n_ref), _logit(ur, self.n_ref)])
        return self.lr.decision_function(F)

    # ---- 학습
    def fit(self, df, y, groups, val_frac=0.2):
        """df: 원본 표, y: 0/1, groups: CMD. 학습/검증은 CMD 묶음 단위로 나눈다(host_ens.split_val과 같음)."""
        import host_ens as E
        y = np.asarray(y).astype(int)
        self.spec = FeatureSpec().fit(df)
        X = self.spec.transform(df)
        itr, iv = E.split_val(np.arange(len(y)), np.asarray(groups), y, val_frac, self.seed)
        self._fit_ae(X[itr][y[itr] == 0])
        self._fit_rf(X[itr], y[itr])
        av, rv = self.base_scores(X[iv])
        yv = y[iv]
        self.ref_ae, self.ref_rf = np.sort(av[yv == 0]), np.sort(rv[yv == 0])
        self.n_ref = int((yv == 0).sum())
        if self.combine == "ens_lr":
            F = np.column_stack([_logit(_ecdf(self.ref_ae, av), self.n_ref), _logit(_ecdf(self.ref_rf, rv), self.n_ref)])
            self.lr = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=self.seed).fit(F, yv)
        sv = self._combine(av, rv)
        self.threshold = E.thr_by_rule(self.rule, sv, yv)
        self.val_info = {"n_train": int(len(itr)), "n_val": int(len(iv)), "val_attack_rate": float(yv.mean()),
                         "val_recall": float((sv[yv == 1] > self.threshold).mean()),
                         "val_fpr": float((sv[yv == 0] > self.threshold).mean())}
        return self

    # ---- 예측
    def score(self, df):
        return self._combine(*self.base_scores(self.spec.transform(df)))

    def predict(self, df):
        """1 = 공격 의심, 0 = 정상."""
        return (self.score(df) > self.threshold).astype(int)
