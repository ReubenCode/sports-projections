"""Audit: leak test on REAL data. Permute all results (goals + xG) dated on/after a cut T among those rows, rerun the
walk-forward (my code AND the study's models.py, imported read-only) and require identical predictions for every match
whose week starts on/before the cut week. Also confirms the permutation changed later predictions."""
import os, sys
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../v1"))
import a_models as A, a_data
import models as M  # the study's code, not edited

df = a_data.build()
cases = {"EPL": (pd.Timestamp("2022-01-15"), (10, 50, 0.2), (730, 0.4), "2006-07", [f"{y}-{(y + 1) % 100:02d}" for y in range(2016, 2026)]),
         "MLS": (pd.Timestamp("2022-07-09"), (10, 50, 0.4), (365, 0.2), "2014", [str(y) for y in range(2019, 2027)])}
lines = []
for lg, (T, (K, H, r), (hl, sg), of, ts) in cases.items():
    d0 = df[df.league == lg].copy()
    d1 = d0.copy()
    m = d1.date >= T
    rng = np.random.default_rng(5)
    perm = rng.permutation(m.sum())
    for c in ["hg", "ag", "hxg", "axg"]:
        v = d1.loc[m, c].to_numpy()
        d1.loc[m, c] = v[perm]
    res = {}
    for tag, d in (("orig", d0), ("perm", d1)):
        L = A.Lg(d)
        msk = np.isin(L.season, ts)
        Pe = A.elo(L, K, H, r, of)
        P, O3, EH, EA, B = A.dc_walk(L, hl, sg, msk)
        L2 = M.League(d)
        _, eH, eD, eA = M.elo_walk(L2, K, H, r, of)
        R2 = M.dc_walk(L2, hl, sg, msk, variants=("a", "c"))
        res[tag] = (L, Pe, P, O3, B, eH, R2["c"]["pH"], R2["c"]["pO"], R2["a"]["pH"])
    L = res["orig"][0]
    wk_cut = np.datetime64(str((T - pd.to_timedelta(T.weekday(), unit="D")).date()))
    before = np.isin(L.season, ts) & (L.wk < wk_cut)
    after = np.isin(L.season, ts) & (L.wk > wk_cut)
    nb, na = before.sum(), after.sum()
    o, p = res["orig"], res["perm"]
    chk = {"mine Elo": (o[1], p[1]), "mine DC": (o[2], p[2]), "mine DC 3+": (o[3], p[3]), "mine base": (o[4], p[4]),
           "study Elo pH": (o[5], p[5]), "study DC pH": (o[6], p[6]), "study DC pO": (o[7], p[7]), "study base pH": (o[8], p[8])}
    lines.append(f"{lg}: cut {T.date()} (week of {wk_cut}); {nb} scored matches in earlier weeks, {na} in later weeks")
    for k, (x, y) in chk.items():
        x = np.asarray(x); y = np.asarray(y)
        same = np.array_equal(x[before], y[before], equal_nan=True) if x.ndim == 1 else np.array_equal(x[before], y[before], equal_nan=True)
        diff_after = np.nanmax(np.abs(x[after] - y[after]))
        lines.append(f"   {k:14s}: earlier predictions bit-identical {same}; max change in later predictions {diff_after:.4f}")
print("\n".join(lines))
open(os.path.join(HERE, "out/leak_real.txt"), "w").write("\n".join(lines) + "\n")
