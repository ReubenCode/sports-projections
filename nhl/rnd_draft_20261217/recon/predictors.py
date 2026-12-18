#!/usr/bin/env python3
"""NHL draft research (2026-12-17): what pre-draft facts predict becoming an NHL regular, beyond draft slot?
Writes f_predictor_tables.md (all numbers quoted in f_predictors.md). No network calls.

Steps
1. League equivalency factors (NHLe) from players who played in two leagues in the same season or in consecutive seasons:
   weighted least squares of log(PPG in league B) - log(PPG in league A) = theta_B - theta_A (+ an age-specific development
   step for consecutive seasons), NHL fixed at factor 1. Forwards only (defencemen's points are a weaker signal); 20+ GP in
   both. LEAK-FREE version (used in the models): only 2005-12 draftees' seasons, plus later draftees' PRE-draft seasons.
   A descriptive version on every season of all 2005-19 draftees is shown for comparison with Vollman (2017).
2. Pre-draft features (draft season and the season before; regular-season stats, height/weight from the draft listing,
   birth date, international tournaments played before the draft). Nothing after the draft enters a feature.
3. Univariate association with 200+ GP in 7 seasons, raw and after draft slot.
4. Logistic models trained on classes 2005-12, tested on 2013-19: slot only / stats only / slot + stats, F and D separately;
   one gradient-boosting check. AUC, log loss, Brier, calibration; paired bootstrap for the gain over slot.
5. Focused questions: what adds information beyond slot; age within class at the same slot and production; goals vs assists.

    ~/MLB2026_venv311/bin/python predictors.py
"""
import os
import warnings
from datetime import date

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

import draft_lib as L
from draft_lib import md

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
RNG = np.random.default_rng(20261217)
TRAIN_LAST = 2012
MIN_PAIRS = 40
VOLLMAN = {"KHL": .74, "SHL": .58, "AHL": .47, "Liiga": .43, "Swiss NL": .43, "OHL": .30, "WHL": .29, "QMJHL": .25,
           "NCAA": "0.23-0.43 by conference (Hockey East .38, Big Ten .33, ECAC .23, NCHC .43)"}
WILSON = {"KHL": .73, "SHL": .67, "Liiga": .60, "HockeyAllsvenskan": .46, "Russia junior (MHL)": .31, "Finland U20": .26,
          "Sweden J20": .25}


def age_on_sep15(birth, season_start):
    return (date(season_start, 9, 15) - birth).days / 365.25


# ---- 1. league factors -------------------------------------------------------------------------------------------------
def mover_pairs(df, rows, allowed):
    """allowed(player_row, season_start) -> bool decides whether a season may be used."""
    out = []
    for p in df.itertuples():
        if p.pos != "F" or not isinstance(p.birth, date):
            continue
        rs = rows[p.pid]
        seasons = sorted({r["season"] for r in rs if allowed(p, r["season"])})
        by = {s: {g: v for g, v in L.season_by_group(rs, s).items() if v[0] >= 20} for s in seasons}
        for s in seasons:
            items = list(by[s].items())
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    out.append((items[i][0], items[i][1], items[j][0], items[j][1], None))
            if s + 1 in by:
                age = int(np.floor(age_on_sep15(p.birth, s)))
                for ga, va in items:
                    for gb, vb in by[s + 1].items():
                        out.append((ga, va, gb, vb, age))
    return out


def age_bin(a):
    return "<=17" if a <= 17 else str(a) if a <= 22 else "23-24" if a <= 24 else "25+"


def fit_factors(pairs, min_pairs=MIN_PAIRS, boot=0):
    cnt = {}
    for a, va, b, vb, _ in pairs:
        cnt[a] = cnt.get(a, 0) + 1; cnt[b] = cnt.get(b, 0) + 1
    fam = {}
    for a, va, b, vb, _ in pairs:
        fam[a] = va[4]; fam[b] = vb[4]
    node = {g: (g if n >= min_pairs else "fam:" + str(fam[g])) for g, n in cnt.items()}
    ncnt = {}
    for g, n in cnt.items():
        ncnt[node[g]] = ncnt.get(node[g], 0) + n
    keep = {k for k, n in ncnt.items() if n >= min_pairs}
    P = [(node[a], va, node[b], vb, ag) for a, va, b, vb, ag in pairs if node[a] in keep and node[b] in keep and node[a] != node[b] or
         (node[a] == node[b] and ag is not None and node[a] in keep)]
    nodes = sorted({x for a, _, b, _, _ in P for x in (a, b)} - {"NHL"})
    ages = sorted({age_bin(ag) for *_, ag in P if ag is not None})
    ni, ai = {n: i for i, n in enumerate(nodes)}, {a: len(nodes) + i for i, a in enumerate(ages)}
    X = np.zeros((len(P), len(nodes) + len(ages)))
    y = np.zeros(len(P)); w = np.zeros(len(P))
    for k, (a, va, b, vb, ag) in enumerate(P):
        if b != "NHL":
            X[k, ni[b]] += 1
        if a != "NHL":
            X[k, ni[a]] -= 1
        if ag is not None:
            X[k, ai[age_bin(ag)]] = 1
        y[k] = np.log((vb[3] + .5) / vb[0]) - np.log((va[3] + .5) / va[0])
        w[k] = 1 / (1 / (va[3] + 1) + 1 / (vb[3] + 1))

    def solve(ix):
        sw = np.sqrt(w[ix])
        beta, *_ = np.linalg.lstsq(X[ix] * sw[:, None], y[ix] * sw, rcond=None)
        return beta
    beta = solve(np.arange(len(P)))
    fac = {n: float(np.exp(-beta[ni[n]])) for n in nodes}  # theta = log(league PPG / NHL PPG); factor = NHL/league
    fac["NHL"] = 1.0
    dev = {a: float(np.exp(beta[ai[a]])) for a in ages}
    ci = {}
    if boot:
        # bootstrap over pairs (approximate; pairs from one player are not independent)
        bs = np.array([np.exp(-solve(RNG.integers(0, len(P), len(P)))[:len(nodes)]) for _ in range(boot)])
        ci = {n: (np.quantile(bs[:, i], .05), np.quantile(bs[:, i], .95)) for n, i in ni.items()}
    npairs = {n: ncnt.get(n, 0) for n in nodes}
    return fac, node, dev, ci, npairs, len(P)


