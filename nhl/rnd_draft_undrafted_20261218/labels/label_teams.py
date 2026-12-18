"""Label identification only (step 5, as study A's label_checks/label_teams.py): for each unmapped label in the rated seasons
of the undrafted population, the team names, season start, games played, and the same team's other rows in that season
(label + games). No points, no names, no playerIds, no feature, no rating. Run from the study folder after `labels`:
    ~/MLB2026_venv311/bin/python labels/label_teams.py > labels/label_teams.txt
"""
import gzip, json, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import undrafted as U
L = U.L

U.require_frozen()
U.check_data()
pop = U.population(U.load_records(), U.load_bios())
rows = defaultdict(list)
for b in pop:
    d = json.load(gzip.open(os.path.join(U.NEW_SNAP, "landing", f"{b['playerId']}.json.gz")))
    sr = L.season_rows(d)
    for s in sr:
        if not (b["fe"] - 2 <= s["season"] <= b["fe"] + 1) or s["group"] != None:
            continue
        other = [f"{o['abbrev']} {o['gp']}GP" for o in sr if o is not s and o["season"] == s["season"]
                 and o["team"] == s["team"]]
        rows[s["abbrev"]].append(f"{s['season']}-{(s['season'] + 1) % 100:02d} | {s['team']} | {s['gp']} GP | "
                                 f"same team same season: {', '.join(other) or '-'}")
for k in sorted(rows, key=lambda k: -len(rows[k])):
    print(f"## {k} ({len(rows[k])} rows){'  [international event]' if U.intl_event(k) else ''}")
    for r in sorted(rows[k]):
        print("  " + r)
