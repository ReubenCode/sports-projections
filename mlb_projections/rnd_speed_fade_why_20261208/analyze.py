"""All PREREG statistics from out/player_seasons.csv (xstat.py build) + savant_expected.csv + sprint_speed.csv.
Writes out/results.txt and small CSVs. Gap sign: G = wOBA - xwOBA (positive = beat the expected stat)."""
import os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SMOKE = "--smoke" in sys.argv               # code check only: speeds permuted within season, output to the given dir
if SMOKE:
    OUT = sys.argv[sys.argv.index("--smoke") + 1]
D = os.path.expanduser("~/sql_practice/mlb")
EARLY, MID, LATE = [2015, 2016, 2017, 2018, 2019], [2021, 2022, 2023, 2024], [2025, 2026]
PRE, POST = [2021, 2022], [2023, 2024]
SEASONS = EARLY + [2020] + MID + LATE
NB = 2000
if SMOKE:
    EARLY, MID, LATE, SEASONS, NB = [2021, 2022], [2023, 2024], [2025, 2026], list(range(2021, 2027)), 200
LOG = []


def say(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


# ---------------- population ----------------
x = pd.read_csv(os.path.join(D, "savant_expected.csv"))
sp = pd.read_csv(os.path.join(D, "sprint_speed.csv"))[["season", "player_id", "sprint_speed"]]
P = pd.read_csv(os.path.join(OUT, "player_seasons.csv"))
if SMOKE:
    sp["sprint_speed"] = sp.groupby("season").sprint_speed.transform(lambda v: v.sample(frac=1, random_state=1).values)
m = x.merge(sp, on=["season", "player_id"]).merge(P, on=["season", "player_id"], how="left", suffixes=("_lb", ""))
thr = np.where(m.season == 2020, 111, 300)
m = m[(m.pa >= thr) & m.sprint_speed.notna() & m.woba.notna() & m.xwoba.notna()].copy()
say("population rows (300+ PA, 2020 111+, with speed): %d; missing per-PA aggregates: %d" % (len(m), m.pa_n.isna().sum()))
m = m[m.pa_n.notna()].reset_index(drop=True)
d = m.denom
m["woba_e"] = m.woba_num / d
m["x_own"] = m.x_own_pa / d
m["x_evt"] = m.x_evt_pa / d
m["G_sav"] = m.woba - m.xwoba
m["G_own"] = m.woba_e - m.x_own
m["A"] = m.x_own - m.x_evt
m["B"] = m.x_evt - m.xwoba
m["C"] = m.woba - m.woba_e
for c in ["bunt", "untracked", "gb", "ld", "fbpu"]:
    m["c_" + c] = m["res_" + c] / d
m["G_k50"] = m.woba_e - m.x_k50_pa / d
m["G_pool"] = m.woba_e - m.x_pool_pa / d
m["G_evt"] = m.woba_e - m.x_evt
m["wk_mean"] = m.wk_a / m.wk_n.replace(0, np.nan)
m["oth_mean"] = m.oth_a / m.oth_n.replace(0, np.nan)
chk = (m.G_own + m.A + m.B + m.C - m.G_sav).abs().max()
chk2 = (m[["c_bunt", "c_untracked", "c_gb", "c_ld", "c_fbpu"]].sum(axis=1) - m.G_own).abs().max()
say("identity checks (max abs error): G_sav = G_own+A+B+C %.2e ; G_own = sum of class parts %.2e" % (chk, chk2))
say("C = wOBA lb - wOBA e: mean %+.4f sd %.4f; G_sav - G_evt (= B + C): mean %+.4f sd %.4f" % (m.C.mean(), m.C.std(),
    (m.G_sav - m.G_evt).mean(), (m.G_sav - m.G_evt).std()))
say("alignment: mean |PA leaderboard - PA per-PA file| %.2f, rows with |diff|>5: %d; mean |wOBA lb - wOBA e| %.4f, max %.4f" % (
    (m.pa - m.pa_n).abs().mean(), ((m.pa - m.pa_n).abs() > 5).sum(), m.C.abs().mean(), m.C.abs().max()))

m["fifth"] = m.groupby("season").sprint_speed.transform(lambda v: pd.qcut(v.rank(method="first"), 5, labels=False)) + 1
pull_share = m.gb_pull / m.gb_spray.replace(0, np.nan)
m["pull_top3"] = m.assign(ps=pull_share).groupby("season").ps.transform(lambda v: v.rank(pct=True) > 2 / 3)
m["slowpull"] = (m.fifth == 1) & m.pull_top3

# ---------------- bootstrap weights (players move together) ----------------
players = np.sort(m.player_id.unique())
pix = np.searchsorted(players, m.player_id.values)
rng = np.random.default_rng(7)
cnt = rng.multinomial(len(players), np.full(len(players), 1 / len(players)), size=NB).astype(float)
W = np.vstack([np.ones(len(m)), cnt[:, pix]])        # row 0 = point estimate
S = {s: (m.season == s).values for s in SEASONS}


def wstat(mask, xc, yc):
    """slope, r, sd_x, sd_y for rows in mask, every bootstrap draw (row 0 = point)."""
    w = W[:, mask]; xv = m.loc[mask, xc].values; yv = m.loc[mask, yc].values
    sw = w.sum(1); mx = w @ xv / sw; my = w @ yv / sw
    sxy = w @ (xv * yv) / sw - mx * my; sxx = w @ (xv * xv) / sw - mx ** 2; syy = w @ (yv * yv) / sw - my ** 2
    return dict(b=sxy / sxx, r=sxy / np.sqrt(sxx * syy), sdx=np.sqrt(sxx), sdy=np.sqrt(syy))


def wsum(mask, c):
    return W[:, mask] @ m.loc[mask, c].values


def ci(v):
    v = v[1:][np.isfinite(v[1:])]
    if len(v) == 0:
        return np.nan, np.nan
    return np.percentile(v, 2.5), np.percentile(v, 97.5)


def fmt(v, f="%+.4f"):
    lo, hi = ci(v)
    return (f + " [" + f + ", " + f + "]") % (v[0], lo, hi)


def era(dct, seasons):
    return np.mean([dct[s] for s in seasons], axis=0)


# ---------------- reproduction ----------------
say("\n== Reproduction: r(speed, xwOBA - wOBA) per season (prior study: -.23..-.33 2015-19, -.13..-.18 2021-24, -.065 2025, -.058 2026)")
say("  " + "  ".join("%d %+.3f" % (s, -m[S[s]].G_sav.corr(m[S[s]].sprint_speed)) for s in SEASONS if s != 2020))

# ---------------- per-season table ----------------
GAPS = ["G_sav", "G_own", "A", "B", "C", "c_bunt", "c_untracked", "c_gb", "c_ld", "c_fbpu", "G_evt", "G_k50", "G_pool"]
ST = {g: {s: wstat(S[s], "sprint_speed", g) for s in SEASONS} for g in GAPS}
rows = []
say("\n== Per season (n, r and slope x1000 wOBA per ft/s with 95% player-bootstrap CI). 2020 = 111+ PA, flagged, not in eras.")
for s in SEASONS:
    r = dict(season=s, n=int(S[s].sum()), speed_mean=m[S[s]].sprint_speed.mean(), speed_sd=m[S[s]].sprint_speed.std(),
             share_285=(m[S[s]].sprint_speed >= 28.5).mean())
    for g in GAPS:
        r["b_" + g] = ST[g][s]["b"][0] * 1000
        lo, hi = ci(ST[g][s]["b"]); r["b_%s_lo" % g], r["b_%s_hi" % g] = lo * 1000, hi * 1000
        r["r_" + g] = ST[g][s]["r"][0]
        lo, hi = ci(ST[g][s]["r"]); r["r_%s_lo" % g], r["r_%s_hi" % g] = lo, hi
        r["sd_" + g] = ST[g][s]["sdy"][0]
    rows.append(r)
    say("%d n=%4d | r G_sav %+.3f [%+.3f,%+.3f]  r G_own %+.3f [%+.3f,%+.3f] | slopes x1000: sav %+.2f own %+.2f A %+.2f B %+.2f C %+.2f |"
        " own by class: bunt %+.2f untr %+.2f GB %+.2f LD %+.2f FB/PU %+.2f | sd G_sav %.4f G_own %.4f" % (
            s, r["n"], r["r_G_sav"], r["r_G_sav_lo"], r["r_G_sav_hi"], r["r_G_own"], r["r_G_own_lo"], r["r_G_own_hi"], r["b_G_sav"],
            r["b_G_own"], r["b_A"], r["b_B"], r["b_C"], r["b_c_bunt"], r["b_c_untracked"], r["b_c_gb"], r["b_c_ld"], r["b_c_fbpu"],
            r["sd_G_sav"], r["sd_G_own"]))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "season_table.csv"), index=False, float_format="%.5g")

