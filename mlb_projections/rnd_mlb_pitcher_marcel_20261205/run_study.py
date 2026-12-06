"""MLB pitcher Marcel vs naive baselines and five preregistered candidates (PREREG.md).
Usage: run_study.py [--derive-only]   (derive-only stops before any test season is graded)."""
import itertools, json, os, sys
import numpy as np
import pandas as pd
from pmarcel_lib import (Data, COMPS, CI_, STATS, TUNE, TEST, K_TANGO_IP, project, derive, baseline_rates, actuals, wstats,
                         ip_forecast, HERE)

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
DERIVE_ONLY = "--derive-only" in sys.argv
data = Data()
curves = data.fit_aging()
C = len(COMPS)
print("FIP constant (2015-2023 pooled): %.3f" % data.cfip)
print("League ER per BaseRuns run:", {s: round(v, 3) for s, v in data.er_per_bsr.items()})
print("Fitted aging curves (log C relative to age 21; every 2 years):")
for c in ["so", "bb", "hr", "h", "er"]:
    print("  %-4s " % c + " ".join("%d:%+.3f" % (a, curves[c][a]) for a in range(21, 39, 2)))

H = {t: data.history(t) for t in TUNE + TEST}
A = {t: actuals(data, H[t]) for t in TUNE + TEST}
PER_BF = [c for c in COMPS if c not in ("bf", "er", "r")]
PER_OUT = ["bf", "er", "r"]


def run(t, spec):
    """Stats dict and per-out rates on graded rows."""
    Ht, At = H[t], A[t]
    kind = spec.get("kind", "marcel")
    if kind in ("last", "three"):
        rate = baseline_rates(Ht, kind)
        bad = ~np.isfinite(rate).all(1)
        rate[bad] = data.lg[t - 1]                         # no outs in history: league average (few rows)
        st = derive(data, rate, t, era_mode="raw")
        lgst = derive(data, data.lg[t - 1][None, :], t, era_mode="raw")
        for s in st:                                       # e.g. BABIP with 0 balls in play last season: league value
            st[s] = np.where(np.isfinite(st[s]), st[s], lgst[s][0])
    else:
        kw = {k: spec[k] for k in ("K", "aging", "lam", "rho") if k in spec}
        rate = project(data, Ht, **kw)
        st = derive(data, rate, t, Ht, era_mode=spec.get("era_mode", "marcel"), lam_b=spec.get("lam_b", 0.0), sc=spec.get("sc"))
    ok = At["ok"]
    return {s: v[ok] for s, v in st.items()}, rate[ok]


def sse(seasons, spec, stat):
    tot = 0.0
    for t in seasons:
        st, _ = run(t, spec)
        w = A[t]["w"][stat]
        e = np.where(w > 0, st[stat] - A[t]["st"][stat], 0.0)
        tot += (w * e * e).sum()
    return tot


def sse_comp(seasons, spec):
    """Per-component squared error vector: per-BF rate (BF-weighted) for PER_BF comps, per-out rate (outs-weighted) for bf/er/r."""
    tot = np.zeros(C)
    for t in seasons:
        _, rate = run(t, spec)
        cnt, bf, outs = A[t]["cnt"], A[t]["bf"], A[t]["outs"]
        for j, c in enumerate(COMPS):
            if c in PER_OUT:
                m = outs > 0
                e = rate[m, j] - cnt[m, j] / outs[m]
                tot[j] += (outs[m] * e * e).sum()
            else:
                e = rate[:, j] / rate[:, CI_["bf"]] - cnt[:, j] / bf
                tot[j] += (bf * e * e).sum()
    return tot


def wtot(seasons, stat):
    return sum(A[t]["w"][stat].sum() for t in seasons)


MARCEL = dict(kind="marcel")
pct = lambda e, b: 100 * (np.sqrt(e / b) - 1)
base = {s: sse(TUNE, MARCEL, s) for s in STATS}
base_comp = sse_comp(TUNE, MARCEL)
print("\nTUNING (targets %s): Marcel RMSE " % TUNE + " ".join("%s %.4f" % (s, np.sqrt(base[s] / wtot(TUNE, s))) for s in STATS))
for b in ("last", "three"):
    print("  %-5s " % b + " ".join("%s %+.1f%%" % (s, pct(sse(TUNE, dict(kind=b), s), base[s])) for s in STATS) + "  (vs Marcel)")

