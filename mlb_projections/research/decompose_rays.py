"""How much of each Rays hitter's 2027 model-vs-Marcel difference comes from each part of the preregistered combined model.
One part switched off at a time (Statcast gap term, fitted aging -> Tango's step, minor leagues off); the rest is interaction and
the era / per-component regression steps. Quoted on /research/mlb/2027-hitter-projections and /research/mlb/rays-2026-luck.
Run: python -W ignore mlb_projections/research/decompose_rays.py > mlb_projections/research/decompose_rays.txt
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.join(HERE, "..", "rnd_mlb_marcel_statcast_20261205")
sys.path.insert(0, STUDY)
from marcel_lib import Data, project, derive  # noqa: E402

S = json.load(open(os.path.join(STUDY, "out", "settings.json")))["settings"]["combined"]
sc = S.pop("sc")
spec = {k: (np.array(v) if k in ("K", "lam") else (tuple(v) if k == "era" else v)) for k, v in S.items()}
d = Data(); d.fit_aging(); d.fit_translation()
H = d.history(2027); ids = list(H["ids"])
m = derive(project(d, H), H)
full = derive(project(d, H, **spec), H, sc)
nosc = derive(project(d, H, **spec), H, None)
na = derive(project(d, H, **{**spec, "aging": "tango"}), H, sc)
nm = derive(project(d, H, **{**spec, "milb_m": 0.0}), H, sc)
print("wOBA 2027: Marcel, model, then each part's contribution (model minus model-without-that-part)")
for pid, n in ((691406, "Junior Caminero"), (802415, "Chandler Simpson"), (676356, "Jonny DeLuca"), (683748, "Victor Mesa Jr."),
               (689414, "Liam Hicks"), (670764, "Taylor Walls"), (650490, "Yandy Diaz")):
    i = ids.index(pid)
    print("%-18s Marcel %.4f  model %.4f  diff %+.4f | Statcast %+.4f  fitted aging %+.4f  minor leagues %+.4f" % (
        n, m["woba"][i], full["woba"][i], full["woba"][i] - m["woba"][i], full["woba"][i] - nosc["woba"][i],
        full["woba"][i] - na["woba"][i], full["woba"][i] - nm["woba"][i]))
