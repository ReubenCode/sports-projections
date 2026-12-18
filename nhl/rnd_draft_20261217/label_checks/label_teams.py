# label identification only: team names + class per unmapped label (no stats, no picks, no careers)
import sys, os
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import draft_lib as L
L.CACHE = os.environ["PE_DRAFT_CACHE"]
teams = defaultdict(set); yrs = defaultdict(set)
for p in L.load_picks(2005, 2026):
    if not p.get("playerId"): continue
    d = L.load_landing(p["playerId"])
    if d is None: continue
    y = p["draftYear"]
    for s in L.season_rows(d):
        if s["season"] in (y-1, y-2) and s["group"] is None:
            teams[s["abbrev"]].add(s["team"]); yrs[s["abbrev"]].add(y)
for k in sorted(teams):
    print(f"{k!r}: classes {sorted(yrs[k])}; teams {sorted(teams[k])[:6]}")