# ---------------- eras, fades, shares ----------------
say("\n== Eras (mean of season values). Slopes x1000 wOBA per ft/s. Fade = later era minus early.")
E = {}
for g in GAPS:
    for k in ("b", "r"):
        dct = {s: ST[g][s][k] for s in SEASONS}
        E[(g, k)] = {n_: era(dct, ss) for n_, ss in (("early", EARLY), ("mid", MID), ("late", LATE))}
for g in GAPS:
    e_ = E[(g, "b")]; rr = E[(g, "r")]
    say("%-12s slope early %s | mid %s | late %s | fade late-early %s | mid-early %s" % (
        g, fmt(e_["early"] * 1000, "%+.2f"), fmt(e_["mid"] * 1000, "%+.2f"), fmt(e_["late"] * 1000, "%+.2f"),
        fmt((e_["late"] - e_["early"]) * 1000, "%+.2f"), fmt((e_["mid"] - e_["early"]) * 1000, "%+.2f")))
    say("%-12s r     early %s | mid %s | late %s | fade late-early %s" % (
        "", fmt(rr["early"], "%+.3f"), fmt(rr["mid"], "%+.3f"), fmt(rr["late"], "%+.3f"), fmt(rr["late"] - rr["early"], "%+.3f")))

say("\n== Shares of the slope fade (exact partition G_sav = G_own + A + B + C; class split of G_own)")
share_rows = []
for later in ("late", "mid"):
    dsav = E[("G_sav", "b")][later] - E[("G_sav", "b")]["early"]
    dd = {g: E[(g, "b")][later] - E[(g, "b")]["early"] for g in GAPS}
    parts = {"measurement (A+B)": dd["A"] + dd["B"], "  A per-event Savant vs own": dd["A"], "  B leaderboard vs per-event": dd["B"],
             "real (G_own)": dd["G_own"], "  bunts": dd["c_bunt"], "  untracked BIP": dd["c_untracked"], "  ground balls": dd["c_gb"],
             "  line drives": dd["c_ld"], "  fly/pop": dd["c_fbpu"], "alignment C": dd["C"]}
    say("%s vs early: Delta b_sav x1000 %s" % (later, fmt(dsav * 1000, "%+.2f")))
    for k_, v in parts.items():
        sh = 100 * v / dsav
        say("   %-30s Delta x1000 %s   share %s" % (k_, fmt(v * 1000, "%+.2f"), fmt(sh, "%+.0f%%")))
        share_rows.append(dict(contrast=later + "-early", part=k_.strip(), delta_x1000=v[0] * 1000, lo=ci(v)[0] * 1000, hi=ci(v)[1] * 1000,
                               share_pct=sh[0], share_lo=ci(sh)[0], share_hi=ci(sh)[1]))
