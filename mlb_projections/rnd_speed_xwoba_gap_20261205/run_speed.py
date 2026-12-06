"""Sprint-speed credit inside the Statcast blend (PREREG.md). Usage: run_speed.py [--derive-only]
Imports the hitter study's marcel_lib from the main checkout; nothing re-implemented except the speed term."""
import itertools, json, os, sys
import numpy as np
import pandas as pd

MAIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rnd_mlb_marcel_statcast_20261205')
sys.path.insert(0, MAIN)
from marcel_lib import Data, COMPS, STATS, TUNE, TEST, W, project, derive, actuals, wstats   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DERIVE_ONLY = "--derive-only" in sys.argv
D = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
st_ = json.load(open(os.path.join(MAIN, "out", "settings.json")))["settings"]
GREEDY = st_["combined_greedy"]
PLAIN_P = st_["a_statcast"]["sc"]            # beta .6 Ka 600
PLAIN_S = GREEDY["sc"]                       # beta .4 Ka 2400

data = Data()
data.fit_aging()
data.fit_translation()
spd = pd.read_csv(os.path.join(D, "sprint_speed.csv")).set_index(["season", "player_id"]).sprint_speed
spd_by = {s: spd.loc[s] for s in spd.index.get_level_values(0).unique()}

# ---------- speed line f, seasons 2018-2023 only ----------
sav = data.sav.reset_index()
sav = sav[(sav.season >= 2018) & (sav.season <= 2023)].merge(spd.reset_index(), on=["season", "player_id"])
sav["gap"] = sav.xwoba - sav.woba
sav = sav[np.isfinite(sav.gap)]
MU = np.average(sav.sprint_speed, weights=sav.pa)
fb = np.polyfit(sav.sprint_speed - MU, sav.gap, 1, w=np.sqrt(sav.pa))
F_B, F_A = fb
print("f(speed) = %+.5f %+.5f x (speed - %.3f)  [PA-weighted OLS, %d rows 2018-2023]" % (F_A, F_B, MU, len(sav)))
f = lambda sp: np.where(np.isfinite(sp), F_A + F_B * (sp - MU), 0.0)

# ---------- histories and actuals (as in the hitter study) ----------
def build(t):
    H = data.history(t)
    n = len(H["ids"])
    SP = np.full((n, 3), np.nan)
    for i in range(3):
        s = t - 1 - i
        if s in spd_by:
            SP[:, i] = pd.Series(H["ids"]).map(spd_by[s]).values
    H["SP"] = SP
    return H


H = {t: build(t) for t in TUNE + TEST}
A, SEL = {}, {}
for t in TUNE + TEST:
    ok, stt, pa = actuals(data, H[t])
    valid = np.all([np.isfinite(stt[s]) for s in STATS], axis=0)
    A[t] = dict(woba=stt["woba"][valid], pa=pa[valid], ids=H[t]["ids"][ok][valid], age=H[t]["age_t"][ok][valid])
    SEL[t] = np.where(ok)[0][valid]

MARCEL = dict()
GR = {k: v for k, v in GREEDY.items() if k != "sc"}
BASE = {"P": MARCEL, "S": GR}
base_woba = {(k, t): derive(project(data, H[t], **spec), H[t])["woba"][SEL[t]] for k, spec in BASE.items() for t in TUNE + TEST}


def terms(t, Ka):
    Ht, sel = H[t], SEL[t]
    wP = (W[None, :] * Ht["SPA"])[sel]
    GW = Ht["GW"][sel]
    FS = f(Ht["SP"][sel]) * (wP > 0)
    den = np.maximum(wP.sum(1) + Ka, 1e-9)   # Ka=0 and no Savant history: gap term 0 (study code gives NaN there)
    return (wP * (GW - FS)).sum(1) / den, (wP * FS).sum(1) / den


def pred(k, t, beta, Ka, delta):
    G, E = terms(t, Ka)
    return base_woba[(k, t)] + beta * G + delta * E


