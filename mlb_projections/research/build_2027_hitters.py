"""2027 MLB hitter projections for /research/mlb/2027-hitter-projections (data through the 2026 season).

Model = the PREREGISTERED combined model of mlb_projections/rnd_mlb_marcel_statcast_20261205 (RESULTS.md, blind-audited 12/5:
-6.0% wOBA RMSE vs Marcel on 2024-26), with Tango's Marcel alongside. Same code and tuned settings as the study
(marcel_lib.py + out/settings.json "combined"); nothing is re-tuned here. PA = Marcel's playing-time rule (0.5 PA1 + 0.1 PA2 + 200)
for both; HR = rate x that PA.

Who is listed: every non-pitcher with 2026 MLB PA, plus active hitters who missed all of 2026 after 200+ PA in 2025
(fetch_missed_2026.py) and Rays players with a verified roster fact (rays_notes.py).
Team = the 2026 team of record (last team for traded players, fetch_2026_teams.py). It is NOT a 2027 roster; only the Rays
carry verified offseason moves.

Inputs: ~/sql_practice/mlb/{mlb_hitting,milb_hitting,savant_expected}.csv (same files as the study), positions.csv,
teams_2026.csv, multi_team_2026.csv, missed_2026_active.csv, rays_40man_20261205.csv.
Output: mlb-app/src/app/research/mlb/_data/hitters_2027.json
Run:    python mlb_projections/research/build_2027_hitters.py
Check:  the script asserts its Rays rows equal the study's out/rays_2027.csv (Marcel + prereg combined) to 1e-9.
"""
import json, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.join(HERE, "..", "rnd_mlb_marcel_statcast_20261205")
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
from marcel_lib import Data, COMPS, project, derive  # noqa: E402
import common  # noqa: E402
import rays_notes  # noqa: E402

S = json.load(open(os.path.join(STUDY, "out", "settings.json")))
spec = dict(S["settings"]["combined"])
sc = spec.pop("sc")
spec = {k: (np.array(v) if k in ("K", "lam") else (tuple(v) if k == "era" else v)) for k, v in spec.items()}

data = Data()
data.fit_aging()
T, _ = data.fit_translation()
for L in ("AAA", "AA"):   # the translation factors must be the study's
    assert np.allclose(T[L], S["T"][L], rtol=0, atol=1e-12), L
H = data.history(2027)
ids = H["ids"]
P = H["P"]
pa27 = 0.5 * P[:, 0] + 0.1 * P[:, 1] + 200
m = derive(project(data, H), H)
c = derive(project(data, H, **spec), H, sc)

pos = pd.read_csv(os.path.join(STUDY, "positions.csv")).set_index("player_id").primary_position.to_dict()
abbr = common.team_abbr()
multi = common.multi_team("hitting")
missed = common.missed_2026("hitting")
forty = rays_notes.forty_man()
d26 = data._mlb_idx[2026]
d25 = data._mlb_idx[2025]

rows = []
for i, pid in enumerate(ids):
    pid = int(pid)
    in26 = pid in d26.index and d26.loc[pid].pa > 0
    if not (in26 or pid in missed or pid in rays_notes.HITTERS):
        continue
    if in26:
        a = d26.loc[pid]
        team, stints, teams = common.team_of_record(pid, a.team, abbr, multi)
        st = derive((a[COMPS].values.astype(float) / a.pa)[None, :])
        hist = [int(a.pa), int(a.hr), common.r(st["woba"][0], 4), common.r(st["obp"][0], 4), common.r(st["so"][0], 4), common.r(st["bb"][0], 4)]
        name = a["name"]
    else:
        b = d25.loc[pid] if pid in d25.index else None
        team, stints, teams = "", "", set()
        hist = [0, None, None, None, None, None]
        name = b["name"] if b is not None else data.hit[data.hit.player_id == pid].iloc[-1]["name"]
        t25 = ("multiple teams" if str(b.team).endswith("TM") else abbr.get(b.team, b.team)) if b is not None else ""
        stints = "No 2026 MLB games" + (f"; 2025: {t25}" if t25 else "")
    note, left = rays_notes.HITTERS.get(pid, ("", False))
    if "TB" in teams and team != "TB" and not note:   # Rays stint, finished 2026 elsewhere (trade/claim, game log)
        note, left = f"Finished 2026 with {team} ({stints})" + ("" if pid in forty else "; not on the 40-man (12/5)"), True
    rays = ("TB" in teams) or pid in rays_notes.HITTERS or pid in forty
    rows.append([pid, name, team, stints, pos.get(pid, ""), int(H["age_t"][i]) if H["age_t"][i] == H["age_t"][i] else None, *hist,
                 int(round(pa27[i])),
                 common.r(m["hr"][i] * pa27[i], 1), common.r(c["hr"][i] * pa27[i], 1),
                 common.r(m["so"][i], 4), common.r(c["so"][i], 4), common.r(m["bb"][i], 4), common.r(c["bb"][i], 4),
                 common.r(m["obp"][i], 4), common.r(c["obp"][i], 4), common.r(m["woba"][i], 4), common.r(c["woba"][i], 4),
                 1 if rays else 0, note, 1 if left else 0, 1 if pid in forty else 0])

# check against the study's Rays illustration (2026 Rays, whole season, PA >= 50)
ref = pd.read_csv(os.path.join(STUDY, "out", "rays_2027.csv"))
idx = {pid: k for k, pid in enumerate(ids)}
for _, x in ref.iterrows():
    pid = int(d26.index[d26.name == x["name"]][0]); i = idx[pid]
    for col, val in (("m_woba", m["woba"][i]), ("c_woba", c["woba"][i]), ("m_obp", m["obp"][i]), ("c_obp", c["obp"][i]),
                     ("m_k", m["so"][i]), ("c_k", c["so"][i]), ("m_hr", m["hr"][i] * pa27[i]), ("c_hr", c["hr"][i] * pa27[i])):
        assert abs(x[col] - val) < 1e-9, (x["name"], col, x[col], val)
    assert round(pa27[i]) == x["pa27"], x["name"]
print("Rays check OK:", len(ref), "rows match out/rays_2027.csv")

cols = ["id", "name", "team", "stints", "pos", "age", "pa26", "hr26", "woba26", "obp26", "k26", "bb26", "pa",
        "m_hr", "c_hr", "m_k", "c_k", "m_bb", "c_bb", "m_obp", "c_obp", "m_woba", "c_woba", "rays", "note", "left", "forty"]
rows.sort(key=lambda x: -x[cols.index("pa")])
common.write("hitters_2027.json", {
    "generated": "2026-12-05", "through": "2026 regular season", "model": "rnd_mlb_marcel_statcast_20261205 combined (preregistered)",
    "n": len(rows), "cols": cols, "rows": rows})
print(len(rows), "hitters;", sum(1 for x in rows if x[cols.index("rays")]), "in the Rays view;",
      sum(1 for x in rows if x[cols.index("pa26")] == 0), "missed 2026")
