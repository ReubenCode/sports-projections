"""Auditor's metrics from my own predictions (out/mine_*.csv). Own implementation of the PREREG items."""
import os
import sys, math
import numpy as np
import pandas as pd

HERE = __file__.rsplit("/", 1)[0] + "/"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "cache") + "/"
FRESH = "2026-27"


def ols(x, y):
    xm = x - x.mean()
    return float((xm * (y - y.mean())).sum() / (xm * xm).sum())


def boot(df, f, B=1000, seed=1):
    wk = (df.date - pd.to_timedelta(df.date.dt.weekday, unit="D")).dt.normalize()
    u, inv = np.unique(wk.values, return_inverse=True)
    members = [np.where(inv == i)[0] for i in range(len(u))]
    rng = np.random.default_rng(seed)
    r = []
    for _ in range(B):
        d = rng.integers(0, len(u), len(u))
        r.append(f(df.iloc[np.concatenate([members[j] for j in d])]))
    return np.percentile(r, [2.5, 97.5])


def ll(d, v):
    p = np.where(d.out == 0, d[f"{v}_pH"], np.where(d.out == 1, d[f"{v}_pD"], d[f"{v}_pA"]))
    return -np.log(np.maximum(p, 1e-15))


BANDS = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001]
GB = [0, .8, 1.0, 1.2, 1.4, 1.6, 1.9, 2.3, 99]


def report(lg, d, v, ref_ll, lines):
    d = d.copy()
    y3 = ((d.hg + d.ag) >= 3).astype(float)
    p3 = d[f"{v}_p3"]
    ok = True
    lines.append(f"  [{lg} {v}] n={len(d)}  3+ pred {p3.mean():.4f} obs {y3.mean():.4f}  (mean rule |diff|<=0.02: {abs(p3.mean()-y3.mean())<=0.02})")
    for lo, hi in zip(BANDS[:-1], BANDS[1:]):
        m = (p3 >= lo) & (p3 < hi)
        n = int(m.sum())
        if n == 0:
            continue
        pm, ob = p3[m].mean(), y3[m].mean()
        tol = max(0.03, 2 * math.sqrt(pm * (1 - pm) / n))
        j = n >= 100
        pas = abs(ob - pm) <= tol
        if j and not pas:
            ok = False
        lines.append(f"     band {lo:.1f}-{min(hi,1):.1f} n={n:5d} pred {pm:.4f} obs {ob:.4f} diff {ob-pm:+.4f} tol {tol:.4f} {'(not judged)' if not j else ('pass' if pas else 'FAIL')}")
    et = d[f"{v}_eh"] + d[f"{v}_ea"]
    tot = d.hg + d.ag
    sl = ols(et.values, tot.values)
    ci = boot(d.assign(_et=et, _t=tot), lambda z: ols(z._et.values, z._t.values))
    lines.append(f"     totals slope {sl:.3f} CI [{ci[0]:.3f},{ci[1]:.3f}]  proj total {et.mean():.3f} obs {tot.mean():.3f}")
    # per-team
    pred = np.concatenate([d[f"{v}_eh"].values, d[f"{v}_ea"].values])
    act = np.concatenate([d.hg.values, d.ag.values]).astype(float)
    lines.append(f"     home proj {d[f'{v}_eh'].mean():.4f} obs {d.hg.mean():.4f} bias {d[f'{v}_eh'].mean()-d.hg.mean():+.4f} | away proj {d[f'{v}_ea'].mean():.4f} obs {d.ag.mean():.4f} bias {d[f'{v}_ea'].mean()-d.ag.mean():+.4f}")
    tsl = ols(pred, act)
    lines.append(f"     per-team slope {tsl:.3f}")
    row = []
    for lo, hi in zip(GB[:-1], GB[1:]):
        m = (pred >= lo) & (pred < hi)
        n = int(m.sum())
        if n < 2:
            continue
        pm, ob = pred[m].mean(), act[m].mean()
        tol = max(0.10, 2 * act[m].std(ddof=1) / math.sqrt(n))
        row.append(f"{lo:.1f}-{hi if hi<99 else 'up'}: n{n} {pm:.2f}/{ob:.2f} {'ok' if abs(ob-pm)<=tol else 'FAIL'}")
    lines.append("     goal bands " + "; ".join(row))
    # 1X2 ll
    l = ll(d, v)
    lines.append(f"     1X2 LL {l.mean():.4f}")
    if v != "a":
        diff = (l - ref_ll)
        dd = d.assign(_d=np.asarray(diff))
        lo_, hi_ = boot(dd, lambda z: z._d.mean())
        lines.append(f"     LL minus v1(a): {diff.mean():+.4f} [{lo_:+.4f},{hi_:+.4f}]")
    return ok


def main():
    lines = []
    prd = pd.read_csv(CACHE + "preds_test.csv.gz", parse_dates=["date"], dtype={"season": str})
    for lg in ("EPL", "MLS"):
        m = pd.read_csv(HERE + f"out/mine_{lg}.csv", parse_dates=["date"], dtype={"season": str})
        m["out"] = np.where(m.hg > m.ag, 0, np.where(m.hg == m.ag, 1, 2))
        # compare with study preds
        s = prd[prd.league == lg]
        j = m.merge(s, on=["league", "date", "home", "away"], suffixes=("", "_s"))
        lines.append(f"== {lg}: matched {len(j)} of mine {len(m)} / theirs {len(s)}")
        for v in "abc":
            for k in ("pH", "p3", "eh", "ea"):
                dif = (j[f"{v}_{k}"] - j[f"{v}_{k}_s"]).abs()
                lines.append(f"   {v}_{k}: mean abs diff vs study {dif.mean():.2e} max {dif.max():.2e}")
        test = m[m.season != FRESH]
        refl = ll(test, "a")
        for v in "abc":
            report(lg, test, v, refl, lines)
        # 2023-24 / per season
        lines.append("   per-season proj total vs obs total, 3+ pred/obs (model c):")
        for s_, g in m.groupby("season"):
            lines.append(f"     {s_}: n{len(g)} proj {(g.c_eh+g.c_ea).mean():.2f} obs {(g.hg+g.ag).mean():.2f} 3+ {g.c_p3.mean():.3f}/{((g.hg+g.ag)>=3).mean():.3f}")
        if lg == "EPL":
            f = m[m.season == FRESH]
            f = f.assign(out=f.out)
            lines.append(f"   FRESH 2026-27 n={len(f)}: obs total {(f.hg+f.ag).mean():.3f} 3+ obs {((f.hg+f.ag)>=3).mean():.3f}")
            for v in "abc":
                lines.append(f"     {v}: 3+ pred {f[v+'_p3'].mean():.3f} proj total {(f[v+'_eh']+f[v+'_ea']).mean():.3f} home {f[v+'_eh'].mean():.3f}/{f.hg.mean():.3f} away {f[v+'_ea'].mean():.3f}/{f.ag.mean():.3f} 1X2LL {ll(f,v).mean():.4f}")
    open(HERE + "out/metrics.txt", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


main()
