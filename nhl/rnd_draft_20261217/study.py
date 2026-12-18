#!/usr/bin/env python3
"""NHL draft study (preregistered 2026-12-17; PREREG.md in this folder). No network calls.

    ~/MLB2026_venv311/bin/python study.py dev     # dev classes 2005-2019 only: frozen/*.json + dev/dev_results.md
    ~/MLB2026_venv311/bin/python study.py labels  # test step 1: unmapped league labels of 2020-2026 draftees ONLY (no metric)
    ~/MLB2026_venv311/bin/python study.py test    # test step 2; both REFUSE unless PREREG.md matches PREREG.sha256 and is committed

Data: build_dataset.py's cache (records.nhl.com draft lists + api-web player landing pages), path from $PE_DRAFT_CACHE
(default: recon/cache, where recon/build_dataset.py writes). Central Scouting final lists from
$PE_DRAFT_RANKINGS (default: recon/raw, where recon/fetch.py writes rank_<Y>_<1|2>.json).

draft_lib.py and predictors.py are frozen copies of docs/nhl_draft_research_2026-12-17/ (commit 99a8ca98); only their
loaders, league map, NHLe network fit (fit_factors/mover_pairs/factor_for/nhle) and features() are used.

Dev mode guard: only records_draft_2005..2019 are read and every landing page opened must belong to a 2005-2019 draftee
(any other playerId raises). Test mode is not run before the prereg hash is committed.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import unicodedata
import warnings

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegressionCV, RidgeCV
from sklearn.metrics import log_loss, roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import draft_lib as L  # noqa: E402
import predictors as P  # noqa: E402

warnings.filterwarnings("ignore")
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.path.expanduser(os.environ.get("PE_DRAFT_CACHE", os.path.join(HERE, "recon", "cache")))
RANKINGS = os.path.expanduser(os.environ.get("PE_DRAFT_RANKINGS", os.path.join(HERE, "recon", "raw")))
FROZEN = os.path.join(HERE, "frozen")
DEVDIR = os.path.join(HERE, "dev")
DEV_FIRST, DEV_LAST = 2005, 2019
TEST_H1 = (2023, 2024, 2025, 2026)
TEST_H2 = (2020, 2021)
OOS_H1 = (2020, 2021, 2022)          # out-of-sample, not in the preregistered H1 test (secondary)
H2_WINDOW, H2_GP = 5, 100            # 100+ NHL regular-season GP in season start years Y..Y+4
SEED = 20261217

FAM_COLS = P.FAM_COLS
# H1 rating features (pre-draft only). EXTRA by position: F centre, D right shot.
H1_COLS = ["prod", "prod_sq", "prod_d1_f", "d1_missing", "goal_share_f", "raw_ppg_f", "age_in_class",
           "overage_years", "height_z", "weight_z", "games_f", "u18_played", "u18_ppg", "wjc_played"] + FAM_COLS
H1_EXTRA = {"F": ["center"], "D": ["right_shot"]}
N1_COLS = ["log_raw_ppg_f"] + FAM_COLS            # naive benchmark: own-league raw PPG + league family
N2_COLS = ["prod"]                                # benchmark 2: adjusted production alone
H2_SLOT = ["log_pick", "log_pick2"]
H2_LEAN = H2_SLOT + ["prod", "prod_d1_f", "d1_missing", "age_in_class", "overage_years"]


# ---- loading ------------------------------------------------------------------------------------------------------------
def guard_loader(allowed):
    orig = L.load_landing

    def guarded(pid):
        if pid not in allowed:
            raise RuntimeError(f"guard: landing page {pid} is not a {DEV_FIRST}-{DEV_LAST} draftee")
        return orig(pid)
    L.load_landing = guarded


def load(last_class):
    L.CACHE = CACHE
    if last_class <= DEV_LAST:
        allowed = {p["playerId"] for p in L.load_picks(DEV_FIRST, DEV_LAST) if p.get("playerId")}
        guard_loader(allowed)
    df, unmapped, rows = L.build(last_class=last_class, keep_rows=True)
    df = df[df["loaded"] == True].copy()  # noqa: E712
    gp5 = []
    for p in df.itertuples():
        nhl = [s for s in rows[p.pid] if s["abbrev"] == "NHL" and p.year <= s["season"] <= p.year + H2_WINDOW - 1]
        gp5.append(sum(s["gp"] for s in nhl))
    df["gp5"] = gp5
    df["y5"] = (df.gp5 >= H2_GP).astype(int)
    df["reg"] = (df.gp7 >= 200).astype(int)
    return df, unmapped, rows


# ---- frozen league factors + features -----------------------------------------------------------------------------------
def fit_frozen_factors(df, rows):
    """NHLe network on every season of the 2005-2019 draftees (forwards, 20+ GP in both leagues), NHL = 1."""
    pairs = P.mover_pairs(df, rows, lambda p, s: True)
    fac, node, dev, _, npairs, n = P.fit_factors(pairs)
    return {"fac": fac, "node": node, "dev_step": dev, "n_pairs": n}


def build_features(df, frz_factors, stats=None):
    """Feature frame. `stats` = frozen dev standardisation/imputation values (None = compute from this frame = dev)."""
    f = P.features(df, frz_factors["fac"], frz_factors["node"])
    f = f[f.pos != "G"].copy()
    # missing-season rule (prereg 'Missing seasons and COVID'): carry the other season, flag it
    f["d1_missing"] = f.prod_d1.isna().astype(int)
    f["ds_carry"] = (f["prod"].isna() & f.prod_d1.notna()).astype(int)
    f["prod"] = f["prod"].fillna(f.prod_d1)
    f["prod_d1_f"] = f.prod_d1.fillna(f["prod"])
    f["rated"] = f["prod"].notna() & f.age_sep15.notna() & f.height.notna() & f.weight.notna()
    f["prod_sq"] = f["prod"] ** 2
    f["log_pick"] = np.log(f.overall)
    f["log_pick2"] = f.log_pick ** 2
    f["games_f"] = f.games.fillna(0)
    if stats is None:
        dv = f[f.rated]
        stats = {"height": {g: [float(dv[dv.pos == g].height.mean()), float(dv[dv.pos == g].height.std())] for g in "FD"},
                 "weight": {g: [float(dv[dv.pos == g].weight.mean()), float(dv[dv.pos == g].weight.std())] for g in "FD"},
                 "goal_share": {g: float(dv[dv.pos == g].goal_share.median()) for g in "FD"},
                 "raw_ppg": {g: float(dv[dv.pos == g].raw_ppg.median()) for g in "FD"}}
    for g in "FD":
        m = f.pos == g
        for c in ("height", "weight"):
            mu, sd = stats[c][g]
            f.loc[m, c + "_z"] = (f.loc[m, c] - mu) / sd
        f.loc[m, "goal_share_f"] = f.loc[m, "goal_share"].fillna(stats["goal_share"][g])
        f.loc[m, "raw_ppg_f"] = f.loc[m, "raw_ppg"].fillna(stats["raw_ppg"][g])
    f["log_raw_ppg_f"] = np.log1p(f.raw_ppg_f)
    return f, stats


# ---- models -------------------------------------------------------------------------------------------------------------
def standardize(X, mu=None, sd=None):
    if mu is None:
        mu, sd = X.mean(0), X.std(0)
        sd = np.where(sd == 0, 1, sd)
    return (X - mu) / sd, mu, sd


def fit_ridge(d, cols):
    X, mu, sd = standardize(d[cols].astype(float).values)
    m = RidgeCV(alphas=np.logspace(-2, 3, 21)).fit(X, d.log_pick.values)
    return {"kind": "ridge", "cols": cols, "mu": mu.tolist(), "sd": sd.tolist(), "coef": m.coef_.tolist(),
            "intercept": float(m.intercept_), "alpha": float(m.alpha_)}


def fit_ols(d, cols):
    X, mu, sd = standardize(d[cols].astype(float).values)
    A = np.column_stack([np.ones(len(X)), X])
    b, *_ = np.linalg.lstsq(A, d.log_pick.values, rcond=None)
    return {"kind": "ols", "cols": cols, "mu": mu.tolist(), "sd": sd.tolist(), "coef": b[1:].tolist(), "intercept": float(b[0])}


def apply_lin(m, d):
    X = (d[m["cols"]].astype(float).values - np.array(m["mu"])) / np.array(m["sd"])
    return m["intercept"] + X @ np.array(m["coef"])


def fit_gbm(d, cols):
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40,
                                      random_state=SEED)
    return m.fit(d[cols].astype(float).values, d.log_pick.values)


def h1_fit(train, kind="ridge", cols_fn=None):
    """Per-position models predicting log(overall pick). Returns {pos: model}."""
    out = {}
    for g in "FD":
        d = train[(train.pos == g) & train.rated]
        cols = cols_fn(g)
        out[g] = fit_ridge(d, cols) if kind == "ridge" else fit_ols(d, cols) if kind == "ols" else (fit_gbm(d, cols), cols)
    return out


def h1_predict(models, d):
    pred = pd.Series(np.nan, index=d.index)
    for g, m in models.items():
        ix = d.index[(d.pos == g) & d.rated]
        sub = d.loc[ix]
        pred.loc[ix] = m[0].predict(sub[m[1]].astype(float).values) if isinstance(m, tuple) else apply_lin(m, sub)
    return pred


H1_COLS_FN = lambda g: H1_COLS + H1_EXTRA[g]  # noqa: E731
N1_FN = lambda g: N1_COLS  # noqa: E731
N2_FN = lambda g: N2_COLS  # noqa: E731


# ---- H1 metrics -----------------------------------------------------------------------------------------------------------
def spearman(a, b):
    return L.spearman(a, b)


def class_metrics(d, pred):
    """Within-class Spearman(pred, overall), round-1 overlap, R^2 on log pick, among rated skaters of one class."""
    ok = pred.notna()
    x, y = pred[ok].values, d.loc[ok, "overall"].values
    rnd = d.loc[ok, "round"].values
    k = int((rnd == 1).sum())
    top = np.argsort(x, kind="stable")[:k]
    ov = float(np.mean(rnd[top] == 1)) if k else np.nan
    lp = np.log(y)
    r2 = 1 - np.sum((lp - x) ** 2) / np.sum((lp - lp.mean()) ** 2)
    return {"n": int(ok.sum()), "rho": spearman(x, y), "r1_k": k, "r1_overlap": ov, "r2": float(r2)}


def boot_rho_diff(d, p_a, p_b, n=2000, seed=SEED):
    """Mean within-class Spearman difference (a - b) over classes; bootstrap resamples players within each class."""
    rng = np.random.default_rng(seed)
    classes = sorted(d.year.unique())
    idx = {c: np.where((d.year == c).values & p_a.notna().values & p_b.notna().values)[0] for c in classes}
    pa, pb, ov = p_a.values, p_b.values, d.overall.values
    obs = np.mean([spearman(pa[i], ov[i]) - spearman(pb[i], ov[i]) for i in idx.values()])
    bs = []
    for _ in range(n):
        diffs = []
        for i in idx.values():
            s = rng.choice(i, len(i))
            diffs.append(spearman(pa[s], ov[s]) - spearman(pb[s], ov[s]))
        bs.append(np.mean(diffs))
    return obs, np.quantile(bs, [.025, .975])


# ---- Central Scouting benchmark -------------------------------------------------------------------------------------------
def norm_name(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalpha())


def css_join(d, years):
    """Attach Central Scouting FINAL skater rank: css_list (NA / INTL), css_rank. Join = birth date + normalised name,
    fallback birth date + last name (unique)."""
    d = d.copy()
    d["css_list"], d["css_rank"] = None, np.nan
    for y in years:
        recs = []
        for cat, lab in ((1, "NA"), (2, "INTL")):
            f = os.path.join(RANKINGS, f"rank_{y}_{cat}.json")
            if not os.path.exists(f):
                continue
            for r in json.load(open(f))["rankings"]:
                if r.get("finalRank"):
                    recs.append((r.get("birthDate"), norm_name(r.get("firstName", "") + r.get("lastName", "")),
                                 norm_name(r.get("lastName", "")), lab, r["finalRank"]))
        for i in d.index[d.year == y]:
            b = str(d.at[i, "birth"])[:10]
            full = norm_name(d.at[i, "name"])
            last = norm_name(str(d.at[i, "name"]).split(" ")[-1])
            hit = [r for r in recs if r[0] == b and r[1] == full]
            if not hit:
                hit = [r for r in recs if r[0] == b and r[2] == last]
                hit = hit if len(hit) == 1 else []
            if hit:
                d.at[i, "css_list"], d.at[i, "css_rank"] = hit[0][3], hit[0][4]
    return d


def css_fit(d):
    """log(pick) = a_list + b_list * log(final rank); unranked drafted skaters = one constant. Fit on dev classes 2008-19."""
    m = {}
    for lab in ("NA", "INTL"):
        x = d[d.css_list == lab]
        A = np.column_stack([np.ones(len(x)), np.log(x.css_rank.values)])
        b, *_ = np.linalg.lstsq(A, x.log_pick.values, rcond=None)
        m[lab] = b.tolist()
    m["unranked"] = float(d[d.css_list.isna()].log_pick.mean())
    return m


def css_predict(m, d):
    out = pd.Series(m["unranked"], index=d.index, dtype=float)
    for lab in ("NA", "INTL"):
        ix = d.css_list == lab
        out[ix] = m[lab][0] + m[lab][1] * np.log(d.loc[ix, "css_rank"].astype(float))
    return out


# ---- H2: careers beyond slot ----------------------------------------------------------------------------------------------
def fit_logit(d, cols, y="y5"):
    X, mu, sd = standardize(d[cols].astype(float).values)
    m = LogisticRegressionCV(Cs=np.logspace(-3, 2, 16), cv=5, scoring="neg_log_loss", max_iter=5000).fit(X, d[y].values)
    return {"cols": cols, "mu": mu.tolist(), "sd": sd.tolist(), "coef": m.coef_[0].tolist(), "intercept": float(m.intercept_[0]),
            "C": float(m.C_[0])}


def logit_apply(m, d):
    X = (d[m["cols"]].astype(float).values - np.array(m["mu"])) / np.array(m["sd"])
    return 1 / (1 + np.exp(-(m["intercept"] + X @ np.array(m["coef"]))))


def gamma_test(y, p0, p1):
    """y ~ a + b*logit(p0) + gamma*(logit(p1) - logit(p0)). Returns gamma, se, one-sided p (gamma > 0), 95% CI."""
    l0 = np.log(p0 / (1 - p0))
    dl = np.log(p1 / (1 - p1)) - l0
    X = np.column_stack([np.ones(len(y)), l0, dl])
    b, cov, _ = L.logit_fit(X, y)
    se = float(np.sqrt(cov[2, 2]))
    g = float(b[2])
    return g, se, float(norm.sf(g / se)), (g - 1.96 * se, g + 1.96 * se)


def h2_call(g, se, p):
    lo, hi = g - 1.96 * se, g + 1.96 * se
    if p < 0.05 and hi < 1:
        return "PASS (smaller than dev)"
    if p < 0.05:
        return "PASS"
    if hi < 1:
        return "FAIL"
    return "INCONCLUSIVE"


def h2_power(te, p0, p1, n, sims=2000, seed=SEED):
    """Calls when resampling n players from `te`: (a) y drawn from p1 (frozen effect true), (b) y drawn from p0 (no effect),
    (c) real dev outcomes resampled."""
    rng = np.random.default_rng(seed)
    res = {}
    for lab in ("effect true (y ~ p1)", "no effect (y ~ p0)", "real dev outcomes"):
        calls = []
        for _ in range(sims):
            s = rng.integers(0, len(te), n)
            pp0, pp1 = p0[s], p1[s]
            y = (rng.random(n) < (pp1 if lab.startswith("effect") else pp0)).astype(int) if not lab.startswith("real") \
                else te.y5.values[s]
            if y.sum() < 5:
                calls.append("INCONCLUSIVE"); continue
            g, se, p, _ = gamma_test(y, pp0, pp1)
            calls.append(h2_call(g, se, p).split(" ")[0])
        c = pd.Series(calls).value_counts(normalize=True)
        res[lab] = {k: float(c.get(k, 0)) for k in ("PASS", "FAIL", "INCONCLUSIVE")}
    return res


# ---- dev ----------------------------------------------------------------------------------------------------------------
def dev():
    os.makedirs(FROZEN, exist_ok=True); os.makedirs(DEVDIR, exist_ok=True)
    df, unmapped, rows = load(DEV_LAST)
    assert df.year.max() <= DEV_LAST
    fz = fit_frozen_factors(df, rows)
    F, stats = build_features(df, fz)
    out = ["# Dev results (classes 2005-2019 only; generated by `study.py dev` before the prereg hash)", "",
           f"Skaters {len(F)} (F {sum(F.pos == 'F')}, D {sum(F.pos == 'D')}); rated {int(F.rated.sum())}; "
           f"draft season carried from D-1: {int(F.ds_carry.sum())}; D-1 carried from draft season: {int(F.d1_missing.sum())}; "
           f"NHLe pairs {fz['n_pairs']:,}.", ""]

    # H1: model choice by forward-chained dev classes 2013-2019 (train on classes before c), then LOCO for the page
    fc = {k: [] for k in ("ridge", "gbm", "N1", "N2", "css")}
    preds_fc = {k: pd.Series(np.nan, index=F.index) for k in fc}
    for c in range(2013, DEV_LAST + 1):
        tr, te = F[F.year < c], F[F.year == c]
        for k, (kind, fn) in {"ridge": ("ridge", H1_COLS_FN), "gbm": ("gbm", H1_COLS_FN), "N1": ("ols", N1_FN),
                              "N2": ("ols", N2_FN)}.items():
            preds_fc[k].loc[te.index] = h1_predict(h1_fit(tr, kind, fn), te)
    rows_fc = []
    TE = F[F.year >= 2013]
    for c in range(2013, DEV_LAST + 1):
        d = TE[TE.year == c]
        r = [c]
        for k in ("ridge", "gbm", "N1", "N2"):
            m = class_metrics(d, preds_fc[k].loc[d.index])
            r.append(f"{m['rho']:.3f}")
            fc[k].append(m)
        r += [fc["ridge"][-1]["n"], f"{fc['ridge'][-1]['r1_overlap']:.2f} ({fc['ridge'][-1]['r1_k']})",
              f"{fc['ridge'][-1]['r2']:.2f}"]
        rows_fc.append(r)
    mean = {k: float(np.mean([m["rho"] for m in fc[k]])) for k in ("ridge", "gbm", "N1", "N2")}
    sdc = {k: float(np.std([m["rho"] for m in fc[k]], ddof=1)) for k in ("ridge", "gbm", "N1", "N2")}
    ov = float(np.mean([m["r1_overlap"] for m in fc["ridge"]]))
    r2 = float(np.mean([m["r2"] for m in fc["ridge"]]))
    diff, ci = boot_rho_diff(TE, preds_fc["ridge"].loc[TE.index], preds_fc["N1"].loc[TE.index], n=500)
    chosen = "gbm" if mean["gbm"] >= mean["ridge"] + 0.02 else "ridge"
    out += ["## H1 dev: forward-chained (class c rated by a model fit on classes 2005..c-1), classes 2013-2019", "",
            L.md(["Class", "ridge rho", "GBM rho", "N1 (raw PPG + family) rho", "N2 (adjusted production) rho", "rated n",
                  "ridge round-1 overlap (K)", "ridge R^2 log pick"], rows_fc), "",
            "Mean within-class Spearman: " + ", ".join(f"{k} {mean[k]:.3f} (class SD {sdc[k]:.3f})" for k in mean) + ".",
            f"Ridge minus N1: {diff:+.3f} (95% CI {ci[0]:+.3f} to {ci[1]:+.3f}, players resampled within class, 500 resamples).",
            f"Ridge round-1 overlap mean {ov:.3f}; R^2 on log pick mean {r2:.3f}.",
            f"Model rule (fixed before running): GBM only if it beats ridge by >= 0.02 mean rho. Chosen: **{chosen}**.", ""]

    # CSS benchmark (reference only; never a model input), dev classes 2008-2019
    Fc = css_join(F[F.year >= 2008], range(2008, DEV_LAST + 1))
    cm = css_fit(Fc[Fc.rated])
    pc = css_predict(cm, Fc)
    rc = []
    for c in range(2013, DEV_LAST + 1):
        d = Fc[(Fc.year == c) & Fc.rated]
        rc.append(class_metrics(d, pc.loc[d.index])["rho"])
    match = Fc.css_list.notna().mean()
    out += ["## Central Scouting benchmark (reference only), dev", "",
            f"Final-list match rate among 2008-19 drafted skaters: {match:.3f} (unmatched = unranked or name/birth-date mismatch). "
            f"Mapping (fit on 2008-19): NA {cm['NA'][0]:.3f} + {cm['NA'][1]:.3f} log rank; INTL {cm['INTL'][0]:.3f} + "
            f"{cm['INTL'][1]:.3f} log rank; unranked {cm['unranked']:.3f}.",
            f"Within-class Spearman with pick, classes 2013-2019 (in-sample mapping): mean {np.mean(rc):.3f} "
            f"({', '.join(f'{x:.3f}' for x in rc)}).", ""]

    # frozen H1 model on all dev classes
    assert chosen == "ridge", "GBM chosen: freeze path not written (stop and amend the prereg)"
    final = h1_fit(F, "ridge", H1_COLS_FN)
    n1 = h1_fit(F, "ols", N1_FN); n2 = h1_fit(F, "ols", N2_FN)
    coef_rows = []
    for col in H1_COLS + ["center", "right_shot"]:
        r = [P.LABEL.get(col, col)]
        for g in "FD":
            m = final[g]
            r.append(f"{-m['coef'][m['cols'].index(col)]:+.3f}" if col in m["cols"] else "-")
        coef_rows.append(r)
    out += ["## Frozen H1 ridge coefficients (per SD; sign flipped so + = drafted EARLIER)", "",
            f"alpha F {final['F']['alpha']:.2f}, D {final['D']['alpha']:.2f}. Target log(overall pick).", "",
            L.md(["Feature", "F", "D"], coef_rows), ""]

    # leave-one-class-out ratings for the page (2005-2019 'back-test')
    loco = pd.Series(np.nan, index=F.index)
    for c in range(DEV_FIRST, DEV_LAST + 1):
        loco.loc[F.index[F.year == c]] = h1_predict(h1_fit(F[F.year != c], "ridge", H1_COLS_FN), F[F.year == c])
    lr = [class_metrics(F[F.year == c], loco.loc[F.index[F.year == c]])["rho"] for c in range(DEV_FIRST, DEV_LAST + 1)]
    out += ["## Leave-one-class-out (page 'back-test' ratings), classes 2005-2019", "",
            "Within-class Spearman: " + ", ".join(f"{c} {x:.3f}" for c, x in zip(range(DEV_FIRST, DEV_LAST + 1), lr)) +
            f". Mean {np.mean(lr):.3f}.", ""]

    # H2 dev: train 2005-12, held out 2013-19, outcome 100+ GP in 5 seasons
    h2 = {}
    exp_n = {"F": 0, "D": 0}
    picks_test = 217 + 224                                     # 2020 and 2021 draft sizes (public; not read from the cache)
    for g in "FD":
        share = (F.pos == g).sum() / len(df)                   # share of all dev picks that are rated-eligible F / D
        exp_n[g] = int(round(picks_test * share * F[F.pos == g].rated.mean()))
    rows_h2 = []
    for g in "FD":
        d = F[(F.pos == g) & F.rated]
        tr, te = d[d.year <= 2012], d[d.year >= 2013]
        m0, m1 = fit_logit(tr, H2_SLOT), fit_logit(tr, H2_LEAN)
        p0, p1 = logit_apply(m0, te), logit_apply(m1, te)
        gm, se, pv, (lo, hi) = gamma_test(te.y5.values, p0, p1)
        auc = roc_auc_score(te.y5, p1) - roc_auc_score(te.y5, p0)
        ll = log_loss(te.y5, p1) - log_loss(te.y5, p0)
        pw = h2_power(te, p0, p1, exp_n[g], sims=1000)
        rows_h2.append([g, len(te), int(te.y5.sum()), f"{te.y5.mean():.3f}", f"{auc:+.3f}", f"{ll:+.4f}",
                        f"{gm:.2f} ({lo:.2f} to {hi:.2f}), p {pv:.3f}", h2_call(gm, se, pv)])
        h2[g] = pw
    rate_all = {g: float(F[(F.pos == g) & F.rated].y5.mean()) for g in "FD"}
    out += ["## H2 dev: 100+ NHL GP in 5 seasons, train 2005-12, held out 2013-19", "",
            L.md(["Pos", "held-out n", "events", "rate", "AUC gain lean vs slot", "log-loss change", "gamma (95% CI), one-sided p",
                  "call"], rows_h2), "",
            f"Rate of 100+ GP in 5 seasons, all dev rated skaters: F {rate_all['F']:.3f}, D {rate_all['D']:.3f}.",
            f"Expected H2 test n (2020+2021, {picks_test} picks x dev share of rated F / D): F {exp_n['F']}, D {exp_n['D']}.", "",
            "### Power of the H2 rule at the expected test n (1,000 resamples of the 2013-19 held-out players)", "",
            L.md(["Pos", "scenario", "PASS", "FAIL", "INCONCLUSIVE"],
                 [[g, lab, f"{v['PASS']:.2f}", f"{v['FAIL']:.2f}", f"{v['INCONCLUSIVE']:.2f}"] for g in "FD" for lab, v in h2[g].items()]),
            ""]
    # frozen H2 models on all dev classes
    h2_models = {g: {"slot": fit_logit(F[(F.pos == g) & F.rated], H2_SLOT), "lean": fit_logit(F[(F.pos == g) & F.rated], H2_LEAN)}
                 for g in "FD"}

    frozen = {"factors": {"fac": fz["fac"], "node": fz["node"], "dev_step": fz["dev_step"], "n_pairs": fz["n_pairs"]},
              "feature_stats": stats, "h1_model": chosen, "h1": final, "n1": n1, "n2": n2, "css_map": cm, "h2": h2_models,
              "dev_summary": {"fc_mean_rho": mean, "fc_class_sd": sdc, "fc_ridge_minus_n1": [diff, list(ci)],
                              "fc_r1_overlap": ov, "fc_r2": r2, "loco_mean_rho": float(np.mean(lr)), "css_fc_mean_rho": float(np.mean(rc)),
                              "h2_expected_n": exp_n}}
    json.dump(frozen, open(os.path.join(FROZEN, "frozen_dev.json"), "w"), indent=1, default=float)
    loco_df = F[["year", "pid", "name", "pos", "overall", "round", "team", "rated", "ds_carry", "d1_missing"]].copy()
    loco_df["pred_log_pick"] = loco
    loco_df["backtest_rank"] = loco_df.groupby("year").pred_log_pick.rank(method="first")
    loco_df.to_csv(os.path.join(DEVDIR, "backtest_ratings_2005_2019.csv"), index=False)
    out += [f"Unmapped draft-season / D-1 league labels (row counts): {sorted(unmapped.items(), key=lambda kv: -kv[1])[:30]}", ""]
    open(os.path.join(DEVDIR, "dev_results.md"), "w").write("\n".join(out))
    print("\n".join(out))


# ---- test (NOT run before the prereg hash is committed) -------------------------------------------------------------------
def prereg_frozen():
    h = hashlib.sha256(open(os.path.join(HERE, "PREREG.md"), "rb").read()).hexdigest()
    want = open(os.path.join(HERE, "PREREG.sha256")).read().split()[0]
    if h != want:
        sys.exit("PREREG.md does not match PREREG.sha256: refusing to run the test")
    st = subprocess.run(["git", "-C", HERE, "status", "--porcelain", "PREREG.md", "PREREG.sha256", "frozen"], capture_output=True,
                        text=True).stdout.strip()
    if st:
        sys.exit("prereg files are not committed: refusing to run the test")


def labels():
    """Test step 1 (PREREG 'Order at test time'): print only the draft-season / D-1 league labels that the frozen league map
    does not know, for classes 2020-2026. No feature, rating, pick or career number is computed or printed."""
    prereg_frozen()
    L.CACHE = CACHE
    _, unmapped, _ = L.build(last_class=2026, keep_rows=False)
    print("unmapped draft-season / D-1 labels, all classes 2005-2026 (label: rows):")
    for k, v in sorted(unmapped.items(), key=lambda kv: -kv[1]):
        print(f"  {k}: {v}")


def test():
    prereg_frozen()
    fr = json.load(open(os.path.join(FROZEN, "frozen_dev.json")))
    df, unmapped, rows = load(2026)
    F, _ = build_features(df, fr["factors"], fr["feature_stats"])
    out = ["# Test results (study.py test)", "", f"Unmapped labels: {sorted(unmapped.items(), key=lambda kv: -kv[1])[:40]}", ""]
    # H1
    T = F[F.year.isin(TEST_H1)]
    preds = {"rating": h1_predict(fr["h1"], T), "N1": h1_predict(fr["n1"], T), "N2": h1_predict(fr["n2"], T)}
    rows_ = []
    for c in TEST_H1:
        d = T[T.year == c]
        unr = int((~d.rated).sum())
        ms = {k: class_metrics(d, v.loc[d.index]) for k, v in preds.items()}
        rows_.append([c, len(d), unr, f"{ms['rating']['rho']:.3f}", f"{ms['N1']['rho']:.3f}", f"{ms['N2']['rho']:.3f}",
                      f"{ms['rating']['r1_overlap']:.2f} ({ms['rating']['r1_k']})", f"{ms['rating']['r2']:.2f}"])
    mrho = float(np.mean([class_metrics(T[T.year == c], preds["rating"].loc[T.index[T.year == c]])["rho"] for c in TEST_H1]))
    diff, ci = boot_rho_diff(T, preds["rating"], preds["N1"])
    out += ["## H1 (primary 1)", "", L.md(["Class", "skaters", "unrated", "rating rho", "N1 rho", "N2 rho", "round-1 overlap (K)",
                                           "R^2 log pick"], rows_), "",
            f"Mean within-class Spearman {mrho:.3f}; rating minus N1 {diff:+.3f} (95% CI {ci[0]:+.3f} to {ci[1]:+.3f}).", ""]
    Tc = css_join(T, [c for c in TEST_H1])
    pc = css_predict(fr["css_map"], Tc)
    out.append("CSS benchmark rho by class: " + ", ".join(
        f"{c} {class_metrics(Tc[Tc.year == c], pc.loc[Tc.index[Tc.year == c]])['rho']:.3f} (matched {Tc[Tc.year == c].css_list.notna().mean():.2f})"
        for c in TEST_H1 if os.path.exists(os.path.join(RANKINGS, f"rank_{c}_1.json"))))
    # secondary: classes 2020-2022 (frozen model, never used for fitting; not part of the preregistered H1 test)
    O = F[F.year.isin(OOS_H1)]
    po, pn = h1_predict(fr["h1"], O), h1_predict(fr["n1"], O)
    out += ["", "Secondary, classes 2020-2022 (out-of-sample): " + ", ".join(
        f"{c} rating {class_metrics(O[O.year == c], po.loc[O.index[O.year == c]])['rho']:.3f} / N1 "
        f"{class_metrics(O[O.year == c], pn.loc[O.index[O.year == c]])['rho']:.3f} (carried draft season "
        f"{int(O[O.year == c].ds_carry.sum())}, carried D-1 {int(O[O.year == c].d1_missing.sum())}, unrated {int((~O[O.year == c].rated).sum())})"
        for c in OOS_H1)]
    # H2
    out += ["", "## H2 (primary 2 = forwards)", ""]
    for g in "FD":
        d = F[(F.pos == g) & F.rated & F.year.isin(TEST_H2)]
        p0, p1 = logit_apply(fr["h2"][g]["slot"], d), logit_apply(fr["h2"][g]["lean"], d)
        gm, se, pv, (lo, hi) = gamma_test(d.y5.values, p0, p1)
        out.append(f"{g}: n {len(d)}, events {int(d.y5.sum())}, gamma {gm:.2f} ({lo:.2f} to {hi:.2f}), one-sided p {pv:.3f}: "
                   f"{h2_call(gm, se, pv)}; AUC gain {roc_auc_score(d.y5, p1) - roc_auc_score(d.y5, p0):+.3f}; "
                   f"log-loss change {log_loss(d.y5, p1) - log_loss(d.y5, p0):+.4f}; draft-season carried {int(d.ds_carry.sum())}")
    open(os.path.join(HERE, "test_results_raw.md"), "w").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["dev", "labels", "test"])
    a = ap.parse_args()
    {"dev": dev, "labels": labels, "test": test}[a.mode]()
