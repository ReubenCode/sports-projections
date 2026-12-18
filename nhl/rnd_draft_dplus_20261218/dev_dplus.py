#!/usr/bin/env python3
"""NHL draft study A (D+1 / D+2 scoring vs NHL careers): DEV ONLY (classes 2005-2013). PREREG.md (DRAFT) in this folder.

    PE_DRAFT_CACHE=~/rnd_data_backup/nhl_draft_20261217/cache ~/MLB2026_venv311/bin/python dev_dplus.py

Reads only: records_draft_2005..2019 (pick lists; 2014-2019 lists are used ONLY to drop players re-drafted in a later class,
no career or season is read for them) and the landing pages of 2005-2013 draftees whose last selection is 2005-2013. Any other
landing page raises. Writes dev/dev_results.md and dev/dev_frozen_candidates.json. No network calls.

Reuses the frozen code of the first draft study (nhl/rnd_draft_20261217: draft_lib.py, predictors.py, study.py helpers);
league factors are REFIT here on 2005-2013 draftees only, so no 2014+ draftee's season enters them.
"""
import json
import os
import sys
import warnings
from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import rankdata

HERE = os.path.dirname(os.path.abspath(__file__))
S1 = os.path.abspath(os.path.join(HERE, "..", "rnd_draft_20261217"))
os.environ.setdefault("PE_DRAFT_CACHE", "~/rnd_data_backup/nhl_draft_20261217/cache")
sys.path.insert(0, S1)
import draft_lib as L  # noqa: E402
import predictors as P  # noqa: E402
import study as S  # noqa: E402

warnings.filterwarnings("ignore")
DEV_FIRST, DEV_LAST, TEST_LAST = 2005, 2013, 2019
SEED = 20261218
NHL_D1_MAX = 9                      # primary population: <= 9 NHL regular-season GP in D+1 (10 = slide/ELC line)
MIN_GP = 10                         # games in factored non-NHL leagues needed for a D+1 / D+2 line
REF_AGE = 18                        # age-adjust every post-draft line to an 'age-18 season' (Sept 15 age, floored)
DEVDIR = os.path.join(HERE, "dev")


# ---- loading (guarded) ----------------------------------------------------------------------------------------------------
def load_dev():
    L.CACHE = S.CACHE
    picks_all = [p for p in L.load_picks(DEV_FIRST, TEST_LAST) if p.get("playerId")]
    later = {p["playerId"] for p in picks_all if p["draftYear"] > DEV_LAST}          # re-drafted in a test class -> excluded
    allowed = {p["playerId"] for p in picks_all if p["draftYear"] <= DEV_LAST} - later
    orig = L.load_landing

    def guarded(pid):
        if pid in later:
            return None                                                             # never opened
        if pid not in allowed:
            raise RuntimeError(f"guard: landing page {pid} is not a {DEV_FIRST}-{DEV_LAST} draftee")
        return orig(pid)
    L.load_landing = guarded
    df, unmapped, rows = L.build(last_class=DEV_LAST, keep_rows=True)
    n_redrafted = int(df.pid.isin(later).sum())
    df = df[df["loaded"] == True].copy()  # noqa: E712
    assert df.year.max() <= DEV_LAST and not df.pid.isin(later).any()
    gp5 = []
    for p in df.itertuples():
        gp5.append(sum(s["gp"] for s in rows[p.pid] if s["abbrev"] == "NHL" and p.year <= s["season"] <= p.year + 4))
    df["gp5"] = gp5
    df["y5"] = (df.gp5 >= 100).astype(int)
    df["reg"] = (df.gp7 >= 200).astype(int)
    return df, rows, n_redrafted


# ---- post-draft features -----------------------------------------------------------------------------------------------
def age_factor(age_floor, dev_step):
    """Cumulative development multiplier from age REF_AGE to age_floor (network age steps)."""
    m = 1.0
    for a in range(REF_AGE, int(age_floor)):
        m *= dev_step.get(P.age_bin(a), 1.0)
    return m