pd.DataFrame(share_rows).to_csv(os.path.join(OUT, "fade_shares.csv"), index=False, float_format="%.4g")

say("\n== r fade split (G_sav): Delta ln r = Delta ln slope + Delta ln sd(speed) - Delta ln sd(G); point values, era means of season logs")
for g in ("G_sav", "G_own"):
    def lmean(key, ss):
        return np.mean([np.log(abs(ST[g][s][key][0])) for s in ss])
    for later, ss in (("mid", MID), ("late", LATE)):
        dl = lambda key: lmean(key, ss) - lmean(key, EARLY)
        say("  %s %s-early: Delta ln r %+.3f = slope %+.3f + sd(speed) %+.3f - sd(G) %+.3f" % (
            g, later, dl("r"), dl("b"), dl("sdx"), dl("sdy")))

say("\n== H1-b verdict inputs (fixed in PREREG)")
dsav = E[("G_sav", "b")]["late"] - E[("G_sav", "b")]["early"]
down = E[("G_own", "b")]["late"] - E[("G_own", "b")]["early"]
dmeas = (E[("A", "b")]["late"] + E[("B", "b")]["late"]) - (E[("A", "b")]["early"] + E[("B", "b")]["early"])
lo, hi = ci(down)
say("  Delta b_own CI includes 0: %s ; |Delta b_own| < half |Delta b_sav|: %s -> 'stays at old strength': %s" % (
    lo <= 0 <= hi, abs(down[0]) < abs(dsav[0]) / 2, (lo <= 0 <= hi) and abs(down[0]) < abs(dsav[0]) / 2))
shm = 100 * dmeas / dsav; slo, shi = ci(shm)
verdict = ("explains none" if slo <= 0 <= shi else "explains none: CI below 0, measurement works AGAINST the fade (case the PREREG rule"
           " did not name)" if shi < 0 else ("explains most" if shm[0] >= 50 else "explains part"))
say("  measurement share %+.0f%% [%+.0f, %+.0f] -> %s" % (shm[0], slo, shi, verdict))