# ---------- candidate tuners (each can run inside a current structure) ----------
KGRID = [25, 50, 100, 150, 200, 268, 400, 600, 900, 1200, 1800, 2700]
LGRID = np.arange(0, 1.51, .25)
BGRID = np.arange(0, 40.1, 2); KAGRID = [0, 250, 500, 1000, 2000, 4000]
RGRID = [0, .25, .5, .75, 1.0]
FIT = {"so", "bb", "hr", "h", "hbp", "er", "r", "d2", "t3"}


def tune_K(spec):
    """bf held at the current K; every other comp's K chosen on its own error; then bf's K on its own per-out error."""
    cur = np.broadcast_to(np.asarray(spec.get("K", K_TANGO_IP), float), (C,)).copy()
    errs = []
    for k in KGRID:
        kv = np.full(C, float(k)); kv[CI_["bf"]] = cur[CI_["bf"]]
        errs.append(sse_comp(TUNE, dict(spec, K=kv)))
    errs = np.array(errs)
    Kc = np.array([KGRID[i] for i in errs.argmin(0)], float)
    Kc[CI_["bf"]] = cur[CI_["bf"]]
    eb = [sse_comp(TUNE, dict(spec, K=np.where(np.arange(C) == CI_["bf"], k, Kc)))[CI_["bf"]] for k in KGRID]
    Kc[CI_["bf"]] = KGRID[int(np.argmin(eb))]
    return dict(K=Kc), errs


def tune_aging(spec):
    errs = np.array([sse_comp(TUNE, dict(spec, aging=["fit" if c in FIT else "tango" for c in COMPS], lam=np.full(C, l))) for l in LGRID])
    lam = LGRID[errs.argmin(0)]
    return dict(aging=["fit" if c in FIT else "tango" for c in COMPS], lam=lam), errs


def tune_b(spec):
    best = min((sse(TUNE, dict(spec, era_mode=m, lam_b=l), "era"), m, l) for m in ("fip", "bsr") for l in np.round(np.arange(0, 1.01, .1), 1))
    return dict(era_mode=best[1], lam_b=best[2]), best[0]


def tune_sc(spec):
    best = min((sse(TUNE, dict(spec, sc=dict(beta=b, Ka=ka)), "era"), b, ka) for b, ka in itertools.product(BGRID, KAGRID))
    return dict(sc=dict(beta=float(best[1]), Ka=best[2])), best[0]


def tune_role(spec):
    best = min((sse(TUNE, dict(spec, rho=r), "era"), r) for r in RGRID)
    return dict(rho=best[1]), best[0]


TUNERS = {"a_compK": tune_K, "b_components": tune_b, "c_statcast": tune_sc, "d_aging": tune_aging, "e_role": tune_role}
CANDS = {}
pa, kerr = tune_K(MARCEL); CANDS["a_compK"] = pa
print("\na. tuned K (weighted IP) by component:", dict(zip(COMPS, pa["K"].astype(int))))
print("   tuning comp RMSE change vs Marcel %:", {c: round(pct(kerr.min(0)[j], base_comp[j]), 2) for j, c in enumerate(COMPS) if c != "bf"})
pd_, derr = tune_aging(MARCEL); CANDS["d_aging"] = pd_
print("d. tuned lambda:", dict(zip(COMPS, pd_["lam"])))
print("   tuning comp RMSE change vs Marcel %:", {c: round(pct(derr.min(0)[j], base_comp[j]), 2) for j, c in enumerate(COMPS) if c in FIT})
pb, eb = tune_b(MARCEL); CANDS["b_components"] = pb
print("b. ERA from components:", pb, "tuning ERA %+.2f%%" % pct(eb, base["era"]))
for m in ("fip", "bsr"):
    print("   %s lam grid ERA %%: " % m + " ".join("%.1f:%+.2f" % (l, pct(sse(TUNE, dict(era_mode=m, lam_b=l), "era"), base["era"])) for l in (0, .2, .4, .6, .8, 1.0)))
