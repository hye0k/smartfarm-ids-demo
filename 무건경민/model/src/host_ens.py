"""E1b 호스트 IDS 개선(사후): 오토인코더 + 랜덤포레스트 섞기, 검증으로만 정한 임계값.

사전 고정: docs/modeling_plan.md "E1b 호스트 IDS 개선 (사후)".
- 분할: CMD 묶음 5겹(섞는 시드 101~103). 학습 쪽 묶음의 20%(행 기준)를 검증으로 뗀다.
- 후보: ae, rf, ens_mean(검증 정상 백분위 평균), ens_lr(검증 라벨로 로지스틱 회귀).
- 임계값: 후보마다 검증 정상 점수의 99% 분위수. 시험 데이터는 쓰지 않는다.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

import host_ids as H

CANDS = ("ae", "rf", "ens_mean", "ens_lr")
PREV = 0.01  # 실제 운영을 가정한 공격 비율


# ---------------------------------------------------------------- 분할
def group_folds(groups, k=5, seed=101):
    """묶음을 섞은 순서대로, 지금 가장 가벼운 겹에 넣는다. 같은 묶음은 한 겹에만 들어간다."""
    g = pd.Series(groups)
    size = g.value_counts()
    order = size.index.to_numpy()[np.random.default_rng(seed).permutation(len(size))]
    load, fold_of = np.zeros(k), {}
    for name in order:
        f = int(np.argmin(load))
        fold_of[name] = f
        load[f] += size[name]
    fid = g.map(fold_of).to_numpy()
    for f in range(k):
        yield f, np.where(fid != f)[0], np.where(fid == f)[0]


def split_val(tr, groups, y, frac=0.2, seed=101, tries=50):
    """학습 쪽 행 tr을 묶음 단위로 (안쪽 학습, 검증)으로 나눈다. 검증에 정상과 공격이 둘 다 있어야 한다."""
    gtr = pd.Series(groups[tr])
    size = gtr.value_counts()
    rng = np.random.default_rng(seed)
    for _ in range(tries):
        order = size.index.to_numpy()[rng.permutation(len(size))]
        cum = np.cumsum(size[order].to_numpy())
        chosen = set(order[: int(np.searchsorted(cum, frac * len(tr))) + 1])
        is_val = gtr.isin(chosen).to_numpy()
        yv = y[tr[is_val]]
        if 0 < yv.mean() < 1 and (~is_val).sum() > 0 and 0 < y[tr[~is_val]].mean() < 1:
            return tr[~is_val], tr[is_val]
    raise RuntimeError("검증 묶음에 정상·공격이 함께 들어가는 나눔을 찾지 못함")


# ---------------------------------------------------------------- 점수
def ecdf(ref, x):
    """x가 ref(검증 정상 점수)보다 큰 비율. 0~1. 같은 값은 절반으로 센다."""
    r = np.sort(ref)
    lo = np.searchsorted(r, x, "left")
    hi = np.searchsorted(r, x, "right")
    return (lo + hi) / (2.0 * len(r))


def _logit(u, n):
    e = 0.5 / (n + 1)
    u = np.clip(u, e, 1 - e)
    return np.log(u / (1 - u))


def fit_base(Xtr, ytr, Xv, Xte, seed, models=("ae", "rf")):
    """기본 모델을 안쪽 학습으로 한 번 학습하고 검증·시험 점수를 함께 낸다."""
    name = {"ae": "autoencoder", "rf": "rf"}
    Z = np.vstack([Xv, Xte])
    out = {}
    for m in models:
        s = H.fit_score(name[m], Xtr, ytr, Z, seed)
        out[m] = (s[: len(Xv)], s[len(Xv):])
    return out


def combine(base, yv, seed):
    """기본 점수(검증, 시험) → 후보 4개의 (검증, 시험) 점수."""
    nv0 = int((yv == 0).sum())
    u = {m: (ecdf(v[yv == 0], v), ecdf(v[yv == 0], t)) for m, (v, t) in base.items()}
    S = {"ae": base["ae"], "rf": base["rf"],
         "ens_mean": ((u["ae"][0] + u["rf"][0]) / 2, (u["ae"][1] + u["rf"][1]) / 2)}
    Fv = np.column_stack([_logit(u["ae"][0], nv0), _logit(u["rf"][0], nv0)])
    Ft = np.column_stack([_logit(u["ae"][1], nv0), _logit(u["rf"][1], nv0)])
    lr = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed).fit(Fv, yv)
    S["ens_lr"] = (lr.decision_function(Fv), lr.decision_function(Ft))
    return S, {"lr_w_ae": float(lr.coef_[0, 0]), "lr_w_rf": float(lr.coef_[0, 1])}


# ---------------------------------------------------------------- 지표
def _prf(r, fpr, prev):
    p = r * prev / (r * prev + fpr * (1 - prev)) if (r * prev + fpr * (1 - prev)) > 0 else np.nan
    f = 2 * p * r / (p + r) if p == p and (p + r) > 0 else 0.0
    return p, f


def op_metrics(yt, st, thr, types):
    """임계값 thr(검증으로 정함)에서의 시험 지표."""
    pred = st > thr
    pos, neg = yt == 1, yt == 0
    r = float(pred[pos].mean()) if pos.any() else np.nan
    fpr = float(pred[neg].mean()) if neg.any() else np.nan
    tp, fp = int((pred & pos).sum()), int((pred & neg).sum())
    prec = tp / (tp + fp) if tp + fp else np.nan
    f1 = 2 * prec * r / (prec + r) if prec == prec and (prec + r) > 0 else 0.0
    p1, f1_1 = _prf(r, fpr, PREV)
    d = {"recall": r, "fpr": fpr, "precision": prec, "f1": f1, "precision@1%": p1, "f1@1%": f1_1}
    for t in np.unique(types[pos]):
        d[f"rec_{t}"] = float(pred[types == t].mean())
    return d


def free_metrics(yt, st):
    """임계값과 무관한 지표 + 참고용(시험으로 고른) 값."""
    f, t, _ = roc_curve(yt, st)
    pr = yt.mean()
    # 참고: 시험 점수로 고른 최고 F1 (성능 근거로 쓰지 않는다)
    o = np.argsort(-st)
    tp = np.cumsum(yt[o]); k = np.arange(1, len(yt) + 1)
    prec, rec = tp / k, tp / yt.sum()
    f1 = np.where(prec + rec > 0, 2 * prec * rec / (prec + rec + 1e-12), 0)
    return {"roc": roc_auc_score(yt, st), "ap": average_precision_score(yt, st),
            "tpr@fpr1_test": float(np.interp(0.01, f, t)),
            "ref_bestF1_testpicked": float(f1.max()), "ref_F1_all_attack": 2 * pr / (1 + pr)}


# ---------------------------------------------------------------- 실행
def run_fold(X, y, types, groups, tr, te, seed, drop_type=None, base_cache=None):
    """한 겹. drop_type이 있으면 그 유형을 안쪽 학습·검증에서 뺀다(처음 보는 공격)."""
    itr, iv = split_val(tr, groups, y, 0.2, seed)
    keep_v = np.ones(len(iv), bool)
    if drop_type is not None:
        itr = itr[types[itr] != drop_type]
        keep_v = types[iv] != drop_type
        iv = iv[keep_v]
    yv, yt = y[iv], y[te]
    if base_cache is not None and "ae" in base_cache:
        base = fit_base(X[itr], y[itr], X[iv], X[te], seed, models=("rf",))
        av, at = base_cache["ae"]  # 오토인코더는 정상만 보므로 유형을 빼도 같다(같은 분할 시드)
        base["ae"] = (av[keep_v], at)
    else:
        base = fit_base(X[itr], y[itr], X[iv], X[te], seed)
    S, extra = combine(base, yv, seed)
    rows = []
    for c in CANDS:
        sv, st = S[c]
        thr = float(np.quantile(sv[yv == 0], 0.99))
        rows.append({"cand": c, "n_test": len(te), "test_attack_rate": float(yt.mean()),
                     "n_val": len(iv), **free_metrics(yt, st), **op_metrics(yt, st, thr, types[te]), **extra})
    return rows, base


def run_main(X, y, types, groups, seeds=(101, 102, 103), k=5, log=print):
    X = np.asarray(X, float)
    out = []
    for sd in seeds:
        for f, tr, te in group_folds(groups, k, sd):
            rows, _ = run_fold(X, y, types, groups, tr, te, sd)
            for r in rows:
                out.append({"seed": sd, "fold": f, **r})
            log(f"seed {sd} fold {f}: test {len(te)}행, 공격 {y[te].mean():.3f}")
    return pd.DataFrame(out)


def run_unseen(X, y, types, groups, seed=101, k=5, log=print):
    """처음 보는 공격: 유형 t를 안쪽 학습·검증에서 뺀다. 시험 겹의 t 행 재현율을 본다."""
    X = np.asarray(X, float)
    atk = [t for t in np.unique(types[y == 1])]
    out = []
    for f, tr, te in group_folds(groups, k, seed):
        _, base = run_fold(X, y, types, groups, tr, te, seed)
        for t in atk:
            if (types[te] == t).sum() == 0:
                continue
            itr, iv = split_val(tr, groups, y, 0.2, seed)
            iv2 = iv[types[iv] != t]
            if (y[iv2] == 1).sum() == 0 or (y[itr[types[itr] != t]] == 1).sum() == 0:
                continue
            rows, _ = run_fold(X, y, types, groups, tr, te, seed, drop_type=t, base_cache={"ae": base["ae"]})
            for r in rows:
                out.append({"seed": seed, "fold": f, "held_out": t, "cand": r["cand"],
                            "n_held_test": int((types[te] == t).sum()), "recall_held": r.get(f"rec_{t}", np.nan),
                            "fpr": r["fpr"], "recall_all": r["recall"]})
        log(f"처음 보는 공격 fold {f} 끝")
    return pd.DataFrame(out)


def summarize(res):
    cols = ["roc", "ap", "tpr@fpr1_test", "recall", "fpr", "precision", "f1", "precision@1%", "f1@1%",
            "ref_bestF1_testpicked", "ref_F1_all_attack"]
    g = res.groupby("cand")
    s = g[cols].mean().add_suffix("_mean")
    s["roc_worst"] = g["roc"].min()
    s["recall_worst"] = g["recall"].min()
    s["fpr_max"] = g["fpr"].max()
    s["folds"] = g.size()
    return s.reindex(list(CANDS)).round(4).reset_index()


def adoption(summary, unseen=None):
    """사전 고정 채택 규칙 점검."""
    s = summary.set_index("cand")
    ae, en = s.loc["ae"], s.loc["ens_mean"]
    checks = {
        "1_recall_gain>=0.10": float(en["recall_mean"] - ae["recall_mean"]),
        "2_fpr_mean<=0.02": float(en["fpr_mean"]),
        "3_roc_worst>=0.70": float(en["roc_worst"]),
    }
    ok = [checks["1_recall_gain>=0.10"] >= 0.10, checks["2_fpr_mean<=0.02"] <= 0.02, checks["3_roc_worst>=0.70"] >= 0.70]
    if unseen is not None and len(unseen):
        u = unseen.groupby(["cand", "held_out"])["recall_held"].mean().unstack(0)
        d = float(u["ens_mean"].mean() - u["ae"].mean())
        checks["4_unseen_gap>=-0.02"] = d
        ok.append(d >= -0.02)
    checks["adopt_ens_mean"] = bool(all(ok))
    return checks


# ---------------------------------------------------------------- E1c: 교차 보정 (사후, 2026-12-08 고정)
def _eval_cands(S, yv, yt, types_te, n_val, extra):
    rows = []
    for c in CANDS:
        sv, st = S[c]
        thr = float(np.quantile(sv[yv == 0], 0.99))
        rows.append({"cand": c, "n_test": len(yt), "test_attack_rate": float(yt.mean()),
                     "n_val": n_val, **free_metrics(yt, st), **op_metrics(yt, st, thr, types_te), **extra})
    return rows


def oof_fit(X, y, types, groups, tr, te, seed, k_in=5, drop_type=None, models=("ae", "rf")):
    """학습 쪽 tr을 CMD 묶음 k_in겹으로 다시 나눠 out-of-fold 점수를 내고, tr 전체로 다시 학습해 시험 점수를 낸다.
    drop_type이 있으면 그 유형 행을 학습·보정에서 뺀다(겹 나눔은 유형을 빼기 전에 정해서 오토인코더 재사용이 가능하다)."""
    fid = np.empty(len(tr), int)
    for f, _, b in group_folds(groups[tr], k_in, seed + 7):
        fid[b] = f
    keep = np.ones(len(tr), bool) if drop_type is None else types[tr] != drop_type
    oof = {m: np.full(len(tr), np.nan) for m in models}
    empty = X[:0]
    for f in range(k_in):
        a = np.where((fid != f) & keep)[0]
        b = np.where((fid == f) & keep)[0]
        if len(b) == 0:
            continue
        sc = fit_base(X[tr[a]], y[tr[a]], X[tr[b]], empty, seed, models)
        for m in models:
            oof[m][b] = sc[m][0]
    full = fit_base(X[tr[keep]], y[tr[keep]], empty, X[te], seed, models)
    return {m: (oof[m][keep], full[m][1]) for m in models}, keep


def run_fold_oof(X, y, types, groups, tr, te, seed, drop_type=None, ae_cache=None):
    if ae_cache is not None:
        base, keep = oof_fit(X, y, types, groups, tr, te, seed, drop_type=drop_type, models=("rf",))
        av, at = ae_cache  # 오토인코더는 정상 행만 보므로, 공격 유형을 빼도 점수가 같다
        base["ae"] = (av[keep], at)
    else:
        base, keep = oof_fit(X, y, types, groups, tr, te, seed, drop_type=drop_type)
    yv = y[tr][keep]
    S, extra = combine(base, yv, seed)
    return _eval_cands(S, yv, y[te], types[te], int(keep.sum()), extra), base


def run_main_oof(X, y, types, groups, seeds=(201, 202, 203), k=5, log=print):
    X = np.asarray(X, float)
    out = []
    for sd in seeds:
        for f, tr, te in group_folds(groups, k, sd):
            rows, _ = run_fold_oof(X, y, types, groups, tr, te, sd)
            out += [{"seed": sd, "fold": f, **r} for r in rows]
            log(f"seed {sd} fold {f}: test {len(te)}행, 공격 {y[te].mean():.3f}")
    return pd.DataFrame(out)


def run_unseen_oof(X, y, types, groups, seed=201, k=5, log=print):
    X = np.asarray(X, float)
    atk = list(np.unique(types[y == 1]))
    out = []
    for f, tr, te in group_folds(groups, k, seed):
        _, base = run_fold_oof(X, y, types, groups, tr, te, seed)
        for t in atk:
            if (types[te] == t).sum() == 0 or (y[tr][types[tr] != t] == 1).sum() == 0:
                continue
            rows, _ = run_fold_oof(X, y, types, groups, tr, te, seed, drop_type=t, ae_cache=base["ae"])
            out += [{"seed": seed, "fold": f, "held_out": t, "cand": r["cand"],
                     "n_held_test": int((types[te] == t).sum()), "recall_held": r.get(f"rec_{t}", np.nan),
                     "fpr": r["fpr"], "recall_all": r["recall"]} for r in rows]
        log(f"처음 보는 공격 fold {f} 끝")
    return pd.DataFrame(out)


def adoption_c(summary, unseen):
    """E1c 사전 고정 채택 규칙."""
    s = summary.set_index("cand")
    u = unseen.groupby(["cand", "held_out"])["recall_held"].mean().unstack(0).mean()
    rep = {}
    for c in ("ens_mean", "ens_lr"):
        r = s.loc[c]
        chk = {"1_fpr_mean<=0.02": float(r["fpr_mean"]), "1_fpr_max<=0.10": float(r["fpr_max"]),
               "2_recall_mean>=0.40": float(r["recall_mean"]), "3_roc_worst>=0.65": float(r["roc_worst"]),
               "4_unseen_gap>=-0.02": float(u[c] - u["ae"])}
        ok = (chk["1_fpr_mean<=0.02"] <= 0.02 and chk["1_fpr_max<=0.10"] <= 0.10 and chk["2_recall_mean>=0.40"] >= 0.40
              and chk["3_roc_worst>=0.65"] >= 0.65 and chk["4_unseen_gap>=-0.02"] >= -0.02)
        rep[c] = {**chk, "pass": bool(ok)}
    rep["adopt"] = "ens_mean" if rep["ens_mean"]["pass"] else ("ens_lr" if rep["ens_lr"]["pass"] else "ae(유지)")
    return rep


# ---------------------------------------------------------------- E1d: 게이트웨이 시나리오 (사후, 2026-12-08 고정)
def dup_key(X, groups):
    """피처 값과 CMD가 완전히 같은 행은 같은 묶음. 똑같은 행이 학습·시험에 갈라지지 않게 한다."""
    h = pd.util.hash_pandas_object(pd.DataFrame(np.asarray(X)), index=False).to_numpy()
    return (pd.Series(groups).astype(str) + "|" + pd.Series(h).astype(str)).to_numpy()


def val_key(y, groups, dkey):
    """검증 떼기 단위: 정상은 중복 묶음, 공격은 CMD 묶음."""
    g = pd.Series(groups).astype(str).to_numpy()
    return np.where(y == 1, np.char.add("A|", g.astype(str)), np.char.add("N|", np.asarray(dkey).astype(str)))


def gw_folds(y, groups, dkey, k=5, seed=301):
    """겹 f마다 (f, 학습, 시험[처음 보는 공격 + 아는 정상], 새 프로그램 정상)을 낸다."""
    n = len(y)
    A, N = np.where(y == 1)[0], np.where(y == 0)[0]
    fa, fd = np.full(n, -1), np.full(n, -1)
    for f, _, b in group_folds(groups[A], k, seed):
        fa[A[b]] = f
    cmd_fold = {}
    for f, _, b in group_folds(groups[N], k, seed + 1):
        for c in np.unique(groups[N[b]]):
            cmd_fold[c] = f
    fp = pd.Series(groups).map(cmd_fold).fillna(-1).astype(int).to_numpy()
    for f, _, b in group_folds(dkey[N], k, seed + 2):
        fd[N[b]] = f
    for f in range(k):
        new = fp == f
        te_atk = A[fa[A] == f]
        te_new = N[new[N]]
        te_known = N[~new[N] & (fd[N] == f)]
        tr = np.sort(np.r_[A[(fa[A] != f) & ~new[A]], N[~new[N] & (fd[N] != f)]])
        yield f, tr, np.sort(np.r_[te_atk, te_known]), te_new


def run_fold_gw(X, y, types, vkey, tr, te, te_new, seed, drop_type=None, ae_cache=None):
    itr, iv = split_val(tr, vkey, y, 0.2, seed)
    keep_v = np.ones(len(iv), bool)
    if drop_type is not None:
        itr = itr[types[itr] != drop_type]
        keep_v = types[iv] != drop_type
        iv = iv[keep_v]
    Z = np.r_[te, te_new]
    if ae_cache is not None:
        base = fit_base(X[itr], y[itr], X[iv], X[Z], seed, models=("rf",))
        av, az = ae_cache  # 오토인코더는 정상 행만 보므로 공격 유형을 빼도 같다(같은 분할 시드)
        base["ae"] = (av[keep_v], az)
    else:
        base = fit_base(X[itr], y[itr], X[iv], X[Z], seed)
    yv, yt, nk = y[iv], y[te], len(te)
    S, extra = combine(base, yv, seed)
    rows = []
    for c in CANDS:
        sv, sz = S[c]
        st, sn = sz[:nk], sz[nk:]
        thr = float(np.quantile(sv[yv == 0], 0.99))
        r = {"cand": c, "n_test": nk, "n_new_normal": len(te_new), "test_attack_rate": float(yt.mean()),
             "n_val": len(iv), **free_metrics(yt, st), **op_metrics(yt, st, thr, types[te]), **extra}
        if len(sn):
            r["fpr_new"] = float((sn > thr).mean())
            r["roc_new"] = roc_auc_score(np.r_[np.ones(int(yt.sum())), np.zeros(len(sn))], np.r_[st[yt == 1], sn])
        rows.append(r)
    return rows, base


def run_main_gw(X, y, types, groups, seeds=(301, 302, 303), k=5, log=print):
    X = np.asarray(X, float)
    dk = dup_key(X, groups)
    vk = val_key(y, groups, dk)
    out = []
    for sd in seeds:
        for f, tr, te, tn in gw_folds(y, groups, dk, k, sd):
            rows, _ = run_fold_gw(X, y, types, vk, tr, te, tn, sd)
            out += [{"seed": sd, "fold": f, **r} for r in rows]
            log(f"seed {sd} fold {f}: 학습 {len(tr)}, 시험 {len(te)}(공격 {y[te].mean():.3f}), 새 프로그램 정상 {len(tn)}")
    return pd.DataFrame(out)


def run_unseen_gw(X, y, types, groups, seed=301, k=5, log=print):
    X = np.asarray(X, float)
    dk = dup_key(X, groups)
    vk = val_key(y, groups, dk)
    atk = list(np.unique(types[y == 1]))
    out = []
    for f, tr, te, tn in gw_folds(y, groups, dk, k, seed):
        _, base = run_fold_gw(X, y, types, vk, tr, te, tn, seed)
        itr, iv = split_val(tr, vk, y, 0.2, seed)
        for t in atk:
            if (types[te] == t).sum() == 0:
                continue
            if (y[iv[types[iv] != t]] == 1).sum() == 0 or (y[itr[types[itr] != t]] == 1).sum() == 0:
                continue
            rows, _ = run_fold_gw(X, y, types, vk, tr, te, tn, seed, drop_type=t, ae_cache=base["ae"])
            out += [{"seed": seed, "fold": f, "held_out": t, "cand": r["cand"],
                     "n_held_test": int((types[te] == t).sum()), "recall_held": r.get(f"rec_{t}", np.nan),
                     "fpr": r["fpr"], "recall_all": r["recall"]} for r in rows]
        log(f"처음 보는 공격 fold {f} 끝")
    return pd.DataFrame(out)


def summarize_gw(res):
    cols = ["roc", "ap", "tpr@fpr1_test", "recall", "fpr", "fpr_new", "roc_new", "precision", "f1",
            "precision@1%", "f1@1%", "ref_bestF1_testpicked", "ref_F1_all_attack"]
    g = res.groupby("cand")
    s = g[cols].mean().add_suffix("_mean")
    s["roc_worst"] = g["roc"].min()
    s["recall_worst"] = g["recall"].min()
    s["fpr_max"] = g["fpr"].max()
    s["fpr_new_max"] = g["fpr_new"].max()
    s["folds"] = g.size()
    return s.reindex(list(CANDS)).round(4).reset_index()


def pick_gw(summary, unseen):
    """E1d 사전 고정 규칙: ens_mean → ens_lr → rf → ae 순서로 모두 만족하는 첫 후보."""
    s = summary.set_index("cand")
    u = unseen.groupby(["cand", "held_out"])["recall_held"].mean().unstack(0).mean()
    rep, pick = {}, None
    for c in ("ens_mean", "ens_lr", "rf", "ae"):
        r = s.loc[c]
        chk = {"1_fpr_mean<=0.02": float(r["fpr_mean"]), "1_fpr_max<=0.05": float(r["fpr_max"]),
               "2_recall_mean>=0.40": float(r["recall_mean"]), "3_roc_worst>=0.70": float(r["roc_worst"]),
               "4_unseen_gap>=-0.02": float(u[c] - u["ae"]), "unseen_recall": float(u[c]),
               "fpr_new_mean": float(r["fpr_new_mean"])}
        ok = (chk["1_fpr_mean<=0.02"] <= 0.02 and chk["1_fpr_max<=0.05"] <= 0.05 and chk["2_recall_mean>=0.40"] >= 0.40
              and chk["3_roc_worst>=0.70"] >= 0.70 and chk["4_unseen_gap>=-0.02"] >= -0.02)
        rep[c] = {**chk, "pass": bool(ok)}
        if ok and pick is None:
            pick = c
    rep["pick"] = pick or "기준 미달(ae 값 보고)"
    return rep


# ---------------------------------------------------------------- E1e: 임계값 규칙 비교 (사후, 2026-12-08 고정)
THR_RULES = ("q99", "q975", "q95", "q90", "vF1", "vF1p1")


def thr_by_rule(rule, sv, yv):
    """검증 점수 sv·라벨 yv만으로 임계값을 정한다. 시험 데이터는 보지 않는다."""
    q = {"q99": 0.99, "q975": 0.975, "q95": 0.95, "q90": 0.90}
    if rule in q:
        return float(np.quantile(sv[yv == 0], q[rule]))
    t = np.unique(sv)
    if len(t) > 2000:
        t = np.unique(np.quantile(sv, np.linspace(0, 1, 2001)))
    pos, neg = sv[yv == 1], sv[yv == 0]
    r = (pos[None, :] > t[:, None]).mean(1)
    f = (neg[None, :] > t[:, None]).mean(1)
    if rule == "vF1":   # 검증 공격 비율 그대로의 F1 최대
        tp, fp = r * len(pos), f * len(neg)
        p = np.where(tp + fp > 0, tp / np.maximum(tp + fp, 1e-12), 0)
    elif rule == "vF1p1":   # 공격 1% 가정 F1 최대
        p = np.where(r * PREV + f * (1 - PREV) > 0, r * PREV / np.maximum(r * PREV + f * (1 - PREV), 1e-12), 0)
    else:
        raise ValueError(rule)
    f1 = np.where(p + r > 0, 2 * p * r / np.maximum(p + r, 1e-12), 0)
    return float(t[int(np.argmax(f1))])


def run_main_thr(X, y, types, groups, seeds=(401, 402, 403), k=5, log=print):
    """E1b와 같은 분할·모델. 임계값 규칙만 바꿔 같은 점수에 적용한다."""
    X = np.asarray(X, float)
    out = []
    for sd in seeds:
        for f, tr, te in group_folds(groups, k, sd):
            itr, iv = split_val(tr, groups, y, 0.2, sd)
            base = fit_base(X[itr], y[itr], X[iv], X[te], sd)
            yv, yt = y[iv], y[te]
            S, _ = combine(base, yv, sd)
            for c in CANDS:
                sv, st = S[c]
                for rule in THR_RULES:
                    thr = thr_by_rule(rule, sv, yv)
                    out.append({"seed": sd, "fold": f, "cand": c, "rule": rule, "thr": thr,
                                **op_metrics(yt, st, thr, types[te])})
            log(f"seed {sd} fold {f} 끝")
    return pd.DataFrame(out)


def summarize_thr(res):
    g = res.groupby(["cand", "rule"])
    s = g[["recall", "fpr", "precision", "f1", "precision@1%", "f1@1%"]].mean().add_suffix("_mean")
    s["fpr_max"] = g["fpr"].max()
    s["recall_worst"] = g["recall"].min()
    s = s.reindex(pd.MultiIndex.from_product([CANDS, THR_RULES], names=["cand", "rule"]))
    return s.round(4).reset_index()


def adopt_thr(summary):
    """사전 고정: 후보(ae, ens_mean)마다 vF1p1이 q99보다 F1@1% 평균이 0.02 이상 높고, 실제 오경보 평균 ≤ 5%면 운영점을 바꾼다."""
    s = summary.set_index(["cand", "rule"])
    rep = {}
    for c in ("ae", "ens_mean"):
        a, b = s.loc[(c, "q99")], s.loc[(c, "vF1p1")]
        gain = float(b["f1@1%_mean"] - a["f1@1%_mean"])
        rep[c] = {"f1@1%_q99": float(a["f1@1%_mean"]), "f1@1%_vF1p1": float(b["f1@1%_mean"]), "gain": gain,
                  "fpr_vF1p1": float(b["fpr_mean"]), "adopt_vF1p1": bool(gain >= 0.02 and b["fpr_mean"] <= 0.05)}
    return rep


# ---------------------------------------------------------------- E1f: ens_lr 확인 (사후, 2026-12-08 고정)
def run_unseen_thr(X, y, types, groups, seed=501, k=5, rule="vF1p1", log=print):
    """처음 보는 공격 유형: 유형 t를 안쪽 학습·검증에서 빼고, 임계값 규칙 rule로 시험 겹의 t 행 재현율을 본다."""
    X = np.asarray(X, float)
    atk = list(np.unique(types[y == 1]))
    out = []
    for f, tr, te in group_folds(groups, k, seed):
        itr0, iv0 = split_val(tr, groups, y, 0.2, seed)
        full = fit_base(X[itr0], y[itr0], X[iv0], X[te], seed)
        for t in atk:
            if (types[te] == t).sum() == 0:
                continue
            keep_v = types[iv0] != t
            itr, iv = itr0[types[itr0] != t], iv0[keep_v]
            if (y[iv] == 1).sum() == 0 or (y[itr] == 1).sum() == 0:
                continue
            base = fit_base(X[itr], y[itr], X[iv], X[te], seed, models=("rf",))
            base["ae"] = (full["ae"][0][keep_v], full["ae"][1])   # 오토인코더는 정상만 보므로 같다
            S, _ = combine(base, y[iv], seed)
            for c in CANDS:
                sv, st = S[c]
                thr = thr_by_rule(rule, sv, y[iv])
                out.append({"seed": seed, "fold": f, "held_out": t, "cand": c,
                            "recall_held": float((st[types[te] == t] > thr).mean()),
                            "fpr": float((st[y[te] == 0] > thr).mean())})
        log(f"처음 보는 공격 fold {f} 끝")
    return pd.DataFrame(out)


def pick_e1f(summary, unseen):
    """사전 고정: ens_lr(vF1p1)이 ens_mean(vF1p1)보다 F1@1% 평균 +0.02 이상, 실제 오경보 평균 ≤ 0.07,
    처음 보는 공격 유형 평균 재현율이 ens_mean − 0.05 이상이면 ens_lr, 아니면 ens_mean."""
    s = summary.set_index(["cand", "rule"])
    a, b = s.loc[("ens_mean", "vF1p1")], s.loc[("ens_lr", "vF1p1")]
    u = unseen.groupby(["cand", "held_out"])["recall_held"].mean().unstack(0).mean()
    chk = {"f1@1%_ens_mean": float(a["f1@1%_mean"]), "f1@1%_ens_lr": float(b["f1@1%_mean"]),
           "gain": float(b["f1@1%_mean"] - a["f1@1%_mean"]), "fpr_ens_lr": float(b["fpr_mean"]),
           "unseen_ens_mean": float(u["ens_mean"]), "unseen_ens_lr": float(u["ens_lr"]), "unseen_ae": float(u["ae"])}
    ok = chk["gain"] >= 0.02 and chk["fpr_ens_lr"] <= 0.07 and chk["unseen_ens_lr"] >= chk["unseen_ens_mean"] - 0.05
    chk["pick"] = "ens_lr" if ok else "ens_mean"
    return chk