def sse(k, seasons, beta, Ka, delta):
    return sum((A[t]["pa"] * (pred(k, t, beta, Ka, delta) - A[t]["woba"]) ** 2).sum() for t in seasons)


wtune = sum(A[t]["pa"].sum() for t in TUNE)
rm = lambda e: np.sqrt(e / wtune)
print("\nReproduction on tuning (hitter study: Marcel .03964, plain blend beta .6 Ka 600 .03882, greedy+plain .03767):")
print("  Marcel %.5f | plain P %.5f | greedy base %.5f | plain S (beta .4 Ka 2400) %.5f" % (
    rm(sse("P", TUNE, 0, 0, 0)), rm(sse("P", TUNE, PLAIN_P["beta"], PLAIN_P["Ka"], PLAIN_P["beta"])),
    rm(sse("S", TUNE, 0, 0, 0)), rm(sse("S", TUNE, PLAIN_S["beta"], PLAIN_S["Ka"], PLAIN_S["beta"]))))

BG = np.round(np.arange(0, 1.51, .1), 2); KG = [0, 300, 600, 1200, 2400]
TUNED = {}
for k in ("P", "S"):
    res = sorted((sse(k, TUNE, b, ka, d), b, ka, d) for b, ka, d in itertools.product(BG, KG, BG))
    e, b, ka, d = res[0]
    plain = PLAIN_P if k == "P" else PLAIN_S
    eplain = sse(k, TUNE, plain["beta"], plain["Ka"], plain["beta"])
    # tuning best with delta tied to beta (plain family re-tuned), for the extra-parameter fairness check
    tied = min((sse(k, TUNE, b2, ka2, b2), b2, ka2) for b2, ka2 in itertools.product(BG, KG))
    TUNED[k] = dict(beta=float(b), Ka=int(ka), delta=float(d))
    print("\n[%s] tuned speed blend: beta %.1f Ka %d delta %.1f | tuning wOBA RMSE %.5f vs stored plain %.5f (%+.2f%%) vs re-tuned plain "
          "(beta %.1f Ka %d) %.5f (%+.2f%%)" % (k, b, ka, d, rm(e), rm(eplain), 100 * (rm(e) / rm(eplain) - 1), tied[1], tied[2], rm(tied[0]),
                                                100 * (rm(e) / rm(tied[0]) - 1)))
    print("    next best 3 settings:", [(round(rm(r[0]), 5),) + tuple(r[1:]) for r in res[1:4]])
    tp = {t: 100 * (np.sqrt((A[t]["pa"] * (pred(k, t, b, ka, d) - A[t]["woba"]) ** 2).sum() / A[t]["pa"].sum()) /
                    np.sqrt((A[t]["pa"] * (pred(k, t, plain["beta"], plain["Ka"], plain["beta"]) - A[t]["woba"]) ** 2).sum() / A[t]["pa"].sum()) - 1)
          for t in TUNE}
    print("    tuning per-season change vs stored plain %:", {t: round(v, 2) for t, v in tp.items()})
json.dump(dict(f=dict(a=F_A, b=F_B, mu=MU), tuned=TUNED, plain=dict(P=PLAIN_P, S=PLAIN_S)), open(os.path.join(OUT, "tuned.json"), "w"), indent=1)
if DERIVE_ONLY:
    print("\n--derive-only: stopping before the test seasons.")
    sys.exit(0)

