"""2026 team of record for the /research/mlb projection tables (MLB Stats API, public).

The season CSVs (~/sql_practice/mlb/) give traded players one combined row with team "2TM"/"3TM"/"4TM". For those players this
reads the 2026 regular-season game log and records every team stint (PA or BF per team, in order of first game) and the team of
the LAST game. Single-team players keep the CSV team. Also writes the team name -> abbreviation map.

Writes next to this file:
  teams_2026.csv          team_id, name, abbr
  multi_team_2026.csv     group (hitting|pitching), player_id, name, stints ("SF:464;PHI:191"), last_team, last_date
Run:  python mlb_projections/research/fetch_2026_teams.py      (~2-3 min, 0.15 s between calls)
"""
import csv, json, os, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
UA = {"User-Agent": "Mozilla/5.0 (projections research)"}


def get(u):
    for k in range(4):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
        except Exception:
            if k == 3:
                raise
            time.sleep(2 + 3 * k)


teams = get("https://statsapi.mlb.com/api/v1/teams?sportId=1&season=2026")["teams"]
abbr = {t["id"]: t["abbreviation"] for t in teams}
with open(os.path.join(HERE, "teams_2026.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["team_id", "name", "abbr"])
    for t in sorted(teams, key=lambda t: t["name"]):
        w.writerow([t["id"], t["name"], t["abbreviation"]])
print(len(teams), "teams")

out = []
for group, fn, stat in (("hitting", "mlb_hitting.csv", "plateAppearances"), ("pitching", "mlb_pitching.csv", "battersFaced")):
    rows = [r for r in csv.DictReader(open(os.path.join(D, fn))) if r["season"] == "2026" and r["team"].endswith("TM")]
    for r in rows:
        j = get(f"https://statsapi.mlb.com/api/v1/people/{r['player_id']}/stats?stats=gameLog&group={group}&season=2026&gameType=R")
        splits = j["stats"][0]["splits"] if j.get("stats") else []
        splits = sorted(splits, key=lambda s: (s.get("date", ""), (s.get("game") or {}).get("gamePk", 0)))
        stints, order = {}, []
        for s in splits:
            tid = (s.get("team") or {}).get("id")
            if tid not in stints:
                stints[tid] = 0
                order.append(tid)
            stints[tid] += int(s["stat"].get(stat) or 0)
        last = (splits[-1].get("team") or {}).get("id") if splits else None
        out.append([group, r["player_id"], r["name"], ";".join(f"{abbr.get(t, t)}:{stints[t]}" for t in order),
                    abbr.get(last, ""), splits[-1].get("date", "") if splits else ""])
        time.sleep(0.15)
    print(group, len(rows), "multi-team players")
with open(os.path.join(HERE, "multi_team_2026.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["group", "player_id", "name", "stints", "last_team", "last_date"])
    w.writerows(out)
print("wrote", len(out), "rows")
