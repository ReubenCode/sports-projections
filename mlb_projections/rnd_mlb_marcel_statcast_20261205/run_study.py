"""MLB hitter Marcel vs naive baselines and five preregistered candidates (PREREG.md).
Usage: run_study.py [--derive-only]   (derive-only stops before any test season is graded)."""
import itertools, json, os, sys
import numpy as np
import pandas as pd
from marcel_lib import (Data, COMPS, CI_, STATS, TUNE, TEST, project, derive, baseline_rates, actuals, wstats, HERE)

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
DERIVE_ONLY = "--derive-only" in sys.argv
data = Data()
curves = data.fit_aging()
T, npairs = data.fit_translation()
print("MiLB translation pairs (<=2023):", npairs)
for L in T:
    print("  T[%s] " % L + " ".join("%s %.3f" % (c, T[L][j]) for j, c in enumerate(COMPS)))
print("Fitted aging curves (log C relative to age 21; every 2 years):")
for c in ["hr", "so", "ubb", "s1", "d2", "t3"]:
    print("  %-4s " % c + " ".join("%d:%+.3f" % (a, curves[c][a]) for a in range(21, 39, 2)))

H = {t: data.history(t) for t in TUNE + TEST}
A = {}
for t in TUNE + TEST:
    ok, st, pa = actuals(data, H[t])
    d = data._mlb_idx[t]
    dd = d.loc[H[t]["ids"][ok]]
    crate = dd[COMPS].values / dd.pa.values[:, None]
    valid = np.all([np.isfinite(st[s]) for s in STATS], axis=0)
    A[t] = dict(ok=ok, st={s: v[valid] for s, v in st.items()}, crate=crate[valid], pa=pa[valid], valid=valid,
                ids=H[t]["ids"][ok][valid], age=H[t]["age_t"][ok][valid])


def run(t, spec):
    """spec: dict(kind='marcel'|'last'|'three', project kwargs..., sc=...). Returns (stats dict, comp rates) on graded rows."""
    Ht, At = H[t], A[t]
    kind = spec.get("kind", "marcel")
    if kind in ("last", "three"):
        rate = baseline_rates(Ht, kind)
    else:
        kw = {k: v for k, v in spec.items() if k not in ("kind", "sc")}
        rate = project(data, Ht, **kw)
    st = derive(rate, Ht, spec.get("sc"))
    sel = np.where(At["ok"])[0][At["valid"]]
    return {s: v[sel] for s, v in st.items()}, rate[sel]


def sse(seasons, spec, stat=None, comp=None):
    """PA-weighted squared error pooled over seasons, for a derived stat or a component rate (vector over comps if comp='all')."""
    tot = 0.0
    for t in seasons:
        st, rate = run(t, spec)
        w = A[t]["pa"]
        if comp == "all":
            tot = tot + (w[:, None] * (rate - A[t]["crate"]) ** 2).sum(0)
        elif comp is not None:
            j = CI_[comp]
            tot += (w * (rate[:, j] - A[t]["crate"][:, j]) ** 2).sum()
        else:
            tot += (w * (st[stat] - A[t]["st"][stat]) ** 2).sum()
    return tot


def wtot(seasons):
    return sum(A[t]["pa"].sum() for t in seasons)


MARCEL = dict(kind="marcel")
rm = lambda x, s=TUNE: np.sqrt(x / wtot(s))
log = {}

# ---------- tuning (2018-2023 targets only) ----------
base_comp = sse(TUNE, MARCEL, comp="all")
base_woba, base_obp = sse(TUNE, MARCEL, "woba"), sse(TUNE, MARCEL, "obp")
print("\nTUNING (targets %s), Marcel wOBA RMSE %.5f  OBP %.5f" % (TUNE, rm(base_woba), rm(base_obp)))

