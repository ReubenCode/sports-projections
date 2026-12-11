"""Audit: metrics from my own predictions + side-by-side with the study's predictions (cache/preds_test.csv.gz)."""
import os
import sys
import numpy as np, pandas as pd
SCR = os.environ.get("AUD_OUT", "/tmp/audit_scratch")
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v1", "cache")
P = pd.read_pickle(f"{SCR}/audit_preds_EPL_MLS_LaLiga_Bundesliga_SerieA_Ligue1.pkl")
T = pd.read_csv(f"{C}/preds_test.csv.gz", dtype={"season": str}, parse_dates=["date"])
BANDS = [0, .1, .2, .3, .4, .5, .6, .7, .8, 1.0001]


def ll(p3, o):
    return -np.log(np.clip(p3[np.arange(len(o)), o], 1e-15, None))


def boot(d, cl, B=2000, seed=1):
    u, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, d, len(u)); c = np.bincount(inv, None, len(u))
    r = np.random.default_rng(seed).integers(0, len(u), (B, len(u)))
    m = s[r].sum(1) / c[r].sum(1)
    return np.percentile(m, [2.5, 97.5])


def bands(p, y):
    rows, ok = [], True
    for lo, hi in zip(BANDS[:-1], BANDS[1:]):
        m = (p >= lo) & (p < hi)
        n = m.sum()
        if not n:
            continue
        pm, ob = p[m].mean(), y[m].mean()
        tol = max(.03, 2 * np.sqrt(pm * (1 - pm) / n))
        j = n >= 100
        if j and abs(ob - pm) > tol:
            ok = False
        rows.append((f"{lo:.1f}", n, pm, ob, j and abs(ob - pm) > tol))
    return rows, ok


def trip(d, k):
    return d[[f"{k}_pH", f"{k}_pD", f"{k}_pA"]].to_numpy()


out = []
for lg in ["EPL", "MLS", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]:
    d = P[P.league == lg].reset_index(drop=True)
    o = d.out.to_numpy()
    cl = d.wk.to_numpy()
    out.append(f"=== {lg} n={len(d)}")
    lls = {}
    for k in ["a", "b", "c"] + (["d"] if lg == "MLS" else []):
        p3 = trip(d, k)
        assert not np.isnan(p3).any(), (lg, k)
        lls[k] = ll(p3, o)
        br = ((p3 - np.eye(3)[o]) ** 2).sum(1).mean()
        line = f" {k} LL {lls[k].mean():.4f} Brier {br:.4f}"
        if k != "a":
            dd = lls["a"] - lls[k]
            ci = boot(dd, cl)
            line += f" dLL {dd.mean():+.4f} [{ci[0]:+.4f},{ci[1]:+.4f}]"
        pP = np.concatenate([p3[:, 0], p3[:, 1], p3[:, 2]])
        yY = np.concatenate([o == 0, o == 1, o == 2]).astype(float)
        rows, ok = bands(pP, yY)
        line += f" bands {'ok' if ok else 'FAIL'} draw {p3[:, 1].mean():.3f}/{(o == 1).mean():.3f}"
        if k != "b":
            y3 = ((d.hg + d.ag) >= 3).to_numpy().astype(float)
            q = d[f"{k}_o3"].to_numpy()
            r3, ok3 = bands(q, y3)
            line += f" 3+ {q.mean():.3f}/{y3.mean():.3f} bands {'ok' if ok3 else 'FAIL'} mean {'ok' if abs(q.mean() - y3.mean()) <= .02 else 'FAIL'}"
            line += f" MAE {(np.abs(d[k + '_eh'] - d.hg) + np.abs(d[k + '_ea'] - d.ag)).mean() / 2:.3f}"
        out.append(line)
        if lg == "EPL" and k in ("b", "c"):
            out.append("   1X2 bands (lo, n, pred, obs, FAIL?): " + "; ".join(f"{r[0]} n{r[1]} {r[2]:.3f}/{r[3]:.3f}{' FAIL' if r[4] else ''}" for r in rows))
            if k == "c":
                out.append("   3+ bands: " + "; ".join(f"{r[0]} n{r[1]} {r[2]:.3f}/{r[3]:.3f}{' FAIL' if r[4] else ''}" for r in r3))
        if lg == "MLS" and k == "c":
            out.append("   3+ bands: " + "; ".join(f"{r[0]} n{r[1]} {r[2]:.3f}/{r[3]:.3f}{' FAIL' if r[4] else ''}" for r in r3))
    for x, y in (("b", "c"), ("c", "d")):
        if x in lls and y in lls:
            dd = lls[x] - lls[y]
            ci = boot(dd, cl)
            out.append(f" LL({x})-LL({y}) {dd.mean():+.4f} [{ci[0]:+.4f},{ci[1]:+.4f}]")
    # side by side with the study's predictions
    t = T[T.league == lg].reset_index(drop=True)
    assert len(t) == len(d) and (t.home.values == d.home.values).all() and (t.date.values == d.date.values).all()
    for k in ["a", "b", "c"]:
        dm = np.abs(trip(d, k) - trip(t.rename(columns={}), k)).max(1)
        out.append(f" max |my p - their p| model {k}: mean {dm.mean():.5f} max {dm.max():.4f}; their LL {ll(trip(t, k), o).mean():.4f}")
    out.append(f" 3+ c: mine {d.c_o3.mean():.4f} theirs {t.c_pO.mean():.4f}")
print("\n".join(out))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "metrics.txt"), "w").write("\n".join(out) + "\n")
