"""Total-goals LL gains with CI, style-direction test (kappa 8 vs perfect mirror), mirror stats on the published ratings."""
import os
import sys, pickle
import numpy as np
import pandas as pd
from scipy.special import gammaln
HERE = __file__.rsplit("/", 1)[0] + "/"
sys.path.insert(0, HERE)
import a_walk as W
L = []
def say(s):
    print(s, flush=True); L.append(s)

def boot_mean(d, x, B=2000, seed=1):
    wk = (d.date - pd.to_timedelta(d.date.dt.weekday, unit="D")).dt.normalize()
    u, inv = np.unique(wk.values, return_inverse=True)
    sums = np.bincount(inv, np.asarray(x, float), len(u)); cnt = np.bincount(inv, None, len(u))
    rng = np.random.default_rng(seed)
    dr = rng.integers(0, len(u), (B, len(u)))
    m = sums[dr].sum(1) / cnt[dr].sum(1)
    return np.percentile(m, [2.5, 97.5])

def pll(d, v):
    e1, e2 = d[f"{v}_eh"].values, d[f"{v}_ea"].values
    return (d.hg.values * np.log(e1) - e1 - gammaln(d.hg.values + 1)) + (d.ag.values * np.log(e2) - e2 - gammaln(d.ag.values + 1))

for lg in ("EPL", "MLS"):
    m = pd.read_csv(HERE + f"out/mine_{lg}.csv", parse_dates=["date"], dtype={"season": str})
    t = m[m.season != "2026-27"]
    for v in ("b", "c"):
        dd = t.a_tll.values - t[f"{v}_tll"].values
        lo, hi = boot_mean(t, dd)
        say(f"{lg}: total-goals LL gain of ({v}) over v1 (a) {dd.mean():+.4f} [{lo:+.4f},{hi:+.4f}]   (mean total-goals LL a {t.a_tll.mean():.4f}, {v} {t[f'{v}_tll'].mean():.4f})")
    for kp in (10000,):
        r, _ = W.run(lg, variants=("c",), kappa_override=kp)
        r = r[r.season != "2026-27"]
        dm = pll(t, "c") - pll(r, "c")
        lo, hi = boot_mean(t, dm)
        say(f"{lg}: team-score Poisson LL, (c) tuned kappa minus (c) kappa=10000 (pure mirror image att=-def): {dm.mean():+.5f} per match [{lo:+.5f},{hi:+.5f}]  (positive = the att+def 'style' direction helps)")
        l1 = -np.log(np.where(t.hg > t.ag, t.c_pH, np.where(t.hg == t.ag, t.c_pD, t.c_pA)))
        l2 = -np.log(np.where(r.hg > r.ag, r.c_pH, np.where(r.hg == r.ag, r.c_pD, r.c_pA)))
        dl = np.asarray(l2) - np.asarray(l1)
        lo, hi = boot_mean(t, dl)
        say(f"{lg}: 1X2 LL, mirror-only minus tuned (c): {dl.mean():+.5f} [{lo:+.5f},{hi:+.5f}]  (positive = mirror-only worse)")

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "out") + "/"
rv = pd.read_csv(R + "ratings_vs_league_mean.csv")
for (lg, mod), g in rv.groupby(["league", "model"]):
    a, c = g.attack_vs_mean_pct.values, g.concede_vs_mean_pct.values
    say(f"published ratings {lg} {mod} as_of {g.as_of_week.iloc[0]}: {len(g)} clubs; corr(attack%, concede%) {np.corrcoef(a, c)[0,1]:+.3f}; "
        f"sd attack {a.std():.1f}% sd concede {c.std():.1f}%; clubs where attack and concede point the SAME way as strength (att>0 & concede<0 or reverse) {(np.sign(a)!=np.sign(c)).sum()} of {len(g)}; "
        f"corr(attack, -concede) {np.corrcoef(a, -c)[0,1]:+.3f}")
    # ranks: how different is the ranking by attack vs by (-concede)
    ra = pd.Series(a).rank(ascending=False).values; rc = pd.Series(-c).rank(ascending=False).values
    say(f"   rank gap between attack rank and defence rank: mean |gap| {np.abs(ra-rc).mean():.1f}, max {np.abs(ra-rc).max():.0f}; Spearman {pd.Series(a).corr(pd.Series(-c), method='spearman'):+.3f}")
open(HERE + "out/final.txt", "w").write("\n".join(L) + "\n")