# b. component K
KGRID = [100, 200, 300, 450, 600, 900, 1200, 1800, 2400, 3600, 4800, 7200]
kerr = np.array([sse(TUNE, dict(K=k), comp="all") for k in KGRID])
Kb = np.array([KGRID[i] for i in kerr.argmin(0)], float)
print("b. tuned K by component:", dict(zip(COMPS, Kb.astype(int))))
print("   tuning comp RMSE change vs Marcel %:", {c: round(100 * (np.sqrt(kerr.min(0)[j] / base_comp[j]) - 1), 2) for j, c in enumerate(COMPS)})

# reliability-implied K (teaching): consecutive seasons both >= 300 PA, later <= 2023
h = data.hit[data.hit.pa >= 300]
a = h[h.season < 2023].copy(); a["season"] += 1
pr = a.merge(h[h.season <= 2023], on=["season", "player_id"], suffixes=("_p", "_n"))
rel = {}
for c in COMPS + ["bb"]:
    x = pr[c + "_p"] / pr.pa_p; y = pr[c + "_n"] / pr.pa_n
    r = np.corrcoef(x, y)[0, 1]
    mpa = pr.pa_p.mean()
    rel[c] = (round(r, 3), round(mpa * (1 - r) / r))
print("   year-to-year r and implied K (single-season PA of league average), pairs>=300 PA, n=%d:" % len(pr), rel)
# BABIP stickiness for the teaching note
for df, sfx in ((pr, "_p"), (pr, "_n")):
    pass
bab = lambda d, s: (d["h" + s] - d["hr" + s]) / (d["ab" + s] - d["so" + s] - d["hr" + s] + d["sf" + s])
print("   BABIP year-to-year r = %.3f" % np.corrcoef(bab(pr, "_p"), bab(pr, "_n"))[0, 1])

# c. era
era_all = tuple(COMPS)
cerr = sse(TUNE, dict(era=era_all), comp="all")
era_comps = tuple(c for j, c in enumerate(COMPS) if cerr[j] < base_comp[j])
print("c. era: tuning comp RMSE change %:", {c: round(100 * (np.sqrt(cerr[j] / base_comp[j]) - 1), 2) for j, c in enumerate(COMPS)},
      " wOBA %.2f%%" % (100 * (np.sqrt(sse(TUNE, dict(era=era_all), "woba") / base_woba) - 1)))

# d. fitted aging, lambda per component
LGRID = np.arange(0, 1.51, .25)
derr = np.array([sse(TUNE, dict(aging="fit", lam=np.full(len(COMPS), l)), comp="all") for l in LGRID])
lam_d = LGRID[derr.argmin(0)]
fit_comps = [c for j, c in enumerate(COMPS) if derr.min(0)[j] < base_comp[j]]
print("d. tuned lambda:", dict(zip(COMPS, lam_d)), " comps beating Tango on tuning:", fit_comps)

# e. MiLB
MGRID = [0, .1, .2, .3, .5, .7, 1.0]
eerr = [sse(TUNE, dict(milb_m=m), "woba") for m in MGRID]
m_e = MGRID[int(np.argmin(eerr))]
print("e. MiLB m grid wOBA RMSE:", {m: round(rm(e), 5) for m, e in zip(MGRID, eerr)}, "-> m", m_e)

# a. Statcast
BGRID = np.round(np.arange(0, 1.51, .1), 2); KAGRID = [0, 300, 600, 1200, 2400]
best = None
for b, ka in itertools.product(BGRID, KAGRID):
    e = sse(TUNE, dict(sc=dict(beta=b, Ka=ka)), "woba")
    if best is None or e < best[0]:
        best = (e, b, ka)
bestb = None
for b, ka in itertools.product(BGRID, KAGRID):
    e = sse(TUNE, dict(sc=dict(beta=0, Ka=ka, beta_ba=b, Ka_ba=ka)), "obp")
    if bestb is None or e < bestb[0]:
        bestb = (e, b, ka)
SC_A = dict(beta=best[1], Ka=best[2], beta_ba=bestb[1], Ka_ba=bestb[2])
print("a. Statcast: beta %.1f Ka %d (tuning wOBA %.5f vs %.5f); beta_ba %.1f Ka_ba %d (OBP %.5f vs %.5f)" %
      (best[1], best[2], rm(best[0]), rm(base_woba), bestb[1], bestb[2], rm(bestb[0]), rm(base_obp)))

