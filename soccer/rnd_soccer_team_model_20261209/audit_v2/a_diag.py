"""Diagnostics: attack/defence mirror correlation, kappa + half-life sensitivity, season exclusions, level lag."""
import os
import sys, math
import numpy as np
import pandas as pd
from scipy.special import gammaln
HERE = __file__.rsplit("/", 1)[0] + "/"
sys.path.insert(0, HERE)
import a_walk as W

L = []


def say(s=""):
    print(s, flush=True); L.append(s)


def ols(x, y):
    xm = x - x.mean()
    return float((xm * (y - y.mean())).sum() / (xm * xm).sum())


def pois_ll(d, v):
    out = []
    for e, g in ((d[f"{v}_eh"].values, d.hg.values), (d[f"{v}_ea"].values, d.ag.values)):
        out.append(g * np.log(e) - e - gammaln(g + 1))
    return float(np.concatenate(out).mean())


def summ(d, v, tag):
    d = d[d.season != "2026-27"]
    y3 = ((d.hg + d.ag) >= 3).astype(float).values
    p3 = d[f"{v}_p3"].values
    m = (p3 >= .4) & (p3 < .5)
    n = m.sum(); pm = p3[m].mean(); ob = y3[m].mean()
    et = (d[f"{v}_eh"] + d[f"{v}_ea"]).values
    pred = np.concatenate([d[f"{v}_eh"].values, d[f"{v}_ea"].values]); act = np.concatenate([d.hg.values, d.ag.values])
    ll = -np.log(np.where(d.hg > d.ag, d[f"{v}_pH"], np.where(d.hg == d.ag, d[f"{v}_pD"], d[f"{v}_pA"]))).mean()
    say(f"  {tag:34s} 3+ {p3.mean():.3f}/{y3.mean():.3f}  slope {ols(et, (d.hg + d.ag).values):.2f}  team slope {ols(pred, act.astype(float)):.2f}  "
        f"40-50 band n{n} {pm:.3f}/{ob:.3f} ({ob-pm:+.3f}, tol {max(.03, 2*math.sqrt(pm*(1-pm)/n)):.3f})  1X2 LL {ll:.4f}  team-goal Poisson LL {pois_ll(d, v):.4f}")


say("== A. attack / defence relation (mine, all weekly refits; clubs of the predicted season only)")
for lg in ("EPL", "MLS"):
    r, last, hist = W.run(lg, with_hist=True)
    for v in "abc":
        h = pd.DataFrame(hist[v], columns="week season n corr sd_att sd_def sd_tot sd_str ch ca".split())
        say(f"  {lg} {v}: mean corr(att, def) over {len(h)} refits {h['corr'].mean():+.3f} (min {h['corr'].min():+.3f}, max {h['corr'].max():+.3f}); "
            f"sd att {h.sd_att.mean():.3f} sd def {h.sd_def.mean():.3f}; sd(att+def) {h.sd_tot.mean():.3f} vs sd(att-def) {h.sd_str.mean():.3f}; "
            f"share of rating variance in the att+def direction {np.mean(h.sd_tot**2/(h.sd_tot**2+h.sd_str**2)):.3f}")
    if lg == "EPL":
        r.to_csv(HERE + "out/mine_EPL_withhist.csv", index=False)

say("\n== A2. their published current-club ratings (ratings_vs_league_mean.csv; page-shaped)")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "out") + "/"
rv = pd.read_csv(R + "ratings_vs_league_mean.csv")
say("  columns: " + ", ".join(rv.columns))
rr = pd.read_csv(R + "ratings_last_refit_raw.csv")
say("  raw columns: " + ", ".join(rr.columns))

say("\n== B. EPL sensitivity (model c only unless noted; test seasons 2016-17..2025-26)")
for kp in (1, 4, 8, 16, 64, 10000):
    r, _ = W.run("EPL", variants=("c",), kappa_override=kp)
    summ(r, "c", f"EPL c kappa={kp}")
for hl in (365, 548):
    r, _ = W.run("EPL", variants=("c",), hl_override=hl)
    summ(r, "c", f"EPL c kappa=8 half-life {hl} (post hoc)")
r, _ = W.run("EPL", variants=("c",))
for ex in ("2023-24",):
    summ(r[r.season != ex], "c", f"EPL c excluding {ex}")
say("\n== C. MLS sensitivity")
for kp in (1, 2, 8, 10000):
    r, _ = W.run("MLS", variants=("c",), kappa_override=kp)
    summ(r, "c", f"MLS c kappa={kp}")
r, _ = W.run("MLS", variants=("c",), hl_override=180)
summ(r, "c", "MLS c kappa=2 half-life 180 (post hoc)")
open(HERE + "out/diag.txt", "w").write("\n".join(L) + "\n")
