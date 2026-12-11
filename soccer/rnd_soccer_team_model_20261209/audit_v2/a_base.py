"""Own baseline (window outcome shares, unweighted, 1095 d before the week's Monday) and gain of (c) over it, with CI."""
import os
import numpy as np, pandas as pd
HERE = __file__.rsplit("/", 1)[0] + "/"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "cache") + "/"
L = []
for lg in ("EPL", "MLS"):
    m = pd.read_csv(CACHE + "matches.csv.gz", parse_dates=["date"], dtype={"season": str})
    m = m[m.league == lg]
    if lg == "MLS": m = m[m.season >= "2013"]
    m = m.sort_values(["date", "home"], kind="stable").reset_index(drop=True)
    mine = pd.read_csv(HERE + f"out/mine_{lg}.csv", parse_dates=["date"], dtype={"season": str})
    mine = mine[mine.season != "2026-27"].copy()
    mine["wk"] = (mine.date - pd.to_timedelta(mine.date.dt.weekday, unit="D")).dt.normalize()
    out = np.where(m.hg > m.ag, 0, np.where(m.hg == m.ag, 1, 2))
    sh = {}
    for wk in mine.wk.unique():
        tr = (m.date < wk) & (m.date >= wk - pd.Timedelta(days=1095))
        sh[wk] = np.bincount(out[tr.values], minlength=3) / tr.sum()
    mine["o"] = np.where(mine.hg > mine.ag, 0, np.where(mine.hg == mine.ag, 1, 2))
    pb = np.array([sh[w][o] for w, o in zip(mine.wk, mine.o)])
    lb = -np.log(pb)
    lc = -np.log(np.where(mine.o == 0, mine.c_pH, np.where(mine.o == 1, mine.c_pD, mine.c_pA)))
    la = -np.log(np.where(mine.o == 0, mine.a_pH, np.where(mine.o == 1, mine.a_pD, mine.a_pA)))
    u, inv = np.unique(mine.wk.values, return_inverse=True)
    def ci(x):
        s = np.bincount(inv, x, len(u)); c = np.bincount(inv, None, len(u))
        dr = np.random.default_rng(1).integers(0, len(u), (2000, len(u)))
        r = s[dr].sum(1) / c[dr].sum(1)
        return np.percentile(r, [2.5, 97.5])
    for tag, x in (("baseline minus (c)", lb - lc), ("baseline minus v1 (a)", lb - la)):
        lo, hi = ci(x)
        L.append(f"{lg}: LL {tag}: {x.mean():+.4f} [{lo:+.4f},{hi:+.4f}]  (baseline LL {lb.mean():.4f}, c {lc.mean():.4f}, a {la.mean():.4f})")
print("\n".join(L)); open(HERE + "out/base.txt", "w").write("\n".join(L) + "\n")
