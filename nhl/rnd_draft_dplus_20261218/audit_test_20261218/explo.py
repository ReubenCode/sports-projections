import json, gzip, os, numpy as np, pandas as pd, sys, math
from datetime import date
from scipy.stats import rankdata
fr = json.load(open(sys.argv[1]))
F = pd.read_pickle("audit_frame.pkl")
def predict(m, d):
    X = (d[m["cols"]].astype(float).values - np.array(m["mu"])) / np.array(m["sd"]); return 1/(1+np.exp(-(m["intercept"] + X @ np.array(m["coef"]))))
def auc(y, p):
    y=np.asarray(y); n1=y.sum(); n0=len(y)-n1; r=rankdata(p); return (r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)
d = F[(F.pos=="F") & (F.nhl_dp1<=9)]
for drop in (None, 2018):
    s = d if drop is None else d[d.year != drop]
    M = fr["models"]["F_reg"]
    print("F reg, drop", drop, "n", len(s), "AUC gain", round(auc(s.reg, predict(M["m1"], s)) - auc(s.reg, predict(M["m0"], s)), 4))
s = d[d.year == 2018]; M = fr["models"]["F_reg"]
print("2018 F: AUC M0", round(auc(s.reg, predict(M["m0"], s)),3), "M1", round(auc(s.reg, predict(M["m1"], s)),3), "slot", round(auc(s.reg, predict(M["slot"], s)),3))
# FCHL sensitivity: Pilon's D+1 at the 'NA minor pro/senior' factor
fac = fr["factors"]["fac"]; node = fr["factors"]["node"]
f = fac.get(node.get("NA minor pro/senior")) or fac.get("fam:NA pro (AHL/minor)")
print("NA minor pro/senior factor", f)
dd = F[(F.pos=="D") & (F.nhl_dp1<=9)].copy()
i = dd.index[dd.name=="Ryan Pilon"][0]
pg = json.load(gzip.open(os.path.expanduser(f"~/rnd_data_backup/nhl_draft_20261217/cache/landing/{dd.loc[i,'pid']}.json.gz")))
r = [x for x in pg["seasonTotals"] if x["gameTypeId"]==2 and x["season"]==20152016][0]
print("Pilon D+1 raw", r["leagueAbbrev"], r["gamesPlayed"], r["goals"], r["assists"])
M = fr["models"]["D_reg"]
base = auc(dd.reg, predict(M["m1"], dd)) - auc(dd.reg, predict(M["m0"], dd))
dd.loc[i, "dp1_raw"] = math.log1p(82*(r["goals"]+r["assists"])*f/r["gamesPlayed"]/ (1.2197919091066407*1.1475239857000799))
dd.loc[i, "dp1_f"] = dd.loc[i, "dp1_raw"]; dd.loc[i, "dp1_missing"] = 0
alt = auc(dd.reg, predict(M["m1"], dd)) - auc(dd.reg, predict(M["m0"], dd))
print("D reg gain base", round(base,5), "with FCHL at minor-pro/senior factor", round(alt,5))
