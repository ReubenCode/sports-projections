"""MLB player projections, step 0: pull the raw season data (free, public) into the owner's practice DuckDB.

Sources (no keys):
  MLB Stats API  /api/v1/stats?stats=season&group=hitting&sportId=1|11|12  -> one row per player-season, traded players already
                 combined (numTeams), includes season age. sportId 1 = MLB, 11 = Triple-A, 12 = Double-A.
  Baseball Savant expected-statistics leaderboard CSV (Statcast, 2015+): xBA / xSLG / xwOBA vs actual per batter-season.
Writes CSVs to ~/sql_practice/mlb/ and (re)creates tables mlb_hitting, milb_hitting, savant_expected in
~/sql_practice/practice.duckdb. Re-runnable: tables are replaced, never appended (no double counting).
Usage: python mlb_projections/fetch_data.py [first_year] [last_year]   (default 2015 2026; 2026 added 12/4)
"""
import csv, io, json, os, sys, time, urllib.request

OUT = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
DB = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'practice.duckdb')
UA = {"User-Agent": "Mozilla/5.0 (projections research)"}
FIELDS = ["plateAppearances", "atBats", "hits", "doubles", "triples", "homeRuns", "baseOnBalls", "intentionalWalks", "hitByPitch",
          "strikeOuts", "sacFlies", "sacBunts", "stolenBases", "caughtStealing", "runs", "rbi", "gamesPlayed"]
COLS = ["pa", "ab", "h", "doubles", "triples", "hr", "bb", "ibb", "hbp", "so", "sf", "sh", "sb", "cs", "r", "rbi", "g"]


def get(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception:
            time.sleep(2 + 3 * i)
    raise SystemExit("failed: " + url)


def stats_api(sport, year):
    url = ("https://statsapi.mlb.com/api/v1/stats?stats=season&group=hitting&season=%d&sportId=%d&playerPool=ALL&limit=5000"
           % (year, sport))
    rows = []
    for s in json.loads(get(url))["stats"][0]["splits"]:
        st = s["stat"]
        r = {"season": year, "player_id": s["player"]["id"], "name": s["player"]["fullName"], "age": st.get("age"),
             "team": (s.get("team") or {}).get("abbreviation") or (s.get("team") or {}).get("name") if s.get("numTeams", 1) == 1 else "%dTM" % s["numTeams"],
             "level": {1: "MLB", 11: "AAA", 12: "AA"}[sport]}
        for f, c in zip(FIELDS, COLS):
            r[c] = st.get(f, 0)
        rows.append(r)
    return rows


def savant(year):
    url = ("https://baseballsavant.mlb.com/leaderboard/expected_statistics?type=batter&year=%d&position=&team=&min=1&csv=true" % year)
    txt = get(url).decode("utf-8-sig")
    out = []
    for r in csv.DictReader(io.StringIO(txt)):
        out.append({"season": year, "player_id": int(r["player_id"]), "pa": int(r["pa"]), "bip": int(r["bip"]),
                    "ba": r["ba"], "xba": r["est_ba"], "slg": r["slg"], "xslg": r["est_slg"], "woba": r["woba"], "xwoba": r["est_woba"]})
    return out


def write(name, rows):
    path = os.path.join(OUT, name + ".csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    return path


def main():
    y0, y1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2015, 2026)
    os.makedirs(OUT, exist_ok=True)
    mlb, milb, sav = [], [], []
    for y in range(y0, y1 + 1):
        mlb += stats_api(1, y)
        for sp in (11, 12):
            milb += stats_api(sp, y) if y != 2020 else []   # no minor-league season in 2020
        sav += savant(y)
        print(y, len(mlb), len(milb), len(sav), flush=True)
        time.sleep(1)
    paths = {n: write(n, r) for n, r in (("mlb_hitting", mlb), ("milb_hitting", milb), ("savant_expected", sav))}
    import duckdb
    con = duckdb.connect(DB)
    for n, p in paths.items():
        con.execute("CREATE OR REPLACE TABLE %s AS SELECT * FROM read_csv_auto('%s')" % (n, p))
        print(n, con.execute("SELECT COUNT(*) FROM %s" % n).fetchone()[0], "rows")
    con.close()


if __name__ == "__main__":
    main()
