#!/usr/bin/env python3
# Run from a scratch folder: PY -I <this folder>/audit_recompute.py <worktree root>; then framediff.py <study folder>, labels_check.py <worktree root>, spot.py / explo.py <frozen json>
"""Blind audit recomputation of study A H1 (and D secondary) from the raw 12/17 snapshot + frozen artifacts.
Own code for: test-set selection, outcome labels, pre-draft and D+1 features, imputation, predictions, AUC, log loss,
class gains, class-cluster bootstrap, t-interval, call. Reused from draft_lib only: classify() (league map) and
season_by_group() (alias/dedupe rules), each cross-checked against a naive aggregation."""
import gzip, json, os, sys, math
from datetime import date
import numpy as np
import pandas as pd
from scipy.stats import rankdata, t as tdist

WT = sys.argv[1]
CACHE = os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217/cache")
STUDY = os.path.join(WT, "nhl/rnd_draft_dplus_20261218")
S1 = os.path.join(WT, "nhl/rnd_draft_20261217")
sys.path.insert(0, S1)
import draft_lib as L  # noqa: E402  (classify + season_by_group only)

fr = json.load(open(os.path.join(STUDY, "frozen/frozen_dplus.json")))
FAC, NODE, STEP = fr["factors"]["fac"], fr["factors"]["node"], fr["factors"]["dev_step"]
TEST = list(range(2014, 2020))

# ---- test-set selection (own) ----
picks = []
for y in range(2014, 2027):
    picks += [p for p in json.load(open(f"{CACHE}/records_draft_{y}.json"))["data"] if p.get("playerId")]
last = {}
for p in picks:
    if p["playerId"] not in last or p["draftYear"] > last[p["playerId"]]["draftYear"]:
        last[p["playerId"]] = p
test_picks = [p for p in last.values() if p["draftYear"] in TEST]
redrafted_out = {p["playerId"] for p in picks if p["draftYear"] in TEST} - {p["playerId"] for p in test_picks}
print("test-class picks (last selection in 2014-19):", len(test_picks), "| drafted 2014-19 and again 2020-26:", len(redrafted_out))
print("all 2014-19 pick rows:", sum(1 for p in picks if p["draftYear"] in TEST))


def rows_of(d):
    out = []
    for s in d.get("seasonTotals", []):
        if s.get("gameTypeId") != 2 or s.get("gamesPlayed") is None:
            continue
        team = (s.get("teamName") or {}).get("default", "")
        g, fam = L.classify(s.get("leagueAbbrev"), team)
        out.append({"season": s["season"] // 10000, "abbrev": s.get("leagueAbbrev"), "team": team, "group": g,
                    "family": fam, "gp": s.get("gamesPlayed") or 0, "g": s.get("goals") or 0, "a": s.get("assists") or 0,
                    "pts": s.get("points") or 0})
    return out


def fac_for(group, family):
    n = NODE.get(group)
    if n in FAC:
        return FAC[n]
    return FAC.get("fam:" + str(family))


def nhle_rate(rows, start, naive=False):
    """games-weighted NHLe (g+a)/gp over mapped, non-tournament, non-NHL leagues with a factor; NaN if < 10 gp."""
    if naive:
        agg = {}
        for r in rows:
            if r["season"] == start and r["group"] not in (None, "TOURNAMENT"):
                v = agg.setdefault(r["group"], [0, 0, 0, 0, r["family"]])
                v[0] += r["gp"]; v[1] += r["g"]; v[2] += r["a"]; v[3] += r["pts"]
    else:
        agg = L.season_by_group(rows, start)
    gp = ga = 0.0
    for grp, (n, g, a, pts, fam) in agg.items():
        if grp == "NHL":
            continue
        f = fac_for(grp, fam)
        if f is None or n == 0:
            continue
        gp += n; ga += (g + a) * f
    return (np.nan if gp < 10 else ga / gp), gp, agg


def age_mult(age):
    m = 1.0
    for a in range(18, int(age)):
        m *= STEP["<=17" if a <= 17 else str(a) if a <= 22 else "23-24" if a <= 24 else "25+"]
    return m


bt = pd.read_csv(os.path.join(S1, "dev/backtest_ratings_2005_2019.csv"))
bt = bt[bt.year.isin(TEST)].set_index("pid")["pred_log_pick"]