def factor_for(group, family, fac, node):
    n = node.get(group)
    if n in fac:
        return fac[n]
    f = "fam:" + str(family)
    return fac.get(f)


def nhle(agg, fac, node):
    """Games-weighted league-adjusted (goals, assists, points) per game over a season's domestic leagues with a factor."""
    gp = g = a = 0.0
    for grp, (n, gg, aa, pp, fam) in (agg or {}).items():
        f = factor_for(grp, fam, fac, node)
        if f is None or n == 0:
            continue
        gp += n; g += gg * f; a += aa * f
    if gp < 10:
        return np.nan, np.nan, np.nan, gp
    return g / gp, a / gp, (g + a) / gp, gp


# ---- 2. features -------------------------------------------------------------------------------------------------------
FAMGRP = {L.FAM_CHL: "CHL", L.FAM_USHL: "USHL/USNTDP", L.FAM_NTDP: "USHL/USNTDP", L.FAM_NCAA: "NCAA",
          L.FAM_EUTOP: "Europe men's", L.FAM_EU2: "Europe men's", L.FAM_EULOW: "Europe men's", L.FAM_EUJR: "Europe junior",
          L.FAM_EU18: "Europe junior"}


def features(df, fac, node):
    f = df.copy()
    v = [nhle(a, fac, node) for a in f.ds_agg]
    f["nhle_g"], f["nhle_a"], f["nhle"], f["nhle_gp"] = zip(*v)
    v = [nhle(a, fac, node) for a in f.d1_agg]
    f["d1_nhle_g"], f["d1_nhle_a"], f["d1_nhle"], _ = zip(*v)
    f["nhle82"] = 82 * f.nhle
    f["prod"] = np.log1p(f.nhle82)
    f["prod_d1"] = np.log1p(82 * f.d1_nhle)
    f["jump"] = f["prod"] - f["prod_d1"]
    f["log_pick"] = np.log(f.overall)
    f["raw_ppg"] = np.where(f.ds_gp >= 10, f.ds_ptspg, np.nan)
    f["raw_gpg"] = np.where(f.ds_gp >= 10, f.ds_gpg, np.nan)
    f["raw_apg"] = np.where(f.ds_gp >= 10, f.ds_apg, np.nan)
    f["goal_share"] = np.where(f.ds_pts >= 5, f.ds_g / f.ds_pts.where(f.ds_pts > 0), np.nan)
    f["overage"] = (~f.first_eligible.astype(bool)).astype(int)
    f["age_in_class"] = f.age_sep15 - 18 - f.overage * np.floor(f.age_sep15 - 18)  # 0 = youngest, 1 = oldest of a cohort
    f["overage_years"] = np.clip(np.floor(f.age_sep15 - 18), 0, 3)  # 0 first-time eligible, 1, 2, 3+ years older
    for gname in ("F", "D"):
        m = f.pos == gname
        for c in ("height", "weight"):
            f.loc[m, c + "_z"] = (f.loc[m, c] - f.loc[m, c].mean()) / f.loc[m, c].std()
    f["games"] = f.ds_gp_all
    f["u18_played"] = (f.intl_u18_gp > 0).astype(int)
    f["u18_ppg"] = np.where(f.intl_u18_gp > 0, f.intl_u18_pts / f.intl_u18_gp.where(f.intl_u18_gp > 0), 0.0)
    f["wjc_played"] = (f.intl_u20_gp + f.intl_men_gp > 0).astype(int)
    f["famgrp"] = f.ds_family.map(FAMGRP).fillna("Other NA (HS/Jr A/midget)")
    for k in ("USHL/USNTDP", "NCAA", "Europe men's", "Europe junior", "Other NA (HS/Jr A/midget)"):
        f["fam_" + k] = (f.famgrp == k).astype(int)
    f["center"] = (f.pos_raw == "C").astype(int)
    f["right_shot"] = (f.shoots == "R").astype(int)
    for q in (2, 3, 4):
        f[f"q{q}"] = (f.quarter == q).astype(int)
    f["reg"] = (f.gp7 >= 200).astype(int)
    f["reg400"] = (f.gp7 >= 400).astype(int)
    return f


