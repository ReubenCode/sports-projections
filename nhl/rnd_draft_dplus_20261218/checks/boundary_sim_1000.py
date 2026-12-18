#!/usr/bin/env python3
"""Study A, review M1 decision aid: 1,000-draw boundary simulation, DEV classes 2005-2013 only (no 2014+ page opened).

    ~/MLB2026_venv311/bin/python checks/boundary_sim_1000.py      # writes checks/boundary_sim_1000_output.md

Same scheme as the reviewer's review_20261218/boundary_sim.py and dev_dplus.main(): leave-one-class-out M0/M1 predictions
on the primary population (gp7); each simulated test = 6 classes drawn with replacement from the 9 dev classes, inner
class-cluster bootstrap 200. Truth: logit = (1-lam) x logit(M0) + lam x logit(M1); 'boundary' = the lam in 0.30..0.60
(step 0.05) whose expected AUC gain (mean over 200 full-dev outcome draws) is closest to 0, picked per position before the
1,000 tests; 'y ~ M1' = lam 1; 'real dev' = real outcomes of the drawn classes. Rules, both with FAIL checked first (owner
decision D1, floor +0.010): option b = A + guard (binding now); option a = A + guard + t-interval lower end > 0 (review M1).
Coverage = share of tests whose interval contains the scenario's true gain.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as tdist

STUDY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, STUDY)
import power_order_check as POC  # noqa: E402  (loco(): same LOCO predictions as dev_dplus.main)

DD = POC.DD
N, NB, SEED = 1000, 200, 20261218 + 1000
lg = lambda x: np.log(x / (1 - x))  # noqa: E731


def one(d, p0, p1, idx, draw, y, s, seed):
    sub = pd.DataFrame({"year": np.concatenate([[i] * len(idx[c]) for i, c in enumerate(draw)])})
    ci, _ = DD.cluster_boot(sub.assign(reg=y), p0[s], p1[s], "reg", n=NB, seed=seed)
    a, l_ = DD.gains(y, p0[s], p1[s])
    st = np.cumsum([0] + [len(idx[c]) for c in draw])
    cg = np.array([DD.auc(y[st[i]:st[i + 1]], p1[s][st[i]:st[i + 1]]) - DD.auc(y[st[i]:st[i + 1]], p0[s][st[i]:st[i + 1]])
                   for i in range(6)])
    v = cg[~np.isnan(cg)]
    h = tdist.ppf(.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else np.nan
    return dict(lo=ci[0], hi=ci[1], l=l_, k=int(np.sum(cg > 0)), tlo=v.mean() - h, thi=v.mean() + h)


def call(r, tcond):
    if r["hi"] < 0.010:
        return "FAIL"
    if r["lo"] > 0 and r["l"] > 0 and r["k"] >= 5 and (not tcond or r["tlo"] > 0):
        return "PASS"
    return "INC"


def main():
    P = POC.loco()
    rng = np.random.default_rng(SEED)
    rows, notes = [], []
    for g in "FD":
        d, p0, p1 = P[g]
        cls = sorted(d.year.unique()); idx = {c: np.where(d.year.values == c)[0] for c in cls}
        truth = lambda lam: 1 / (1 + np.exp(-((1 - lam) * lg(p0) + lam * lg(p1))))  # noqa: E731
        tg = {lam: float(np.mean([DD.gains((rng.random(len(d)) < truth(lam)).astype(int), p0, p1)[0] for _ in range(200)]))
              for lam in np.round(np.arange(0.30, 0.601, 0.05), 2)}
        lam_b = min(tg, key=lambda k: abs(tg[k]))
        notes.append(f"{g}: expected AUC gain by lam: " + ", ".join(f"{k:.2f} {v:+.4f}" for k, v in tg.items()) +
                     f"; boundary lam = {lam_b:.2f}.")
        tg1 = float(np.mean([DD.gains((rng.random(len(d)) < truth(1.0)).astype(int), p0, p1)[0] for _ in range(200)]))
        for lab, lam, true_gain in (("boundary (true gain ~0)", lam_b, tg[lam_b]), ("y ~ M1", 1.0, tg1),
                                    ("real dev resampled", None, DD.gains(d.reg.values, p0, p1)[0])):
            rs = []
            for _ in range(N):
                draw = rng.choice(cls, 6)
                s = np.concatenate([idx[c] for c in draw])
                y = d.reg.values[s] if lam is None else (rng.random(len(s)) < truth(lam)[s]).astype(int)
                rs.append(one(d, p0, p1, idx, draw, y, s, int(rng.integers(1e9))))
            pb = np.mean([call(r, False) == "PASS" for r in rs])
            pa = np.mean([call(r, True) == "PASS" for r in rs])
            fb = np.mean([call(r, False) == "FAIL" for r in rs])
            cov_c = np.mean([r["lo"] <= true_gain <= r["hi"] for r in rs])
            cov_t = np.mean([r["tlo"] <= true_gain <= r["thi"] for r in rs])
            se = lambda p: np.sqrt(p * (1 - p) / N)  # noqa: E731
            rows.append([g, lab, f"{true_gain:+.4f}", f"{pb:.3f} ({se(pb):.3f})", f"{pa:.3f} ({se(pa):.3f})", f"{fb:.3f}",
                         f"{cov_c:.3f}", f"{cov_t:.3f}"])
            print(rows[-1], flush=True)
    out = ["# Study A: 1,000-draw boundary simulation for review M1 (dev classes 2005-2013 only; checks/boundary_sim_1000.py)",
           "", f"{N} simulated 6-class tests per row, inner class-cluster bootstrap {NB}, rng seed {SEED}. PASS share with its "
           "standard error sqrt(p(1-p)/N). Option b = binding rule now (A + guard, FAIL first); option a = b + t-interval "
           "lower end > 0. FAIL share is the same under both options. At the boundary the PASS share is the false-pass rate.",
           "", POC.L.md(["Pos", "scenario", "true AUC gain", "PASS option b (SE)", "PASS option a (SE)", "FAIL",
                          "class-cluster 95% CI covers truth", "t-interval covers truth"], rows), ""] + notes + [""]
    open(os.path.join(STUDY, "checks", "boundary_sim_1000_output.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