def post_draft(F, rows, fz):
    fac, node, dstep = fz["fac"], fz["node"], fz["dev_step"]
    out = []
    for p in F.itertuples():
        rs = rows[p.pid]
        r = {}
        for k, start in (("dp1", p.year), ("dp2", p.year + 1)):
            r[f"nhl_gp_{k}"] = sum(s["gp"] for s in rs if s["abbrev"] == "NHL" and s["season"] == start)
            agg = {g: v for g, v in L.season_by_group(rs, start).items() if g != "NHL"}
            _, _, rate, gp = P.nhle(agg, fac, node)
            r[f"{k}_gp"] = gp
            if np.isnan(rate) or gp < MIN_GP:
                r[f"{k}_raw"] = np.nan
                r[f"{k}_noage_raw"] = np.nan
                continue
            age = np.floor(P.age_on_sep15(p.birth, start)) if isinstance(p.birth, date) else np.nan
            adj = rate / age_factor(age, dstep) if not np.isnan(age) else np.nan
            r[f"{k}_raw"] = np.log1p(82 * adj)
            r[f"{k}_noage_raw"] = np.log1p(82 * rate)            # sensitivity: no age step (age only via M0 covariates)
            pr = L.primary(agg)
            r[f"{k}_family"] = pr[1][4] if pr else None
        out.append(r)
    X = pd.DataFrame(out, index=F.index)
    return pd.concat([F, X], axis=1)


def impute_dp(F, train_mask):
    """Missing D+1 / D+2 line -> linear prediction from pre-draft production + age (fit on training rows), plus a flag."""
    for k in ("dp1", "dp2"):
        cols = ["prod", "prod_d1_f", "age_in_class", "overage_years"] + (["dp1_f"] if k == "dp2" else [])
        ok = train_mask & F[f"{k}_raw"].notna()
        A = np.column_stack([np.ones(ok.sum()), F.loc[ok, cols].astype(float).values])
        b, *_ = np.linalg.lstsq(A, F.loc[ok, f"{k}_raw"].values, rcond=None)
        pred = np.column_stack([np.ones(len(F)), F[cols].astype(float).values]) @ b
        F[f"{k}_missing"] = F[f"{k}_raw"].isna().astype(int)
        F[f"{k}_f"] = F[f"{k}_raw"].fillna(pd.Series(pred, index=F.index))
    ok = train_mask & F["dp1_noage_raw"].notna()
    cols = ["prod", "prod_d1_f", "age_in_class", "overage_years"]
    A = np.column_stack([np.ones(ok.sum()), F.loc[ok, cols].astype(float).values])
    b, *_ = np.linalg.lstsq(A, F.loc[ok, "dp1_noage_raw"].values, rcond=None)
    pred = np.column_stack([np.ones(len(F)), F[cols].astype(float).values]) @ b
    F["dp1_noage_f"] = F["dp1_noage_raw"].fillna(pd.Series(pred, index=F.index))
    return F


# ---- metrics -------------------------------------------------------------------------------------------------------------
def auc(y, p):
    y = np.asarray(y); p = np.asarray(p)
    n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(p)
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def ll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def gains(y, p0, p1):
    return auc(y, p1) - auc(y, p0), ll(y, p0) - ll(y, p1)          # log-loss gain: + = M1 better


def cluster_boot(d, p0, p1, ycol, n=2000, seed=SEED):
    rng = np.random.default_rng(seed)
    cls = sorted(d.year.unique())
    idx = {c: np.where(d.year.values == c)[0] for c in cls}
    y = d[ycol].values
    ga, gl = [], []
    for _ in range(n):
        s = np.concatenate([idx[c] for c in rng.choice(cls, len(cls))])
        a, b = gains(y[s], p0[s], p1[s])
        ga.append(a); gl.append(b)
    q = lambda v: (float(np.nanquantile(v, .025)), float(np.nanquantile(v, .975)))  # noqa: E731
    return q(ga), q(gl)


def call(ci_ll, auc_pt, ll_floor):
    """Rule L (log-loss led): PASS if the log-loss gain CI is above 0 and the AUC gain > 0; FAIL if the CI's upper end is
    below the floor (25% of the dev gain)."""
    if ci_ll[0] > 0 and auc_pt > 0:
        return "PASS"
    if ci_ll[1] < ll_floor:
        return "FAIL"
    return "INCONCLUSIVE"


def call_auc(ci_auc, ll_pt, auc_floor):
    """Rule A (AUC led): PASS if the AUC gain CI is above 0 and the log-loss gain > 0; FAIL if the CI's upper end is below
    the floor (25% of the dev gain)."""
    if ci_auc[0] > 0 and ll_pt > 0:
        return "PASS"
    if ci_auc[1] < auc_floor:
        return "FAIL"
    return "INCONCLUSIVE"


