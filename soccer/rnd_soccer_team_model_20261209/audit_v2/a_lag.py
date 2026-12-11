"""League-level lag and early-season low scoring (descriptive, own code)."""
import os
import numpy as np, pandas as pd
HERE = __file__.rsplit("/", 1)[0] + "/"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "cache") + "/"
L = []
def say(s):
    print(s); L.append(s)
for lg in ("EPL", "MLS"):
    mine = pd.read_csv(HERE + f"out/mine_{lg}.csv", parse_dates=["date"], dtype={"season": str})
    g = mine.groupby("season").apply(lambda d: pd.Series({"n": len(d), "obs": (d.hg + d.ag).mean(), "proj_c": (d.c_eh + d.c_ea).mean(), "proj_a": (d.a_eh + d.a_ea).mean()}), include_groups=False)
    g["gap_c"] = g.obs - g.proj_c
    g["gap_a"] = g.obs - g.proj_a
    g["obs_change_vs_prev_season"] = g.obs.diff()
    say(f"{lg}: season level, observed total goals per match vs projected by (c) and v1 (a)\n{g.round(3).to_string()}")
    gg = g[g.n >= 300].dropna()
    say(f"  corr(gap_c, observed change vs previous season) over {len(gg)} seasons: {np.corrcoef(gg.gap_c, gg.obs_change_vs_prev_season)[0,1]:+.2f}; "
        f"sd of season gap_c {g[g.n>=300].gap_c.std():.3f} goals; rms gap_c {np.sqrt((g[g.n>=300].gap_c**2).mean()):.3f}")
    # expected sampling sd of a season mean total: sd(total)/sqrt(n)
    d = mine[mine.n if False else mine.season.isin(g[g.n >= 300].index)]
    sdt = (d.hg + d.ag).std()
    say(f"  sampling sd of one season's mean total (sd {sdt:.2f}, n~{int(g[g.n>=300].n.mean())}): {sdt/np.sqrt(g[g.n>=300].n.mean()):.3f} goals")
m = pd.read_csv(CACHE + "matches.csv.gz", parse_dates=["date"], dtype={"season": str})
e = m[m.league == "EPL"].copy()
e["tot"] = e.hg + e.ag
rows = []
for s, d in e.groupby("season"):
    d = d.sort_values("date")
    if len(d) < 300: continue
    first = d.iloc[:140]; rest = d.iloc[140:]
    rows.append((s, first.tot.mean(), rest.tot.mean(), (first.tot >= 3).mean(), (rest.tot >= 3).mean()))
r = pd.DataFrame(rows, columns=["season", "first140_total", "rest_total", "first140_3plus", "rest_3plus"]).set_index("season")
say("EPL: first 140 matches of a season vs the rest (all seasons 2010-11..2025-26)\n" + r.round(3).to_string())
say(f"  mean difference first140 - rest: total {np.mean(r.first140_total - r.rest_total):+.3f} goals (sd {np.std(r.first140_total - r.rest_total, ddof=1):.3f}); 3+ share {np.mean(r.first140_3plus - r.rest_3plus):+.3f} (sd {np.std(r.first140_3plus - r.rest_3plus, ddof=1):.3f})")
f = e[e.season == "2026-27"]
say(f"EPL 2026-27: n {len(f)}, mean total {f.tot.mean():.3f} (se {f.tot.std()/np.sqrt(len(f)):.3f}), 3+ share {(f.tot>=3).mean():.3f} (se {np.sqrt(.25/len(f)):.3f}); home {f.hg.mean():.2f} away {f.ag.mean():.2f}")
open(HERE + "out/lag.txt", "w").write("\n".join(L) + "\n")