recs, nopage, naive_diff = [], [], []
for p in test_picks:
    if p.get("position") == "G":
        continue
    pid, Y = p["playerId"], p["draftYear"]
    f = f"{CACHE}/landing/{pid}.json.gz"
    if not os.path.exists(f):
        nopage.append(pid); continue
    rows = rows_of(json.load(gzip.open(f)))
    nhl = {}
    for r in rows:
        if r["abbrev"] == "NHL":
            nhl[r["season"]] = nhl.get(r["season"], 0) + r["gp"]
    b = date.fromisoformat(p["birthDate"][:10]) if p.get("birthDate") else None
    rec = {"pid": pid, "name": p["playerName"], "year": Y, "overall": p["overallPickNumber"], "round": p["roundNumber"],
           "pos": "D" if p["position"] == "D" else "F", "height": p.get("height"), "weight": p.get("weight"),
           "gp7": sum(v for s, v in nhl.items() if Y <= s <= Y + 6), "gp5": sum(v for s, v in nhl.items() if Y <= s <= Y + 4),
           "nhl_dp1": nhl.get(Y, 0), "nhl_dp2": nhl.get(Y + 1, 0)}
    ds, _, _ = nhle_rate(rows, Y - 1)
    d1, _, _ = nhle_rate(rows, Y - 2)
    rec["prod_raw"] = np.log1p(82 * ds); rec["prod_d1"] = np.log1p(82 * d1)
    for k, st in (("dp1", Y), ("dp2", Y + 1)):
        r_, gp_, agg = nhle_rate(rows, st)
        rn, gpn, _ = nhle_rate(rows, st, naive=True)
        if not (np.isnan(r_) and np.isnan(rn)) and not (abs((r_ if not np.isnan(r_) else -9) - (rn if not np.isnan(rn) else -9)) < 1e-12):
            naive_diff.append((pid, p["playerName"], k, r_, rn))
        if np.isnan(r_) or b is None:
            rec[f"{k}_raw"] = np.nan; rec[f"{k}_noage_raw"] = np.nan; rec[f"{k}_fam"] = None
        else:
            age = math.floor((date(st, 9, 15) - b).days / 365.25)
            rec[f"{k}_raw"] = np.log1p(82 * r_ / age_mult(age)); rec[f"{k}_noage_raw"] = np.log1p(82 * r_)
            prim = max(((g, v) for g, v in agg.items() if g != "NHL"), key=lambda kv: (kv[1][0], kv[1][3]))
            rec[f"{k}_fam"] = prim[1][4]
        rec[f"{k}_gp"] = gp_
    if b:
        a = (date(Y, 9, 15) - b).days / 365.25
        fe = date(Y - 19, 9, 15) < b <= date(Y - 18, 9, 15)
        rec["age_sep15"] = a
        rec["age_in_class"] = a - 18 - (0 if fe else 1) * math.floor(a - 18)
        rec["overage_years"] = min(max(math.floor(a - 18), 0), 3)
    else:
        rec["age_sep15"] = np.nan
    rec["h1_rating"] = bt.get(pid, np.nan)
    recs.append(rec)

F = pd.DataFrame(recs)
print("skaters with a page:", len(F), "(F", (F.pos == "F").sum(), "D", (F.pos == "D").sum(), ") no page:", len(nopage))
F["d1_missing"] = F.prod_d1.isna().astype(int)
F["prod"] = F.prod_raw.fillna(F.prod_d1)
F["prod_d1_f"] = F.prod_d1.fillna(F["prod"])
F["rated"] = F["prod"].notna() & F.age_sep15.notna() & F.height.notna() & F.weight.notna()
print("unrated: prod missing", F["prod"].isna().sum(), "| age missing", F.age_sep15.isna().sum(), "| height missing",
      F.height.isna().sum(), "| weight missing", F.weight.isna().sum(), "| no backtest rating", F.h1_rating.isna().sum(),
      "| draft-season NHLe missing (before carry)", F.prod_raw.isna().sum())
F = F[F.rated & F.h1_rating.notna()].copy()
print("rated with H1:", len(F), "(F", (F.pos == "F").sum(), "D", (F.pos == "D").sum(), ")")
print("D+1/D+2 rows where the alias/dedupe aggregation differs from a naive sum:", len(naive_diff))
for x in naive_diff[:10]:
    print("   ", x)
F["log_pick"] = np.log(F.overall); F["log_pick2"] = F.log_pick ** 2
F["reg"] = (F.gp7 >= 200).astype(int); F["y5"] = (F.gp5 >= 100).astype(int)

# imputation (frozen)
for k, raw in (("dp1", "dp1_raw"), ("dp2", "dp2_raw"), ("dp1_noage", "dp1_noage_raw")):
    im = fr["impute"][k]
    pred = np.column_stack([np.ones(len(F)), F[im["cols"]].astype(float).values]) @ np.array(im["b"])
    if k != "dp1_noage":
        F[f"{k}_missing"] = F[raw].isna().astype(int)
    F[f"{k}_f"] = F[raw].fillna(pd.Series(pred, index=F.index))


def predict(m, d):
    X = (d[m["cols"]].astype(float).values - np.array(m["mu"])) / np.array(m["sd"])
    return 1 / (1 + np.exp(-(m["intercept"] + X @ np.array(m["coef"]))))


