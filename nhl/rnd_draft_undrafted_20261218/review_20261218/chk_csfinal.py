# Reviewer scratch: CS list membership only (no size value used, no rating). Midterm-only vs final-list entries.
import sys, os, json
sys.argv = ["x"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import undrafted as U
pop = U.population(U.load_records(), U.load_bios())
allc, fin = {}, {}
for f in sorted(os.listdir(U.CS_DIR)):
    if f.startswith("rank_") and f.endswith(("_1.json", "_2.json")):
        y = int(f.split("_")[1])
        for r in json.load(open(os.path.join(U.CS_DIR, f)))["rankings"]:
            if r.get("birthDate") and r.get("heightInInches") and r.get("weightInPounds"):
                k = (U.norm(r.get("lastName")), r["birthDate"][:10])
                allc.setdefault(k, set()).add(y)
                if r.get("finalRank"):
                    fin.setdefault(k, set()).add(y)
def n(m):
    return sum(any(b["fe"] <= y <= b["fe"] + 3 for y in m.get((U.norm(b["lastName"]), b["birthDate"][:10]), ())) for b in pop)
print("pop on any CS list fe..fe+3:", n(allc), " on a FINAL list (finalRank set):", n(fin))
# chosen-year differences for Y0: list year picked by the code vs by a final-only rule
diff = 0
for b in pop:
    k = (U.norm(b["lastName"]), b["birthDate"][:10])
    a = [y for y in allc.get(k, ()) if b["fe"] <= y <= b["fe"] + 3]; f_ = [y for y in fin.get(k, ()) if b["fe"] <= y <= b["fe"] + 3]
    for c in (b["fe"], b["fe"] + 1, b["fe"] + 2):
        pa = min(a, key=lambda y: (abs(y - c), y)) if a else None
        pf = min(f_, key=lambda y: (abs(y - c), y)) if f_ else None
        diff += pa != pf
print("player-class pairs whose size source/year changes under a final-only rule:", diff, "of", 3 * len(pop))
for lo, hi in ((2005, 2007), (2008, 2026)):
    sub = [b for b in pop if lo <= b["fe"] <= hi]
    f2 = sum(any(b["fe"] <= y <= b["fe"] + 3 for y in fin.get((U.norm(b["lastName"]), b["birthDate"][:10]), ())) for b in sub)
    a2 = sum(any(b["fe"] <= y <= b["fe"] + 3 for y in allc.get((U.norm(b["lastName"]), b["birthDate"][:10]), ())) for b in sub)
    print(f"fe {lo}-{hi}: n {len(sub)}, any list {a2}, final list {f2}")
