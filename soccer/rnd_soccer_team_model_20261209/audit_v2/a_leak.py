"""Permutation leak test (as in the v1 audit): permute every result dated on/after CUT among those rows, rerun, and check
that predictions for every week whose Monday is on/before CUT are bit-identical while later predictions move.
Runs the auditor's code and, unchanged and imported read-only, the study's models.py."""
import os
import sys
import numpy as np
import pandas as pd
HERE = __file__.rsplit("/", 1)[0] + "/"
sys.path.insert(0, HERE)
import a_walk as W
STUDY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2")
sys.path.insert(0, STUDY)
import models as M  # study code, not edited

L = []
def say(s):
    print(s, flush=True); L.append(s)

CUT = {"EPL": "2022-01-15", "MLS": "2022-07-09"}
for lg in ("EPL", "MLS"):
    base, _ = W.run(lg)
    perm, _ = W.run(lg, permute_from=CUT[lg], seed=7)
    wk = (base.date - pd.to_timedelta(base.date.dt.weekday, unit="D")).dt.normalize()
    early = (wk <= pd.Timestamp(CUT[lg])).to_numpy()
    cols = [c for c in base.columns if c[:2] in ("a_", "b_", "c_")]
    same = all(np.array_equal(base.loc[early, c].to_numpy(), perm.loc[early, c].to_numpy()) for c in cols)
    maxd = max(np.abs(base.loc[~early, c] - perm.loc[~early, c]).max() for c in cols)
    say(f"{lg} (auditor's code): {early.sum()} predictions in weeks starting on/before {CUT[lg]}: bit-identical across all of a/b/c = {same}; "
        f"{(~early).sum()} later predictions: max change {maxd:.3f}")
    # the study's own code, unchanged, on the same permutation
    df = pd.read_csv(W.CACHE + "matches.csv.gz", parse_dates=["date"], dtype={"season": str})
    df = df[df.league == lg]
    if lg == "MLS":
        df = df[df.season >= "2013"]
    df = df.sort_values(["date", "home"], kind="stable").reset_index(drop=True)
    def go(d):
        Lg = M.League(d)
        hl, sg, kap, tests = W.SET[lg]
        mask = np.isin(Lg.season, tests)
        return Lg, M.walk(Lg, hl, sg, mask, variants=("base", "a", "b", "c"), kappa=kap), mask
    L0, r0, mask = go(df)
    d2 = df.copy()
    idx = np.where((d2.date >= pd.Timestamp(CUT[lg])).to_numpy())[0]
    pi = np.random.default_rng(7).permutation(idx)
    for c in ("hg", "ag"):
        v = d2[c].to_numpy().copy(); v[idx] = v[pi]; d2[c] = v
    L1, r1, _ = go(d2)
    e = (L0.week <= np.datetime64(CUT[lg])) & mask
    ok = all(np.array_equal(r0[v][k][e], r1[v][k][e]) for v in ("base", "a", "b", "c") for k in M.KEYS)
    late = mask & ~(L0.week <= np.datetime64(CUT[lg]))
    ch = max(np.nanmax(np.abs(r0[v]["pH"][late] - r1[v]["pH"][late])) for v in ("a", "b", "c"))
    say(f"{lg} (study's models.py, unchanged): {e.sum()} early predictions bit-identical for base/a/b/c = {ok}; later max change in pH {ch:.3f}")
open(HERE + "out/leak.txt", "w").write("\n".join(L) + "\n")