CANDS = {
    "a_statcast": dict(sc=SC_A),
    "b_compK": dict(K=Kb),
    "c_era": dict(era=era_all),
    "d_aging": dict(aging="fit", lam=lam_d),
    "e_milb": dict(milb_m=m_e),
}
# ---------- combined (structure from tuning) ----------
cand_woba = {k: sse(TUNE, v, "woba") for k, v in CANDS.items()}
print("\nTuning wOBA RMSE change vs Marcel %:", {k: round(100 * (np.sqrt(v / base_woba) - 1), 2) for k, v in cand_woba.items()})
aging_modes = ["fit" if c in fit_comps else "tango" for c in COMPS]
comb = dict(era=era_comps, milb_m=m_e if cand_woba["e_milb"] < base_woba else 0.0, aging=aging_modes, lam=lam_d)
kerr2 = np.array([sse(TUNE, dict(comb, K=k), comp="all") for k in KGRID])
comb["K"] = np.array([KGRID[i] for i in kerr2.argmin(0)], float)
if cand_woba["a_statcast"] < base_woba:
    bc = None
    for b, ka in itertools.product(BGRID, KAGRID):
        e = sse(TUNE, dict(comb, sc=dict(beta=b, Ka=ka)), "woba")
        if bc is None or e < bc[0]:
            bc = (e, b, ka)
    bcb = None
    for b, ka in itertools.product(BGRID, KAGRID):
        e = sse(TUNE, dict(comb, sc=dict(beta=0, Ka=ka, beta_ba=b, Ka_ba=ka)), "obp")
        if bcb is None or e < bcb[0]:
            bcb = (e, b, ka)
    comb["sc"] = dict(beta=bc[1], Ka=bc[2], beta_ba=bcb[1], Ka_ba=bcb[2])
CANDS["combined"] = comb
print("Combined structure:", {k: (list(v) if isinstance(v, (tuple, np.ndarray)) else v) for k, v in comb.items() if k != "lam"})
print("Combined tuning wOBA RMSE change %%: %.2f" % (100 * (np.sqrt(sse(TUNE, comb, "woba") / base_woba) - 1)))
for c in ["obp", "hr", "so"]:
    print("   %s %.2f%%" % (c, 100 * (np.sqrt(sse(TUNE, comb, c) / sse(TUNE, MARCEL, c)) - 1)))

# ---------- amendment (PREREG_AMENDMENT.md, before the test read): greedy forward selection on tuning wOBA ----------
def tune_sc(spec):
    bw = min(((sse(TUNE, dict(spec, sc=dict(beta=b, Ka=ka)), "woba"), b, ka) for b, ka in itertools.product(BGRID, KAGRID)))
    bo = min(((sse(TUNE, dict(spec, sc=dict(beta=0, Ka=ka, beta_ba=b, Ka_ba=ka)), "obp"), b, ka) for b, ka in itertools.product(BGRID, KAGRID)))
    return dict(beta=bw[1], Ka=bw[2], beta_ba=bo[1], Ka_ba=bo[2])


PIECES = {"e_milb": dict(milb_m=m_e), "d_aging": dict(aging=aging_modes, lam=lam_d), "c_era": dict(era=era_comps), "b_compK": dict(K=Kb)}
greedy, chosen, cur = {}, [], base_woba
while True:
    trials = {}
    for k, v in PIECES.items():
        if k not in chosen:
            trials[k] = (sse(TUNE, dict(greedy, **v), "woba"), dict(greedy, **v))
    if "a_statcast" not in chosen:
        s_ = tune_sc(greedy)
        trials["a_statcast"] = (sse(TUNE, dict(greedy, sc=s_), "woba"), dict(greedy, sc=s_))
    k, (e, spec) = min(trials.items(), key=lambda kv: kv[1][0])
    if e >= cur:
        break
    print("  greedy step: + %-10s tuning wOBA RMSE %.5f (%+.2f%% vs Marcel)" % (k, rm(e), 100 * (np.sqrt(e / base_woba) - 1)))
    chosen.append(k); greedy = spec; cur = e