pc, ec = tune_sc(MARCEL); CANDS["c_statcast"] = pc
print("c. Statcast:", pc, "tuning ERA %+.2f%%" % pct(ec, base["era"]))
pe, ee = tune_role(MARCEL); CANDS["e_role"] = pe
print("e. role rho:", pe, "tuning ERA %+.2f%%" % pct(ee, base["era"]))
print("   role pools 2023 per-BF K%%: starters %.3f relievers %.3f" % (data.lg_role[2023][0][CI_["so"]] / data.lg_role[2023][0][CI_["bf"]],
                                                                   data.lg_role[2023][1][CI_["so"]] / data.lg_role[2023][1][CI_["bf"]]))

print("\nTuning ERA / FIP RMSE change vs Marcel %:")
for k, v in CANDS.items():
    print("  %-13s ERA %+.2f%%  FIP %+.2f%%  K %+.2f%%  BB %+.2f%%  HR %+.2f%%  BABIP %+.2f%%" % (
        k, *(pct(sse(TUNE, v, s), base[s]) for s in ("era", "fip", "k", "bb", "hr", "babip"))))

# reliability teaching table: consecutive seasons both >= 400 BF, later <= 2023
pp = data.pit[(data.pit.bf >= 400)]
a = pp[pp.season < 2023].copy(); a["season"] += 1
pr = a.merge(pp[pp.season <= 2023], on=["season", "player_id"], suffixes=("_p", "_n"))
bab = lambda d, s: (d["h" + s] - d["hr" + s]) / (d["bf" + s] - d["so" + s] - d["bb" + s] - d["hbp" + s] - d["hr" + s] - d["sh" + s] - d["ci" + s])
rel = {}
for nm, f in (("K%", lambda d, s: d["so" + s] / d["bf" + s]), ("BB%", lambda d, s: d["bb" + s] / d["bf" + s]),
              ("HR%", lambda d, s: d["hr" + s] / d["bf" + s]), ("BABIP", bab), ("ERA", lambda d, s: 27 * d["er" + s] / d["outs" + s])):
    r = np.corrcoef(f(pr, "_p"), f(pr, "_n"))[0, 1]
    rel[nm] = (round(r, 3), round(pr.bf_p.mean() * (1 - r) / r))
print("\nYear-to-year r and implied regression (BF of league average, one season), pairs >= 400 BF, n=%d:" % len(pr), rel)

# ---------- combined: greedy forward selection on tuning ERA ----------
greedy, chosen, cur = {}, [], base["era"]
while True:
    trials = {}
    for k, tuner in TUNERS.items():
        if k in chosen:
            continue
        piece, _ = tuner(dict(greedy))
        spec = dict(greedy, **piece)
        trials[k] = (sse(TUNE, spec, "era"), spec)
    if not trials:
        break
    k, (e, spec) = min(trials.items(), key=lambda kv: kv[1][0])
    if e >= cur:
        break
    print("  greedy step: + %-13s tuning ERA RMSE %.4f (%+.2f%% vs Marcel)" % (k, np.sqrt(e / wtot(TUNE, "era")), pct(e, base["era"])))
    chosen.append(k); greedy = spec; cur = e
CANDS["combined"] = greedy
show = lambda v: {k: (np.round(np.asarray(vv, float), 2).tolist() if k in ("K", "lam") else vv) for k, vv in v.items() if k != "aging"}
print("Combined (greedy):", chosen, show(greedy))
print("   tuning " + " ".join("%s %+.2f%%" % (s, pct(sse(TUNE, greedy, s), base[s])) for s in STATS))

settings = {k: {kk: (np.asarray(vv).tolist() if isinstance(vv, (np.ndarray, list, tuple)) else vv) for kk, vv in v.items()} for k, v in CANDS.items()}
json.dump(dict(settings=settings, greedy_order=chosen, cfip=data.cfip), open(os.path.join(OUT, "settings.json"), "w"), indent=1, default=float)
if DERIVE_ONLY:
    print("\n--derive-only: stopping before the test seasons.")
    sys.exit(0)

