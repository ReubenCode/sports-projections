"""Column-wise diff: my independent frame vs dplus.py's frame() path (functions imported; no mode run, nothing written)."""
import sys, json, os
import numpy as np, pandas as pd
sys.argv_ = sys.argv
STUDY = sys.argv[1]
sys.path.insert(0, STUDY)
import dplus as X
fr = json.load(open(os.path.join(STUDY, "frozen/frozen_dplus.json")))
df, unm, rows, nred = X.load_classes(2014, 2019)
df = X.add_outcomes(df, rows)
F = X.frame(df, rows, fr, X.backtest_rating(X.TEST), label_map={})
pr = X.frozen_preds(F, fr["models"])
print("their frame", len(F), "unmapped pre-draft labels", unm, "redrafted", nred)
M = pd.read_pickle("audit_frame.pkl").set_index("pid")
F = F.set_index("pid")
assert set(F.index) == set(M.index), "different players"
M = M.loc[F.index]
pairs = [("gp7", "gp7"), ("gp5", "gp5"), ("nhl_gp_dp1", "nhl_dp1"), ("nhl_gp_dp2", "nhl_dp2"), ("dp1_raw", "dp1_raw"),
         ("dp2_raw", "dp2_raw"), ("dp1_noage_raw", "dp1_noage_raw"), ("dp1_f", "dp1_f"), ("dp2_f", "dp2_f"),
         ("prod", "prod"), ("prod_d1_f", "prod_d1_f"), ("d1_missing", "d1_missing"), ("age_in_class", "age_in_class"),
         ("overage_years", "overage_years"), ("h1_rating", "h1_rating"), ("log_pick", "log_pick"), ("reg", "reg"), ("y5", "y5")]
for a, b in pairs:
    x, y = F[a].astype(float).values, M[b].astype(float).values
    both_nan = np.isnan(x) & np.isnan(y)
    diff = np.nanmax(np.abs(np.where(both_nan, 0, x - y)))
    print(f"{a:15s} max abs diff {diff:.2e}  nan mismatch {int((np.isnan(x) != np.isnan(y)).sum())}")
# rebuilt-rating rows (secondary) for D and F
for g in "FD":
    d = F[(F.pos == g) & (F.nhl_gp_dp1 <= 9)]
    for y in ("reg", "y5"):
        p0 = X.S.logit_apply(fr["models"][f"{g}_{y}"]["m0_rb"], d); p1 = X.S.logit_apply(fr["models"][f"{g}_{y}"]["m1_rb"], d)
        print(g, y, "rebuilt-rating M1 vs M0 AUC gain", round(X.DD.auc(d[y].values, p1) - X.DD.auc(d[y].values, p0), 4))