# ---------- TEST (read once) ----------
rows = []
for t in TEST:
    Ht, sel = H[t], SEL[t]
    P = Ht["P"][sel]; SP = Ht["SP"][sel]
    wsp = W[None, :] * P * np.isfinite(SP)
    with np.errstate(invalid="ignore", divide="ignore"):
        spw = np.nansum(wsp * np.nan_to_num(SP), 1) / wsp.sum(1)
    pa_ok = np.isfinite(spw)
    fifth = np.full(len(sel), 0)
    fifth[pa_ok] = pd.qcut(pd.Series(spw[pa_ok]).rank(method="first"), 5, labels=False) + 1
    base = dict(season=t, player_id=A[t]["ids"], pa=A[t]["pa"], a=A[t]["woba"], speed=spw, fifth=fifth)
    G, E = terms(t, 0)
    meth = {"marcel": base_woba[("P", t)],
            "plainP": pred("P", t, PLAIN_P["beta"], PLAIN_P["Ka"], PLAIN_P["beta"]),
            "speedP": pred("P", t, TUNED["P"]["beta"], TUNED["P"]["Ka"], TUNED["P"]["delta"]),
            "greedy": base_woba[("S", t)],
            "plainS": pred("S", t, PLAIN_S["beta"], PLAIN_S["Ka"], PLAIN_S["beta"]),
            "speedS": pred("S", t, TUNED["S"]["beta"], TUNED["S"]["Ka"], TUNED["S"]["delta"])}
    for m_, p in meth.items():
        rows.append(pd.DataFrame(dict(base, method=m_, p=p)))
R = pd.concat(rows, ignore_index=True)
R.to_csv(os.path.join(OUT, "test_rows.csv"), index=False)
M = {k: R[R.method == k].reset_index(drop=True) for k in R.method.unique()}
players = np.sort(R.player_id.unique()); pidx = {p: i for i, p in enumerate(players)}
rng = np.random.default_rng(7)
counts = rng.multinomial(len(players), np.full(len(players), 1 / len(players)), size=2000)


def sums(df, mask):
    d = df[mask]
    e2 = d.pa * (d.p - d.a) ** 2
    ix = d.player_id.map(pidx)
    return np.bincount(ix, weights=e2, minlength=len(players)), np.bincount(ix, weights=d.pa, minlength=len(players))


def chg(c, b, mask):
    """RMSE change % of method c vs b over rows in mask: point, 95% CI (player bootstrap)."""
    a_, w = sums(M[c], mask); b_, _ = sums(M[b], mask)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = 100 * (np.sqrt(counts @ a_ / (counts @ w)) / np.sqrt(counts @ b_ / (counts @ w)) - 1)
    d = d[np.isfinite(d)]
    return 100 * (np.sqrt(a_.sum() / b_.sum()) - 1), np.percentile(d, 2.5), np.percentile(d, 97.5)


def rmse(k, mask):
    d = M[k][mask]
    return wstats(d.p.values, d.a.values, d.pa.values)


allm = np.ones(len(M["marcel"]), bool)
season = M["marcel"].season.values
fifth = M["marcel"].fifth.values
print("\nTUNED:", TUNED, " f:", dict(a=F_A, b=F_B, mu=MU))
print("graded rows %d, players %d; with projection-time speed: %d" % (len(allm), len(players), (fifth > 0).sum()))
GROUPS = [("ALL", allm), ("fastest fifth", fifth == 5), ("fourth", fifth == 4), ("middle", fifth == 3), ("second", fifth == 2),
          ("slowest fifth", fifth == 1), ("no speed history", fifth == 0)]
PAIRS = [("speedP", "plainP"), ("speedP", "marcel"), ("plainP", "marcel"), ("speedS", "plainS"), ("speedS", "greedy"), ("plainS", "greedy")]
print("\n--- wOBA RMSE change %, pooled [95% player-bootstrap CI] | by season 2024 / 2025 / 2026 ---")
for gname, gm in GROUPS:
    print("\n%s (rows %d, PA %d)" % (gname, gm.sum(), M["marcel"].pa[gm].sum()))
    for c, b in PAIRS:
        p, lo, hi = chg(c, b, gm)
        per = [chg(c, b, gm & (season == t))[0] for t in TEST]
        print("  %-7s vs %-7s %+6.2f%% [%+.2f, %+.2f] | %s" % (c, b, p, lo, hi, " / ".join("%+.2f" % x for x in per)))
