"""Replicate the kappa tuning on tuning seasons only (EU 2012-13..2015-16 pooled over 5 leagues; MLS 2015-2018), my code."""
import sys
import numpy as np
HERE = __file__.rsplit("/", 1)[0] + "/"
sys.path.insert(0, HERE)
import a_walk as W

EU = ["EPL", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]
TU_EU = ["2012-13", "2013-14", "2014-15", "2015-16"]
TU_MLS = ["2015", "2016", "2017", "2018"]
GRID = [1, 2, 4, 8, 16, 32, 64]
L = []
def say(s):
    print(s, flush=True); L.append(s)
for g, lgs, ts in (("EU", EU, TU_EU), ("MLS", ["MLS"], TU_MLS)):
    say(f"{g}: tuning seasons {ts}")
    res = {}
    for kp in GRID:
        tl = []; n = 0; ll1 = []
        for lg in lgs:
            r, _ = W.run(lg, variants=("c",), kappa_override=kp, tests_override=ts)
            assert r.date.max() < np.datetime64("2016-07-01" if g == "EU" else "2019-01-01")
            tl.append(r.c_tll.values)
        t = np.concatenate(tl)
        res[kp] = t.mean()
        say(f"  kappa {kp:3d}: n {len(t)} mean total-goals LL {t.mean():.5f}")
    best = min(res.values())
    near = [k for k in GRID if res[k] <= best + 0.0005]
    say(f"  best {min(res, key=res.get)}; within 0.0005: {near}; rule picks {near[0]}")
open(HERE + "out/tune_replication.txt", "w").write("\n".join(L) + "\n")