# ---------- TEST (read once) ----------
METHODS = {"marcel": MARCEL, "last": dict(kind="last"), "three": dict(kind="three"), **CANDS}
rows = []
for t in TEST:
    Ht = H[t]
    wO = (np.array([3, 2, 1]) * Ht["O"]).sum(1) / 3.0
    s_role = np.where(Ht["gs_share"] >= .5, "SP", "RP")
    for name, spec in METHODS.items():
        st, _ = run(t, spec)
        ok = A[t]["ok"]
        df = pd.DataFrame({"season": t, "method": name, "player_id": A[t]["ids"], "age": A[t]["age"], "wip": wO[ok], "role": s_role[ok],
                           "ip": A[t]["ip"]})
        for s in STATS:
            df["p_" + s] = st[s]; df["a_" + s] = A[t]["st"][s]; df["w_" + s] = A[t]["w"][s]
        rows.append(df)
R = pd.concat(rows, ignore_index=True)
R.to_csv(os.path.join(OUT, "test_rows.csv.gz"), index=False)
print("\n================ TEST seasons %s ================" % TEST)
mr = R[R.method == "marcel"]
print("Graded pitcher-seasons:", mr.groupby("season").size().to_dict(), "players:", mr.player_id.nunique(),
      "BF:", {t: int(A[t]["bf"].sum()) for t in TEST}, "IP:", {t: int(A[t]["ip"].sum()) for t in TEST})


def grade(df, s):
    return wstats(df["p_" + s].values, df["a_" + s].values, df["w_" + s].values)


def bias_removed_rmse(df, s):
    out = 0.0
    for t, g in df.groupby("season"):
        w = g["w_" + s].values; e = (g["p_" + s] - g["a_" + s]).values
        e = np.where(w > 0, e, 0)
        b = (w * e).sum() / w.sum()
        out += (w * (e - b) ** 2).sum()
    return np.sqrt(out / df["w_" + s].sum())


players = np.sort(R.player_id.unique())
pidx = {p: i for i, p in enumerate(players)}
rng = np.random.default_rng(7)
counts = rng.multinomial(len(players), np.full(len(players), 1 / len(players)), size=2000)


def player_sums(df, s):
    w = df["w_" + s].values
    e = np.where(w > 0, df["p_" + s] - df["a_" + s], 0.0)
    i = df.player_id.map(pidx).values
    return np.bincount(i, weights=w * e * e, minlength=len(players)), np.bincount(i, weights=w, minlength=len(players))


def boot_pct(df_c, df_b, s):
    a, w = player_sums(df_c, s); b, _ = player_sums(df_b, s)
    rc = np.sqrt(counts @ a / (counts @ w)); rb = np.sqrt(counts @ b / (counts @ w))
    d = 100 * (rc / rb - 1)
    return 100 * (np.sqrt(a.sum() / b.sum()) - 1), np.percentile(d, 2.5), np.percentile(d, 97.5)


M = {k: R[R.method == k].reset_index(drop=True) for k in METHODS}
summary = {}
print("\n--- Full grades, test pooled (rates BF-weighted, BABIP BIP-weighted, ERA/FIP IP-weighted) ---")
for s in STATS:
    print("\n%s" % s)
    print("  %-13s %8s %8s %9s %6s %8s  | RMSE by season %s" % ("method", "MAE", "RMSE", "bias", "corr", "RMSE-nb", TEST))
    for k in METHODS:
        g = grade(M[k], s); br = bias_removed_rmse(M[k], s)
        per = [grade(M[k][M[k].season == t], s)["rmse"] for t in TEST]
        perb = [grade(M[k][M[k].season == t], s)["bias"] for t in TEST]
        summary[(k, s)] = dict(g, rmse_nobias=br, per=per)
        print("  %-13s %8.4f %8.4f %+9.4f %6.3f %8.4f  | %s | bias %s" % (k, g["mae"], g["rmse"], g["bias"], g["corr"], br,
                                                                       " ".join("%.4f" % x for x in per), " ".join("%+.4f" % x for x in perb)))

print("\n--- Marcel vs naive baselines: RMSE change of Marcel vs baseline (pooled, 95% player bootstrap) ---")
for b in ("last", "three"):
    for s in STATS:
        p, lo, hi = boot_pct(M["marcel"], M[b], s)
        print("  Marcel vs %-5s %-5s %+6.1f%% [%+.1f, %+.1f]" % (b, s, p, lo, hi))

