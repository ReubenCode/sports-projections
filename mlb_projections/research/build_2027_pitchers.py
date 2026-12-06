"""2027 MLB pitcher projections for /research/mlb/2027-pitcher-projections (data through the 2026 season).

Model = the combined model of mlb_projections/rnd_mlb_pitcher_marcel_20261205 (greedy order preregistered; RESULTS.md, blind-
audited 12/5: -2.0% ERA RMSE vs Marcel on 2024-26), with Tango's pitcher Marcel alongside. Same code and tuned settings as the
study (pmarcel_lib.py + out/settings.json "combined"), the same code path as its rays_2027.py; nothing is re-tuned here.
IP = Marcel's playing-time rule (0.5 IP1 + 0.1 IP2 + 25 to 60 by GS/G) for both.

Who is listed: every pitcher (primary P or TWP) with 2026 MLB batters faced, plus active pitchers who missed all of 2026 after
40+ IP in 2025 (fetch_missed_2026.py) and Rays pitchers with a verified roster fact (rays_notes.py).
Team = 2026 team of record (last team for traded pitchers, fetch_2026_teams.py), not a 2027 roster.

Inputs: ~/sql_practice/mlb/{mlb_pitching,savant_expected_pitching}.csv, teams_2026.csv, multi_team_2026.csv,
missed_2026_active.csv, rays_40man_20261205.csv.
Output: mlb-app/src/app/research/mlb/_data/pitchers_2027.json
Run:    python mlb_projections/research/build_2027_pitchers.py
Check:  asserts its Rays rows equal the study's out/rays_2027.csv (Marcel + combined ERA, FIP, K%, BB%, IP) to 1e-9.
"""
import json, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.join(HERE, "..", "rnd_mlb_pitcher_marcel_20261205")
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
from pmarcel_lib import Data, project, derive, ip_forecast  # noqa: E402
import common  # noqa: E402
import rays_notes  # noqa: E402

S = json.load(open(os.path.join(STUDY, "out", "settings.json")))["settings"]["combined"]
data = Data()
data.fit_aging()
H = data.history(2027)
ids = H["ids"]
kw = {k: (np.array(S[k]) if k in ("K", "lam") else S[k]) for k in ("K", "aging", "lam", "rho") if k in S}
m = derive(data, project(data, H), 2027, H)
c = derive(data, project(data, H, **kw), 2027, H, era_mode=S.get("era_mode", "marcel"), lam_b=S.get("lam_b", 0), sc=S.get("sc"))
ipf = ip_forecast(H)

abbr = common.team_abbr()
multi = common.multi_team("pitching")
missed = common.missed_2026("pitching")
forty = rays_notes.forty_man()
d26 = data._idx[2026]
d25 = data._idx[2025]


def line(a):
    ip = a.outs / 3
    return dict(ip=ip, era=9 * a.er / ip if ip else None, fip=(13 * a.hr + 3 * (a.bb + a.hbp) - 2 * a.so) / ip + data.cfip if ip else None,
                k=a.so / a.bf, bb=a.bb / a.bf, hr=a.hr / a.bf, role="SP" if a.g and a.gs / a.g >= .5 else "RP")


# Missed 2026 for a non-baseball reason, so the "missed 2026 but active" rule would wrongly list him as returning.
EXCLUDE = {661403: "Emmanuel Clase: on MLB leave since July 2025, not an injury absence"}

rows = []
for i, pid in enumerate(ids):
    pid = int(pid)
    in26 = pid in d26.index and d26.loc[pid].bf > 0
    if not (in26 or pid in missed or pid in rays_notes.PITCHERS) or pid in EXCLUDE:
        continue
    if in26:
        a = d26.loc[pid]
        team, stints, teams = common.team_of_record(pid, a.team, abbr, multi)
        L = line(a)
        hist = [common.r(L["ip"], 1), common.r(L["era"], 2), common.r(L["fip"], 2), common.r(L["k"], 4), common.r(L["bb"], 4), common.r(L["hr"], 4)]
        name, role = a["name"], L["role"]
    else:
        b = d25.loc[pid]
        team, teams = "", set()
        t25 = "multiple teams" if str(b.team).endswith("TM") else abbr.get(b.team, b.team)
        stints = f"No 2026 MLB games; 2025: {t25}"
        hist = [0, None, None, None, None, None]
        name, role = b["name"], line(b)["role"]
    note, left = rays_notes.PITCHERS.get(pid, ("", False))
    if "TB" in teams and team != "TB" and not note:   # Rays stint, finished 2026 elsewhere (trade/claim, game log)
        note, left = f"Finished 2026 with {team} ({stints})" + ("" if pid in forty else "; not on the 40-man (12/5)"), True
    rays = ("TB" in teams) or pid in rays_notes.PITCHERS or pid in forty
    rows.append([pid, name, team, stints, role, int(H["age_t"][i]), *hist, int(round(ipf[i])),
                 common.r(m["k"][i], 4), common.r(c["k"][i], 4), common.r(m["bb"][i], 4), common.r(c["bb"][i], 4),
                 common.r(m["hr"][i], 4), common.r(c["hr"][i], 4), common.r(m["era"][i], 3), common.r(c["era"][i], 3),
                 common.r(m["fip"][i], 3), common.r(c["fip"][i], 3), 1 if rays else 0, note, 1 if left else 0, 1 if pid in forty else 0])

ref = pd.read_csv(os.path.join(STUDY, "out", "rays_2027.csv"))
idx = {pid: k for k, pid in enumerate(ids)}
nchk = 0
for _, x in ref.iterrows():
    hit = d26.index[d26.name == x["name"]]
    if not len(hit):
        continue
    i = idx[int(hit[0])]
    for col, val in (("m_era", m["era"][i]), ("c_era", c["era"][i]), ("m_fip", m["fip"][i]), ("c_fip", c["fip"][i]),
                     ("m_k", m["k"][i]), ("c_k", c["k"][i]), ("m_bb", m["bb"][i]), ("c_bb", c["bb"][i])):
        assert abs(x[col] - val) < 1e-9, (x["name"], col, x[col], val)
    assert round(ipf[i]) == x["ip27"], x["name"]
    nchk += 1
print("Rays check OK:", nchk, "of", len(ref), "rows match out/rays_2027.csv")

cols = ["id", "name", "team", "stints", "role", "age", "ip26", "era26", "fip26", "k26", "bb26", "hr26", "ip",
        "m_k", "c_k", "m_bb", "c_bb", "m_hr", "c_hr", "m_era", "c_era", "m_fip", "c_fip", "rays", "note", "left", "forty"]
rows.sort(key=lambda x: -x[cols.index("ip")])
common.write("pitchers_2027.json", {
    "generated": "2026-12-05", "through": "2026 regular season", "model": "rnd_mlb_pitcher_marcel_20261205 combined",
    "fip_constant": round(float(data.cfip), 3), "n": len(rows), "cols": cols, "rows": rows})
print(len(rows), "pitchers;", sum(1 for x in rows if x[cols.index("rays")]), "in the Rays view;",
      sum(1 for x in rows if x[cols.index("ip26")] == 0), "missed 2026")
