"""Players who missed all of 2026 (no MLB PA / BF) after a real 2025 season: are they still active? (MLB Stats API, public)

The projection tables list every 2026 MLB player. A player hurt for all of 2026 has no 2026 row, so he is listed only if
he had 200+ PA (hitters) or 40+ IP (pitchers) in 2025 AND the API marks him active (not retired) today. Extra ids can be
forced in (Rays players with a verified 2026-27 roster fact; see build_2027_*.py RAYS_NOTES).

Writes missed_2026_active.csv next to this file: group, player_id, name, pa_or_outs_2025, active, current_team (API's
currentTeam name; informational only, NOT used as a team of record).
Run:  python mlb_projections/research/fetch_missed_2026.py
"""
import csv, json, os, time, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
UA = {"User-Agent": "Mozilla/5.0 (projections research)"}
FORCE = {"hitting": [669261], "pitching": [686752, 670955]}   # Suwinski; Pepiot, Uceta (Rays notes)


def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())


h = pd.read_csv(os.path.join(D, "mlb_hitting.csv"))
pos = pd.read_csv(os.path.join(HERE, "..", "rnd_mlb_marcel_statcast_20261205", "positions.csv"))
h = h.merge(pos, on="player_id", how="left")
maxpa = h.groupby("player_id").pa.max()
h = h[~((h.primary_position == "P") & (h.player_id.map(maxpa) < 100))]
p = pd.read_csv(os.path.join(D, "mlb_pitching.csv"))
p = p[p.primary_position.isin(["P", "TWP"])]

cand = []
in26 = set(h[(h.season == 2026) & (h.pa > 0)].player_id)
for _, r in h[(h.season == 2025) & ((h.pa >= 200) | h.player_id.isin(FORCE["hitting"]))].iterrows():
    if r.player_id not in in26:
        cand.append(("hitting", int(r.player_id), r["name"], int(r.pa)))
in26p = set(p[(p.season == 2026) & (p.bf > 0)].player_id)
for _, r in p[(p.season == 2025) & ((p.outs >= 120) | p.player_id.isin(FORCE["pitching"]))].iterrows():
    if r.player_id not in in26p:
        cand.append(("pitching", int(r.player_id), r["name"], int(r.outs)))
info = {}
ids = sorted({c[1] for c in cand})
for k in range(0, len(ids), 100):
    j = get("https://statsapi.mlb.com/api/v1/people?personIds=" + ",".join(map(str, ids[k:k + 100])) + "&hydrate=currentTeam")
    for q in j["people"]:
        info[q["id"]] = (q.get("active"), (q.get("currentTeam") or {}).get("name", ""))
    time.sleep(0.3)
with open(os.path.join(HERE, "missed_2026_active.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["group", "player_id", "name", "pa_or_outs_2025", "active", "current_team"])
    for g, pid, n, x in cand:
        a, t = info.get(pid, (None, ""))
        w.writerow([g, pid, n, x, a, t])
print(len(cand), "candidates;", sum(1 for c in cand if info.get(c[1], (None,))[0]), "active")