print("\n--- Candidates vs Marcel: RMSE change %, pooled [95% CI], by season, bias-removed change, verdict (ERA rule) ---")
verdicts = {}
for k in CANDS:
    for s in STATS:
        p, lo, hi = boot_pct(M[k], M["marcel"], s)
        per = [100 * (summary[(k, s)]["per"][i] / summary[("marcel", s)]["per"][i] - 1) for i in range(3)]
        nb = 100 * (summary[(k, s)]["rmse_nobias"] / summary[("marcel", s)]["rmse_nobias"] - 1)
        ok = hi < 0 and max(per) <= 1.0
        v = "PASS" if ok else ("FAIL (no clear gain)" if p < 0 else "FAIL (worse or tied)")
        if abs(p) < 1e-9:
            v = "unchanged"
        verdicts[(k, s)] = (p, lo, hi, per, nb, v)
        print("  %-13s %-5s %+6.2f%% [%+.2f, %+.2f] | %s | nb %+.2f%% | %s" % (k, s, p, lo, hi, " / ".join("%+.2f" % x for x in per), nb, v))
pd.DataFrame([dict(method=k, stat=s, pct=v[0], lo=v[1], hi=v[2], s2024=v[3][0], s2025=v[3][1], s2026=v[3][2], nobias_pct=v[4], verdict=v[5])
              for (k, s), v in verdicts.items()]).to_csv(os.path.join(OUT, "test_verdicts.csv"), index=False)

print("\n--- Subsets (exploratory): ERA and FIP RMSE change vs Marcel [95% CI] ---")
subs = {"prior SP (GS/G>=.5)": lambda d: d.role == "SP", "prior RP": lambda d: d.role == "RP",
        "light history (<200 wIP)": lambda d: d.wip < 200, "middle (200-600 wIP)": lambda d: (d.wip >= 200) & (d.wip < 600),
        "heavy (600+ wIP)": lambda d: d.wip >= 600, "target IP>=100 (outcome-selected)": lambda d: d.ip >= 100}
for nm, f in subs.items():
    mm = M["marcel"][f(M["marcel"])]
    line = "  %-34s n=%4d  Marcel ERA rmse %.3f bias %+.3f |" % (nm, len(mm), grade(mm, "era")["rmse"], grade(mm, "era")["bias"])
    for k in ["last", "three"] + list(CANDS):
        mk = M[k][f(M[k])]
        p, lo, hi = boot_pct(mk, mm, "era")
        line += " %s %+.1f [%+.1f,%+.1f]" % (k, p, lo, hi)
    print(line)
    line = "  %-34s FIP:" % ""
    for k in list(CANDS):
        mk = M[k][f(M[k])]
        p, lo, hi = boot_pct(mk, mm, "fip")
        line += " %s %+.1f [%+.1f,%+.1f]" % (k, p, lo, hi)
    print(line)

print("\n--- ERA by age band (target-season age): bias and RMSE, Marcel vs combined ---")
for lo_, hi_ in [(19, 25), (26, 29), (30, 33), (34, 45)]:
    sel = lambda d: d[(d.age >= lo_) & (d.age <= hi_)]
    gm, gc = grade(sel(M["marcel"]), "era"), grade(sel(M["combined"]), "era")
    print("  %d-%d n=%d  Marcel bias %+.3f rmse %.3f | combined bias %+.3f rmse %.3f" % (lo_, hi_, len(sel(M["marcel"])), gm["bias"], gm["rmse"], gc["bias"], gc["rmse"]))

print("\n--- IP forecast (Marcel 0.5/0.1/+25..60 by GS/G) ---")
for t in TEST:
    Ht = H[t]; f = ip_forecast(Ht); last = Ht["O"][:, 0] / 3
    act = np.zeros(len(f)); act[A[t]["ok"]] = A[t]["ip"]
    ok = A[t]["ok"]
    reg = last >= 100
    print("  %d all projected n=%d (no %d row: %d)  MAE Marcel %.1f  same-as-last %.1f  bias Marcel %+.1f | pitched in %d: MAE %.1f vs %.1f | 100+ IP last season n=%d: MAE %.1f vs %.1f bias %+.1f" % (
        t, len(f), t, (~ok).sum(), np.abs(f - act).mean(), np.abs(last - act).mean(), (f - act).mean(), t,
        np.abs(f - act)[ok].mean(), np.abs(last - act)[ok].mean(), reg.sum(), np.abs(f - act)[reg].mean(), np.abs(last - act)[reg].mean(), (f - act)[reg].mean()))