say("\n== Sensitivity: slope fade (late-early, x1000) for other x-stats; r late-early")
for g in ("G_own", "G_k50", "G_pool", "G_evt"):
    say("  %-7s slope fade %s  r early %+.3f late %+.3f" % (g, fmt((E[(g, "b")]["late"] - E[(g, "b")]["early"]) * 1000, "%+.2f"),
                                                          E[(g, "r")]["early"][0], E[(g, "r")]["late"][0]))

# ---------------- H1-a: speed credit on topped/weak balls per event ----------------
say("\n== H1-a: Savant per-event minus own value on topped/weak balls (lsa 1-2), WLS on speed (weights = balls) x1000 per ft/s;"
    " and slope of B (leaderboard - per-event) on speed")
h1a = []
for s in SEASONS:
    mk = S[s] & m.wk_n.gt(0).values
    w = W[:, mk] * m.loc[mk, "wk_n"].values; xv = m.loc[mk, "sprint_speed"].values; yv = m.loc[mk, "wk_mean"].values
    sw = w.sum(1); mx = w @ xv / sw; my = w @ yv / sw
    bw = (w @ (xv * yv) / sw - mx * my) / (w @ (xv * xv) / sw - mx ** 2)
    mk2 = S[s] & m.oth_n.gt(0).values
    w2 = W[:, mk2] * m.loc[mk2, "oth_n"].values; x2 = m.loc[mk2, "sprint_speed"].values; y2 = m.loc[mk2, "oth_mean"].values
    s2 = w2.sum(1); m2x = w2 @ x2 / s2; m2y = w2 @ y2 / s2
    bo = (w2 @ (x2 * y2) / s2 - m2x * m2y) / (w2 @ (x2 * x2) / s2 - m2x ** 2)
    say("  %d topped/weak: %s (mean per-event minus own %.4f) | other BIP: %s | B slope: %s" % (
        s, fmt(bw * 1000, "%+.2f"), np.average(yv, weights=m.loc[mk, "wk_n"]), fmt(bo * 1000, "%+.2f"), fmt(ST["B"][s]["b"] * 1000, "%+.2f")))
    h1a.append(dict(season=s, wk_slope_x1000=bw[0] * 1000, wk_lo=ci(bw)[0] * 1000, wk_hi=ci(bw)[1] * 1000, other_slope_x1000=bo[0] * 1000,
                    B_slope_x1000=ST["B"][s]["b"][0] * 1000, B_lo=ci(ST["B"][s]["b"])[0] * 1000, B_hi=ci(ST["B"][s]["b"])[1] * 1000))
pd.DataFrame(h1a).to_csv(os.path.join(OUT, "h1a_speed_credit.csv"), index=False, float_format="%.4g")

# ---------------- H2 / H3 fifth tables ----------------
say("\n== H2/H3 by speed fifth (within season). GB = non-bunt ground balls; resid = mean (woba_value - own x) per tracked GB")
F = {}
frows = []
for s in SEASONS:
    for q in range(1, 6):
        mk = S[s] & (m.fifth == q).values
        v = dict(babip=wsum(mk, "gb_hit") / wsum(mk, "gb"), ifh=wsum(mk, "gb_ifh") / wsum(mk, "gb"),
                 resid=wsum(mk, "gb_res") / wsum(mk, "gb_tr"), rate=wsum(mk, "gb_tr") / wsum(mk, "denom"),
                 gbpa=wsum(mk, "gb") / wsum(mk, "pa_n"), gbshare=wsum(mk, "gb") / wsum(mk, "bip"),
                 shift=wsum(mk, "al_shift") / np.maximum(wsum(mk, "al_known"), 1e-9))
        F[(s, q)] = v
        frows.append(dict(season=s, fifth=q, n=int(mk.sum()), speed=m.loc[mk, "sprint_speed"].mean(),
                          **{k: v[k][0] for k in v}, resid_lo=ci(v["resid"])[0], resid_hi=ci(v["resid"])[1],
                          babip_lo=ci(v["babip"])[0], babip_hi=ci(v["babip"])[1]))
ft = pd.DataFrame(frows)
ft.to_csv(os.path.join(OUT, "fifth_table.csv"), index=False, float_format="%.5g")
for q in (1, 5):
    say("  fifth %d: " % q + " | ".join("%d BABIP %.3f IFH %.3f resid %+.3f GB/PA %.3f shift %.2f" % (
        s, F[(s, q)]["babip"][0], F[(s, q)]["ifh"][0], F[(s, q)]["resid"][0], F[(s, q)]["gbpa"][0], F[(s, q)]["shift"][0]) for s in SEASONS))


