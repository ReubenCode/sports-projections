"""NHL player seasons for the owner's projections practice (owner 12/5: MLB + NHL). Free, public NHL stats API.

Pulls regular-season skater and goalie season lines 2010-11 .. 2026-27 (the current season to date) into the same practice
DuckDB the MLB tables live in (~/sql_practice/practice.duckdb), plus CSV copies in ~/sql_practice/nhl/.
  api.nhle.com/stats/rest/en/skater/summary  -> one row per player-season (traded players combined; teamAbbrevs "TOR,BOS")
  api.nhle.com/stats/rest/en/skater/bios     -> birth date (season age = age on Feb 1 of the season, hockey-reference style)
  api.nhle.com/stats/rest/en/goalie/summary  -> one row per goalie-season
Usage: python mlb_projections/fetch_nhl.py [first_start_year] [last_start_year]   (default 2010 2026)
       python mlb_projections/fetch_nhl.py --load-only   (reload the CSVs into DuckDB)
The shell (sql.py) must be closed while this runs: DuckDB lets one program hold the file.
"""
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.request

HOME = os.path.expanduser(os.environ.get("DATA_DIR", "~/sql_practice"))
OUT = os.path.join(HOME, "nhl")
DB = os.path.join(HOME, "practice.duckdb")
# sort by playerId: without a stable sort the API pages overlap (first run 12/5: 829 duplicate rows, 446 missing birth dates)
API = ("https://api.nhle.com/stats/rest/en/%s?isAggregate=false&isGame=false&start=%d&limit=100"
       "&sort=%%5B%%7B%%22property%%22:%%22playerId%%22,%%22direction%%22:%%22ASC%%22%%7D%%5D&cayenneExp=seasonId=%s%%20and%%20gameTypeId=2")


def get_all(report, season_id):
    rows, start = [], 0
    while True:
        for i in range(4):
            try:
                req = urllib.request.Request(API % (report, start, season_id), headers={"User-Agent": "Mozilla/5.0"})
                d = json.load(urllib.request.urlopen(req, timeout=30))
                break
            except Exception:
                if i == 3:
                    raise
                time.sleep(3)
        rows += d["data"]
        start += 100
        if start >= d["total"]:
            ids = [r["playerId"] for r in rows]
            assert len(ids) == len(set(ids)) == d["total"], (report, season_id, len(ids), len(set(ids)), d["total"])
            return rows
        time.sleep(0.3)


def age_feb1(birth, season_start):
    if not birth:
        return None
    b = dt.date.fromisoformat(birth)
    ref = dt.date(season_start + 1, 2, 1)
    return ref.year - b.year - ((ref.month, ref.day) < (b.month, b.day))


def main():
    y0, y1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2010, 2026)
    os.makedirs(OUT, exist_ok=True)
    skaters, goalies = [], []
    for y in range(y0, y1 + 1):
        sid = "%d%d" % (y, y + 1)
        label = "%d-%02d" % (y, (y + 1) % 100)
        births = {r["playerId"]: r.get("birthDate") for r in get_all("skater/bios", sid)}
        for r in get_all("skater/summary", sid):
            toi = r.get("timeOnIcePerGame") or 0
            skaters.append({
                "season": label, "season_start": y, "player_id": r["playerId"], "name": r["skaterFullName"],
                "age": age_feb1(births.get(r["playerId"]), y), "teams": r["teamAbbrevs"], "position": r["positionCode"],
                "gp": r["gamesPlayed"], "goals": r["goals"], "assists": r["assists"], "points": r["points"],
                "shots": r["shots"], "pp_goals": r["ppGoals"], "pp_points": r["ppPoints"], "ev_goals": r["evGoals"],
                "plus_minus": r["plusMinus"], "pim": r["penaltyMinutes"], "toi_per_gp_min": round(toi / 60.0, 2),
            })
        for r in get_all("goalie/summary", sid):
            goalies.append({
                "season": label, "season_start": y, "player_id": r["playerId"], "name": r["goalieFullName"],
                "teams": r["teamAbbrevs"], "gp": r["gamesPlayed"], "gs": r["gamesStarted"], "wins": r["wins"],
                "shots_against": r["shotsAgainst"], "saves": r["saves"], "goals_against": r["goalsAgainst"],
                "shutouts": r["shutouts"], "toi_min": round((r.get("timeOnIce") or 0) / 60.0, 1),
            })
        print(label, len(skaters), len(goalies), flush=True)
    paths = {}
    for name, rows in (("nhl_skaters", skaters), ("nhl_goalies", goalies)):
        path = paths[name] = os.path.join(OUT, name + ".csv")
        with open(path, "w", newline="") as f:   # CSVs first: if the shell holds the DB lock, rerun with --load-only
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    load(paths)


def load(paths):
    import duckdb
    con = duckdb.connect(DB)
    for name, path in paths.items():
        con.execute("CREATE OR REPLACE TABLE %s AS SELECT * FROM read_csv_auto('%s')" % (name, path))
        print(name, con.execute("SELECT COUNT(*) FROM %s" % name).fetchone()[0], "rows")
    con.close()


if __name__ == "__main__":
    if "--load-only" in sys.argv:
        load({n: os.path.join(OUT, n + ".csv") for n in ("nhl_skaters", "nhl_goalies")})
    else:
        main()
