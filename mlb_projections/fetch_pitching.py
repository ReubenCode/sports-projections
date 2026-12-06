"""MLB pitcher season lines (free, public, no keys) -> CSVs in ~/sql_practice/mlb/ (CSV only; never touches the DuckDB file).

Sources:
  MLB Stats API /api/v1/stats?stats=season&group=pitching&sportId=1&playerPool=ALL -> one row per player-season, traded
      players combined (numTeams > 1 -> team "2TM"/"3TM"), season age. Same call shape as fetch_data.py (mlb_hitting).
  MLB Stats API /api/v1/people -> primary position (P, TWP, or a position player who pitched in a blowout).
  Baseball Savant expected-statistics leaderboard, type=pitcher (Statcast, 2015+): xBA/xSLG/xwOBA allowed, ERA vs xERA.

Innings: the API's "inningsPitched" string uses thirds after the dot (5.1 = 5 1/3 IP, 5.2 = 5 2/3). We store `outs`
(the API's own outs count) and ip = outs / 3, and check that the string parses to the same outs for every row.

Writes mlb_pitching.csv and savant_expected_pitching.csv.
Usage: python mlb_projections/fetch_pitching.py [first_year last_year [out_dir]]   (default 2015 2026 ~/sql_practice/mlb)
"""
import csv, io, json, os, sys, time, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (projections research)"}
FIELDS = [("gamesPitched", "g"), ("gamesStarted", "gs"), ("gamesFinished", "gf"), ("outs", "outs"), ("battersFaced", "bf"),
          ("hits", "h"), ("doubles", "doubles"), ("triples", "triples"), ("homeRuns", "hr"), ("baseOnBalls", "bb"),
          ("intentionalWalks", "ibb"), ("hitByPitch", "hbp"), ("strikeOuts", "so"), ("earnedRuns", "er"), ("runs", "r"),
          ("atBats", "ab"), ("sacFlies", "sf"), ("sacBunts", "sh"), ("catchersInterference", "ci"), ("groundOuts", "go"),
          ("airOuts", "ao"), ("wildPitches", "wp"), ("balks", "bk"), ("wins", "w"), ("losses", "l"), ("saves", "sv"),
          ("holds", "hld"), ("numberOfPitches", "pitches")]


def get(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception:
            time.sleep(2 + 3 * i)
    raise SystemExit("failed: " + url)


def ip_to_outs(s):
    """'5.1' -> 16 outs (5 innings + 1 out). The digit after the dot is outs, not tenths."""
    whole, _, frac = str(s).partition(".")
    frac = int(frac or 0)
    if frac not in (0, 1, 2):
        raise ValueError("bad IP string %r" % s)
    return 3 * int(whole or 0) + frac


def stats_api(year):
    url = ("https://statsapi.mlb.com/api/v1/stats?stats=season&group=pitching&season=%d&sportId=1&playerPool=ALL&limit=5000"
           % year)
    block = json.loads(get(url))["stats"][0]
    rows, bad = [], 0
    for s in block["splits"]:
        st = s["stat"]
        team = s.get("team") or {}
        r = {"season": year, "player_id": s["player"]["id"], "name": s["player"]["fullName"], "age": st.get("age"),
             "team": (team.get("abbreviation") or team.get("name")) if s.get("numTeams", 1) == 1 else "%dTM" % s["numTeams"],
             "league": (s.get("league") or {}).get("name", "") if s.get("numTeams", 1) == 1 else ""}
        for f, c in FIELDS:
            r[c] = st.get(f, 0)
        r["ip_str"] = st.get("inningsPitched", "0.0")
        if ip_to_outs(r["ip_str"]) != r["outs"]:
            bad += 1
        r["ip"] = round(r["outs"] / 3.0, 4)
        rows.append(r)
    ids = [r["player_id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate player rows in %d" % year
    assert len(rows) == block.get("totalSplits", len(rows)), "truncated %d" % year
    print(year, len(rows), "pitchers; IP-string/outs mismatches:", bad, flush=True)
    return rows


def positions(ids):
    out = {}
    ids = sorted(ids)
    for i in range(0, len(ids), 150):
        url = "https://statsapi.mlb.com/api/v1/people?personIds=" + ",".join(map(str, ids[i:i + 150]))
        for p in json.loads(get(url))["people"]:
            out[p["id"]] = (p.get("primaryPosition") or {}).get("abbreviation", "")
        time.sleep(0.4)
    return out


def savant(year):
    url = ("https://baseballsavant.mlb.com/leaderboard/expected_statistics?type=pitcher&year=%d&position=&team=&min=1&csv=true"
           % year)
    txt = get(url).decode("utf-8-sig")
    out = []
    for r in csv.DictReader(io.StringIO(txt)):
        out.append({"season": year, "player_id": int(r["player_id"]), "pa": int(r["pa"]), "bip": int(r["bip"]),
                    "ba": r["ba"], "xba": r["est_ba"], "slg": r["slg"], "xslg": r["est_slg"], "woba": r["woba"],
                    "xwoba": r["est_woba"], "era": r.get("era", ""), "xera": r.get("xera", "")})
    return out


def write(out, name, rows):
    path = os.path.join(out, name + ".csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print("wrote", path, len(rows), "rows")


def main():
    y0, y1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2015, 2026)
    out = os.path.expanduser(sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.environ.get("DATA_DIR", "~/sql_practice"), "mlb"))
    os.makedirs(out, exist_ok=True)
    rows, sav = [], []
    for y in range(y0, y1 + 1):
        rows += stats_api(y)
        if y >= 2015:
            sav += savant(y)
        time.sleep(1)
    pos = positions({r["player_id"] for r in rows})
    for r in rows:
        r["primary_position"] = pos.get(r["player_id"], "")
    write(out, "mlb_pitching", rows)
    if sav:
        write(out, "savant_expected_pitching", sav)


if __name__ == "__main__":
    main()
