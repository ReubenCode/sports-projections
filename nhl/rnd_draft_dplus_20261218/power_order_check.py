#!/usr/bin/env python3
"""Study A: the section 6 power simulation re-scored under the owner's 12/18 rule order (FAIL checked before PASS), DEV
classes 2005-2013 only. Writes dev/power_order_check.md.

    ~/MLB2026_venv311/bin/python power_order_check.py

Part 1 replays dev_dplus.main()'s power loop draw for draw (same LOCO predictions, same rng = default_rng(20261218) and the
same order of rng calls), keeps every simulated test's interval, log-loss gain, classes-positive count and per-class gains,
and scores them under: (a) the PASS-first order with the simulation's floor (25% of the dev gain) = the published table, which
must reproduce exactly; (b) FAIL first, floor +0.010 (PREREG s4, owner decision D1); (c) as (b) plus 't-interval over the 6
class gains has lower end > 0' (review M1, owner decision pending).
Part 2 (forwards only): the reviewer's boundary scenario, truth logit = 0.55 x M0 + 0.45 x M1 (expected AUC gain about 0),
300 draws, own rng (seed 20261218 + 45), scored under (b) and (c).
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as tdist

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("PE_DRAFT_CACHE", os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217/cache"))
sys.path.insert(0, HERE)
import dev_dplus as DD  # noqa: E402

S, L = DD.S, DD.L


def loco():
    df, rows, _ = DD.load_dev()
    fz = S.fit_frozen_factors(df, rows)
    F, _ = S.build_features(df, fz)
    bt = pd.read_csv(os.path.join(DD.S1, "dev", "backtest_ratings_2005_2019.csv"))
    bt = bt[bt.year <= DD.DEV_LAST][["pid", "pred_log_pick"]].rename(columns={"pred_log_pick": "h1_rating"})
    F = F.merge(bt, on="pid", how="left").set_index(F.index)
    F = F[F.rated & F.h1_rating.notna()].copy()
    F = DD.post_draft(F, rows, fz)
    F = DD.impute_dp(F, pd.Series(True, index=F.index))
    out = {}
    for g in "FD":
        d = F[(F.pos == g) & (F.nhl_gp_dp1 <= DD.NHL_D1_MAX)].copy()
        pr = {k: pd.Series(np.nan, index=d.index) for k in ("m0", "m1")}
        for c in range(DD.DEV_FIRST, DD.DEV_LAST + 1):
            tr, te = d[d.year != c], d[d.year == c]
            for k, cols in (("m0", DD.M0), ("m1", DD.M1)):
                pr[k].loc[te.index] = S.logit_apply(S.fit_logit(tr, cols, "reg"), te)
        out[g] = (d, pr["m0"].values, pr["m1"].values)
    return out


def one_test(d, p0, p1, idx, draw, y, s, seed):
    sub = pd.DataFrame({"year": np.concatenate([[i] * len(idx[c]) for i, c in enumerate(draw)])})
    ci_a, _ = DD.cluster_boot(sub.assign(reg=y), p0[s], p1[s], "reg", n=200, seed=seed)
    a, l_ = DD.gains(y, p0[s], p1[s])
    st = np.cumsum([0] + [len(idx[c]) for c in draw])
    cg = np.array([DD.auc(y[st[i]:st[i + 1]], p1[s][st[i]:st[i + 1]]) - DD.auc(y[st[i]:st[i + 1]], p0[s][st[i]:st[i + 1]])
                   for i in range(6)])
    k = int(np.sum(cg > 0))
    v = cg[~np.isnan(cg)]
    tlo = v.mean() - tdist.ppf(.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else np.nan
    return dict(lo=ci_a[0], hi=ci_a[1], a=a, l=l_, k=k, tlo=tlo)


def score(r, rule, floor):
    lo, hi, l_, k, tlo = r["lo"], r["hi"], r["l"], r["k"], r["tlo"]
    if rule == "pass_first":                        # dev_dplus.call_auc + guard (the published table)
        if lo > 0 and l_ > 0:
            return "INCONCLUSIVE" if k < 5 else "PASS"
        return "FAIL" if hi < floor else "INCONCLUSIVE"
    if hi < floor:                                   # owner decision D1: FAIL first
        return "FAIL"
    if lo > 0 and l_ > 0 and k >= 5 and (rule == "fail_first" or tlo > 0):
        return "PASS"
    return "INCONCLUSIVE"


def shares(rs, rule, floor):
    c = pd.Series([score(r, rule, floor) for r in rs]).value_counts(normalize=True)
    return f"{c.get('PASS', 0):.2f} / {c.get('FAIL', 0):.2f} / {c.get('INCONCLUSIVE', 0):.2f}"


def main():
    P = loco()
    dev_gain = {g: DD.gains(P[g][0].reg.values, P[g][1], P[g][2])[0] for g in "FD"}
    rng = np.random.default_rng(DD.SEED)
    sims = {}
    for g in "FD":                                   # replay of dev_dplus.main()'s power loop
        d, p0, p1 = P[g]
        cls = sorted(d.year.unique()); idx = {c: np.where(d.year.values == c)[0] for c in cls}
        for lab in ("real dev outcomes", "effect true (y ~ M1)", "no effect (y ~ M0)"):
            rs = []
            for _ in range(300):
                draw = rng.choice(cls, 6)
                s = np.concatenate([idx[c] for c in draw])
                y = d.reg.values[s] if lab.startswith("real") else \
                    (rng.random(len(s)) < (p1[s] if lab.startswith("effect") else p0[s])).astype(int)
                rs.append(one_test(d, p0, p1, idx, draw, y, s, int(rng.integers(1e9))))
            sims[(g, lab)] = rs
    rows = []
    for (g, lab), rs in sims.items():
        rows.append([g, lab, shares(rs, "pass_first", 0.25 * dev_gain[g]), shares(rs, "fail_first", 0.010),
                     shares(rs, "fail_first_t", 0.010),
                     int(sum(1 for r in rs if 0 < r["lo"] and r["hi"] < 0.010))])
    # part 2: boundary (forwards)
    d, p0, p1 = P["F"]
    cls = sorted(d.year.unique()); idx = {c: np.where(d.year.values == c)[0] for c in cls}
    lg = lambda x: np.log(x / (1 - x))  # noqa: E731
    pt = 1 / (1 + np.exp(-(0.55 * lg(p0) + 0.45 * lg(p1))))
    rng2 = np.random.default_rng(DD.SEED + 45)
    rb = []
    for _ in range(300):
        draw = rng2.choice(cls, 6)
        s = np.concatenate([idx[c] for c in draw])
        y = (rng2.random(len(s)) < pt[s]).astype(int)
        rb.append(one_test(d, p0, p1, idx, draw, y, s, int(rng2.integers(1e9))))
    tg = np.mean([DD.gains((rng2.random(len(d)) < pt).astype(int), p0, p1)[0] for _ in range(200)])
    cov = np.mean([r["lo"] <= tg <= r["hi"] for r in rb])
    out = ["# Study A power re-scored under the owner's 12/18 rule order (dev classes 2005-2013 only; `power_order_check.py`)", "",
           "Each cell: PASS / FAIL / INCONCLUSIVE share of 300 simulated 6-class tests. Column (a) must equal the 'A + guard' "
           "rows of dev/dev_results.md (same draws). (b) = binding rule after owner decision D1. (c) = (b) + review M1 option "
           "(a) (owner decision pending). Last column: tests whose CI lies wholly between 0 and +0.010 (the cases D1 moves).", "",
           L.md(["Pos", "scenario", "(a) PASS first, sim floor 25% of dev gain (published)", "(b) FAIL first, floor +0.010",
                 "(c) (b) + t-interval lower end > 0", "CI wholly in (0, +0.010)"], rows), "",
           f"Sim floors in (a): F {0.25 * dev_gain['F']:+.4f}, D {0.25 * dev_gain['D']:+.4f}.", "",
           "## Boundary scenario (forwards; truth logit 0.55 x M0 + 0.45 x M1; review M1)", "",
           f"True AUC gain about {tg:+.4f} (mean over 200 full-dev draws). Class-cluster CI covers it in {cov:.2f} of tests.",
           f"(b) FAIL first: {shares(rb, 'fail_first', 0.010)}; (c) with the t-interval condition: "
           f"{shares(rb, 'fail_first_t', 0.010)} (PASS / FAIL / INCONCLUSIVE).", ""]
    os.makedirs(os.path.join(HERE, "dev"), exist_ok=True)
    open(os.path.join(HERE, "dev", "power_order_check.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
