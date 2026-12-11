"""Rebuild EPL + MLS match tables from the raw cached /fixtures?league&season JSON with my own code; compare to matches.csv.gz."""
import os
import json
import pandas as pd
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "cache") + "/"
rows = []
for lg, lid, ys in (("EPL", 39, range(2010, 2027)), ("MLS", 253, range(2012, 2027))):
    for y in ys:
        d = json.load(open(C + f"api/fixtures__league={lid}&season={y}.json"))["response"]
        for f in d:
            if not f["league"]["round"].startswith("Regular Season") or f["fixture"]["status"]["short"] not in ("FT", "AET", "PEN"):
                continue
            t = pd.Timestamp(f["fixture"]["date"]).tz_convert("UTC")
            dt = t.tz_localize(None).normalize() - (pd.Timedelta(days=1) if t.hour < 8 else pd.Timedelta(0))
            rows.append(dict(league=lg, fixture_id=f["fixture"]["id"], date=dt, home_id=f["teams"]["home"]["id"], away_id=f["teams"]["away"]["id"],
                             hg=f["goals"]["home"], ag=f["goals"]["away"], ft_h=f["score"]["fulltime"]["home"], ft_a=f["score"]["fulltime"]["away"]))
mine = pd.DataFrame(rows)
print("goals != fulltime score in", ((mine.hg != mine.ft_h) | (mine.ag != mine.ft_a)).sum(), "rows")
mine.loc[mine.fixture_id == 128190, "home_id"] = 1616  # their correction, verified separately (venue + schedule + ASA)
th = pd.read_csv(C + "matches.csv.gz", parse_dates=["date"])
th = th[th.league.isin(["EPL", "MLS"])]
j = mine.merge(th, on=["league", "fixture_id"], how="outer", suffixes=("_m", "_t"), indicator=True)
print(j._merge.value_counts().to_dict())
b = j[j._merge == "both"]
for c in ("date", "home_id", "away_id", "hg", "ag"):
    print(c, "mismatches", int((b[c + "_m"] != b[c + "_t"]).sum()))
print(mine[(mine.hg != mine.ft_h) | (mine.ag != mine.ft_a)].to_string())
print("rows per league (mine):", mine.groupby("league").size().to_dict())
# without the 128190 fix the home/away counts for LAFC and Galaxy in 2019
