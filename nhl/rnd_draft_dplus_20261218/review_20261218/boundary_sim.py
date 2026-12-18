"""Reviewer check 12/18 (DEV classes 2005-2013 only). Usage: python boundary_sim.py <study folder> real,0.45,1.0 300.
Power + interval coverage for rule A + guard, forwards gp7, with a boundary null (expected AUC gain about 0).
Truth logit = (1-lam)*logit(M0_loco) + lam*logit(M1_loco); "real" = real dev outcomes. Same draw scheme as dev_dplus.main()."""
import os, sys
import numpy as np, pandas as pd
from scipy.stats import t as tdist
sys.path.insert(0, sys.argv[1])
import dev_dplus as DD
S = DD.S
df, rows, _ = DD.load_dev()
fz = S.fit_frozen_factors(df, rows)
F, stats = S.build_features(df, fz)
bt = pd.read_csv(os.path.join(DD.S1, "dev", "backtest_ratings_2005_2019.csv"))
bt = bt[bt.year <= DD.DEV_LAST][["pid", "pred_log_pick"]].rename(columns={"pred_log_pick": "h1_rating"})
F = F.merge(bt, on="pid", how="left").set_index(F.index)
F = F[F.rated & F.h1_rating.notna()].copy()
F = DD.post_draft(F, rows, fz)
F = DD.impute_dp(F, pd.Series(True, index=F.index))
d = F[(F.pos == "F") & (F.nhl_gp_dp1 <= DD.NHL_D1_MAX)].copy()
p = {k: pd.Series(np.nan, index=d.index) for k in ("m0", "m1")}
for c in range(2005, 2014):
    tr, te = d[d.year != c], d[d.year == c]
    for k, cols in (("m0", DD.M0), ("m1", DD.M1)):
        p[k].loc[te.index] = S.logit_apply(S.fit_logit(tr, cols, "reg"), te)
p0, p1 = p["m0"].values, p["m1"].values
print("check AUC gain", DD.gains(d.reg.values, p0, p1))
lg = lambda x: np.log(x / (1 - x))
cls = sorted(d.year.unique()); idx = {c: np.where(d.year.values == c)[0] for c in cls}
rng = np.random.default_rng(7)
for lam in [(float(x) if x != "real" else x) for x in sys.argv[2].split(",")]:
    pt = None if lam == "real" else 1 / (1 + np.exp(-((1 - lam) * lg(p0) + lam * lg(p1))))
    res = []
    for _ in range(int(sys.argv[3])):
        draw = rng.choice(cls, 6)
        s = np.concatenate([idx[c] for c in draw])
        sub = pd.DataFrame({"year": np.concatenate([[i] * len(idx[c]) for i, c in enumerate(draw)])})
        y = d.reg.values[s] if lam == "real" else (rng.random(len(s)) < pt[s]).astype(int)
        ci_a, _ = DD.cluster_boot(sub.assign(reg=y), p0[s], p1[s], "reg", n=200, seed=int(rng.integers(1e9)))
        a, l_ = DD.gains(y, p0[s], p1[s])
        st = np.cumsum([0] + [len(idx[c]) for c in draw])
        cg = [DD.auc(y[st[i]:st[i+1]], p1[s][st[i]:st[i+1]]) - DD.auc(y[st[i]:st[i+1]], p0[s][st[i]:st[i+1]]) for i in range(6)]
        k = sum(1 for v in cg if v > 0)
        v = np.array([x for x in cg if not np.isnan(x)])
        h = tdist.ppf(.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
        call = "PASS" if (ci_a[0] > 0 and l_ > 0 and k >= 5) else ("FAIL" if ci_a[1] < 0.010 else "INC")
        res.append((a, ci_a[0], ci_a[1], v.mean() - h, v.mean() + h, call, l_, k))
    r = pd.DataFrame(res, columns=["a", "lo", "hi", "tlo", "thi", "call", "l", "k"])
    # 'true' gain under this truth: mean realized gain over many large draws
    big = [DD.gains(d.reg.values, p0, p1)[0]] if lam == "real" else [DD.gains((rng.random(len(d)) < pt).astype(int), p0, p1)[0] for _ in range(200)]
    tg = float(np.mean(big))
    print(f"lam {lam}: true AUC gain ~{tg:+.4f}; PASS {np.mean(r.call=='PASS'):.3f} FAIL {np.mean(r.call=='FAIL'):.3f} "
          f"INC {np.mean(r.call=='INC'):.3f}; cluster CI covers truth {np.mean((r.lo<=tg)&(tg<=r.hi)):.3f}; "
          f"t-int covers {np.mean((r.tlo<=tg)&(tg<=r.thi)):.3f}; cluster lo>0 {np.mean(r.lo>0):.3f}; t lo>0 {np.mean(r.tlo>0):.3f}; "
          f"mean width cluster {np.mean(r.hi-r.lo):.4f} t {np.mean(r.thi-r.tlo):.4f}", flush=True)
    print(f"   rule A+guard AND t-interval lower > 0: PASS {np.mean((r.call=='PASS') & (r.tlo>0)):.3f}", flush=True)
