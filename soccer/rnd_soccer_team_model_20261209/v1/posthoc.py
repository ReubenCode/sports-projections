#!/usr/bin/env python3
"""EXPLORATORY (after the one real run; not preregistered): why the Dixon-Coles total-goals numbers miss.
Reads cache/preds_test.csv.gz written by run.py --test. Output: out/posthoc.txt
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
p = pd.read_csv(HERE / "cache" / "preds_test.csv.gz", dtype={"season": str})
L = ["EXPLORATORY: projected total goals vs actual (test seasons)"]
for lg, g in p.groupby("league", sort=False):
    tot = (g.hg + g.ag).mean()
    row = f"{lg:10s} actual goals/game {tot:.3f} | baseline {g.a_eh.mean() + g.a_ea.mean():.3f} | DC(c) {g.c_eh.mean() + g.c_ea.mean():.3f}"
    if "d_eh" in g and g["d_eh"].notna().any():
        row += f" | xG(d) {g.d_eh.mean() + g.d_ea.mean():.3f}"
    # home and away separately
    row += f" || home: actual {g.hg.mean():.3f} c {g.c_eh.mean():.3f}; away: actual {g.ag.mean():.3f} c {g.c_ea.mean():.3f}"
    L.append(row)
    # spread: correlation of projected total with actual total, and slope
    x = (g.c_eh + g.c_ea).to_numpy()
    y = (g.hg + g.ag).to_numpy()
    b = np.polyfit(x, y, 1)
    L.append(f"           c projected-total spread: sd {x.std():.3f}; actual-on-projected slope {b[0]:.2f} (1 = right spread)")
    by = g.assign(t=g.hg + g.ag, pt=g.c_eh + g.c_ea).groupby("season")[["t", "pt"]].mean()
    L.append("           by season actual/projected: " + "  ".join(f"{s} {r.t:.2f}/{r.pt:.2f}" for s, r in by.iterrows()))
(HERE / "out" / "posthoc.txt").write_text("\n".join(L) + "\n")
print("\n".join(L))
