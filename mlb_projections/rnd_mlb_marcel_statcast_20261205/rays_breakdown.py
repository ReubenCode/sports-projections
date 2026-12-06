"""Rays 2027 (from <=2026): each candidate's own effect on wOBA / HR / K% for the main 2026 Rays hitters (illustration).
Settings from out/settings.json (tuned on 2018-2023)."""
import json, os
import numpy as np
from marcel_lib import Data, COMPS, project, derive

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "out", "settings.json")))["settings"]
data = Data(); data.fit_aging(); data.fit_translation()
H = data.history(2027)
pos = {p: i for i, p in enumerate(H["ids"])}
names = ["Junior Caminero", "Yandy Díaz", "Jonathan Aranda", "Chandler Simpson", "Victor Mesa Jr."]
d26 = data._mlb_idx[2026]


def proj(spec):
    spec = dict(spec)
    sc = spec.pop("sc", None)
    if "K" in spec:
        spec["K"] = np.array(spec["K"])
    if "lam" in spec:
        spec["lam"] = np.array(spec["lam"])
    if "era" in spec:
        spec["era"] = tuple(spec["era"])
    r = project(data, H, **spec)
    return derive(r, H, sc), r


P = H["P"]; fpa = 0.5 * P[:, 0] + 0.1 * P[:, 1] + 200
specs = {"marcel": {}, **S}
res = {k: proj(v) for k, v in specs.items()}
for n in names:
    pid = d26.index[d26.name == n][0]; i = pos[pid]
    print("\n%s (age %d in 2027; MLB PA 2024-26: %s; MiLB PA 2024-26: AAA %s AA %s; Savant xwOBA-wOBA gap 5/4/3: %+.3f)" % (
        n, H["age_t"][i], P[i][::-1].astype(int).tolist(), H["PM"]["AAA"][i][::-1].astype(int).tolist(), H["PM"]["AA"][i][::-1].astype(int).tolist(),
        (np.array([5, 4, 3]) * H["SPA"][i] * H["GW"][i]).sum() / max((np.array([5, 4, 3]) * H["SPA"][i]).sum(), 1)))
    for k, (st, r) in res.items():
        print("   %-16s wOBA %.3f  OBP %.3f  HR/600 %.1f  K%% %.1f  BB%% %.1f" % (k, st["woba"][i], st["obp"][i], 600 * st["hr"][i], 100 * st["so"][i], 100 * st["bb"][i]))
