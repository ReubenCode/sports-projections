"""Check the page sample: recompute attack/concede vs current-club mean from MY last refit; compare with their file."""
import os
import sys, pickle
import numpy as np
import pandas as pd
HERE = __file__.rsplit("/", 1)[0] + "/"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "cache") + "/"
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "out") + "/"
m = pd.read_csv(CACHE + "matches.csv.gz", parse_dates=["date"], dtype={"season": str})
e = m[(m.league == "EPL") & (m.season == "2026-27")]
print("EPL 2026-27: n", len(e), "first", e.date.min().date(), "last", e.date.max().date(), "weeks:", sorted(set((e.date - pd.to_timedelta(e.date.dt.weekday, unit='D')).dt.date))[-3:])
print("matches by date, last 12 days:"); print(e[e.date >= "2026-11-26"].groupby("date").size().to_string())
last = pickle.load(open(HERE + "out/mine_EPL.csv.ratings.pkl", "rb"))["c"]
print("my last refit week", last["week"])
cur = set(e.home_id) | set(e.away_id)
tm = np.array(last["teams"]); keep = np.array([t in cur for t in tm])
att, de = last["att"][keep], last["de"][keep]
nm = dict(zip(m[m.league == "EPL"].home_id, m[m.league == "EPL"].home))
pct_a = 100 * (np.exp(att - att.mean()) - 1); pct_d = 100 * (np.exp(de - de.mean()) - 1)
rv = pd.read_csv(R + "ratings_vs_league_mean.csv")
rv = rv[(rv.league == "EPL") & (rv.model == "c")].set_index("team_id")
mine = pd.DataFrame({"team": [nm[t] for t in tm[keep]], "att%": pct_a, "con%": pct_d}, index=tm[keep])
j = mine.join(rv[["attack_vs_mean_pct", "concede_vs_mean_pct"]])
print("clubs", len(j), "max abs diff attack %", (j["att%"] - j.attack_vs_mean_pct).abs().max().round(3), "concede %", (j["con%"] - j.concede_vs_mean_pct).abs().max().round(3))
print("league level avg v avg: home %.2f away %.2f" % (np.exp(last["ch"] + att.mean() + de.mean()), np.exp(last["ca"] + att.mean() + de.mean())))
# net strength = attack goals-for ratio over goals-against ratio
net = (np.exp(att - att.mean())) / (np.exp(de - de.mean()))
print("net strength (scored/conceded ratio vs avg) range %.2f to %.2f; corr(att, -def) %.3f" % (net.min(), net.max(), np.corrcoef(att, -de)[0, 1]))
# which clubs are NOT mirror images: residual of def on att
b = np.polyfit(att, de, 1); res = de - np.polyval(b, att)
print("regression def on att slope %.2f; residual sd (in %% points) %.1f vs sd of concede %% %.1f" % (b[0], 100 * res.std(), pct_d.std()))
mine["style_resid%"] = 100 * res
print(mine.sort_values("style_resid%").round(1).to_string())
