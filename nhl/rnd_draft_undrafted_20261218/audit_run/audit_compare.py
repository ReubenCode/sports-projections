#!/usr/bin/env python3
"""Audit step 2: compare the run's printed tables (run/results_raw.md, run/numbers.json) with the audit recomputation
(audit_recompute.py OUTDIR). Group rows only.   python audit_compare.py OUTDIR"""
import json, os, sys, re
import numpy as np, pandas as pd
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); STUDY = os.path.dirname(HERE)
OUT = sys.argv[1]
R = pd.read_csv(os.path.join(OUT, "PRIVATE_audit_per_player.csv"))
A = json.load(open(os.path.join(OUT, "audit_numbers.json")))
txt = open(os.path.join(STUDY, "run", "results_raw.md")).read()

def rb(r): return "after" if pd.isna(r) else "R1-2" if r <= 2 else "R3-4" if r <= 4 else "R5-7"
def fmtrow(g):
    rt = g[g.rated]
    q = rt.pct.quantile([.25, .5, .75]).values
    c = Counter(rb(x) for x in rt["round"]); n = len(rt)
    return [str(len(g)), str(int((~g.rated).sum())), str(n), f"{q[1]:.2f}", f"{q[0]:.2f}-{q[2]:.2f}"] + \
        [f"{c[b]} ({100*c[b]/n:.0f}%)" for b in ("R1-2", "R3-4", "R5-7", "after")]

def sections():
    out, cur = {}, None
    for line in txt.splitlines():
        if line.startswith("## "): cur = line[3:5].strip(". "); out[cur] = []
        elif cur and line.startswith("|") and not line.startswith("|---") and not line.startswith("| Group") and not line.startswith("| NHL") and not line.startswith("| Player"):
            out[cur].append([c.strip() for c in line.strip("|").split("|")])
    return out
S = sections()
GPG = (("all (1+ GP)", 1), ("100+ GP", 100), ("200+ GP", 200), ("400+ GP", 400))
bad = 0; checked = 0
for sec, k in (("1", 0), ("2", 1), ("3", 2)):
    Rk = R[R.k == k]; mine = []
    for lab, lo in GPG:
        g = Rk[Rk.gp >= lo]; mine.append([lab] + fmtrow(g))
        for p in "FD": mine.append([f"{lab}, {p}"] + fmtrow(g[g.posg == p]))
        for b in ("2005-2009", "2010-2014", "2015-2022"): mine.append([f"{lab}, first eligible {b}"] + fmtrow(g[g.band == b]))
    for a, b in zip(S[sec], mine):
        checked += 1
        if a != b: bad += 1; print("DIFF table", sec, a, b)
    assert len(S[sec]) == len(mine)
Rm = None
# table 7
R0 = R[R.k == 0]
mine7 = [[f] + fmtrow(g) for f, g in R0[R0.rated].groupby("fam")]
for a, b in zip(S["7"][:-1], mine7):
    checked += 1
    if a != b: bad += 1; print("DIFF table 7", a, b)
print(f"tables 1-3,7 rows checked {checked}, differing {bad}")
# table 4 + sensitivities: medians + differences exact, intervals within 0.02
nums = json.load(open(os.path.join(STUDY, "run", "numbers.json")))
mx = {"med": 0, "diff": 0, "ci": 0}
for key, v in nums["compare"].items():
    lab, bn = key.split(" vs ")
    a = A["compare"][f"{lab.replace(' GP','')} vs {'all rounds' if 'all rounds' in bn else 'rounds 3-7'}"]
    m = a["main"]
    assert (v["n_u"], v["n_b"], v["dropped_u"]) == (m["n_u"], m["n_b"], m["dropped"]), (key, v, m)
    mx["med"] = max(mx["med"], abs(v["med_u"] - m["med_u"]), abs(v["med_b"] - m["med_b"]))
    mx["diff"] = max(mx["diff"], abs(v["diff"] - m["diff"]))
    mx["ci"] = max(mx["ci"], abs(v["lo"] - m["lo"]), abs(v["hi"] - m["hi"]))
    for sname, akey in (("baseline_in_sample", "in_sample"), ("baseline_mixed", "mixed"), ("undrafted_size_off", "size_off"), ("other_baseline", "incl_overage")):
        sv, sa = nums["sensitivity"][key][sname], a[akey]
        mx["diff"] = max(mx["diff"], abs(sv["diff"] - sa["diff"]))
        mx["ci"] = max(mx["ci"], abs(sv["lo"] - sa["lo"]), abs(sv["hi"] - sa["hi"]))
        assert (sv["n_u"], sv["n_b"]) == (sa["n_u"], sa["n_b"]), (key, sname)
print("table 4 + sensitivities: max |median diff|", round(mx["med"], 5), "max |difference diff|", round(mx["diff"], 5), "max |CI bound diff| (own bootstrap seed)", round(mx["ci"], 4))
print("table 5 (size off):", A["table5_size_off"])
print("table 6 undrafted:", A["table6_undrafted"]); print("table 6 drafted ref:", A["table6_drafted_ref"])
print("not rated:", A["not_rated_Y0"], A["not_rated_Y0+1"], A["not_rated_Y0+2"])
