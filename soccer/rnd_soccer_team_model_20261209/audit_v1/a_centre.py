"""Audit, EXPLORATORY (post hoc, not a verdict input): why does Dixon-Coles under-predict the scoring LEVEL?
Hypothesis: the study's ridge prior pulls every defence rating toward 0 and there is no unpenalised league-level
intercept, so the league's average away scoring (~1.2 goals, log = 0.2) is shrunk toward exp(0) = 1.0 goal.
Test: same model, same tuned values, but the defence prior mean = log(weighted league away-goal rate)."""
import os, sys, json
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a_models as A, a_data
T = json.load(open(os.path.join(HERE, "../v1/out/tuned.json")))
EUS = [f"{y}-{(y + 1) % 100:02d}" for y in range(2016, 2026)]
MLS = [str(y) for y in range(2019, 2027)]


def one(a):
    lg, d = a
    g = "MLS" if lg == "MLS" else "EU"
    hl, sg = T[f"{g}_c"]
    L = A.Lg(d)
    m = np.isin(L.season, MLS if lg == "MLS" else EUS)
    r = {"league": lg}
    for tag, c in (("study", False), ("centred", True)):
        P, O3, EH, EA, B = A.dc_walk(L, hl, sg, m, centre=c)
        o = L.out[m]
        ll = -np.log(P[m][np.arange(m.sum()), o])
        lla = -np.log(B[m][np.arange(m.sum()), o])
        y3 = ((L.hg + L.ag) >= 3)[m]
        r[tag] = dict(ll=ll.mean(), dll=(lla - ll).mean(), bias3=(O3[m] - y3).mean(), tot=(EH + EA)[m].mean(), act=(L.hg + L.ag)[m].mean(),
                      slope=np.polyfit((EH + EA)[m], (L.hg + L.ag)[m], 1)[0], hh=EH[m].mean(), aa=EA[m].mean())
    return r


if __name__ == "__main__":
    df = a_data.build()
    with Pool(4) as p:
        res = p.map(one, [(lg, df[df.league == lg]) for lg in ["EPL", "MLS", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]])
    out = ["EXPLORATORY post-hoc: Dixon-Coles with an unpenalised league scoring level (defence prior mean = log league away rate); tuned values unchanged"]
    for r in res:
        for tag in ("study", "centred"):
            x = r[tag]
            out.append(f" {r['league']:10s} {tag:8s} LL {x['ll']:.4f} dLL vs base {x['dll']:+.4f}  3+ bias {x['bias3']:+.4f}  projected total {x['tot']:.3f} vs actual {x['act']:.3f}  (home {x['hh']:.3f} away {x['aa']:.3f})  slope {x['slope']:.2f}")
    print("\n".join(out))
    open(os.path.join(HERE, "out/centre_exploratory.txt"), "w").write("\n".join(out) + "\n")
