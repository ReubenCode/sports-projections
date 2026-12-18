# Reviewer scratch, DRAFTED skaters only: is the Central Scouting listing a draft-time listing or today's?
import sys, os, json
sys.argv = ["x"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import undrafted as U
import numpy as np
records, bios = U.load_records(), U.load_bios()
bb = {b["playerId"]: b for b in bios}
cs = U.load_cs()
rows = []
for p in records:
    if p.get("playerId") and 2008 <= p["draftYear"] <= 2022 and p.get("position") != "G" and p.get("height") and p.get("birthDate"):
        l = cs.get((U.norm(p.get("lastName")), p["birthDate"][:10]), {})
        b = bb.get(p["playerId"])
        if p["draftYear"] in l and b and b.get("weight"):
            h, w = l[p["draftYear"]]
            rows.append((p["draftYear"], w - p["weight"], w - b["weight"], b["weight"] - p["weight"], h - p["height"], h - b["height"]))
a = np.array(rows, float)
print("n (drafted, on CS list of draft year, in NHL bios):", len(a))
for y0, y1 in ((2008, 2012), (2013, 2017), (2018, 2022)):
    m = (a[:, 0] >= y0) & (a[:, 0] <= y1)
    s = a[m]
    print(f"{y0}-{y1} n={m.sum()}: CS-draftday wt med {np.median(s[:,1]):+.0f}; CS-today wt med {np.median(s[:,2]):+.0f}; "
          f"today-draftday wt med {np.median(s[:,3]):+.0f}; share CS wt == today {np.mean(s[:,2]==0):.2f}; share CS wt == draftday {np.mean(s[:,1]==0):.2f}; "
          f"CS-draftday ht med {np.median(s[:,4]):+.0f}; CS-today ht med {np.median(s[:,5]):+.0f}")
# raw sample of one CS file record fields
f = sorted(x for x in os.listdir(U.CS_DIR) if x.startswith("rank_"))[0]
d = json.load(open(os.path.join(U.CS_DIR, f)))
print(f, [k for k in d.keys()], sorted(d["rankings"][0].keys()))
