#!/usr/bin/env python3
"""EXPLORATORY (after the one real run; not a test): re-express the last walk-forward refit's ratings against the mean of
the CURRENT clubs (audit fix 5), as a sample of what a research page could show. No new fit.

Input: out/ratings_last_refit_raw.csv (run.py --test). Output: out/ratings_vs_league_mean.csv, printed table.
attack_vs_mean_pct  = 100 * (exp(att_i - mean att of current clubs) - 1): goals scored vs an average club, same opponent
concede_vs_mean_pct = 100 * (exp(def_i - mean def of current clubs) - 1): goals conceded vs an average club (negative =
                      concedes fewer)
avg-opponent projected goals at home / away = exp(alpha + att_i + mean def of current clubs) etc. (illustration only)
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
r = pd.read_csv(HERE / "out" / "ratings_last_refit_raw.csv", dtype={"season_of_refit": str})
m = pd.read_csv(HERE / "cache" / "matches.csv.gz", dtype={"season": str}, parse_dates=["date"])
rows = []
lines = []
for (lg, v), g in r.groupby(["league", "model"]):
    season = g.season_of_refit.iloc[0]
    cur = set(m[(m.league == lg) & (m.season == season)][["home_id", "away_id"]].to_numpy().ravel())
    g = g[g.team_id.isin(cur)].copy()
    ma, md = g.att.mean(), g["def"].mean()
    g["attack_vs_mean_pct"] = 100 * (np.exp(g.att - ma) - 1)
    g["concede_vs_mean_pct"] = 100 * (np.exp(g["def"] - md) - 1)
    g["proj_goals_home_vs_avg_opp"] = np.exp(g.alpha_h + g.att + md)
    g["proj_goals_away_vs_avg_opp"] = np.exp(g.alpha_a + g.att + md)
    g["n_current_clubs"] = len(g)
    rows.append(g)
    if v == "c" and lg in ("EPL", "MLS"):
        last = m[(m.league == lg) & (m.date < pd.Timestamp(g.as_of_week.iloc[0]))].date.max().date()
        lines.append(f"{lg} model (c), refit week {g.as_of_week.iloc[0]} (data through {last}), {len(g)} current clubs; "
                     f"league level home {np.exp(g.alpha_h.iloc[0] + ma + md):.2f} / away {np.exp(g.alpha_a.iloc[0] + ma + md):.2f} "
                     f"goals for an average v average match")
        for _, x in g.sort_values("attack_vs_mean_pct", ascending=False).iterrows():
            lines.append(f"  {x.team:28s} attack {x.attack_vs_mean_pct:+6.1f}%  concede {x.concede_vs_mean_pct:+6.1f}%")
out = pd.concat(rows)
out.round(4).to_csv(HERE / "out" / "ratings_vs_league_mean.csv", index=False)
(HERE / "out" / "page_sample.txt").write_text("EXPLORATORY page sample (no new fit)\n" + "\n".join(lines) + "\n")
print("\n".join(lines))