if "sc" in greedy:                       # statcast re-tuned on the final structure, as in the prereg combined
    greedy["sc"] = tune_sc({k: v for k, v in greedy.items() if k != "sc"})
CANDS["combined_greedy"] = greedy
print("Greedy combined (amendment):", chosen, {k: (list(v) if isinstance(v, (tuple, np.ndarray)) else v) for k, v in greedy.items() if k != "lam"})
for c in ["woba", "obp", "hr", "so"]:
    print("   %s %.2f%%" % (c, 100 * (np.sqrt(sse(TUNE, greedy, c) / sse(TUNE, MARCEL, c)) - 1)))

settings = {k: {kk: (vv.tolist() if isinstance(vv, np.ndarray) else (list(vv) if isinstance(vv, tuple) else vv)) for kk, vv in v.items()}
            for k, v in CANDS.items()}
json.dump(dict(settings=settings, T={L: T[L].tolist() for L in T}, npairs=npairs), open(os.path.join(OUT, "settings.json"), "w"), indent=1, default=float)
if DERIVE_ONLY:
    print("\n--derive-only: stopping before the test seasons.")
    sys.exit(0)

# ---------- TEST (read once) ----------
METHODS = {"marcel": MARCEL, "last": dict(kind="last"), "three": dict(kind="three"), **CANDS}
rows = []
for t in TEST:
    for name, spec in METHODS.items():
        st, _ = run(t, spec)
        df = pd.DataFrame({"season": t, "method": name, "player_id": A[t]["ids"], "pa": A[t]["pa"], "age": A[t]["age"]})
        for s in STATS:
            df["p_" + s] = st[s]; df["a_" + s] = A[t]["st"][s]
        rows.append(df)
R = pd.concat(rows, ignore_index=True)
R.to_csv(os.path.join(OUT, "test_rows.csv"), index=False)
print("\n================ TEST seasons %s ================" % TEST)
print("Graded player-seasons:", {t: int(len(A[t]["pa"])) for t in TEST}, "players:", R[R.method == "marcel"].player_id.nunique(),
      "PA:", {t: int(A[t]["pa"].sum()) for t in TEST})


def grade(df, s):
    return wstats(df["p_" + s].values, df["a_" + s].values, df.pa.values)


def bias_removed_rmse(df, s):
    e = df["p_" + s] - df["a_" + s]
    w = df.pa
    out = 0.0
    for t, g in df.assign(e=e).groupby("season"):
        b = (g.pa * g.e).sum() / g.pa.sum()
        out += (g.pa * (g.e - b) ** 2).sum()
    return np.sqrt(out / w.sum())


players = np.sort(R.player_id.unique())
pidx = {p: i for i, p in enumerate(players)}
rng = np.random.default_rng(7)
counts = rng.multinomial(len(players), np.full(len(players), 1 / len(players)), size=2000)


def player_sums(df, s):
    e2 = df.pa * (df["p_" + s] - df["a_" + s]) ** 2
    sse_p = np.bincount(df.player_id.map(pidx), weights=e2, minlength=len(players))
    w_p = np.bincount(df.player_id.map(pidx), weights=df.pa, minlength=len(players))
    return sse_p, w_p


def boot_pct(df_c, df_b, s):
    a, w = player_sums(df_c, s); b, _ = player_sums(df_b, s)
    rc = np.sqrt(counts @ a / (counts @ w)); rb = np.sqrt(counts @ b / (counts @ w))
    d = 100 * (rc / rb - 1)
    return 100 * (np.sqrt(a.sum() / b.sum()) - 1), np.percentile(d, 2.5), np.percentile(d, 97.5)


