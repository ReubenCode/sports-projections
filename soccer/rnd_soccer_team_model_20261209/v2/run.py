#!/usr/bin/env python3
"""v2 soccer team-model study driver (PREREG.md).

  python run.py --synth   synthetic plant/recover, leak check, v1 reproduction    -> out/synth.txt
  python run.py --tune    tuning seasons only (loader cuts test rows): kappa grid -> out/tune.txt, out/tuned.json
  python run.py --test    the ONE real run on the test seasons                    -> out/test.txt, out/results.json,
                                                                                     out/ratings_latest.csv,
                                                                                     cache/preds_test.csv.gz
At most 4 worker processes, one thread each.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import argparse
import gzip
import importlib.util
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import models as M  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
CACHE = HERE / "cache"
V1 = HERE.parent / "v1"
WORKERS = 4

EU = ["EPL", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]
LEAGUES = ["EPL", "MLS", "LaLiga", "Bundesliga", "SerieA", "Ligue1"]
EU_TUNE = [f"{y}-{(y + 1) % 100:02d}" for y in range(2012, 2016)]
EU_TEST = [f"{y}-{(y + 1) % 100:02d}" for y in range(2016, 2026)]
MLS_TUNE = [str(y) for y in range(2015, 2019)]
MLS_TEST = [str(y) for y in range(2019, 2027)]
FRESH = {"EPL": ["2026-27"]}  # partial current season, reported only
TEST_CUT = {"EU": pd.Timestamp("2016-07-01"), "MLS": pd.Timestamp("2019-01-01")}
MLS_FIRST = "2013"
V1_SETTINGS = {"EU": (730, 0.4), "MLS": (365, 0.2)}  # v1 tuned half-life, prior sd (v1 out/tuned.json)
KAPPA_GRID = [1, 2, 4, 8, 16, 32, 64]
XG_TEST = {"EPL": ["2024-25", "2025-26"], "MLS": ["2024", "2025", "2026"],
           "LaLiga": ["2024-25", "2025-26"], "Bundesliga": ["2024-25", "2025-26"],
           "SerieA": ["2024-25", "2025-26"], "Ligue1": ["2024-25", "2025-26"]}
NONINF = 0.003  # non-inferiority margin for 1X2 log loss vs v1 (a)
LINES = []


def say(s=""):
    print(s, flush=True)
    LINES.append(str(s))


def grp(lg):
    return "MLS" if lg == "MLS" else "EU"


def load(mode):
    df = pd.read_csv(CACHE / "matches.csv.gz", parse_dates=["date"], dtype={"season": str})
    df = df[(df.league != "MLS") | (df.season >= MLS_FIRST)]
    if mode == "tune":
        keep = np.where(df["league"] == "MLS", df["date"] < TEST_CUT["MLS"], df["date"] < TEST_CUT["EU"])
        df = df[keep]
        assert not df["season"].isin(EU_TEST + MLS_TEST + ["2026-27"]).any(), "tuning mode must not load test seasons"
    return df.reset_index(drop=True)


def total_ll(tpmf, hg, ag):
    t = np.minimum(hg + ag, tpmf.shape[1] - 1)
    return -np.log(np.maximum(tpmf[np.arange(len(t)), t], 1e-15))


# ------------------------------------------------------------------ tuning
def _tune(args):
    lg, df, kappa = args
    L = M.League(df)
    hl, sg = V1_SETTINGS[grp(lg)]
    tune = EU_TUNE if grp(lg) == "EU" else MLS_TUNE
    m = np.isin(L.season, tune)
    variants = ("base", "a", "b", "c") if kappa == 1 else ("c",)
    r = M.walk(L, hl, sg, m, variants=variants, kappa=kappa)
    out = []
    for v in variants:
        p = r[v]
        assert not np.isnan(p["pH"][m]).any(), (lg, v)
        out.append({"league": lg, "variant": v, "kappa": kappa, "n": int(m.sum()),
                    "tll": float(total_ll(p["tpmf"][m], L.hg[m], L.ag[m]).sum()),
                    "ll": float(M.logloss3(p["pH"][m], p["pD"][m], p["pA"][m], L.out[m]).sum()),
                    "p3": float(p["p3"][m].sum()), "y3": float(((L.hg + L.ag)[m] >= 3).sum()),
                    "et": p["et"][m].tolist(), "t": (L.hg + L.ag)[m].tolist()})
    return out


def tune():
    df = load("tune")
    say(f"TUNING (rows loaded {len(df)}; max date EU {df[df.league != 'MLS'].date.max().date()}, "
        f"MLS {df[df.league == 'MLS'].date.max().date()}); half-life/prior sd fixed at v1: {V1_SETTINGS}")
    say(f"kappa grid {KAPPA_GRID}; criterion: mean total-goals log loss over the tuning seasons, pooled (EU) / MLS")
    tasks = [(lg, df[df.league == lg], k) for lg in LEAGUES for k in KAPPA_GRID]
    t0 = time.time()
    with Pool(WORKERS) as pool:
        res = [x for r in pool.map(_tune, tasks, chunksize=1) for x in r]
    say(f"tuning compute {time.time() - t0:.0f} s")
    tab = pd.DataFrame(res)
    chosen = {}
    for g, lgs in (("EU", EU), ("MLS", ["MLS"])):
        say(f"\n{g}: tuning seasons, pooled over {lgs}")
        say("  variant kappa  n      total-goals LL  1X2 LL   P(3+) pred/obs   projected-total slope")
        rows = []
        for (v, k), t in tab[tab.league.isin(lgs)].groupby(["variant", "kappa"]):
            n = t.n.sum()
            et = np.concatenate([np.array(x) for x in t.et])
            tt = np.concatenate([np.array(x) for x in t.t])
            rows.append((v, k, n, t.tll.sum() / n, t.ll.sum() / n, t.p3.sum() / n, t.y3.sum() / n, M.slope(et, tt)))
        for r in sorted(rows, key=lambda z: (z[0], z[1])):
            say(f"  {r[0]:4s} {r[1]:5d}  {r[2]:5d}  {r[3]:.5f}         {r[4]:.5f}  {r[5]:.3f}/{r[6]:.3f}      {r[7]:.2f}")
        cs = sorted([r for r in rows if r[0] == "c"], key=lambda z: z[3])
        best = cs[0][3]
        near = sorted([r[1] for r in cs if r[3] <= best + 0.0005])
        pick = near[0]
        chosen[g] = pick
        say(f"  best kappa {cs[0][1]} (total LL {best:.5f}); within 0.0005: {near}; CHOSEN kappa {pick} (smallest in tie)")
        if pick == KAPPA_GRID[-1]:
            say("  NOTE: chosen value is at the grid edge")
    (OUT / "tuned.json").write_text(json.dumps({"kappa": chosen, "v1": V1_SETTINGS}, indent=1) + "\n")
    (OUT / "tune.txt").write_text("\n".join(LINES) + "\n")


# ------------------------------------------------------------------ test
def _run_league(args):
    lg, df, kappa = args
    L = M.League(df)
    hl, sg = V1_SETTINGS[grp(lg)]
    seasons = (MLS_TEST if lg == "MLS" else EU_TEST) + FRESH.get(lg, [])
    m = np.isin(L.season, seasons)
    has_xg = not np.isnan(L.hxg[np.isin(L.season, XG_TEST[lg])]).all()
    variants = ("base", "a", "b", "c", "d") if has_xg else ("base", "a", "b", "c")
    res = M.walk(L, hl, sg, m, variants=variants, kappa=kappa, keep_ratings=True)
    pr = pd.DataFrame({"league": lg, "season": L.season, "date": L.df["date"].dt.date.astype(str),
                       "week": L.week.astype(str), "home": L.df["home"], "away": L.df["away"],
                       "hg": L.hg, "ag": L.ag, "out": L.out})
    tp = {}
    for v in variants:
        for k in M.KEYS:
            pr[f"{v}_{k}"] = res[v][k]
        tp[v] = total_ll(np.nan_to_num(res[v]["tpmf"], nan=1.0), L.hg, L.ag)
        pr[f"{v}_tll"] = np.where(np.isnan(res[v]["pH"]), np.nan, tp[v])
    pr = pr[m].reset_index(drop=True)
    return lg, pr, res["meta"], res["ratings"], has_xg


def _cl_sums(clusters, cols):
    u, inv = np.unique(clusters, return_inverse=True)
    return u, inv, {k: np.bincount(inv, v, len(u)) for k, v in cols.items()}


def boot_draws(nclu, B=2000, seed=1):
    return np.random.default_rng(seed).integers(0, nclu, size=(B, nclu))


def slope_ci(x, y, clusters, draws=None):
    u, inv, s = _cl_sums(clusters, {"n": np.ones_like(x), "x": x, "y": y, "xx": x * x, "xy": x * y})
    D = boot_draws(len(u)) if draws is None else draws
    n, sx, sy, sxx, sxy = (s[k][D].sum(1) for k in ("n", "x", "y", "xx", "xy"))
    b = (sxy - sx * sy / n) / (sxx - sx * sx / n)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def evaluate(pr, lg, models, judged):
    """judged: list of seasons scored for the verdict (pooled)."""
    pr = pr[pr.season.isin(judged)].reset_index(drop=True)
    o = pr["out"].to_numpy()
    cl = pr["week"].to_numpy()
    hg = pr["hg"].to_numpy(float)
    ag = pr["ag"].to_numpy(float)
    tot = hg + ag
    y3 = (tot >= 3).astype(float)
    R = {"n": int(len(pr)), "seasons": sorted(pr.season.unique()), "models": {}}
    ll = {}
    tll = {}
    for v in models:
        pH, pD, pA = (pr[f"{v}_{k}"].to_numpy() for k in ("pH", "pD", "pA"))
        assert not np.isnan(pH).any(), (lg, v)
        ll[v] = M.logloss3(pH, pD, pA, o)
        tll[v] = pr[f"{v}_tll"].to_numpy()
        r = {"ll": float(ll[v].mean()), "tll": float(tll[v].mean())}
        p3 = pr[f"{v}_p3"].to_numpy()
        r["p3_bands"], r["p3_bands_ok"] = M.band_calib(p3, y3)
        r["p3_pred"], r["p3_obs"] = float(p3.mean()), float(y3.mean())
        r["p3_mean_ok"] = abs(r["p3_pred"] - r["p3_obs"]) <= 0.02
        et = pr[f"{v}_et"].to_numpy()
        r["tot_pred"], r["tot_obs"] = float(et.mean()), float(tot.mean())
        r["tot_slope"] = M.slope(et, tot)
        r["tot_slope_ci"] = list(slope_ci(et, tot, cl))
        r["tot_slope_ok"] = 0.80 <= r["tot_slope"] <= 1.20
        eh = pr[f"{v}_eh"].to_numpy()
        ea = pr[f"{v}_ea"].to_numpy()
        tp = np.concatenate([eh, ea])
        ta = np.concatenate([hg, ag])
        tcl = np.concatenate([cl, cl])
        r["team_bands"], r["team_bands_ok"] = M.goal_band_calib(tp, ta)
        r["team_slope"] = M.slope(tp, ta)
        r["team_slope_ci"] = list(slope_ci(tp, ta, tcl))
        r["team_slope_ok"] = 0.85 <= r["team_slope"] <= 1.15
        r["home_pred"], r["home_obs"] = float(eh.mean()), float(hg.mean())
        r["away_pred"], r["away_obs"] = float(ea.mean()), float(ag.mean())
        r["home_bias_ci"] = list(M.cluster_boot(eh - hg, cl))
        r["away_bias_ci"] = list(M.cluster_boot(ea - ag, cl))
        r["bias_ok"] = abs(r["home_pred"] - r["home_obs"]) <= 0.05 and abs(r["away_pred"] - r["away_obs"]) <= 0.05
        r["mae_team"] = float(np.abs(tp - ta).mean())
        r["draw_pred"], r["draw_obs"] = float(pD.mean()), float((o == 1).mean())
        r["p3_by_season"] = {s: [float(p3[pr.season.to_numpy() == s].mean()), float(y3[pr.season.to_numpy() == s].mean())]
                             for s in R["seasons"]}
        r["tot_by_season"] = {s: [float(et[pr.season.to_numpy() == s].mean()), float(tot[pr.season.to_numpy() == s].mean())]
                              for s in R["seasons"]}
        R["models"][v] = r
    for v in models:
        r = R["models"][v]
        if v != "base":
            d = ll["base"] - ll[v]
            r["dll_base"] = float(d.mean())
            r["dll_base_ci"] = list(M.cluster_boot(d, cl))
            r["dll_base_by_season"] = {s: float(d[pr.season.to_numpy() == s].mean()) for s in R["seasons"]}
        if v not in ("base", "a"):
            d = ll[v] - ll["a"]
            r["ll_vs_a"] = float(d.mean())
            r["ll_vs_a_ci"] = list(M.cluster_boot(d, cl))
            r["noninf_ok"] = r["ll_vs_a_ci"][1] <= NONINF
            dt = tll["a"] - tll[v]
            r["tll_gain_vs_a"] = float(dt.mean())
            r["tll_gain_vs_a_ci"] = list(M.cluster_boot(dt, cl))
            items = {"p3_bands": r["p3_bands_ok"], "p3_mean": r["p3_mean_ok"], "tot_slope": r["tot_slope_ok"],
                     "team_bands": r["team_bands_ok"], "team_bias": r["bias_ok"], "team_slope": r["team_slope_ok"],
                     "wdl_noninf": r["noninf_ok"]}
            r["items"] = items
            r["pass"] = all(items.values())
            # "can't tell" (MLS reading): every failed item's 95% interval reaches the passing range
            reach = {
                "tot_slope": r["tot_slope_ci"][0] <= 1.20 and r["tot_slope_ci"][1] >= 0.80,
                "team_slope": r["team_slope_ci"][0] <= 1.15 and r["team_slope_ci"][1] >= 0.85,
                "team_bias": (r["home_bias_ci"][0] <= 0.05 and r["home_bias_ci"][1] >= -0.05 and
                              r["away_bias_ci"][0] <= 0.05 and r["away_bias_ci"][1] >= -0.05),
                "wdl_noninf": r["ll_vs_a_ci"][0] <= NONINF,
                "p3_mean": False, "p3_bands": False, "team_bands": False,  # these rules already carry their own margin
            }
            failed = [k for k, ok in items.items() if not ok]
            r["failed"] = failed
            r["verdict"] = "PASS" if not failed else ("CAN'T TELL" if all(reach[k] for k in failed) else "FAIL")
    return R


def fmt_model(v, r):
    s = (f"  {v:4s} 1X2 LL {r['ll']:.4f}  total-goals LL {r['tll']:.4f}  P(3+) {r['p3_pred']:.3f}/{r['p3_obs']:.3f} "
         f"bands {'ok' if r['p3_bands_ok'] else 'FAIL'} mean {'ok' if r['p3_mean_ok'] else 'FAIL'}  "
         f"total {r['tot_pred']:.3f}/{r['tot_obs']:.3f} slope {r['tot_slope']:.2f} [{r['tot_slope_ci'][0]:.2f}, "
         f"{r['tot_slope_ci'][1]:.2f}]\n"
         f"       team goals: home {r['home_pred']:.3f}/{r['home_obs']:.3f} away {r['away_pred']:.3f}/{r['away_obs']:.3f} "
         f"(bias CI home [{r['home_bias_ci'][0]:+.3f}, {r['home_bias_ci'][1]:+.3f}] away [{r['away_bias_ci'][0]:+.3f}, "
         f"{r['away_bias_ci'][1]:+.3f}]) slope {r['team_slope']:.2f} [{r['team_slope_ci'][0]:.2f}, {r['team_slope_ci'][1]:.2f}] "
         f"bands {'ok' if r['team_bands_ok'] else 'FAIL'}  MAE {r['mae_team']:.3f}  draw {r['draw_pred']:.3f}/{r['draw_obs']:.3f}")
    if "dll_base" in r:
        s += f"\n       1X2 gain vs base {r['dll_base']:+.4f} [{r['dll_base_ci'][0]:+.4f}, {r['dll_base_ci'][1]:+.4f}]"
    if "ll_vs_a" in r:
        s += (f"  1X2 LL minus v1(a) {r['ll_vs_a']:+.4f} [{r['ll_vs_a_ci'][0]:+.4f}, {r['ll_vs_a_ci'][1]:+.4f}] "
              f"(non-inferiority {NONINF}: {'ok' if r['noninf_ok'] else 'FAIL'})  total-goals LL gain vs a "
              f"{r['tll_gain_vs_a']:+.4f} [{r['tll_gain_vs_a_ci'][0]:+.4f}, {r['tll_gain_vs_a_ci'][1]:+.4f}]"
              f"\n       VERDICT {r['verdict']}" + (f" (failed: {', '.join(r['failed'])})" if r["failed"] else ""))
    return s


def bands_txt(rows):
    return "; ".join(f"{b['band']} n{b['n']} {b['pred']:.3f}/{b['obs']:.3f}"
                     f"{'' if b['pass'] or not b['judged'] else ' FAIL'}{'' if b['judged'] else ' (n<100)'}" for b in rows)


def test():
    T = json.loads((OUT / "tuned.json").read_text())
    df = load("test")
    say(f"TEST RUN (one real run). v1 settings {V1_SETTINGS}; tuned kappa {T['kappa']}")
    tasks = [(lg, df[df.league == lg], T["kappa"][grp(lg)]) for lg in LEAGUES]
    t0 = time.time()
    with Pool(WORKERS) as pool:
        out = pool.map(_run_league, tasks, chunksize=1)
    say(f"compute {time.time() - t0:.0f} s")
    results = {"tuned": T, "leagues": {}}
    allp = []
    rat_rows = []
    for lg, pr, meta, ratings, has_xg in out:
        allp.append(pr)
        main_seasons = MLS_TEST if lg == "MLS" else EU_TEST
        R = {"main": evaluate(pr, lg, ["base", "a", "b", "c"], main_seasons), "n_fits": meta["n_fits"]}
        if has_xg:
            R["xg"] = evaluate(pr, lg, ["base", "a", "b", "c", "d"], XG_TEST[lg])
            R["xg"]["c_minus_d"] = {}
            sub = pr[pr.season.isin(XG_TEST[lg])]
            for nm, col in (("1X2", None), ("total", "tll")):
                if col is None:
                    o = sub.out.to_numpy()
                    dd = M.logloss3(sub.c_pH, sub.c_pD, sub.c_pA, o) - M.logloss3(sub.d_pH, sub.d_pD, sub.d_pA, o)
                else:
                    dd = (sub[f"c_{col}"] - sub[f"d_{col}"]).to_numpy()
                dd = np.asarray(dd)
                R["xg"]["c_minus_d"][nm] = [float(dd.mean()), *M.cluster_boot(dd, sub.week.to_numpy())]
        if lg in FRESH:
            R["fresh"] = evaluate(pr, lg, ["base", "a", "b", "c"] + (["d"] if has_xg else []), FRESH[lg])
        results["leagues"][lg] = R
        for v, rr in ratings.items():
            att, de = np.array(rr["att"]), np.array(rr["def"])
            for t, nm, a_, d_ in zip(rr["teams"], rr["names"], att, de):
                rat_rows.append({"league": lg, "model": v, "as_of_week": rr["week"], "season_of_refit": rr["season"],
                                 "team_id": t, "team": nm, "att": a_, "def": d_, "alpha_h": rr["alpha_h"],
                                 "alpha_a": rr["alpha_a"], "rho": rr["rho"]})
    with gzip.open(CACHE / "preds_test.csv.gz", "wt") as f:
        pd.concat(allp).to_csv(f, index=False)
    pd.DataFrame(rat_rows).round(5).to_csv(OUT / "ratings_last_refit_raw.csv", index=False)
    for lg in LEAGUES:
        R = results["leagues"][lg]
        for part in ("main", "xg", "fresh"):
            if part not in R:
                continue
            E = R[part]
            say(f"\n=== {lg} [{part}] seasons {E['seasons'][0]}..{E['seasons'][-1]}  matches {E['n']}")
            for v, r in E["models"].items():
                say(fmt_model(v, r))
            if part == "xg":
                for k, x in E["c_minus_d"].items():
                    say(f"  {k} LL(c) - LL(d) = {x[0]:+.4f} [{x[1]:+.4f}, {x[2]:+.4f}] (positive = xG ratings better)")
            if part == "main":
                for v, r in E["models"].items():
                    say(f"  P(3+) bands {v}: {bands_txt(r['p3_bands'])}")
                    say(f"  team-goal bands {v}: {bands_txt(r['team_bands'])}")
                for v in ("a", "b", "c"):
                    r = E["models"][v]
                    say(f"  by season {v} total pred/obs: " + "  ".join(f"{s} {x[0]:.2f}/{x[1]:.2f}"
                                                                       for s, x in r["tot_by_season"].items()))
                    if "dll_base_by_season" in r:
                        say(f"  by season {v} 1X2 gain vs base: " + "  ".join(f"{s} {x:+.3f}"
                                                                           for s, x in r["dll_base_by_season"].items()))
    say("\nVERDICTS (main test seasons; EPL decides the page, MLS judged separately, other leagues reported):")
    for lg in LEAGUES:
        E = results["leagues"][lg]["main"]["models"]
        say(f"  {lg:10s} " + "  ".join(f"{v}: {E[v]['verdict']}" for v in ("b", "c")))
        if "xg" in results["leagues"][lg]:
            X = results["leagues"][lg]["xg"]["models"]
            say(f"  {'':10s} xG seasons: " + "  ".join(f"{v}: {X[v]['verdict']}" for v in ("b", "c", "d")))
    (OUT / "results.json").write_text(json.dumps(results, indent=1, default=float) + "\n")
    (OUT / "test.txt").write_text("\n".join(LINES) + "\n")


# ------------------------------------------------------------------ synthetic
def round_robin(n):
    teams = list(range(n))
    rounds = []
    for r in range(n - 1):
        pairs = []
        for i in range(n // 2):
            a, b = teams[i], teams[n - 1 - i]
            pairs.append((a, b) if (r + i) % 2 == 0 else (b, a))
        rounds.append(pairs)
        teams = [teams[0]] + [teams[-1]] + teams[1:-1]
    return rounds + [[(b, a) for a, b in p] for p in rounds]


AH_TRUE, AA_TRUE, RHO_TRUE = math.log(1.70), math.log(1.25), -0.08


def synth_league(seed, n_seasons=8, nteam=20, override=None, drift=0.01, promote=True, sd=0.25):
    from scipy.stats import poisson
    rng = np.random.default_rng(seed)
    att = rng.normal(0, sd, nteam)
    de = rng.normal(0, sd, nteam)
    names = [f"T{i:02d}" for i in range(nteam)]
    nxt = nteam
    rows, truth = [], []
    rng2 = np.random.default_rng(override[1]) if override else None
    k = np.arange(M.GRID)
    for s in range(n_seasons):
        start = pd.Timestamp(f"{2010 + s}-08-07")
        for rd, pairs in enumerate(round_robin(nteam)):
            day = start + pd.Timedelta(days=7 * rd)
            att += rng.normal(0, drift, nteam)
            de += rng.normal(0, drift, nteam)
            for h, a in pairs:
                lam = math.exp(AH_TRUE + att[h] + de[a])
                mu = math.exp(AA_TRUE + att[a] + de[h])
                g = M.grid_probs(np.array([lam]), np.array([mu]), RHO_TRUE)
                J = np.outer(poisson.pmf(k, lam), poisson.pmf(k, mu))
                J[0, 0] *= 1 - lam * mu * RHO_TRUE
                J[0, 1] *= 1 + lam * RHO_TRUE
                J[1, 0] *= 1 + mu * RHO_TRUE
                J[1, 1] *= 1 - RHO_TRUE
                J /= J.sum()
                gg = rng2 if (override and day >= override[0]) else rng
                c = gg.choice(M.GRID * M.GRID, p=J.ravel())
                rows.append({"league": "SYN", "season": f"S{s + 1}", "date": day, "home": names[h], "away": names[a],
                             "hg": int(c // M.GRID), "ag": int(c % M.GRID),
                             "hxg": lam * gg.gamma(8, 1 / 8), "axg": mu * gg.gamma(8, 1 / 8)})
                truth.append({"pH": g["pH"][0], "pD": g["pD"][0], "pA": g["pA"][0], "lam": lam, "mu": mu,
                              "att_h": att[h], "def_h": de[h], "att_a": att[a], "def_a": de[a]})
        if promote:
            for i in np.argsort(att - de)[:3]:
                names[i] = f"T{nxt:02d}"
                nxt += 1
                att[i] = rng.normal(-0.2, 0.15)
                de[i] = rng.normal(0.2, 0.15)
    both = pd.concat([pd.DataFrame(rows), pd.DataFrame(truth)], axis=1)
    both = both.sort_values(["date", "home"], kind="stable").reset_index(drop=True)
    return both[list(rows[0])], both[list(truth[0])]


def load_v1_models():
    spec = importlib.util.spec_from_file_location("v1models", V1 / "models.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def synth():
    say("SYNTHETIC CHECK (PREREG 'Synthetic check'); truth: alpha_h log 1.70, alpha_a log 1.25, att/def sd 0.25, rho -0.08")
    ok_all = True
    # (1) static recovery of the league level, 10 seasons pooled, no drift, no promotion, sigma 10
    d10, t10 = synth_league(7, n_seasons=10, drift=0.0, promote=False)
    L = M.League(d10)
    n = len(L.teams)
    xp = M.fit(L.h, L.a, L.hg.astype(float), L.ag.astype(float), np.ones(len(L.hg)), n, np.zeros(n), np.zeros(n), 10.0,
               True, True, 1.0)
    ta = np.zeros(n)
    td = np.zeros(n)
    np.add.at(ta, L.h, t10.att_h.to_numpy())
    np.add.at(td, L.h, t10.def_h.to_numpy())
    cnt = np.bincount(L.h, minlength=n)
    ta /= cnt
    td /= cnt
    # truth re-expressed against the truth's own team mean (the fit's ratings are deviations from the league mean)
    ah_t = AH_TRUE + ta.mean() + td.mean()
    aa_t = AA_TRUE + ta.mean() + td.mean()
    ca = np.corrcoef(xp[:n], ta)[0, 1]
    cd = np.corrcoef(xp[n:2 * n], td)[0, 1]
    ok = ca >= 0.95 and cd >= 0.95 and abs(xp[2 * n] - ah_t) <= 0.03 and abs(xp[2 * n + 1] - aa_t) <= 0.03
    ok_all &= ok
    say(f"(1) static fit (b), 10 seasons: corr att {ca:.3f}, def {cd:.3f}; alpha_h {xp[2 * n]:.3f} (truth {ah_t:.3f}), "
        f"alpha_a {xp[2 * n + 1]:.3f} (truth {aa_t:.3f}), rho {xp[2 * n + 2]:.3f} -> {'PASS' if ok else 'FAIL'} "
        f"(rule: corr >= 0.95, alphas +-0.03)")
    # (2) walk-forward, MLS-like settings (half-life 365, prior sd 0.2), seasons 3-8
    df, tr = synth_league(11)
    L = M.League(df)
    m = np.isin(L.season, [f"S{i}" for i in range(3, 9)])
    r = M.walk(L, 365, 0.2, m, variants=("base", "a", "b", "c", "d"), kappa=4)
    o = L.out[m]
    lt = M.logloss3(tr.pH.to_numpy()[m], tr.pD.to_numpy()[m], tr.pA.to_numpy()[m], o).mean()
    lls = {v: M.logloss3(r[v]["pH"][m], r[v]["pD"][m], r[v]["pA"][m], o).mean() for v in ("base", "a", "b", "c", "d")}
    lam_t, mu_t = tr.lam.to_numpy()[m].mean(), tr.mu.to_numpy()[m].mean()
    lev = {v: (r[v]["eh"][m].mean(), r[v]["ea"][m].mean()) for v in ("a", "b", "c", "d")}
    ok = (abs(lev["b"][0] - lam_t) <= 0.04 and abs(lev["b"][1] - mu_t) <= 0.04 and
          lls["b"] < lls["base"] and lls["b"] - lt <= 0.02 and lls["c"] - lt <= 0.02)
    ok_all &= ok
    say(f"(2) walk-forward S3-S8 (n {m.sum()}): true mean lam/mu {lam_t:.3f}/{mu_t:.3f}; projected (a) {lev['a'][0]:.3f}/"
        f"{lev['a'][1]:.3f}, (b) {lev['b'][0]:.3f}/{lev['b'][1]:.3f}, (c k=4) {lev['c'][0]:.3f}/{lev['c'][1]:.3f}, "
        f"(d) {lev['d'][0]:.3f}/{lev['d'][1]:.3f}")
    say(f"    1X2 LL truth {lt:.4f}, base {lls['base']:.4f}, a {lls['a']:.4f}, b {lls['b']:.4f}, c {lls['c']:.4f}, "
        f"d {lls['d']:.4f} -> {'PASS' if ok else 'FAIL'} (rule: (b) level within 0.04 of truth both sides; b < base; "
        f"b, c within 0.02 of truth)")
    tt = (L.hg + L.ag)[m]
    say(f"    reported: projected-total slope a {M.slope(r['a']['et'][m], tt):.2f}, b {M.slope(r['b']['et'][m], tt):.2f}, "
        f"c {M.slope(r['c']['et'][m], tt):.2f}; true-mean slope {M.slope(tr.lam.to_numpy()[m] + tr.mu.to_numpy()[m], tt):.2f}")
    # (3) leak check
    cut = pd.Timestamp("2014-12-13")  # mid season S5
    df2, _ = synth_league(11, override=(cut, 99))
    same_before = (df2[df2.date < cut][["hg", "ag"]].to_numpy() == df[df.date < cut][["hg", "ag"]].to_numpy()).all()
    L2 = M.League(df2)
    r2 = M.walk(L2, 365, 0.2, m, variants=("base", "a", "b", "c", "d"), kappa=4)
    wk_cut = M.week_monday(pd.Series([cut])).to_numpy("datetime64[D]")[0]
    before = m & (L.week <= wk_cut)
    after = m & (L.week > wk_cut)
    ident = all(np.array_equal(r[v][k][before], r2[v][k][before]) for v in ("base", "a", "b", "c", "d")
                for k in ("pH", "pD", "pA", "p3", "eh", "ea"))
    differ = all(not np.allclose(r[v]["pH"][after], r2[v]["pH"][after]) for v in ("a", "b", "c", "d"))
    ok = bool(ident and differ and same_before)
    ok_all &= ok
    say(f"(3) leak check: results/xG redrawn from {cut.date()}; {before.sum()} earlier predictions bit-identical: {ident}; "
        f"later predictions changed (a, b, c, d): {differ} -> {'PASS' if ok else 'FAIL'}")
    # (4) model (a) reproduces v1's own code (v1 models.py dc_walk variant 'c') on the synthetic league
    V = load_v1_models()
    rv1 = V.dc_walk(V.League(df), 365, 0.2, m, variants=("c",))
    dmax = max(float(np.nanmax(np.abs(rv1["c"][k][m] - r["a"][k2][m]))) for k, k2 in
               (("pH", "pH"), ("pD", "pD"), ("pA", "pA"), ("eh", "eh"), ("ea", "ea")))
    ok = dmax <= 1e-4
    ok_all &= ok
    say(f"(4) model (a) vs v1 code (dc_walk 'c'), same data and settings: max abs difference {dmax:.2e} -> "
        f"{'PASS' if ok else 'FAIL'} (rule <= 1e-4)")
    # (5) tuning-mode loader
    dfr = load("tune")
    ok5 = (dfr[dfr.league != "MLS"].date.max() < TEST_CUT["EU"]) and (dfr[dfr.league == "MLS"].date.max() < TEST_CUT["MLS"])
    ok_all &= ok5
    say(f"(5) tuning-mode loader: max EU date {dfr[dfr.league != 'MLS'].date.max().date()}, max MLS date "
        f"{dfr[dfr.league == 'MLS'].date.max().date()} -> {'PASS' if ok5 else 'FAIL'}; train < predict asserted on every refit")
    say(f"\nALL MUST CHECKS: {'PASS' if ok_all else 'FAIL'}")
    (OUT / "synth.txt").write_text("\n".join(LINES) + "\n")
    return ok_all


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--synth", action="store_true")
    g.add_argument("--tune", action="store_true")
    g.add_argument("--test", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.synth:
        return 0 if synth() else 1
    if a.tune:
        tune()
    if a.test:
        test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
