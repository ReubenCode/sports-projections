"""Audit extras from my own predictions: season-level uncertainty of dLL, exact draw-rule margins, EPL calibration by outcome."""
import os
import numpy as np, pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.environ.get("AUD_OUT", "/tmp/audit_scratch")
P = pd.read_pickle(f"{SCR}/audit_preds_EPL_MLS_LaLiga_Bundesliga_SerieA_Ligue1.pkl")
out = []


def ll(d, k):
    return -np.log(np.clip(d[[f"{k}_pH", f"{k}_pD", f"{k}_pA"]].to_numpy()[np.arange(len(d)), d.out.to_numpy()], 1e-15, None))


out.append("1. Season-level uncertainty of dLL (t interval over seasons; the study's CI resamples weeks only)")
for lg in ["EPL", "MLS", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]:
    d = P[P.league == lg]
    for k in ("b", "c"):
        x = (ll(d, "a") - ll(d, k))
        s = pd.Series(x).groupby(d.season.to_numpy()).mean()
        m, se = s.mean(), s.std(ddof=1) / np.sqrt(len(s))
        t = stats.t.ppf(0.975, len(s) - 1)
        out.append(f" {lg:10s} {k}: mean of season dLL {m:+.4f}, season-t 95% [{m - t * se:+.4f}, {m + t * se:+.4f}], seasons > 0: {(s > 0).sum()}/{len(s)}")

out.append("\n2. Exact draw-rule margins (|pred draw - obs draw| must be <= 0.02)")
for lg in ["EPL", "MLS", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]:
    d = P[P.league == lg]
    out.append(" " + lg.ljust(11) + " ".join(f"{k}: {abs(d[k + '_pD'].mean() - (d.out == 1).mean()):.4f}" for k in ("b", "c")))

out.append("\n3. EPL calibration by outcome (not pooled), model c and b: predicted vs observed by probability band, n>=100")
d = P[P.league == "EPL"]
for k in ("b", "c"):
    for j, name in enumerate("HDA"):
        p = d[f"{k}_p{name}"].to_numpy()
        y = (d.out.to_numpy() == j).astype(float)
        bs = np.digitize(p, [.1, .2, .3, .4, .5, .6, .7, .8])
        row = []
        for b in range(9):
            m = bs == b
            if m.sum() >= 100:
                row.append(f"[{b / 10:.1f}) n{m.sum()} {p[m].mean():.3f}/{y[m].mean():.3f}")
        out.append(f" {k} {name}: " + "; ".join(row))

out.append("\n4. EPL: model c vs Elo b home-win probability spread and average predicted shares vs observed")
out.append(f" observed H/D/A {np.mean(d.out == 0):.3f}/{np.mean(d.out == 1):.3f}/{np.mean(d.out == 2):.3f}; c mean {d.c_pH.mean():.3f}/{d.c_pD.mean():.3f}/{d.c_pA.mean():.3f}; b mean {d.b_pH.mean():.3f}/{d.b_pD.mean():.3f}/{d.b_pA.mean():.3f}")
print("\n".join(out))
open(os.path.join(HERE, "out/extras.txt"), "w").write("\n".join(out) + "\n")
