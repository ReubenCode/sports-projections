"""Audit: re-express the study's latest ratings against the real league average (current-season members), and check the
'Arsenal concedes about 32% less' sentence in RESULTS.md."""
import numpy as np, pandas as pd, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a_data
raw = a_data.build()
r = pd.read_csv(os.path.join(HERE, "../v1/out/ratings_latest.csv"))
lines = []
for lg, season in (("EPL", "2025-26"), ("MLS", "2026")):
    cur = set(raw[(raw.league == lg) & (raw.season == season)].home)
    c = r[(r.league == lg) & (r.model == "c") & r.team.isin(cur)]
    out_ = r[(r.league == lg) & (r.model == "c") & ~r.team.isin(cur)]
    ma, md = c.att.mean(), c["def"].mean()
    lines.append(f"{lg}: {len(c)} current clubs, {len(out_)} departed clubs still in the file. Mean att {ma:+.3f}, mean def {md:+.3f} (study's 'vs avg' columns assume both = 0)")
    c = c.assign(att_vs_league=100 * (np.exp(c.att - ma) - 1), conc_vs_league=100 * (np.exp(c["def"] - md) - 1))
    lines.append(c.sort_values("att", ascending=False).head(4)[["team", "attack_vs_avg_pct", "att_vs_league", "concede_vs_avg_pct", "conc_vs_league"]].round(1).to_string(index=False))
    lines.append(c.sort_values("def").head(3)[["team", "concede_vs_avg_pct", "conc_vs_league"]].round(1).to_string(index=False))
print("\n".join(lines))
open(os.path.join(HERE, "out/ratings_check.txt"), "w").write("\n".join(lines) + "\n")