def auc(y, p):
    y = np.asarray(y); n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(p)
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def ll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def boot(d, y, p0, p1, seed, n=2000):
    rng = np.random.default_rng(seed)
    cls = sorted(d.year.unique()); idx = {c: np.where(d.year.values == c)[0] for c in cls}
    ga, gl = [], []
    for _ in range(n):
        s = np.concatenate([idx[c] for c in rng.choice(cls, len(cls))])
        ga.append(auc(y[s], p1[s]) - auc(y[s], p0[s])); gl.append(ll(y[s], p0[s]) - ll(y[s], p1[s]))
    q = lambda v: (np.nanquantile(v, .025), np.nanquantile(v, .975))  # noqa
    return q(ga), q(gl)


def call(ci, llg, kpos, tlo):
    if ci[1] < 0.010:
        return "FAIL (real but too small)" if ci[0] > 0 else "FAIL"
    if ci[0] > 0 and llg > 0 and kpos >= 5 and tlo > 0:
        return "PASS"
    return "INCONCLUSIVE"


out = {}
for g in "FD":
    dg = F[F.pos == g]
    big = dg[dg.nhl_dp1 > 9]
    d = dg[dg.nhl_dp1 <= 9].copy()
    print(f"\n==== {g}: rated {len(dg)}, set aside {len(big)} (regulars {big.reg.sum()}), primary n {len(d)}, regulars {d.reg.sum()}, "
          f"y5 {d.y5.sum()}, no D+1 line {d.dp1_missing.mean():.3f}; D+2 pop {(d.nhl_dp2 <= 9).sum()}")
    for yv, label in (("reg", "200+ in 7"), ("y5", "100+ in 5")):
        M = fr["models"][f"{g}_{yv}"]
        y = d[yv].values
        ps = {k: predict(M[k], d) for k in ("slot", "m0", "m1", "m1_noage")}
        ag = auc(y, ps["m1"]) - auc(y, ps["m0"]); lg = ll(y, ps["m0"]) - ll(y, ps["m1"])
        ci_a, ci_l = boot(d, y, ps["m0"], ps["m1"], 20261218)
        ci_a2, _ = boot(d, y, ps["m0"], ps["m1"], 12345)
        cg = {}
        for c in TEST:
            m = (d.year == c).values
            cg[c] = (auc(y[m], ps["m1"][m]) - auc(y[m], ps["m0"][m]), ll(y[m], ps["m0"][m]) - ll(y[m], ps["m1"][m]),
                     int(m.sum()), int(y[m].sum()))
        v = np.array([x[0] for x in cg.values()])
        h = tdist.ppf(0.975, 5) * v.std(ddof=1) / np.sqrt(6)
        kpos = int((v > 0).sum())
        cl = call(ci_a, lg, kpos, v.mean() - h)
        print(f"-- {label}: AUC slot {auc(y, ps['slot']):.4f} M0 {auc(y, ps['m0']):.4f} M1 {auc(y, ps['m1']):.4f}; "
              f"gain {ag:+.4f} CI ({ci_a[0]:+.4f}, {ci_a[1]:+.4f}) [other seed ({ci_a2[0]:+.4f}, {ci_a2[1]:+.4f})]; "
              f"LL gain {lg:+.4f} CI ({ci_l[0]:+.4f}, {ci_l[1]:+.4f}); classes + {kpos}/6; t-int mean {v.mean():+.4f} "
              f"({v.mean() - h:+.4f}, {v.mean() + h:+.4f}); rule -> {cl}")
        print("   per class:", {c: (round(x[0], 4), round(x[1], 4), x[2], x[3]) for c, x in cg.items()})
        if yv == "reg":
            ana = auc(y, ps["m1_noage"]) - auc(y, ps["m0"])
            print(f"   no-age-step M1 gain {ana:+.4f}; M1 vs slot gain {auc(y, ps['m1']) - auc(y, ps['slot']):+.4f}")
            # thirds (all-rounds rows)
            dl = d[d.dp1_missing == 0].copy()
            th = fr["thirds"][g]
            res = dl.dp1_raw - (th["coef"][0] + th["coef"][1] * dl.log_pick + th["coef"][2] * dl.log_pick2)
            dl["third"] = np.where(res >= th["cuts"][1], "top", np.where(res < th["cuts"][0], "bottom", "middle"))
            dl["slotp"] = predict(M["slot"], dl)
            for t in ("top", "middle", "bottom"):
                s = dl[dl.third == t]
                print(f"   third {t}: n {len(s)} regulars {s.reg.sum()} rate {s.reg.mean():.3f} expected {s.slotp.mean():.3f}")
            out[g] = d

F.to_pickle("audit_frame.pkl"  )