def emean(key, q, ss):
    return np.mean([F[(s, q)][key] for s in ss], axis=0)


say("\n== H2 contrasts 2021-22 -> 2023-24 (Hawk-Eye both sides); early era shown for reference")
for key in ("resid", "babip", "ifh"):
    for lab, f_ in (("fastest", lambda k, ss: emean(k, 5, ss)), ("slowest", lambda k, ss: emean(k, 1, ss)),
                    ("fast-slow", lambda k, ss: emean(k, 5, ss) - emean(k, 1, ss))):
        say("  %-6s %-9s early %+.4f | 21-22 %+.4f | 23-24 %+.4f | 25-26 %+.4f | change 23-24 minus 21-22 %s" % (
            key, lab, f_(key, EARLY)[0], f_(key, PRE)[0], f_(key, POST)[0], f_(key, LATE)[0], fmt(f_(key, POST) - f_(key, PRE))))

say("\n== H2 slow pull hitters (slowest fifth AND top third pulled share of GB) vs everyone else")
G2 = {}
for s in SEASONS:
    for lab, mk_ in (("slowpull", m.slowpull.values), ("others", ~m.slowpull.values)):
        mk = S[s] & mk_
        G2[(s, lab)] = dict(n=mk.sum(), pbabip=wsum(mk, "gb_pull_hit") / wsum(mk, "gb_pull"), presid=wsum(mk, "gb_pull_res") / wsum(mk, "gb_pull_tr"),
                            resid=wsum(mk, "gb_res") / wsum(mk, "gb_tr"), babip=wsum(mk, "gb_hit") / wsum(mk, "gb"))
for key in ("pbabip", "presid", "babip", "resid"):
    g = lambda lab, ss: np.mean([G2[(s, lab)][key] for s in ss], axis=0)
    did = (g("slowpull", POST) - g("slowpull", PRE)) - (g("others", POST) - g("others", PRE))
    say("  %-6s slow-pull early %.4f 21-22 %.4f 23-24 %.4f 25-26 %.4f | others %.4f %.4f %.4f %.4f | diff-in-diff (23-24 vs 21-22) %s" % (
        key, g("slowpull", EARLY)[0], g("slowpull", PRE)[0], g("slowpull", POST)[0], g("slowpull", LATE)[0],
        g("others", EARLY)[0], g("others", PRE)[0], g("others", POST)[0], g("others", LATE)[0], fmt(did)))
say("  slow-pull group size by season: " + " ".join("%d:%d" % (s, G2[(s, 'slowpull')]['n']) for s in SEASONS))

say("\n== H3 composition: speed distribution and fastest-fifth batted-ball mix")
for s in SEASONS:
    r_ = [r for r in rows if r["season"] == s][0]
    say("  %d n %4d speed mean %.2f sd %.2f share>=28.5 %.3f | fastest fifth GB/PA %.3f GB/BIP %.3f | slowest GB/PA %.3f" % (
        s, r_["n"], r_["speed_mean"], r_["speed_sd"], r_["share_285"], F[(s, 5)]["gbpa"][0], F[(s, 5)]["gbshare"][0], F[(s, 1)]["gbpa"][0]))

say("\n== Kitagawa split of D = c_GB(fastest) - c_GB(slowest), c = (tracked GB per PA-denom) x (resid per GB); era means")
for later, ss in (("late", LATE), ("mid", MID)):
    out = {}
    for q in (5, 1):
        r0, r1 = emean("rate", q, EARLY), emean("rate", q, ss)
        e0, e1 = emean("resid", q, EARLY), emean("resid", q, ss)
        out[q] = dict(c0=r0 * e0, c1=r1 * e1, rate=(r1 - r0) * (e0 + e1) / 2, per=(r0 + r1) / 2 * (e1 - e0))
    dD = (out[5]["c1"] - out[1]["c1"]) - (out[5]["c0"] - out[1]["c0"])
    rate_p = out[5]["rate"] - out[1]["rate"]; per_p = out[5]["per"] - out[1]["per"]
    say("  %s-early: D early %+.4f -> %+.4f; Delta D %s = rate (composition) %s + per-ball %s; composition share %s" % (
        later, (out[5]["c0"] - out[1]["c0"])[0], (out[5]["c1"] - out[1]["c1"])[0], fmt(dD), fmt(rate_p), fmt(per_p), fmt(100 * rate_p / dD, "%+.0f%%")))

open(os.path.join(OUT, "results.txt"), "w").write("\n".join(LOG) + "\n")
