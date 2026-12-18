import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import draft_lib as L
L.CACHE = os.environ["PE_DRAFT_CACHE"]
SUB = {"PHC","CPSHA","TNPHL","NEPACK 18U","NEPACK 16U","NAPrepHL U16","PPHL 16U","U18 NCC","NAT1HL 18U","THF 16U","Norway U20 2"}
bad = 0; n = 0
for p in L.load_picks(2005, 2026):
    if not p.get("playerId"): continue
    d = L.load_landing(p["playerId"]); y = p["draftYear"]
    rows = L.season_rows(d)
    for s in (y-1, y-2):
        rs = [r for r in rows if r["season"] == s]
        for r in rs:
            if r["abbrev"] in SUB:
                n += 1
                part = [o for o in rs if o is not r and o["team"] == r["team"] and o["group"] not in (None, "TOURNAMENT")]
                if not part or max(o["gp"] for o in part) <= r["gp"]:
                    bad += 1; print("NOT smaller:", y, s, r["abbrev"], r["team"], r["gp"], [(o["abbrev"], o["gp"]) for o in part])
print("rows", n, "exceptions", bad)