# ---- main ----------------------------------------------------------------------------------------------------------------
M0 = ["log_pick", "log_pick2", "h1_rating", "prod", "prod_d1_f", "d1_missing", "age_in_class", "overage_years"]
M1 = M0 + ["dp1_f", "dp1_missing"]
M2 = M1 + ["dp2_f", "dp2_missing"]
SLOT = ["log_pick", "log_pick2"]


def main():
    os.makedirs(DEVDIR, exist_ok=True)
    df, rows, n_redraft = load_dev()
    fz = S.fit_frozen_factors(df, rows)          # NHLe network on every season of 2005-2013 draftees (forwards)
    F, stats = S.build_features(df, fz)
    bt = pd.read_csv(os.path.join(S1, "dev", "backtest_ratings_2005_2019.csv"))
    bt = bt[bt.year <= DEV_LAST][["pid", "pred_log_pick"]].rename(columns={"pred_log_pick": "h1_rating"})
    F = F.merge(bt, on="pid", how="left").set_index(F.index)
    F = F[F.rated & F.h1_rating.notna()].copy()
    F = post_draft(F, rows, fz)
    F = impute_dp(F, pd.Series(True, index=F.index))
    out = ["# Study A (D+1/D+2) dev results (classes 2005-2013 ONLY; generated by `dev_dplus.py` before the prereg is frozen)", "",
           f"Rated skaters {len(F)} (F {sum(F.pos == 'F')}, D {sum(F.pos == 'D')}); players re-drafted in 2014-2019 "
           f"(excluded, pages never opened): {n_redraft}. NHLe pairs (2005-2013 draftees only): {fz['n_pairs']:,}.", "",
           "Network age steps (PPG multiplier from age a to a+1): " +
           ", ".join(f"{k} x{v:.3f}" for k, v in sorted(fz["dev_step"].items())), "",
           "Factors (selected): " + ", ".join(f"{k} {fz['fac'][fz['node'].get(k, k)]:.3f}" for k in
                                             ("AHL", "OHL", "WHL", "QMJHL", "NCAA", "SHL", "Liiga", "KHL", "USHL", "ECHL")
                                             if fz['node'].get(k, k) in fz['fac']), ""]

    # population counts
    tab = []
    for g in "FD":
        d = F[F.pos == g]
        nhl1 = d.nhl_gp_dp1 > NHL_D1_MAX
        pop = d[~nhl1]
        pop2 = pop[pop.nhl_gp_dp2 <= NHL_D1_MAX]
        tab.append([g, len(d), int(nhl1.sum()), f"{d[nhl1].reg.mean():.2f}" if nhl1.any() else "-", len(pop), int(pop.reg.sum()),
                    f"{pop.reg.mean():.3f}", f"{pop.dp1_missing.mean():.3f}", len(pop2), int(pop2.reg.sum()),
                    f"{pop2.dp2_missing.mean():.3f}"])
    out += ["## Populations (dev)", "",
            L.md(["Pos", "rated", "10+ NHL GP in D+1 (separate group)", "their 200+ rate", "primary pop (<=9 NHL GP D+1)",
                  "regulars", "rate", "no D+1 line", "D+2 pop (<=9 in D+1 and D+2)", "regulars", "no D+2 line"], tab), ""]
    fam = F[(F.pos == "F") & (F.nhl_gp_dp1 <= NHL_D1_MAX)].dp1_family.fillna("(no line)").value_counts().head(10)
    out += ["D+1 main league family, primary-population forwards: " + ", ".join(f"{k} {v}" for k, v in fam.items()), ""]

    res = {}
    cand = {}
    for g in "FD":
        d = F[(F.pos == g) & (F.nhl_gp_dp1 <= NHL_D1_MAX)].copy()
        d2 = d[d.nhl_gp_dp2 <= NHL_D1_MAX].copy()
        for y in ("reg", "y5"):
            # (a) leave-one-class-out over 2005-2013
            preds = {k: pd.Series(np.nan, index=d.index) for k in ("slot", "m0", "m1")}
            preds2 = {k: pd.Series(np.nan, index=d2.index) for k in ("m0", "m1", "m2")}
            for c in range(DEV_FIRST, DEV_LAST + 1):
                tr, te = d[d.year != c], d[d.year == c]
                for k, cols in (("slot", SLOT), ("m0", M0), ("m1", M1)):
                    preds[k].loc[te.index] = S.logit_apply(S.fit_logit(tr, cols, y), te)
                tr2, te2 = d2[d2.year != c], d2[d2.year == c]
                for k, cols in (("m0", M0), ("m1", M1), ("m2", M2)):
                    preds2[k].loc[te2.index] = S.logit_apply(S.fit_logit(tr2, cols, y), te2)
            yv = d[y].values
            a1, l1 = gains(yv, preds["m0"].values, preds["m1"].values)
            ci_a, ci_l = cluster_boot(d, preds["m0"].values, preds["m1"].values, y)
            a0, l0 = gains(yv, preds["slot"].values, preds["m0"].values)
            as1, ls1 = gains(yv, preds["slot"].values, preds["m1"].values)
            ci_as, ci_ls = cluster_boot(d, preds["slot"].values, preds["m1"].values, y)
            y2 = d2[y].values
            a2, l2 = gains(y2, preds2["m1"].values, preds2["m2"].values)
            ci2a, ci2l = cluster_boot(d2, preds2["m1"].values, preds2["m2"].values, y)
            a20, l20 = gains(y2, preds2["m0"].values, preds2["m2"].values)
            ci20a, ci20l = cluster_boot(d2, preds2["m0"].values, preds2["m2"].values, y)
            res[(g, y)] = dict(n=len(d), ev=int(yv.sum()), auc_slot=auc(yv, preds["slot"]), auc_m0=auc(yv, preds["m0"]),
                               auc_m1=auc(yv, preds["m1"]), a1=a1, l1=l1, ci_a=ci_a, ci_l=ci_l, a0=a0, l0=l0, as1=as1, ls1=ls1,
                               ci_as=ci_as, ci_ls=ci_ls, n2=len(d2), ev2=int(y2.sum()), a2=a2, l2=l2, ci2a=ci2a, ci2l=ci2l,
                               a20=a20, l20=l20, ci20a=ci20a, ci20l=ci20l)
            if y == "reg":
                res[(g, "preds")] = (d, preds)
            # (b) frozen-style fits on all dev (coefficients for the record)
            m1 = S.fit_logit(d, M1, y)
            cand[f"{g}_{y}"] = {"m0": S.fit_logit(d, M0, y), "m1": m1, "m2": S.fit_logit(d2, M2, y), "slot": S.fit_logit(d, SLOT, y)}

    rows_t = []
    for (g, y), r in [(k, v) for k, v in res.items() if k[1] != "preds"]:
        rows_t.append([g, {"reg": "200+ GP in 7", "y5": "100+ GP in 5"}[y], r["n"], r["ev"],
                       f"{r['auc_slot']:.3f} / {r['auc_m0']:.3f} / {r['auc_m1']:.3f}",
                       f"{r['a1']:+.4f} ({r['ci_a'][0]:+.4f} to {r['ci_a'][1]:+.4f})",
                       f"{r['l1']:+.4f} ({r['ci_l'][0]:+.4f} to {r['ci_l'][1]:+.4f})",
                       f"{r['as1']:+.4f} ({r['ci_as'][0]:+.4f} to {r['ci_as'][1]:+.4f})",
                       f"{r['ls1']:+.4f} ({r['ci_ls'][0]:+.4f} to {r['ci_ls'][1]:+.4f})"])
    out += ["## D+1: leave-one-class-out over dev classes 2005-2013 (class-cluster bootstrap 95% CI, 2,000)", "",
            "M0 = slot (log pick + square) + H1 stats rating (back-test) + pre-draft production (draft season, D-1, flag) + age "
            "in class + years overage. M1 = M0 + age-adjusted D+1 non-NHL production + no-line flag. Log-loss gain: + = M1 better.",
            "", L.md(["Pos", "outcome", "n", "events", "AUC slot / M0 / M1", "AUC gain M1 vs M0", "log-loss gain M1 vs M0",
                      "AUC gain M1 vs slot", "log-loss gain M1 vs slot"], rows_t), ""]
    rows_2 = []
    for (g, y), r in [(k, v) for k, v in res.items() if k[1] != "preds"]:
        rows_2.append([g, {"reg": "200+ GP in 7", "y5": "100+ GP in 5"}[y], r["n2"], r["ev2"],
                       f"{r['a2']:+.4f} ({r['ci2a'][0]:+.4f} to {r['ci2a'][1]:+.4f})",
                       f"{r['l2']:+.4f} ({r['ci2l'][0]:+.4f} to {r['ci2l'][1]:+.4f})",
                       f"{r['a20']:+.4f} ({r['ci20a'][0]:+.4f} to {r['ci20a'][1]:+.4f})",
                       f"{r['l20']:+.4f} ({r['ci20l'][0]:+.4f} to {r['ci20l'][1]:+.4f})"])
    out += ["## D+2 (secondary): population <= 9 NHL GP in D+1 AND in D+2, LOCO dev", "",
            L.md(["Pos", "outcome", "n", "events", "AUC gain M2 vs M1", "log-loss gain M2 vs M1", "AUC gain M2 vs M0",
                  "log-loss gain M2 vs M0"], rows_2), ""]

    # per class (LOCO), 200+ in 7
    pc = []
    for g in "FD":
        d, preds = res[(g, "preds")]
        for c in range(DEV_FIRST, DEV_LAST + 1):
            m = (d.year == c).values
            a, l_ = gains(d.reg.values[m], preds["m0"].values[m], preds["m1"].values[m])
            pc.append([g, c, int(m.sum()), int(d.reg.values[m].sum()), f"{a:+.3f}", f"{l_:+.4f}"])
    out += ["## D+1 per dev class (LOCO, 200+ in 7)", "", L.md(["Pos", "class", "n", "regulars", "AUC gain M1 vs M0",
                                                               "log-loss gain"], pc), ""]

    # coefficients (all-dev fits, per SD)
    crow = []
    for col in M1:
        crow.append([col] + [f"{cand[f'{g}_reg']['m1']['coef'][M1.index(col)]:+.3f}" for g in "FD"])
    out += ["## M1 coefficients, all dev, outcome 200+ in 7 (per SD, L2 logistic)", "", L.md(["feature", "F", "D"], crow), ""]

    # plain-unit effect (forwards, 200+ in 7): thirds of D+1 production relative to slot
    pu = []
    for g in "FD":
        d, preds = res[(g, "preds")]
        dl = d[d.dp1_missing == 0].copy()
        A = np.column_stack([np.ones(len(dl)), dl.log_pick, dl.log_pick2])
        b, *_ = np.linalg.lstsq(A, dl.dp1_raw.values, rcond=None)
        dl["resid"] = dl.dp1_raw - A @ b
        cuts = dl.resid.quantile([1 / 3, 2 / 3]).values
        dl["third"] = np.where(dl.resid >= cuts[1], "top", np.where(dl.resid < cuts[0], "bottom", "middle"))
        for t in ("top", "middle", "bottom"):
            s = dl[dl.third == t]
            pu.append([g, t, len(s), f"{s.reg.mean():.3f}", f"{preds['slot'].loc[s.index].mean():.3f}",
                       f"{s.reg.mean() / preds['slot'].loc[s.index].mean():.2f}"])
        cand[f"{g}_thirds"] = {"coef": b.tolist(), "cuts": cuts.tolist()}
    out += ["## Plain-unit view (dev, 200+ in 7; thirds of D+1 production relative to slot, players with a D+1 line)", "",
            L.md(["Pos", "third", "n", "became regular", "slot-only expected (LOCO)", "observed / expected"], pu), ""]

    # power: test-like samples drawn from dev LOCO predictions (6 classes resampled from the 9 dev classes)
    exp_n = {}
    n_picks_dev = len(df)
    for g in "FD":
        d = F[F.pos == g]
        exp_n[g] = int(round(len(d[d.nhl_gp_dp1 <= NHL_D1_MAX]) * 1283 / n_picks_dev))
    rng = np.random.default_rng(SEED)
    pw = []
    gstats = {}
    for g in "FD":
        d, preds = res[(g, "preds")]
        p0, p1 = preds["m0"].values, preds["m1"].values
        floor = 0.25 * res[(g, "reg")]["l1"]
        afloor = 0.25 * res[(g, "reg")]["a1"]
        cls = sorted(d.year.unique()); idx = {c: np.where(d.year.values == c)[0] for c in cls}
        for lab in ("real dev outcomes", "effect true (y ~ M1)", "no effect (y ~ M0)"):
            calls, calls_a, calls_g, npos = [], [], [], []
            for _ in range(300):
                draw = rng.choice(cls, 6)
                s = np.concatenate([idx[c] for c in draw])
                sub = pd.DataFrame({"year": np.concatenate([[i] * len(idx[c]) for i, c in enumerate(draw)])})
                if lab.startswith("real"):
                    y = d.reg.values[s]
                else:
                    y = (rng.random(len(s)) < (p1[s] if lab.startswith("effect") else p0[s])).astype(int)
                ci_a, ci_l = cluster_boot(sub.assign(reg=y), p0[s], p1[s], "reg", n=200, seed=int(rng.integers(1e9)))
                a, l_ = gains(y, p0[s], p1[s])
                calls.append(call(ci_l, a, floor))
                calls_a.append(call_auc(ci_a, l_, afloor))
                # guard (owner 12/18): PASS also needs a positive AUC gain in >= 5 of the 6 drawn classes
                st = np.cumsum([0] + [len(idx[c]) for c in draw])
                k_pos = sum(1 for i in range(6) if auc(y[st[i]:st[i + 1]], p1[s][st[i]:st[i + 1]]) -
                            auc(y[st[i]:st[i + 1]], p0[s][st[i]:st[i + 1]]) > 0)
                npos.append(k_pos)
                ca = calls_a[-1]
                calls_g.append("INCONCLUSIVE" if ca == "PASS" and k_pos < 5 else ca)
            gstats[(g, lab)] = float(np.mean(np.array(npos) >= 5))
            for rule, cl in (("L (log-loss CI)", calls), ("A (AUC CI)", calls_a), ("A + guard (>= 5 of 6 classes)", calls_g)):
                c = pd.Series(cl).value_counts(normalize=True)
                pw.append([g, lab, rule, f"{c.get('PASS', 0):.2f}", f"{c.get('FAIL', 0):.2f}", f"{c.get('INCONCLUSIVE', 0):.2f}"])
    out += ["## Power of the draft rule at the expected test n (dev LOCO predictions; 300 test-like samples of 6 classes "
            "drawn from the 9 dev classes, inner class-cluster bootstrap 200)", "",
            f"Expected test n (2014-2019, 1,283 picks, dev shares): F {exp_n['F']}, D {exp_n['D']}. FAIL floor = 25% of the "
            f"dev log-loss gain (F {0.25 * res[('F', 'reg')]['l1']:+.4f}, D {0.25 * res[('D', 'reg')]['l1']:+.4f}) for rule L, "
            f"25% of the dev AUC gain (F {0.25 * res[('F', 'reg')]['a1']:+.4f}, D {0.25 * res[('D', 'reg')]['a1']:+.4f}) for rule A.", "",
            L.md(["Pos", "scenario", "rule", "PASS", "FAIL", "INCONCLUSIVE"], pw), "",
            "Share of simulated tests with a positive AUC gain in >= 5 of 6 classes (any call): " +
            "; ".join(f"{g} {lab}: {v:.2f}" for (g, lab), v in gstats.items()) +
            ". A class with no regular (AUC undefined) counts as not positive.", ""]

    # sensitivity (owner 12/18: report both versions): D+1 line without the network age step
    sens = []
    for g in "FD":
        d, preds = res[(g, "preds")]
        pna = pd.Series(np.nan, index=d.index)
        M1N = M0 + ["dp1_noage_f", "dp1_missing"]
        for c in range(DEV_FIRST, DEV_LAST + 1):
            tr, te = d[d.year != c], d[d.year == c]
            pna.loc[te.index] = S.logit_apply(S.fit_logit(tr, M1N, "reg"), te)
        a, l_ = gains(d.reg.values, preds["m0"].values, pna.values)
        ci_a, ci_l = cluster_boot(d, preds["m0"].values, pna.values, "reg")
        r = res[(g, "reg")]
        sens.append([g, f"{r['a1']:+.4f} ({r['ci_a'][0]:+.4f} to {r['ci_a'][1]:+.4f})",
                     f"{a:+.4f} ({ci_a[0]:+.4f} to {ci_a[1]:+.4f})", f"{r['l1']:+.4f}", f"{l_:+.4f} ({ci_l[0]:+.4f} to {ci_l[1]:+.4f})"])
    out += ["## Sensitivity: D+1 with vs without the network age step (LOCO dev, 200+ in 7, M1 vs M0)", "",
            L.md(["Pos", "AUC gain, age step (primary)", "AUC gain, no age step", "log-loss gain, age step",
                  "log-loss gain, no age step"], sens), ""]

    json.dump({"factors": {"fac": fz["fac"], "node": fz["node"], "dev_step": fz["dev_step"], "n_pairs": fz["n_pairs"]},
               "feature_stats": stats, "models": cand, "expected_n": exp_n}, open(os.path.join(DEVDIR, "dev_frozen_candidates.json"), "w"),
              indent=1, default=float)
    open(os.path.join(DEVDIR, "dev_results.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
