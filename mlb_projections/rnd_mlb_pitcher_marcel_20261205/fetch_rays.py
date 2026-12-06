"""2026 Tampa Bay Rays pitchers (team split, so traded players count only their Rays innings) and the Rays' current 40-man
roster, from the public MLB Stats API. Writes rays_2026_pitchers.csv and rays_40man_<UTC date>.csv next to this file."""
import csv, datetime, json, os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (projections research)"}
get = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())

st = get("https://statsapi.mlb.com/api/v1/stats?stats=season&group=pitching&season=2026&sportId=1&teamId=139&playerPool=ALL&limit=500")
rows = []
for s in st["stats"][0]["splits"]:
    t = s["stat"]
    rows.append(dict(player_id=s["player"]["id"], name=s["player"]["fullName"], team=(s.get("team") or {}).get("name", ""),
                     g=t.get("gamesPitched"), gs=t.get("gamesStarted"), outs=t.get("outs"), bf=t.get("battersFaced")))
with open(os.path.join(HERE, "rays_2026_pitchers.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "Rays 2026 pitcher splits; teams:", sorted({r["team"] for r in rows}))

today = datetime.datetime.utcnow().strftime("%Y%m%d")
ro = get("https://statsapi.mlb.com/api/v1/teams/139/roster?rosterType=40Man")
out = [dict(player_id=p["person"]["id"], name=p["person"]["fullName"], position=p["position"]["abbreviation"],
            status=(p.get("status") or {}).get("description", "")) for p in ro["roster"]]
with open(os.path.join(HERE, "rays_40man_%s.csv" % today), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), "on the Rays 40-man as of", today)
