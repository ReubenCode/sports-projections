"""Primary position for every player in ~/sql_practice/mlb/mlb_hitting.csv (MLB Stats API /people, public, no key).
Needed because pre-2022 seasons include pitchers batting and Tango's Marcel league average excludes pitchers.
Writes positions.csv (player_id, primary_position) next to this file. Re-runnable."""
import csv, json, os, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb', 'mlb_hitting.csv')
UA = {"User-Agent": "Mozilla/5.0 (projections research)"}

ids = sorted({int(r["player_id"]) for r in csv.DictReader(open(SRC))})
out = {}
for i in range(0, len(ids), 150):
    chunk = ids[i:i + 150]
    url = "https://statsapi.mlb.com/api/v1/people?personIds=" + ",".join(map(str, chunk))
    for k in range(4):
        try:
            data = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
            break
        except Exception:
            time.sleep(2 + 3 * k)
    else:
        raise SystemExit("failed " + url)
    for p in data["people"]:
        out[p["id"]] = (p.get("primaryPosition") or {}).get("abbreviation", "")
    time.sleep(0.5)
with open(os.path.join(HERE, "positions.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["player_id", "primary_position"])
    for pid in ids:
        w.writerow([pid, out.get(pid, "")])
print(len(ids), "players;", sum(1 for v in out.values() if v == "P"), "pitchers;", sum(1 for p in ids if p not in out), "missing")
