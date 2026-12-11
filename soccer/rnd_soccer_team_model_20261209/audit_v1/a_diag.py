"""Audit diagnostics on my own test predictions: totals (level vs spread, scoring check), newcomers, MLS seasons,
projected-goals calibration (what a page showing 'projected goals' would rest on)."""
import os, sys
import numpy as np, pandas as pd
from scipy.stats import poisson
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.environ.get("AUD_OUT", "/tmp/audit_scratch")
P = pd.read_pickle(f"{SCR}/audit_preds_EPL_MLS_LaLiga_Bundesliga_SerieA_Ligue1.pkl")
sys.path.insert(0, HERE)
import a_data
raw = a_data.build()
out = []
P["tot"] = P.hg + P.ag
P["y3"] = (P.tot >= 3).astype(float)
P["ptot"] = P.c_eh + P.c_ea

out.append("1. TOTALS: is the 3+ miss a scoring bug? Recompute P(3+) for 5 random EPL matches with an independent Poisson+tau sum")
rng = np.random.default_rng(3)
# cannot recover rho/lam directly from the pickle; use expected goals and the Poisson approximation as a sanity bound
for lg in ["EPL", "MLS"]:
    d = P[(P.league == lg)]
    lam, mu = d.c_eh.to_numpy(), d.c_ea.to_numpy()
    # independent Poisson with the same means (no tau): P(total>=3)
    p3 = 1 - poisson.cdf(2, lam + mu)
    out.append(f"   {lg}: study-style DC mean P(3+) {d.c_o3.mean():.4f}; plain independent-Poisson P(3+) at the same projected means {p3.mean():.4f}; "
               f"observed {d.y3.mean():.4f}; Poisson(mean of ACTUAL totals) P(3+) {1 - poisson.cdf(2, d.tot.mean()):.4f}")
    out.append(f"       mean projected total {d.ptot.mean():.3f} vs actual {d.tot.mean():.3f}; actual var {d.tot.var():.3f} (Poisson would equal mean {d.tot.mean():.3f})")

out.append("\n2. TOTALS: bias by league and season (pred 3+ minus obs 3+) and share of the miss that is 'level' (mean total too low)")
for lg in ["EPL", "MLS", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]:
    d = P[P.league == lg]
    by = d.groupby("season").apply(lambda g: g.c_o3.mean() - g.y3.mean())
    neg = (by < 0).sum()
    b = np.polyfit(d.ptot, d.tot, 1)[0]
    # level-corrected: shift each match's projected total so the league mean matches (what a perfect level would do) -> remaining slope effect
    out.append(f"   {lg:10s} bias {d.c_o3.mean() - d.y3.mean():+.4f}; seasons with pred<obs: {neg}/{len(by)}; slope of actual on projected total {b:.2f}; "
               f"bias excl. most-biased season {np.delete(by.values, np.argmin(by.values)).mean():+.4f}")

out.append("\n3. NEWCOMERS (promoted / expansion clubs, first season in the league): predicted vs actual points per game, dc model")
first = {}
for lg in ["EPL", "LaLiga", "Bundesliga", "SerieA", "Ligue1", "MLS"]:
    r = raw[raw.league == lg]
    seas = sorted(r.season.unique())
    mem = {s: set(r[r.season == s].home) | set(r[r.season == s].away) for s in seas}
    rows = []
    d = P[P.league == lg]
    for s in sorted(d.season.unique()):
        pv = seas[seas.index(s) - 1]
        new = mem[s] - mem[pv]
        g = d[d.season == s]
        for side, tm, pw, pl in (("h", g.home, g.c_pH, g.c_pA), ("a", g.away, g.c_pA, g.c_pH)):
            m = tm.isin(new)
            gg = g[m]
            if not len(gg):
                continue
            exp = 3 * (pw[m]) + g.c_pD[m]
            res = gg.out.to_numpy()
            pts = np.where(res == 1, 1, np.where((res == 0) == (side == "h"), 3, 0)) if True else None
            # outcome codes: 0 home win, 1 draw, 2 away win
            if side == "h":
                pts = np.where(res == 0, 3, np.where(res == 1, 1, 0))
            else:
                pts = np.where(res == 2, 3, np.where(res == 1, 1, 0))
            rows.append(pd.DataFrame({"exp": exp.to_numpy(), "pts": pts, "gf": gg.hg.to_numpy() if side == "h" else gg.ag.to_numpy(),
                                      "ef": (gg.c_eh if side == "h" else gg.c_ea).to_numpy()}))
    z = pd.concat(rows)
    out.append(f"   {lg:10s} newcomer team-games {len(z)}: expected pts/g {z.exp.mean():.3f} actual {z.pts.mean():.3f} (se {z.pts.std() / np.sqrt(len(z)):.3f}); "
               f"goals for pred {z.ef.mean():.3f} actual {z.gf.mean():.3f}")
