# Reviewer scratch: which CS list year the size rule picks for each class (years only; no size value, no rating).
import os, sys
from collections import Counter
sys.argv = ["x"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import undrafted as U
pop = U.population(U.load_records(), U.load_bios())
cs = U.load_cs()
for k in (0, 1, 2):
    c = Counter()
    for b in pop:
        src = U.size_for(b, b["fe"] + k, cs, "main")[2]
        c["NHL adj" if src.startswith("NHL") else f"CS list year - rated class = {int(src.split()[1]) - b['fe'] - k:+d}"] += 1
    print(f"Y0+{k}:", dict(sorted(c.items())))