print("\n--- bias (projection - actual) and RMSE, wOBA, by group ---")
for gname, gm in GROUPS:
    print("%-17s " % gname + "  ".join("%s %+.4f/%.4f" % (k, rmse(k, gm)["bias"], rmse(k, gm)["rmse"]) for k in M))
vP = chg("speedP", "plainP", allm)
perP = [chg("speedP", "plainP", season == t)[0] for t in TEST]
print("\nPASS RULE (P, speed vs plain blend, wOBA): CI hi %+.2f, worst season %+.2f -> %s" % (vP[2], max(perP), "PASS" if vP[2] < 0 and max(perP) <= 1.0 else "FAIL"))
pd.DataFrame([dict(group=g, cand=c, base=b, **dict(zip(["pct", "lo", "hi"], chg(c, b, gm)))) for g, gm in GROUPS for c, b in PAIRS]).to_csv(
    os.path.join(OUT, "test_verdicts.csv"), index=False)

# ---------- 2027 Rays ----------
H27 = data.history(2027)
SP27 = np.full((len(H27["ids"]), 3), np.nan)
for i in range(3):
    SP27[:, i] = pd.Series(H27["ids"]).map(spd_by.get(2026 - i, pd.Series(dtype=float))).values
H27["SP"] = SP27
d26 = data._mlb_idx[2026]
rays = d26[(d26.team == "Tampa Bay Rays") & (d26.pa >= 50)].sort_values("pa", ascending=False)
pos = {p: i for i, p in enumerate(H27["ids"])}
bP = derive(project(data, H27), H27)["woba"]
bS = derive(project(data, H27, **GR), H27)["woba"]
wP27 = W[None, :] * H27["SPA"]
FS27 = f(SP27) * (wP27 > 0)
def term27(Ka):
    den = np.maximum(wP27.sum(1) + Ka, 1e-9)
    return (wP27 * (H27["GW"] - FS27)).sum(1) / den, (wP27 * FS27).sum(1) / den
out = []
for pid, r in rays.iterrows():
    i = pos[pid]
    tp_, ts_ = TUNED["P"], TUNED["S"]
    GP, EP = (x[i] for x in term27(tp_["Ka"])); GP0, EP0 = (x[i] for x in term27(PLAIN_P["Ka"]))
    GS, ES = (x[i] for x in term27(ts_["Ka"])); GS0, ES0 = (x[i] for x in term27(PLAIN_S["Ka"]))
    wsp = (W * H27["P"][i] * np.isfinite(SP27[i]))
    spw = (wsp * np.nan_to_num(SP27[i])).sum() / wsp.sum() if wsp.sum() > 0 else np.nan
    out.append(dict(name=r["name"], pa26=int(r.pa), speed26=SP27[i, 0], speed_w=spw, f_speed=float(f(np.array([spw]))[0]) if np.isfinite(spw) else 0.0,
                    marcel=bP[i], plainP=bP[i] + PLAIN_P["beta"] * (GP0 + EP0), speedP=bP[i] + tp_["beta"] * GP + tp_["delta"] * EP,
                    greedy=bS[i], plainS=bS[i] + PLAIN_S["beta"] * (GS0 + ES0), speedS=bS[i] + ts_["beta"] * GS + ts_["delta"] * ES))
rd = pd.DataFrame(out)
rd["d_plainP"] = rd.plainP - rd.marcel; rd["d_speedP"] = rd.speedP - rd.marcel
rd["d_plainS"] = rd.plainS - rd.greedy; rd["d_speedS"] = rd.speedS - rd.greedy
rd.to_csv(os.path.join(OUT, "rays_2027.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print("\n--- Rays 2027 wOBA projections from <=2026 (2026 Rays, 50+ PA), sorted by speed ---")
print(rd.sort_values("speed_w", ascending=False).round(4).to_string(index=False))
