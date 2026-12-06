"""Exploratory follow-ups on the test rows (out/test_rows.csv from run_study.py). Not preregistered; nothing here picks a model.
- where the gains come from: prior MLB playing time (5/4/3-weighted PA) and target PA >= 300, with player-bootstrap CIs
- per-season bias (level) vs ranking
- Marcel PA forecast scored on every projected player (absent = 0 PA)"""
import os
import numpy as np
import pandas as pd
from marcel_lib import Data, TEST, W

HERE = os.path.dirname(os.path.abspath(__file__))
R = pd.read_csv(os.path.join(HERE, "out", "test_rows.csv"))
data = Data()

# prior weighted MLB PA per (season, player)
wpa = []
for t in TEST:
    H = data.history(t)
    wpa.append(pd.DataFrame({"season": t, "player_id": H["ids"], "wpa": (W[None, :] * H["P"]).sum(1), "pa1": H["P"][:, 0]}))
R = R.merge(pd.concat(wpa), on=["season", "player_id"], how="left")
M = {k: g.reset_index(drop=True) for k, g in R.groupby("method")}
rng = np.random.default_rng(7)


def boot(dc, db, s, n=2000):
    players = np.sort(dc.player_id.unique()); pidx = {p: i for i, p in enumerate(players)}
    ix = dc.player_id.map(pidx).values
    a = np.bincount(ix, dc.pa * (dc["p_" + s] - dc["a_" + s]) ** 2, len(players))
    b = np.bincount(ix, db.pa * (db["p_" + s] - db["a_" + s]) ** 2, len(players))
    w = np.bincount(ix, dc.pa, len(players))
    cnt = rng.multinomial(len(players), np.full(len(players), 1 / len(players)), size=n)
    d = 100 * (np.sqrt((cnt @ a) / (cnt @ w)) / np.sqrt((cnt @ b) / (cnt @ w)) - 1)
    return 100 * (np.sqrt(a.sum() / b.sum()) - 1), np.percentile(d, 2.5), np.percentile(d, 97.5)


def rmse(d, s):
    return np.sqrt((d.pa * (d["p_" + s] - d["a_" + s]) ** 2).sum() / d.pa.sum())


print("=== wOBA RMSE change vs Marcel by prior MLB playing time (5/4/3-weighted PA; 7,200 = three 600-PA seasons) ===")
bands = [(0, 1500, "light (<1,500 wPA, ~<1 full season)"), (1500, 4500, "middle (1,500-4,500)"), (4500, 1e9, "regulars (4,500+ wPA)")]
for lo, hi, lab in bands:
    sel = lambda d: d[(d.wpa >= lo) & (d.wpa < hi)]
    m = sel(M["marcel"])
    print("\n%s: n=%d rows, %d target PA, Marcel RMSE %.4f bias %+.4f" % (lab, len(m), m.pa.sum(), rmse(m, "woba"),
          (m.pa * (m.p_woba - m.a_woba)).sum() / m.pa.sum()))
    for k in ["a_statcast", "b_compK", "c_era", "d_aging", "e_milb", "combined", "combined_greedy"]:
        c = sel(M[k])
        p, l, h = boot(c, m, "woba")
        print("   %-16s %+6.2f%% [%+.2f, %+.2f]  bias %+.4f" % (k, p, l, h, (c.pa * (c.p_woba - c.a_woba)).sum() / c.pa.sum()))

print("\n=== Target-season PA >= 300 (the regulars a fan looks at), RMSE change vs Marcel [95% CI] ===")
for s in ["woba", "obp", "hr", "so"]:
    m = M["marcel"][M["marcel"].pa >= 300]
    print(" %s (n=%d, Marcel %.4f)" % (s, len(m), rmse(m, s)) + "".join(
        "  %s %+.1f%% [%+.1f, %+.1f]" % ((k,) + boot(M[k][M[k].pa >= 300], m, s)) for k in ["a_statcast", "d_aging", "e_milb", "combined", "combined_greedy"]))

print("\n=== Per-season wOBA bias (projection - actual, PA-weighted) ===")
for k in ["marcel", "last", "a_statcast", "d_aging", "e_milb", "combined", "combined_greedy"]:
    d = M[k]
    print("  %-16s " % k + "  ".join("%d %+.4f" % (t, (g.pa * (g.p_woba - g.a_woba)).sum() / g.pa.sum()) for t, g in d.groupby("season")))
lw = {t: (lambda g: (g.pa * g.a_woba).sum() / g.pa.sum())(M["marcel"][M["marcel"].season == t]) for t in TEST}
print("  graded hitters' actual wOBA (fixed weights):", {t: round(v, 4) for t, v in lw.items()})

print("\n=== Marcel PA forecast on EVERY projected non-pitcher (no target-season row = 0 PA) ===")
for t in TEST:
    H = data.history(t)
    d = data._mlb_idx[t]
    act = pd.Series(H["ids"]).map(d.pa).fillna(0).values
    P = H["P"]
    f = 0.5 * P[:, 0] + 0.1 * P[:, 1] + 200
    print("  %d n=%d  MAE Marcel %.0f | last-season PA %.0f | bias Marcel %+.0f | share with 0 PA %.0f%%" %
          (t, len(act), np.abs(f - act).mean(), np.abs(P[:, 0] - act).mean(), (f - act).mean(), 100 * (act == 0).mean()))
    big = P[:, 0] >= 400
    print("       regulars (400+ PA last season, n=%d): MAE Marcel %.0f | last-season PA %.0f | bias Marcel %+.0f" %
          (big.sum(), np.abs(f - act)[big].mean(), np.abs(P[:, 0] - act)[big].mean(), (f - act)[big].mean()))
