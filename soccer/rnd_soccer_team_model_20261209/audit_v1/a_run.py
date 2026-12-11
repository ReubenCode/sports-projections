"""Audit driver: gradient check, then walk-forward test predictions for chosen leagues with the study's TUNED values
(tuned.json is read only to know which values to use; tuning itself is re-done in a_tune.py)."""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import json, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.optimize import check_grad
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_models as A
import a_data

SCR = os.environ.get("AUD_OUT", "/tmp/audit_scratch")
TUNED = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../rnd_soccer_team_model_20261209/out/tuned.json")))
EUS = [f"{y}-{(y + 1) % 100:02d}" for y in range(2016, 2026)]
MLS = [str(y) for y in range(2019, 2027)]
OFROM = {"EU": "2006-07", "MLS": "2014"}


def one(args):
    lg, df = args
    g = "MLS" if lg == "MLS" else "EU"
    K, H, r = TUNED[f"{g}_elo"]
    hl, sg = TUNED[f"{g}_c"]
    L = A.Lg(df)
    m = np.isin(L.season, MLS if lg == "MLS" else EUS)
    Pe = A.elo(L, K, H, r, OFROM[g])
    P, O3, EH, EA, B = A.dc_walk(L, hl, sg, m)
    out = pd.DataFrame({"league": lg, "season": L.season, "date": L.df.date, "home": L.df.home, "away": L.df.away,
                        "hg": L.hg, "ag": L.ag, "out": L.out, "wk": L.wk.astype(str)})
    for i, k in enumerate("HDA"):
        out["b_p" + k] = Pe[:, i]
        out["c_p" + k] = P[:, i]
        out["a_p" + k] = B[:, i]
    out["a_o3"], out["a_eh"], out["a_ea"] = B[:, 3], B[:, 4], B[:, 5]
    out["c_o3"], out["c_eh"], out["c_ea"] = O3, EH, EA
    if lg == "MLS":
        Px, O3x, EHx, EAx, _ = A.dc_walk(L, hl, sg, m, use_xg=True)
        for i, k in enumerate("HDA"):
            out["d_p" + k] = Px[:, i]
        out["d_o3"], out["d_eh"], out["d_ea"] = O3x, EHx, EAx
    return out[m]


if __name__ == "__main__":
    # gradient check on random data
    rng = np.random.default_rng(0)
    n = 6
    hi = rng.integers(0, n, 200)
    ai = (hi + rng.integers(1, n, 200)) % n
    x = rng.poisson(1.5, 200).astype(float)
    y = rng.poisson(1.1, 200).astype(float)
    w = rng.uniform(0.3, 1, 200)
    p = np.r_[rng.normal(0, .2, 2 * n), 0.2, -0.05]
    args = (n, hi, ai, x, y, w, np.zeros(n), np.zeros(n), 0.3, True)
    print("grad check err (should be ~1e-4 or less):", check_grad(lambda q: A.objective(q, *args)[0], lambda q: A.objective(q, *args)[1], p))
    lgs = sys.argv[1:] or ["EPL", "MLS", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]
    df = a_data.build()
    with Pool(4) as pool:
        res = pool.map(one, [(lg, df[df.league == lg]) for lg in lgs], chunksize=1)
    pd.concat(res).to_pickle(os.path.join(SCR, "audit_preds_" + "_".join(lgs) + ".pkl"))
    print("done")