FAM_COLS = ["fam_USHL/USNTDP", "fam_NCAA", "fam_Europe men's", "fam_Europe junior", "fam_Other NA (HS/Jr A/midget)"]
# jump (= prod - prod_d1) and age_sep15 (= age_in_class + overage_years) are left out of the multivariable models: they are
# exact combinations of features already in them. Both are tested on their own in the univariate table.
LEAN = ["prod", "prod_d1_f", "d1_missing", "age_in_class", "overage_years"]
STATS = ["prod", "goal_share", "prod_d1_f", "d1_missing", "age_in_class", "overage_years", "height_z", "weight_z", "games",
         "u18_played", "u18_ppg", "wjc_played"] + FAM_COLS
EXTRA = {"F": ["center"], "D": ["right_shot"]}
LABEL = {"log_pick": "draft slot (log pick)", "prod": "draft-season league-adjusted points/GP (log)", "goal_share": "goal share of points",
         "prod_d1_f": "D-1 season adjusted points/GP (log)", "jump_f": "jump D-1 -> draft season", "d1_missing": "no D-1 season stats",
         "age_sep15": "age on Sept 15 (years)", "overage": "older than first-time eligible", "height_z": "height (SD)",
         "weight_z": "weight (SD)", "games": "games played in draft season", "u18_played": "played U18 worlds/Hlinka",
         "u18_ppg": "points/GP at U18 worlds/Hlinka", "wjc_played": "played WJC or men's worlds/Olympics",
         "center": "listed at center", "right_shot": "right shot", "fam_USHL/USNTDP": "from USHL/USNTDP (vs CHL)",
         "fam_NCAA": "from NCAA (vs CHL)", "fam_Europe men's": "from a European men's league (vs CHL)",
         "fam_Europe junior": "from a European junior league (vs CHL)", "fam_Other NA (HS/Jr A/midget)": "from US HS / Jr A / midget (vs CHL)",
         "raw_ppg": "draft-season raw points/GP (own league)", "raw_gpg": "raw goals/GP", "raw_apg": "raw assists/GP",
         "q2": "born Apr-Jun (vs Jan-Mar)", "q3": "born Jul-Sep", "q4": "born Oct-Dec", "age_in_class": "age within class (0 = youngest, 1 = oldest)",
         "overage_years": "years older than first-time eligible (0-3)"}


def prepare(f, train_mask):
    """Impute D-1 fields with training medians + a missing flag; goal share with the training median."""
    f = f.copy()
    f["d1_missing"] = f.prod_d1.isna().astype(int)
    med_d1 = f.loc[train_mask, "prod_d1"].median()
    f["prod_d1_f"] = f.prod_d1.fillna(med_d1)
    f["jump_f"] = f.jump.fillna(0.0)
    f["goal_share"] = f.goal_share.fillna(f.loc[train_mask, "goal_share"].median())
    return f


def design(f, cols, mu=None, sd=None):
    X = f[cols].astype(float).values
    if mu is None:
        mu, sd = X.mean(0), X.std(0)
        sd[sd == 0] = 1
    Z = (X - mu) / sd
    return np.column_stack([np.ones(len(Z)), Z]), mu, sd


def fit_eval(tr, te, cols, y="reg"):
    """L2-penalised logistic regression, penalty chosen by 5-fold cross-validated log loss on the TRAINING classes only."""
    from sklearn.linear_model import LogisticRegressionCV
    Xtr, mu, sd = design(tr, cols)
    Xte, _, _ = design(te, cols, mu, sd)
    m = LogisticRegressionCV(Cs=np.logspace(-3, 2, 16), cv=5, scoring="neg_log_loss", max_iter=5000)
    m.fit(Xtr[:, 1:], tr[y].values)
    return m.predict_proba(Xte[:, 1:])[:, 1], np.r_[m.intercept_, m.coef_[0]], m.C_[0]