M = {k: R[R.method == k].reset_index(drop=True) for k in METHODS}
summary = {}
print("\n--- Full grades, test pooled (PA-weighted per-PA rates) ---")
for s in STATS:
    print("\n%s" % s)
    print("  %-11s %8s %8s %9s %6s %8s  | RMSE by season %s" % ("method", "MAE", "RMSE", "bias", "corr", "RMSE-nb", TEST))
    for k in METHODS:
        g = grade(M[k], s); br = bias_removed_rmse(M[k], s)
        per = [grade(M[k][M[k].season == t], s)["rmse"] for t in TEST]
        summary[(k, s)] = dict(g, rmse_nobias=br, per=per)
        print("  %-11s %8.5f %8.5f %+9.5f %6.3f %8.5f  | %s" % (k, g["mae"], g["rmse"], g["bias"], g["corr"], br, " ".join("%.5f" % x for x in per)))

print("\n--- Marcel vs naive baselines: RMSE change of Marcel vs baseline (pooled, 95% player bootstrap) ---")
for base in ("last", "three"):
    for s in ["woba", "obp", "hr", "so", "bb"]:
        p, lo, hi = boot_pct(M["marcel"], M[base], s)
        print("  Marcel vs %-5s %-5s %+6.1f%% [%+.1f, %+.1f]" % (base, s, p, lo, hi))

print("\n--- Candidates vs Marcel: RMSE change %, pooled [95% CI], by season, bias-removed change, verdict (wOBA rule) ---")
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
        if s in ("woba", "obp", "hr", "so", "bb") or k in ("b_compK", "d_aging", "combined"):
            print("  %-11s %-5s %+6.2f%% [%+.2f, %+.2f] | %s | nb %+.2f%% | %s" % (k, s, p, lo, hi, " / ".join("%+.2f" % x for x in per), nb, v))

# >= 300 PA subset
print("\n--- Subset: target-season PA >= 300 (RMSE, pooled) ---")
for s in ["woba", "obp", "hr", "so"]:
    print("  %-5s " % s + "  ".join("%s %.5f" % (k, grade(M[k][M[k].pa >= 300], s)["rmse"]) for k in ["marcel", "last", "three", "a_statcast", "combined"]))

# by age band for combined vs marcel (wOBA)
print("\n--- wOBA by age band (target-season age): bias and RMSE, Marcel vs combined ---")
for lo_, hi_ in [(19, 25), (26, 29), (30, 33), (34, 45)]:
    sel = lambda d: d[(d.age >= lo_) & (d.age <= hi_)]
    gm, gc = grade(sel(M["marcel"]), "woba"), grade(sel(M["combined"]), "woba")
    print("  %d-%d n=%d  Marcel bias %+.4f rmse %.4f | combined bias %+.4f rmse %.4f" % (lo_, hi_, len(sel(M["marcel"])), gm["bias"], gm["rmse"], gc["bias"], gc["rmse"]))

# PA forecast
print("\n--- PA forecast (Marcel 0.5/0.1/+200) vs actual, graded rows ---")
for t in TEST:
    Ht = H[t]; sel = np.where(A[t]["ok"])[0][A[t]["valid"]]
    P = Ht["P"]; fpa = (0.5 * P[:, 0] + 0.1 * P[:, 1] + 200)[sel]; last = P[sel, 0]
    act = A[t]["pa"]
    absent = (~A[t]["ok"]).sum()
    print("  %d n=%d  MAE Marcel %.0f  last-season PA %.0f  bias Marcel %+.0f   (projected but no %d PA: %d players)" %
          (t, len(act), np.abs(fpa - act).mean(), np.abs(last - act).mean(), (fpa - act).mean(), t, absent))

