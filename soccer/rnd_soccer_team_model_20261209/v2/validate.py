#!/usr/bin/env python3
"""Data check: API-Football results vs the v1 sources for two seasons each (before PREREG; data integrity only).

  EPL 2018-19 and 2024-25: football-data.co.uk mmz4281/<season>/E0.csv  (v1's European source; Date, teams, FTHG, FTAG)
  MLS 2019 and 2025:       ASA public API mls/games (v1's MLS source; regular season, FullTime)
Team names are mapped by co-occurrence on the same date (+-1 day) as the home side (scores not used for the map), then
matches are joined on (home, away, date +-2 days) and the scores compared. Output: out/validate.txt
"""
import io
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
SRC = HERE / "cache" / "v1src"
UA = {"User-Agent": "Mozilla/5.0 (research data client; cached, polite)"}
LOG = []


def log(s):
    print(s, flush=True)
    LOG.append(str(s))


def cached(url, name):
    p = SRC / name
    SRC.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        r = requests.get(url, headers=UA, timeout=60)
        r.raise_for_status()
        p.write_bytes(r.content)
        time.sleep(1)
    return p.read_bytes()


def name_map(ref, api):
    votes = {}
    for _, r in ref.iterrows():
        c = api[(api["date"] - r["date"]).abs() <= pd.Timedelta(days=1)]
        for h in c["home"]:
            votes.setdefault(r["home"], {}).setdefault(h, 0)
            votes[r["home"]][h] += 1
    return {k: max(v, key=v.get) for k, v in votes.items()}


def compare(tag, ref, api):
    nm = name_map(ref, api)
    ref = ref.assign(home=ref["home"].map(nm), away=ref["away"].map(nm))
    used = set()
    miss_ref, mism = [], []
    for _, r in ref.iterrows():
        c = api[(api["home"] == r["home"]) & (api["away"] == r["away"]) & ((api["date"] - r["date"]).abs() <= pd.Timedelta(days=2))]
        c = c[~c.index.isin(used)]
        if len(c) != 1:
            miss_ref.append(f"{r['date'].date()} {r['home']} v {r['away']} (candidates {len(c)})")
            continue
        used.add(c.index[0])
        a = c.iloc[0]
        if (a["hg"], a["ag"]) != (r["hg"], r["ag"]):
            mism.append(f"{r['date'].date()} {r['home']} v {r['away']}: v1 source {r['hg']}-{r['ag']}, API {a['hg']}-{a['ag']}")
    extra = api[~api.index.isin(used)]
    log(f"{tag}: v1 source {len(ref)} matches, API {len(api)}; joined {len(ref) - len(miss_ref)}; score mismatches "
        f"{len(mism)}; v1 rows not found in API {len(miss_ref)}; API rows not in v1 source {len(extra)}")
    for x in mism + miss_ref:
        log(f"    {x}")
    for _, a in extra.iterrows():
        log(f"    API only: {a['date'].date()} {a['home']} v {a['away']} {a['hg']}-{a['ag']}")
    log(f"    name map sample: {dict(list(nm.items())[:4])}")


def main():
    m = pd.read_csv(HERE / "cache" / "matches.csv.gz", parse_dates=["date"], dtype={"season": str})
    for code, sea in (("1819", "2018-19"), ("2425", "2024-25")):
        raw = cached(f"https://football-data.co.uk/mmz4281/{code}/E0.csv", f"E0_{code}.csv").decode("latin-1")
        fd = pd.read_csv(io.StringIO(raw), usecols=lambda c: c in {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"})
        fd = fd.dropna(subset=["HomeTeam", "FTHG"])
        d = pd.to_datetime(fd["Date"], format="%d/%m/%Y", errors="coerce").fillna(
            pd.to_datetime(fd["Date"], format="%d/%m/%y", errors="coerce"))
        ref = pd.DataFrame({"date": d, "home": fd["HomeTeam"].str.strip(), "away": fd["AwayTeam"].str.strip(),
                            "hg": fd["FTHG"].astype(int), "ag": fd["FTAG"].astype(int)})
        api = m[(m.league == "EPL") & (m.season == sea)][["date", "home", "away", "hg", "ag"]].reset_index(drop=True)
        compare(f"EPL {sea} (football-data E0)", ref, api)
    asa = "https://app.americansocceranalysis.com/api/v1/mls"
    teams = json.loads(cached(f"{asa}/teams", "asa_teams.json"))
    tname = {t["team_id"]: t["team_name"] for t in teams}
    for y in (2019, 2025):
        g = json.loads(cached(f"{asa}/games?season_name={y}", f"asa_games_{y}.json"))
        rows = []
        for a in g:
            if a.get("status") != "FullTime" or a["knockout_game"]:
                continue
            dt = pd.Timestamp(a["date_time_utc"][:10])
            if int(a["date_time_utc"][11:13]) < 8:
                dt -= pd.Timedelta(days=1)
            rows.append({"date": dt, "home": tname[a["home_team_id"]], "away": tname[a["away_team_id"]],
                         "hg": int(a["home_score"]), "ag": int(a["away_score"])})
        ref = pd.DataFrame(rows)
        api = m[(m.league == "MLS") & (m.season == str(y))][["date", "home", "away", "hg", "ag"]].reset_index(drop=True)
        compare(f"MLS {y} (ASA)", ref, api)
    (HERE / "out" / "validate.txt").write_text("\n".join(LOG) + "\n")


if __name__ == "__main__":
    sys.exit(main())