def metrics(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    lg = np.log(p / (1 - p))
    X = np.column_stack([np.ones(len(lg)), lg])
    cb, _, _ = L.logit_fit(X, y)
    return {"AUC": roc_auc_score(y, p), "log loss": log_loss(y, p), "Brier": brier_score_loss(y, p),
            "mean pred": p.mean(), "observed": y.mean(), "cal. slope": cb[1]}


def boot_gain(y, p0, p1, n=2000):
    ix = np.arange(len(y))
    da, dl = [], []
    for _ in range(n):
        s = RNG.choice(ix, len(ix))
        if y[s].min() == y[s].max():
            continue
        da.append(roc_auc_score(y[s], p1[s]) - roc_auc_score(y[s], p0[s]))
        dl.append(log_loss(y[s], np.clip(p1[s], 1e-6, 1)) - log_loss(y[s], np.clip(p0[s], 1e-6, 1)))
    return np.quantile(da, [.025, .975]), np.quantile(dl, [.025, .975])


def coef_table(f, cols, y="reg"):
    X, mu, sd = design(f, cols)
    b, cov, ll = L.logit_fit(X, f[y].values, ridge=1e-6)
    se = np.sqrt(np.diag(cov))
    return b, se, ll


def lr_p(ll1, ll0, df_=1):
    from scipy.stats import chi2
    return float(chi2.sf(2 * (ll1 - ll0), df_))


def fmt_p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def main():
    df, _, rows = L.build(keep_rows=True)
    out = ["# F tables: pre-draft predictors of NHL careers (generated by predictors.py)", "",
           "Prose, methods and conclusions: f_predictors.md. Outcome: 200+ NHL regular-season GP in the first 7 seasons after "
           "the draft ('regular'). Classes 2005-2019, skaters; train = 2005-2012, test = 2013-2019. Blind-audited 12/17 "
           "(AUDIT_E_F.md: SOUND WITH FIXES); sections 3b (rolling factors), 3c (per-year overage) and the test-class rows of 1b "
           "were added in response.", ""]

    # 1. factors ------------------------------------------------------------------------------------------------------------
    leak_free = lambda p, s: p.year <= TRAIN_LAST or s <= p.year - 1  # noqa: E731
    pairs_lf = mover_pairs(df, rows, leak_free)
    fac, node, dev, _, npairs, npl = fit_factors(pairs_lf)
    pairs_all = mover_pairs(df, rows, lambda p, s: True)
    fac_all, node_all, dev_all, ci_all, npairs_all, npa = fit_factors(pairs_all, boot=200)
    show = ["KHL", "SHL", "AHL", "Liiga", "Swiss NL", "HockeyAllsvenskan", "Czech Extraliga", "DEL", "VHL", "Mestis", "NCAA",
            "OHL", "WHL", "QMJHL", "USHL", "USNTDP", "Russia junior (MHL)", "Sweden J20", "Finland U20", "Czech U20",
            "Canadian junior A", "US high school/prep", "Sweden J18", "Finland U18", "NA midget/prep/junior B", "ECHL"]
    rws = []
    for g in show:
        n_all = node_all.get(g)
        f_all = fac_all.get(n_all) if n_all else None
        ci = ci_all.get(n_all) if n_all else None
        f_lf = factor_for(g, None, fac, node) if g in node else None
        rws.append([g + ("" if n_all == g else f" (pooled as {n_all})" if n_all else ""), npairs_all.get(n_all, "-"),
                    f"{f_all:.2f}" if f_all else "-", f"{ci[0]:.2f}-{ci[1]:.2f}" if ci else "-",
                    f"{f_lf:.2f}" if f_lf else "-", VOLLMAN.get(g, "-"), WILSON.get(g, "-")])
    out += ["## 1. League equivalency factors (points per game in league x factor = NHL points per game)", "",
            f"Forwards with 20+ GP in both leagues; same-season and consecutive-season pairs ({npa:,} pairs all seasons; "
            f"{npl:,} pairs in the leak-free set used by the models). Leagues with fewer than {MIN_PAIRS} pair-ends are pooled "
            "into their family. 90% interval = bootstrap over pairs (200 resamples; too narrow, since one player gives several pairs).", "",
            md(["League", "pair-ends", "factor (all 2005-19 careers)", "90% interval", "factor (leak-free, used in models)",
                "Vollman 2017", "Wilson/Tulloch 2017"], rws), "",
            "Development step per season (consecutive pairs, same league; multiply PPG): " +
            ", ".join(f"age {k}: x{v:.2f}" for k, v in dev_all.items()), ""]

    # 1b. do our factors or Vollman's rank prospects better? (leagues Vollman covers; primary-league PPG x factor)
    F = features(df, fac, node)
    VF = {"OHL": .30, "WHL": .29, "QMJHL": .25, "NCAA": .33, "SHL": .58, "Liiga": .43, "KHL": .74, "Swiss NL": .43}
    rws = []
    for grp, sample in (("F", "all"), ("D", "all"), ("F", "test 2013-19"), ("D", "test 2013-19")):
        d = F[(F.pos == grp) & F.ds_league.isin(list(VF)) & (F.ds_gp >= 20)].copy()
        if sample != "all":
            d = d[d.year > TRAIN_LAST]
        lp = np.log(d.overall.values)
        X0 = np.column_stack([np.ones(len(d)), lp, lp ** 2])
        _, _, ll0 = L.logit_fit(X0, d.reg.values)
        for name, fx in (("ours (leak-free)", lambda g: factor_for(g, None, fac, node)), ("Vollman 2017", VF.get),
                         ("raw PPG (no factor)", lambda g: 1.0)):
            x = np.log1p(82 * d.ds_ptspg.values * np.array([fx(g) for g in d.ds_league]))
            z = (x - x.mean()) / x.std()
            _, _, ll1 = L.logit_fit(np.column_stack([X0, z]), d.reg.values)
            rws.append([grp, sample, name, len(d), f"{roc_auc_score(d.reg, x):.3f}", f"{L.spearman(x, d.gp7):.2f}", f"{2 * (ll1 - ll0):.1f}"])
    out += ["### 1b. Which factor set ranks prospects better? (draftees from leagues Vollman covers)", "",
            "OHL/WHL/QMJHL/NCAA (0.33 used for all NCAA)/SHL/Liiga/KHL/Swiss NL draftees with 20+ GP; draft-season PPG x factor. "
            "Last column = likelihood-ratio chi-square when the adjusted PPG is added to draft slot (higher = more information "
            "beyond slot). The all-class rows are partly in-sample for 2005-12 (their careers helped fit our factors); the test-class "
            "rows are not.", "",
            md(["Pos", "classes", "factors", "n", "AUC alone (200+ GP)", "Spearman with GP", "chi-square beyond slot"], rws), ""]

    # 2. features + univariate -------------------------------------------------------------------------------------------------
    sk = F[(F.pos != "G") & F.nhle.notna() & F.age_sep15.notna()].copy()
    out += [f"Skaters with a league-adjusted draft season (10+ GP in leagues with a factor): {len(sk)} of {sum(F.pos != 'G')} "
            f"(dropped: {sum(F.pos != 'G') - len(sk)}, mostly injured or tournament-only draft seasons). Goalies are excluded from "
            f"the models (n={sum(F.pos == 'G')}; only {int(F[F.pos == 'G'].reg.sum())} reached 200 GP in 7 seasons).", ""]
    sk = prepare(sk, sk.year <= TRAIN_LAST)
    uni_cols = ["prod", "raw_ppg", "raw_gpg", "raw_apg", "goal_share", "prod_d1_f", "jump_f", "age_sep15", "age_in_class",
                "overage", "overage_years", "q2", "q3", "q4", "height_z", "weight_z", "games", "u18_played", "u18_ppg", "wjc_played"] + FAM_COLS
    for grp in ("F", "D"):
        d = sk[sk.pos == grp]
        lp = d.log_pick.values
        X0 = np.column_stack([np.ones(len(d)), lp, lp ** 2])
        _, _, ll0 = L.logit_fit(X0, d.reg.values)
        rws = []
        for c in uni_cols + EXTRA[grp]:
            x = d[c].astype(float)
            ok = x.notna().values
            auc = roc_auc_score(d.reg[ok], x[ok]) if x[ok].nunique() > 1 else np.nan
            rho = L.spearman(x[ok], d.gp7[ok])
            z = ((x - x.mean()) / x.std()).fillna(0).values
            X1 = np.column_stack([X0, z])
            b1, cov1, ll1 = L.logit_fit(X1, d.reg.values)
            rws.append([LABEL.get(c, c), f"{auc:.2f}", f"{rho:+.2f}", f"{np.exp(b1[3]):.2f}",
                        f"{np.exp(b1[3] - 1.96 * np.sqrt(cov1[3, 3])):.2f}-{np.exp(b1[3] + 1.96 * np.sqrt(cov1[3, 3])):.2f}",
                        fmt_p(lr_p(ll1, ll0))])
        out += [f"## 2{'ab'[grp == 'D']}. Univariate: each feature alone and after draft slot, {'forwards' if grp == 'F' else 'defensemen'} "
                f"(classes 2005-19, n={len(d)}, regulars {d.reg.sum()})", "",
                "AUC alone: 0.50 = no information, above 0.50 = higher values go with becoming a regular. Odds ratio after slot = per "
                "1 SD of the feature (yes/no features too), in a logistic model that already has log "
                "pick and its square; p from a likelihood-ratio test (no multiple-testing correction; ~25 tests per position).", "",
                md(["Feature", "AUC alone", "Spearman with GP", "odds ratio after slot (per SD)", "95% CI", "p"], rws), ""]

    # 3. models ----------------------------------------------------------------------------------------------------------------
    model_rows, gain_rows, coef_out, cal_out, single_rows = [], [], [], [], []
    for grp in ("F", "D"):
        d = sk[sk.pos == grp]
        tr, te = d[d.year <= TRAIN_LAST], d[d.year > TRAIN_LAST]
        yte = te.reg.values
        stats = STATS + EXTRA[grp]
        slot = ["log_pick", "log_pick2"]
        for x in (tr, te):
            x["log_pick2"] = x.log_pick ** 2
        p0, _, _ = fit_eval(tr, te, slot)
        p1, _, _ = fit_eval(tr, te, stats)
        p2, b2, cov2 = fit_eval(tr, te, slot + stats)
        p3, _, _ = fit_eval(tr, te, slot + LEAN)
        gb = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=250, min_samples_leaf=30,
                                            l2_regularization=1.0, random_state=0)
        gb.fit(tr[slot + stats].values, tr.reg.values)
        p4 = gb.predict_proba(te[slot + stats].values)[:, 1]
        for name, p in (("slot only (log pick + square)", p0), ("stats only (no slot)", p1), ("slot + all stats", p2),
                        ("slot + production (2 seasons) + age", p3), ("gradient boosting, slot + all stats", p4)):
            m = metrics(yte, p)
            model_rows.append([grp, name, f"{m['AUC']:.3f}", f"{m['log loss']:.4f}", f"{m['Brier']:.4f}",
                               f"{100 * m['mean pred']:.1f}% / {100 * m['observed']:.1f}%", f"{m['cal. slope']:.2f}"])
        for name, p in (("slot + all stats", p2), ("slot + production (2 seasons) + age", p3), ("gradient boosting", p4), ("stats only", p1)):
            (alo, ahi), (llo, lhi) = boot_gain(yte, p0, p)
            gain_rows.append([grp, name, f"{roc_auc_score(yte, p) - roc_auc_score(yte, p0):+.3f} ({alo:+.3f} to {ahi:+.3f})",
                              f"{log_loss(yte, p) - log_loss(yte, p0):+.4f} ({llo:+.4f} to {lhi:+.4f})"])
        # calibration by predicted decile (slot+stats vs slot)
        qs = pd.qcut(p2, 5, labels=False, duplicates="drop")
        cal = [[f"Q{int(k) + 1}", int((qs == k).sum()), f"{100 * p2[qs == k].mean():.1f}%", f"{100 * p0[qs == k].mean():.1f}%",
                f"{100 * yte[qs == k].mean():.1f}%"] for k in np.unique(qs)]
        cal_out += [f"### {grp}: test classes 2013-19 by fifth of predicted chance (slot + all stats)", "",
                    md(["fifth", "n", "predicted (slot+stats)", "predicted (slot only)", "observed"], cal), ""]
        # single additions to slot: test-set gain + full-data LR test
        full = d.copy(); full["log_pick2"] = full.log_pick ** 2
        _, _, ll_s = coef_table(full, slot)
        for c in stats:
            pc, _, _ = fit_eval(tr, te, slot + [c])
            _, _, ll_c = coef_table(full, slot + [c])
            b, se, _ = coef_table(full, slot + [c])
            single_rows.append([grp, LABEL.get(c, c), f"{roc_auc_score(yte, pc) - roc_auc_score(yte, p0):+.3f}",
                                f"{log_loss(yte, pc) - log_loss(yte, p0):+.4f}", f"{np.exp(b[-1]):.2f}", fmt_p(lr_p(ll_c, ll_s))])
        # coefficients of slot + all stats on all classes
        b, se, _ = coef_table(full, slot + stats)
        rws = [[LABEL.get(c, c), f"{np.exp(b[i + 1]):.2f}", f"{np.exp(b[i + 1] - 1.96 * se[i + 1]):.2f}-{np.exp(b[i + 1] + 1.96 * se[i + 1]):.2f}",
                f"{b[i + 1] / se[i + 1]:+.1f}"] for i, c in enumerate(slot + stats)]
        coef_out += [f"### {grp}: slot + all stats, fitted on all classes 2005-19 (n={len(full)}, regulars {full.reg.sum()})", "",
                     "Odds ratio per 1 SD of each feature, holding the others fixed. |z| above 2 = unlikely to be noise on its own.", "",
                     md(["Feature", "odds ratio per SD", "95% CI", "z"], rws), ""]
    out += ["## 3. Models: train 2005-12, test 2013-19", "",
            "Logistic regression on standardized features with an L2 penalty chosen by 5-fold cross-validation on the training classes. 'mean pred / observed' = calibration in the large; "
            "calibration slope 1.0 = well spread, below 1 = overconfident. Test n: F "
            f"{sum((sk.pos == 'F') & (sk.year > TRAIN_LAST))}, D {sum((sk.pos == 'D') & (sk.year > TRAIN_LAST))}.", "",
            md(["Pos", "Model", "AUC", "log loss", "Brier", "mean pred / observed", "cal. slope"], model_rows), "",
            "### Gain over 'slot only' on the test classes (paired bootstrap 95% interval, 2,000 resamples)", "",
            "AUC gain above 0 = better ranking; log-loss change below 0 = better probabilities.", "",
            md(["Pos", "Model", "AUC gain (95% CI)", "log-loss change (95% CI)"], gain_rows), "", *cal_out,
            "### Each feature added alone to slot", "",
            "Test columns: model trained on 2005-12, scored on 2013-19. Last two columns: all classes, odds ratio per SD and "
            "likelihood-ratio p.", "",
            md(["Pos", "Feature", "test AUC gain", "test log-loss change", "odds ratio per SD (all classes)", "p (all classes)"], single_rows), "",
            "## 4. Coefficients", "", *coef_out]

    # 3b. rolling (deployment-faithful) league factors for the test classes ----------------------------------------------------
    roll_rows = []
    test_rolled = []
    for Y in range(TRAIN_LAST + 1, L.LAST_CLASS + 1):
        pr = mover_pairs(df, rows, lambda p, s, Y=Y: s <= Y - 1)  # only seasons that began by autumn Y-1 (both seasons of a pair)
        fy, ny, _, _, _, npy = fit_factors(pr)
        Fy = features(df[df.year == Y], fy, ny)
        test_rolled.append(Fy)
        roll_rows.append([Y, f"{npy:,}", f"{factor_for('OHL', None, fy, ny):.2f}", f"{factor_for('SHL', None, fy, ny):.2f}",
                          f"{factor_for('NCAA', None, fy, ny):.2f}"])
    TR = pd.concat(test_rolled)
    TR = TR[(TR.pos != "G") & TR.nhle.notna() & TR.age_sep15.notna()]
    rr = []
    for grp in ("F", "D"):
        d = sk[sk.pos == grp].copy()
        tr = d[d.year <= TRAIN_LAST].copy()
        te = prepare(pd.concat([tr, TR[TR.pos == grp]]), np.r_[np.ones(len(tr), bool), np.zeros(sum(TR.pos == grp), bool)])
        te = te[te.year > TRAIN_LAST].copy()
        for x in (tr, te):
            x["log_pick2"] = x.log_pick ** 2
        p0, _, _ = fit_eval(tr, te, ["log_pick", "log_pick2"])
        p3, _, _ = fit_eval(tr, te, ["log_pick", "log_pick2"] + LEAN)
        (alo, ahi), (llo, lhi) = boot_gain(te.reg.values, p0, p3)
        rr.append([grp, len(te), f"{roc_auc_score(te.reg, p3) - roc_auc_score(te.reg, p0):+.3f} ({alo:+.3f} to {ahi:+.3f})",
                   f"{log_loss(te.reg, p3) - log_loss(te.reg, p0):+.4f} ({llo:+.4f} to {lhi:+.4f})"])
    out += ["### 3b. Rolling league factors (as a model would be used live)", "",
            "Each test class Y gets factors refitted only on seasons that began by autumn Y-1 (any player); training features "
            "keep the leak-free factors. Lean model = slot + production (2 seasons) + age.", "",
            md(["Class", "pairs", "OHL factor", "SHL factor", "NCAA factor"], roll_rows), "",
            md(["Pos", "test n", "lean model AUC gain over slot (95% CI)", "log-loss change (95% CI)"], rr), ""]

    # 3c. do the overage and height effects survive scoring? (all classes, descriptive) --------------------------------------
    rws = []
    for grp in ("F", "D"):
        d = sk[sk.pos == grp].copy(); d["log_pick2"] = d.log_pick ** 2
        hz = d.height_z.values
        for label, extra in (("slot only", []), ("slot + production (2 seasons)", ["prod", "prod_d1_f", "d1_missing"])):
            base = np.column_stack([np.ones(len(d)), d[["log_pick", "log_pick2"] + extra].astype(float).values])
            cells = []
            for col, unit in (("overage_years", "per year"), ("height_z", "per SD")):
                X = np.column_stack([base, d[col].astype(float).values])
                b, cov, ll1 = L.logit_fit(X, d.reg.values, ridge=1e-6)
                _, _, ll0 = L.logit_fit(base, d.reg.values, ridge=1e-6)
                se = np.sqrt(cov[-1, -1])
                cells.append(f"{np.exp(b[-1]):.2f} ({np.exp(b[-1] - 1.96 * se):.2f}-{np.exp(b[-1] + 1.96 * se):.2f}), p {fmt_p(lr_p(ll1, ll0))}")
            rws.append([grp, label] + cells)
    out += ["### 3c. Overage and height: odds ratio after slot, and after slot + scoring (all classes)", "",
            "Years overage per YEAR (0 = first-time eligible ... 3+); height per SD within position.", "",
            md(["Pos", "controls", "years overage (per year)", "height (per SD)"], rws), ""]

    # 4. focused questions -----------------------------------------------------------------------------------------------------
    rws, rws_t = [], []
    for grp in ("F", "D"):
        for label, d in (("all", sk[sk.pos == grp]), ("first-time eligible", sk[(sk.pos == grp) & (sk.overage == 0)])):
            d = d.copy(); d["log_pick2"] = d.log_pick ** 2
            base = ["log_pick", "log_pick2", "prod", "prod_d1_f", "d1_missing"] + FAM_COLS + (["overage_years"] if label == "all" else [])
            X, mu, sd = design(d, base + ["age_in_class"])
            b, cov, ll1 = L.logit_fit(X, d.reg.values, ridge=1e-6)
            k = len(base) + 1
            per_year = b[k] / sd[-1]
            se_y = np.sqrt(cov[k, k]) / sd[-1]
            Xb, _, _ = design(d, base)
            _, _, ll0 = L.logit_fit(Xb, d.reg.values, ridge=1e-6)
            rws.append([grp, label, len(d), f"{np.exp(-per_year):.2f}", f"{np.exp(-per_year - 1.96 * se_y):.2f}-{np.exp(-per_year + 1.96 * se_y):.2f}",
                        fmt_p(lr_p(ll1, ll0))])
            if label == "first-time eligible":
                pb = L.logit_predict(Xb, L.logit_fit(Xb, d.reg.values, ridge=1e-6)[0])
                cuts = d.age_sep15.quantile([1 / 3, 2 / 3]).values
                third = np.where(d.age_sep15 < cuts[0], "youngest", np.where(d.age_sep15 < cuts[1], "middle", "oldest"))
                for t in ("youngest", "middle", "oldest"):
                    m = third == t
                    rws_t.append([grp, t, int(m.sum()), f"{100 * d.reg.values[m].mean():.1f}%", f"{100 * pb[m].mean():.1f}%",
                                  f"{d.reg.values[m].sum() / pb[m].sum():.2f}", f"{d.nhle82.values[m].mean():.1f}", f"{d.overall.values[m].mean():.0f}"])
    out += ["## 5. Age within class at the same slot and production", "",
            "Logistic: 200+ GP on log pick (+ square), league-adjusted production in the draft season and the season before, league family (+ years overage), "
            "and age within the birth cohort (age on Sept 15 minus 18 minus years overage; for first-time eligibles = age on Sept 15 - 18). Odds ratio per year YOUNGER (above 1 = younger players do better at the same slot and production).", "",
            md(["Pos", "sample", "n", "odds ratio per year younger", "95% CI", "p (LR test)"], rws), "",
            "### First-time eligibles by age third: observed vs expected from slot + production (2 seasons) + family (no age)", "",
            md(["Pos", "age third", "n", "200+ observed", "expected", "O/E", "mean adjusted pts/82 (NHLe)", "avg pick"], rws_t), ""]

    rws = []
    for grp in ("F", "D"):
        d = sk[sk.pos == grp].copy(); d["log_pick2"] = d.log_pick ** 2
        d["g82"] = 82 * d.nhle_g / 5; d["a82"] = 82 * d.nhle_a / 5  # units of 5 adjusted goals/assists per 82
        for label, base in (("no slot", FAM_COLS), ("with slot", ["log_pick", "log_pick2"] + FAM_COLS)):
            cols = base + ["g82", "a82"]
            X = np.column_stack([np.ones(len(d)), d[cols].astype(float).values])
            b, cov, ll = L.logit_fit(X, d.reg.values, ridge=1e-6)
            ig, ia = len(cols) - 1, len(cols)
            diff = b[ig] - b[ia]
            se = np.sqrt(cov[ig, ig] + cov[ia, ia] - 2 * cov[ig, ia])
            from scipy.stats import norm
            rws.append([grp, label, f"{np.exp(b[ig]):.2f}", f"{np.exp(b[ia]):.2f}",
                        f"{np.exp(diff):.2f} ({np.exp(diff - 1.96 * se):.2f}-{np.exp(diff + 1.96 * se):.2f})",
                        fmt_p(2 * norm.sf(abs(diff / se)))])
    out += ["## 6. Goals vs assists at the same points", "",
            "Logistic on league-adjusted goals per 82 and assists per 82 (NHLe), with league family, without and with slot. "
            "Odds ratios per 5 adjusted (NHL-equivalent) goals or assists per 82 games. Ratio above 1 = a goal is worth more than an assist; "
            "p tests equal weights.", "",
            md(["Pos", "model", "OR per 5 goals/82", "OR per 5 assists/82", "goal/assist ratio (95% CI)", "p (equal)"], rws), ""]

    # 5. secondary outcomes ----------------------------------------------------------------------------------------------------
    rws = []
    for grp in ("F", "D"):
        d = sk[sk.pos == grp].copy(); d["log_pick2"] = d.log_pick ** 2
        tr, te = d[d.year <= TRAIN_LAST], d[d.year > TRAIN_LAST]
        stats = STATS + EXTRA[grp]
        p0, _, _ = fit_eval(tr, te, ["log_pick", "log_pick2"], y="reg400")
        p2, _, _ = fit_eval(tr, te, ["log_pick", "log_pick2"] + stats, y="reg400")
        y = te.reg400.values
        rws.append([grp, "400+ GP (test AUC)", f"{roc_auc_score(y, p0):.3f}", f"{roc_auc_score(y, p2):.3f}", int(y.sum())])
        # NHL points per game among 100+ GP (all classes; linear R^2, in-sample and test)
        e = d[d.gp7 >= 100].copy()
        e["nhl_ppg"] = e.pts7 / e.gp7
        tr2, te2 = e[e.year <= TRAIN_LAST], e[e.year > TRAIN_LAST]
        r2 = []
        for cols in (["log_pick"], ["log_pick"] + ["prod", "goal_share", "age_sep15"] + FAM_COLS):
            Xtr = np.column_stack([np.ones(len(tr2)), tr2[cols].values]); Xte = np.column_stack([np.ones(len(te2)), te2[cols].values])
            bb, *_ = np.linalg.lstsq(Xtr, tr2.nhl_ppg.values, rcond=None)
            res = te2.nhl_ppg.values - Xte @ bb
            r2.append(1 - res.var() / te2.nhl_ppg.var())
        rws.append([grp, f"NHL points/GP, players with 100+ GP (test R2; n train {len(tr2)}, test {len(te2)})",
                    f"{r2[0]:.3f}", f"{r2[1]:.3f}", "-"])
    out += ["## 7. Secondary outcomes (train 2005-12, test 2013-19)", "",
            "Second column = slot only; third = slot + stats (for PPG: slot + production, goal share, age, family).", "",
            md(["Pos", "Outcome", "slot only", "slot + stats", "test events"], rws), ""]
    open(os.path.join(HERE, "f_predictor_tables.md"), "w").write("\n".join(out))
    print("wrote f_predictor_tables.md")


if __name__ == "__main__":
    main()
