"""Audit: (1) re-run the study's tuning grid with my code on rows dated before the first test season only;
(2) probe settings OUTSIDE the study's grids on the same tuning rows (grid-edge check);
(3) post-hoc sensitivity of the TEST result to those outside settings (clearly labelled; not used for any verdict)."""
import os, sys, itertools
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import a_models as A, a_data

EU = ["EPL", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]
ETUNE = [f"{y}-{(y + 1) % 100:02d}" for y in range(2007, 2016)]
MTUNE = [str(y) for y in range(2015, 2019)]
ETEST = [f"{y}-{(y + 1) % 100:02d}" for y in range(2016, 2026)]
MTEST = [str(y) for y in range(2019, 2027)]
CUT = {"EU": pd.Timestamp("2016-07-01"), "MLS": pd.Timestamp("2019-01-01")}
OF = {"EU": "2006-07", "MLS": "2014"}
DF = None


def ll3(P, o):
    return -np.log(np.clip(P[np.arange(len(o)), o], 1e-15, None))


def job(a):
    kind, lg, par, mode = a
    g = "MLS" if lg == "MLS" else "EU"
    d = DF[DF.league == lg]
    if mode == "tune":
        d = d[d.date < CUT[g]]
        sc = MTUNE if g == "MLS" else ETUNE
    else:
        sc = MTEST if g == "MLS" else ETEST
    L = A.Lg(d)
    m = np.isin(L.season, sc)
    if kind == "elo":
        P = A.elo(L, par[0], par[1], par[2], OF[g])
        return kind, lg, par, mode, ll3(P[m], L.out[m]).sum(), m.sum(), 0.0
    P, O3, EH, EA, B = A.dc_walk(L, par[0], par[1], m)
    y3 = ((L.hg + L.ag) >= 3)[m]
    return kind, lg, par, mode, ll3(P[m], L.out[m]).sum(), m.sum(), float((O3[m] - y3).mean())


def pool_table(res, kind, lgs, mode):
    t = pd.DataFrame([r for r in res if r[0] == kind and r[1] in lgs and r[3] == mode],
                     columns=["k", "lg", "par", "mode", "ll", "n", "bias3"])
    t = t.groupby("par").agg(ll=("ll", "sum"), n=("n", "sum"), b3=("bias3", "mean"))
    t["mean_ll"] = t.ll / t.n
    t = t.sort_values("mean_ll")
    t.index = pd.Index(list(t.index), tupleize_cols=False)
    return t


if __name__ == "__main__":
    DF = a_data.build()
    out = []
    ELO = list(itertools.product([10, 20, 30, 40], [50, 75, 100], [0.0, 0.2, 0.4]))
    DC = list(itertools.product([90, 180, 365, 730], [0.1, 0.2, 0.4]))
    ELO_X = list(itertools.product([4, 6, 8, 10, 14], [50], [0.0, 0.2, 0.4, 0.6, 0.8]))
    DC_X = list(itertools.product([365, 730, 1095], [0.4, 0.6, 0.8, 1.2]))
    tasks = []
    for lg in EU + ["MLS"]:
        for p in sorted(set(ELO + ELO_X)):
            tasks.append(("elo", lg, p, "tune"))
        for p in sorted(set(DC + DC_X)):
            tasks.append(("dc", lg, p, "tune"))
    with Pool(4) as pool:
        res = pool.map(job, tasks, chunksize=3)
    for grp, lgs in (("EU pooled", EU), ("MLS", ["MLS"])):
        for kind, base in (("elo", ELO), ("dc", DC)):
            t = pool_table(res, kind, lgs, "tune")
            tin = t[[p in set(base) for p in t.index]]
            out.append(f"\n{grp} {kind}: tuning mean log loss, study's grid (top 5) | n={int(t.n.iloc[0])}")
            for p, r in tin.head(5).iterrows():
                out.append(f"   {p} {r.mean_ll:.5f}")
            best_in = tin.index[0]
            near = [p for p, v in zip(tin.index, tin.mean_ll) if v <= tin.mean_ll.min() + 0.0005]
            out.append(f"   within 0.0005 of grid best: {near}")
            out.append(f"   grid-best {best_in}; whole-table best (incl. outside-grid points) {t.index[0]} {t.mean_ll.iloc[0]:.5f}")
            outside = t[[p not in set(base) for p in t.index]]
            out.append("   best outside-grid points: " + "; ".join(f"{p} {r.mean_ll:.5f}" for p, r in outside.head(4).iterrows()))
    # post-hoc: test sensitivity
    out.append("\nPOST-HOC (labelled exploratory): TEST-season log loss with the study's tuned values vs outside-grid alternatives")
    alt = {"EU": {"elo": [(10, 50, 0.2), (6, 50, 0.2), (8, 50, 0.4), (20, 50, 0.0)], "dc": [(730, 0.4), (730, 0.8), (1095, 0.4), (730, 1.2), (365, 0.4)]},
           "MLS": {"elo": [(10, 50, 0.4), (6, 50, 0.4), (6, 50, 0.8), (10, 50, 0.8)], "dc": [(365, 0.2), (365, 0.4), (730, 0.2), (365, 0.8)]}}
    tasks = []
    for g, lgs in (("EU", EU), ("MLS", ["MLS"])):
        for lg in lgs:
            for kind in ("elo", "dc"):
                for p in alt[g][kind]:
                    tasks.append((kind, lg, p, "test"))
    with Pool(4) as pool:
        res2 = pool.map(job, tasks, chunksize=2)
    for g, lgs in (("EU", EU), ("MLS", ["MLS"])):
        for kind in ("elo", "dc"):
            t = pool_table(res2, kind, lgs, "test")
            out.append(f" {g} {kind} (mean over {'five leagues' if g == 'EU' else 'MLS'}; b3 = mean(pred 3+ - obs 3+) for dc)")
            for p, r in t.iterrows():
                out.append(f"     {p}: LL {r.mean_ll:.5f}" + (f"  3+ bias {r.b3:+.4f}" if kind == "dc" else ""))
    print("\n".join(out))
    open(os.path.join(HERE, "out/tune_replication.txt"), "w").write("\n".join(out) + "\n")