for lg in ["EPL", "MLS"]:
    d = P[P.league == lg]
    r = raw[raw.league == lg]
    seas = sorted(r.season.unique())
    mem = {s: set(r[r.season == s].home) | set(r[r.season == s].away) for s in seas}
    isnew = np.zeros(len(d), bool)
    for s in d.season.unique():
        new = mem[s] - mem[seas[seas.index(s) - 1]]
        isnew |= ((d.season == s) & (d.home.isin(new) | d.away.isin(new))).to_numpy()
    ll = lambda k: -np.log(np.clip(d[[f"{k}_pH", f"{k}_pD", f"{k}_pA"]].to_numpy()[np.arange(len(d)), d.out.to_numpy()], 1e-15, None))
    for k in ["a", "b", "c"]:
        l = ll(k)
        out.append(f"   {lg} matches with a newcomer (n {isnew.sum()}) LL {k}: {l[isnew].mean():.4f}; others (n {(~isnew).sum()}): {l[~isnew].mean():.4f}")

out.append("\n4. MLS by season: n, home goals, away goals, draw share, dLL of c vs a, dLL of b vs a")
d = P[P.league == "MLS"]
for s, g in d.groupby("season"):
    def ll(k):
        return -np.log(np.clip(g[[f"{k}_pH", f"{k}_pD", f"{k}_pA"]].to_numpy()[np.arange(len(g)), g.out.to_numpy()], 1e-15, None)).mean()
    out.append(f"   {s}: n {len(g)} home {g.hg.mean():.2f} away {g.ag.mean():.2f} draw {np.mean(g.out == 1):.3f}  a {ll('a'):.4f}  dLL c {ll('a') - ll('c'):+.4f}  dLL b {ll('a') - ll('b'):+.4f}  dLL xG {ll('a') - ll('d'):+.4f}")
r = raw[(raw.league == "MLS") & (raw.season == "2020")]
out.append(f"   2020 games kept (non-bubble regular season): {len(r)}; per-team games range {pd.concat([r.home, r.away]).value_counts().min()}-{pd.concat([r.home, r.away]).value_counts().max()}")
for s in ["2019", "2021", "2025"]:
    r = raw[(raw.league == "MLS") & (raw.season == s)]
    c = pd.concat([r.home, r.away]).value_counts()
    out.append(f"   {s}: team games range {c.min()}-{c.max()}, teams {len(c)}")

out.append("\n5. PROJECTED GOALS calibration (decile of projected team goals, pooled home+away rows), model c")
for lg in ["EPL", "MLS"]:
    d = P[P.league == lg]
    pr = np.r_[d.c_eh.to_numpy(), d.c_ea.to_numpy()]
    ac = np.r_[d.hg.to_numpy(), d.ag.to_numpy()]
    q = pd.qcut(pr, 5, labels=False, duplicates="drop")
    z = pd.DataFrame({"q": q, "p": pr, "a": ac}).groupby("q").agg(n=("p", "size"), p=("p", "mean"), a=("a", "mean"))
    se = np.sqrt(z.p / z.n)
    out.append(f"   {lg}: " + "; ".join(f"Q{int(i) + 1} n{int(r.n)} proj {r.p:.2f} actual {r.a:.2f}" for i, r in z.iterrows()) + f"; slope {np.polyfit(pr, ac, 1)[0]:.2f}")
    b = np.polyfit(pr, ac, 1)
    # baseline for same
    out.append(f"       corr(projected, actual) c: {np.corrcoef(pr, ac)[0, 1]:.3f}; MAE c {np.abs(pr - ac).mean():.3f} vs baseline {np.abs(np.r_[d.a_eh, d.a_ea] - ac).mean():.3f}; "
               f"RMSE c {np.sqrt(((pr - ac) ** 2).mean()):.3f} vs baseline {np.sqrt(((np.r_[d.a_eh, d.a_ea] - ac) ** 2).mean()):.3f}")
    # does c's projected goals beat baseline's projected goals in Poisson log-lik (the proper score)?
    def pll(m):
        return poisson.logpmf(ac, np.clip(m, 1e-6, None)).mean()
    out.append(f"       Poisson log-lik per team-score: c {pll(pr):.4f} vs baseline {pll(np.r_[d.a_eh, d.a_ea]):.4f}")
print("\n".join(out))
open(os.path.join(HERE, "out/diagnostics.txt"), "w").write("\n".join(out) + "\n")
