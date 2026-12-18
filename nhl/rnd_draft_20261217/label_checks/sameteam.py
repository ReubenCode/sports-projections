# Per candidate label: rows in draft season / D-1, and how many share the SAME TEAM with another domestic league row
# (known map or candidate map) in that season = likely a sub-schedule already inside the team's season-total row.
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import draft_lib as L
from collections import defaultdict
L.CACHE = os.environ["PE_DRAFT_CACHE"]
MAP = dict(l.split("=>") for l in open(sys.argv[1]).read().strip().splitlines())
res = defaultdict(lambda: [0, 0])
def norm(t): return t.replace("U16", "").replace("U18", "").replace("16U", "").replace("18U", "").strip()
for p in L.load_picks(2005, 2026):
    if not p.get("playerId"): continue
    d = L.load_landing(p["playerId"]); y = p["draftYear"]
    if d is None: continue
    rows = L.season_rows(d)
    for s in (y - 1, y - 2):
        rs = [r for r in rows if r["season"] == s]
        for r in rs:
            if r["abbrev"] not in MAP: continue
            res[r["abbrev"]][0] += 1
            dom = [o for o in rs if o is not r and o["abbrev"] != r["abbrev"] and
                   ((o["group"] not in (None, "TOURNAMENT")) or o["abbrev"] in MAP)]
            if any(o["team"] == r["team"] for o in dom): res[r["abbrev"]][1] += 1
for k, v in sorted(res.items(), key=lambda kv: -kv[1][0]):
    print(f"{k:20s} rows {v[0]:3d} same-team other league row {v[1]:3d}")