# Secondary: rookies (no MLB PA in t-1..t-3, MiLB there): league average vs MiLB translated
print("\n--- Secondary (exploratory): rookies with MiLB history, league average vs MiLB-translated (m=%.1f, K=1200, Tango age) ---" % max(m_e, .5))
rk = []
for t in TEST:
    Hr = data.history(t, rookies=True)
    d = data._mlb_idx[t]; d = d[(d.pa >= 1) & ~d.index.isin(data.mlb.player_id[data.mlb.pitcher])]
    ok = np.isin(Hr["ids"], d.index)
    dd = d.loc[Hr["ids"][ok]]
    act = derive(dd[COMPS].values / dd.pa.values[:, None])
    lgr = np.tile(data.lg[t - 1], (ok.sum(), 1))
    lgst = derive(lgr)
    tr = derive(project(data, Hr, milb_m=max(m_e, .5))[ok])
    valid = np.all([np.isfinite(act[s]) for s in STATS], axis=0)
    rk.append((t, dd.pa.values[valid], {s: act[s][valid] for s in STATS}, {s: lgst[s][valid] for s in STATS}, {s: tr[s][valid] for s in STATS}))
for s in ["woba", "obp", "hr", "so"]:
    w = np.concatenate([x[1] for x in rk]); a_ = np.concatenate([x[2][s] for x in rk])
    l_ = np.concatenate([x[3][s] for x in rk]); t_ = np.concatenate([x[4][s] for x in rk])
    gl, gt = wstats(l_, a_, w), wstats(t_, a_, w)
    print("  %-5s n=%d PA=%d  league avg RMSE %.5f bias %+.4f | MiLB-translated RMSE %.5f bias %+.4f corr %.3f (%+.1f%%)" %
          (s, len(w), w.sum(), gl["rmse"], gl["bias"], gt["rmse"], gt["bias"], gt["corr"], 100 * (gt["rmse"] / gl["rmse"] - 1)))

pd.DataFrame([dict(method=k, stat=s, pct=v[0], lo=v[1], hi=v[2], s2024=v[3][0], s2025=v[3][1], s2026=v[3][2], nobias_pct=v[4], verdict=v[5])
              for (k, s), v in verdicts.items()]).to_csv(os.path.join(OUT, "test_verdicts.csv"), index=False)

# ---------- Rays 2027 (illustration) ----------
print("\n--- Rays 2027 projections from <=2026 (2026 Rays non-pitchers, PA >= 50) ---")
H27 = data.history(2027)
d26 = data._mlb_idx[2026]
rays = d26[(d26.team == "Tampa Bay Rays") & (d26.pa >= 50)]
pos = {p: i for i, p in enumerate(H27["ids"])}
mr = derive(project(data, H27), H27); cr_ = project(data, H27, **{k: v for k, v in comb.items() if k != "sc"}); cr = derive(cr_, H27, comb.get("sc"))
gr = derive(project(data, H27, **{k: v for k, v in greedy.items() if k != "sc"}), H27, greedy.get("sc"))
P = H27["P"]; fpa = 0.5 * P[:, 0] + 0.1 * P[:, 1] + 200
out = []
for pid, r in rays.sort_values("pa", ascending=False).iterrows():
    i = pos[pid]
    a26 = derive((r[COMPS].values.astype(float) / r.pa)[None, :])
    out.append(dict(name=r["name"], age27=int(H27["age_t"][i]), pa26=int(r.pa), hr26=int(r.hr), woba26=a26["woba"][0], obp26=a26["obp"][0],
                    k26=a26["so"][0], pa27=round(fpa[i]), m_woba=mr["woba"][i], c_woba=cr["woba"][i], m_obp=mr["obp"][i], c_obp=cr["obp"][i],
                    m_hr=mr["hr"][i] * fpa[i], c_hr=cr["hr"][i] * fpa[i], m_k=mr["so"][i], c_k=cr["so"][i], g_woba=gr["woba"][i], g_obp=gr["obp"][i], g_hr=gr["hr"][i] * fpa[i], g_k=gr["so"][i],
                    xgap=(np.array([5, 4, 3]) * H27["SPA"][i] * H27["GW"][i]).sum() / max((np.array([5, 4, 3]) * H27["SPA"][i]).sum(), 1)))
rays_df = pd.DataFrame(out)
rays_df.to_csv(os.path.join(OUT, "rays_2027.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(rays_df.round(3).to_string(index=False))
