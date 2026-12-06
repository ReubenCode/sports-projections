"""Fetch Baseball Savant sprint-speed leaderboards (one CSV per season) into ~/sql_practice/mlb/sprint_speed.csv.
Columns kept: season, player_id (MLBAM, same id as savant_expected.csv / mlb_hitting.csv), competitive_runs, bolts,
hp_to_1b, sprint_speed (ft/s), position. min=10 competitive runs. Usage: fetch_sprint_speed.py [first_year] [last_year]"""
import io, os, sys, time
import pandas as pd
import requests

OUT = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb', 'sprint_speed.csv')
URL = "https://baseballsavant.mlb.com/leaderboard/sprint_speed?year=%d&position=&team=&min=10&csv=true"
y0, y1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2015, 2026)
parts = []
for y in range(y0, y1 + 1):
    r = requests.get(URL % y, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    r.raise_for_status()
    d = pd.read_csv(io.StringIO(r.text.lstrip("﻿")))
    d.columns = [c.strip() for c in d.columns]
    d = d.rename(columns={"last_name, first_name": "name"})
    d["season"] = y
    print(y, len(d), "rows; mean speed %.2f" % d.sprint_speed.mean())
    parts.append(d[["season", "player_id", "name", "position", "competitive_runs", "bolts", "hp_to_1b", "sprint_speed"]])
    time.sleep(1)
pd.concat(parts).to_csv(OUT, index=False)
print("wrote", OUT)
