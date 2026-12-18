"""Scratch (reviewer): exercise dplus.py's never-run TEST code path (frame with rb=None, frozen_preds, remap_post_rows with a
non-empty map, report with 6 classes) on DEV classes 2005-2013 only, using the committed frozen JSON. No 2014+ page opened."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
import dplus as X
L, S, DD = X.L, X.S, X.DD
fr = json.load(open(X.FROZEN_JSON))
dev = range(2005, 2014)
df, unm, rows, nred = X.load_classes(2005, 2013)
df = X.add_outcomes(df, rows)
bt = X.backtest_rating(dev)
F = X.frame(df, rows, fr, bt)                        # rb=None -> frozen rebuilt ridge (test path)
print("rows", len(F), "h1_rb null", int(F.h1_rb.isna().sum()))
ins = S.h1_predict(fr["rebuilt_h1"], S.build_features(df, fr["factors"], fr["feature_stats"])[0])
print("h1_rb equals in-sample frozen ridge:", np.allclose(F.h1_rb.values, ins.loc[F.index].values))
pr = X.frozen_preds(F, fr["models"])
# frozen M1 in-sample on dev must equal a refit-free logit_apply of the same JSON model
d, _ = X.pops(F, "F")
print("frozen_preds m1 F reg equals logit_apply:", np.allclose(pr[("F", "reg", "m1")].values, S.logit_apply(fr["models"]["F_reg"]["m1"], d)))
# report on a 6-class subset with the test guard (5 of 6), frozen (in-sample) predictions: crash check only
F6 = F[F.year >= 2008]
pr6 = {k: v.loc[v.index.intersection(F6.index)] for k, v in pr.items()}
out, res = X.report(F6, pr6, fr, range(2008, 2014), X.MIN_POS, "dev 6-class crash check")
print("report ok; F_reg call (in-sample, meaningless):", res["F_reg"]["call"], res["F_reg"]["n_classes"], "classes")
json.dumps(res, default=float); print("res json ok")
# remap_post_rows with a non-empty map: take dev unmapped D+1/D+2 labels
ls = X.label_scan(2005, 2013, fr["factors"]["fac"], fr["factors"]["node"])
labs = [x[2:].split(":")[0] for x in ls if x.startswith("- ")][:6]
print("dev unmapped labels (first):", labs)
lab = labs[0]
lm = {lab: "OHL"}
F2 = X.frame(df, rows, fr, bt, label_map=lm)
ch = (F2.dp1_raw.fillna(-9) != F.dp1_raw.fillna(-9)) | (F2.dp2_raw.fillna(-9) != F.dp2_raw.fillna(-9))
print(f"map {lab}->OHL: players whose D+1/D+2 line changed: {int(ch.sum())}; D+1 missing before/after "
      f"{int(F.dp1_missing.sum())}/{int(F2.dp1_missing.sum())}")
# rows outside D+1/D+2 untouched?
rr = X.remap_post_rows(F, rows, lm)
bad = sum(1 for p in F.itertuples() for a, b in zip(rows[p.pid], rr[p.pid]) if a != b and a["season"] not in (p.year, p.year + 1))
print("rows changed outside D+1/D+2:", bad, "; original rows mutated:", any(s.get("group") == "OHL" and s["abbrev"] == lab for r in rows.values() for s in r))
try:
    X.frame(df, rows, fr, bt, label_map={lab: "NoSuchGroup"})
except SystemExit as e:
    print("bad group refused:", e)
