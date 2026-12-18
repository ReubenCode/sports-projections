#!/usr/bin/env python3
"""Blind audit of the undrafted study run (2026-12-18): independent recomputation from the read-only snapshots + frozen
artifacts. Does NOT import undrafted.py or study.py. From the first study it uses only the frozen league table and season
parsing primitives of draft_lib.py (classify / season_rows / season_by_group / primary / tournament; the frozen rating
"as is") and frozen_dev.json. Feature assembly, ridge application, population, size rule, insertion rank, baseline
selection, reweighting, weighted medians and the stratified bootstrap are re-written here.

    ~/MLB2026_venv311/bin/python audit_recompute.py OUTDIR

OUTDIR receives a PRIVATE per-player comparison file (playerIds; never commit it) and audit_numbers.json (group numbers only).
"""
import gzip
import json
import os
import sys
import unicodedata
from collections import Counter
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
S1 = os.path.join(STUDY, "..", "rnd_draft_20261217")
sys.path.insert(0, S1)
import draft_lib as L  # noqa: E402  (frozen league table + season parsing only)

NEW = os.path.expanduser("~/rnd_data_backup/nhl_undrafted_20261218")
C17 = os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217/cache")
CS = os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217/central_scouting_raw_b")
FR = json.load(open(os.path.join(S1, "frozen", "frozen_dev.json")))
FAC, NODE = FR["factors"]["fac"], FR["factors"]["node"]
PAGE = pd.read_csv(os.path.join(S1, "page_ratings_2005_2026.csv"))
LMAP = json.load(open(os.path.join(STUDY, "label_map_undrafted.json")))
FAMGRP = {L.FAM_CHL: "CHL", L.FAM_USHL: "USHL/USNTDP", L.FAM_NTDP: "USHL/USNTDP", L.FAM_NCAA: "NCAA",
          L.FAM_EUTOP: "Europe men's", L.FAM_EU2: "Europe men's", L.FAM_EULOW: "Europe men's",
          L.FAM_EUJR: "Europe junior", L.FAM_EU18: "Europe junior"}
GROUP_FAM = {g: f for g, f in L.LEAGUE.values()}
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/audit_out"
os.makedirs(OUT, exist_ok=True)


# ---------------------------------------------------------------- raw loaders
def load_json_dir(d, prefix):
    rows = []
    for f in sorted(os.listdir(d)):
        if f.startswith(prefix):
            rows += json.load(open(os.path.join(d, f)))["data"]
    return rows


records = load_json_dir(os.path.join(NEW, "records"), "records_draft_") + load_json_dir(C17, "records_draft_")
bios = load_json_dir(os.path.join(NEW, "bios"), "skater_bios_")
bios_by = {b["playerId"]: b for b in bios}
GP = {b["playerId"]: b["gamesPlayed"] for b in bios}
ROUND = {}
for p in records:
    if p.get("overallPickNumber"):
        ROUND[(p["draftYear"], p["overallPickNumber"])] = p["roundNumber"]


def fe_of(birth):
    """First draft year Y such that he is 18 on Sept 15 of Y."""
    y = birth.year + 18
    return y if birth <= date(birth.year, 9, 15) else y + 1


def nrm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return "".join(c for c in s if c.isalpha())


# ---------------------------------------------------------------- features + frozen ridge (own assembly)
def factor(group, fam):
    n = NODE.get(group)
    if n in FAC:
        return FAC[n]
    return FAC.get("fam:" + str(fam))


def adj(agg):
    gp = g = a = 0.0
    for grp, (n, gg, aa, pp, fam) in (agg or {}).items():
        f = factor(grp, fam)
        if f is None or n == 0:
            continue
        gp += n; g += gg * f; a += aa * f
    return (np.nan, gp) if gp < 10 else ((g + a) / gp, gp)


def rows_of(page, lmap):
    rows = L.season_rows(page)
    for r in rows:
        if r["group"] is None and r["abbrev"] in lmap:
            r["group"] = lmap[r["abbrev"]]
            r["family"] = GROUP_FAM[r["group"]]
    return rows


def feat(rows, cls, birth, pos_raw, shoots, h, w):
    pos = "D" if pos_raw == "D" else "F"
    ds, d1 = L.season_by_group(rows, cls - 1), L.season_by_group(rows, cls - 2)
    ppg, _ = adj(ds)
    ppg1, _ = adj(d1)
    prod = np.log1p(82 * ppg) if not np.isnan(ppg) else np.nan
    prod1 = np.log1p(82 * ppg1) if not np.isnan(ppg1) else np.nan
    d1_missing = int(np.isnan(prod1))
    ds_carry = int(np.isnan(prod) and not np.isnan(prod1))
    if np.isnan(prod):
        prod = prod1
    prod_d1_f = prod if np.isnan(prod1) else prod1
    pr = L.primary(ds)
    if pr:
        lg, (dgp, dg, da, dpts, dfam) = pr
        games = sum(v[0] for v in ds.values())
    else:
        lg, dgp, dg, da, dpts, dfam, games = None, np.nan, np.nan, np.nan, np.nan, None, np.nan
    st = FR["feature_stats"]
    raw_ppg = dpts / dgp if (not np.isnan(dgp) and dgp >= 10) else st["raw_ppg"][pos]
    goal_share = dg / dpts if (not np.isnan(dpts) and dpts >= 5) else st["goal_share"][pos]
    age = (date(cls, 9, 15) - birth).days / 365.25
    first = L.first_time_eligible(birth, cls)
    ov = 0 if first else 1
    age_in_class = age - 18 - ov * np.floor(age - 18)
    ov_years = float(np.clip(np.floor(age - 18), 0, 3))
    u18gp, u18pts = L.tournament(rows, cls - 1, "U18 top")
    u20gp, _ = L.tournament(rows, cls - 1, "U20 top")
    mengp, _ = L.tournament(rows, cls - 1, "men")
    fam = FAMGRP.get(dfam, "Other NA (HS/Jr A/midget)")
    rated = (not np.isnan(prod)) and h is not None and w is not None
    x = {"prod": prod, "prod_sq": prod ** 2, "prod_d1_f": prod_d1_f, "d1_missing": d1_missing, "goal_share_f": goal_share,
         "raw_ppg_f": raw_ppg, "age_in_class": age_in_class, "overage_years": ov_years,
         "height_z": (h - st["height"][pos][0]) / st["height"][pos][1] if h is not None else np.nan,
         "weight_z": (w - st["weight"][pos][0]) / st["weight"][pos][1] if w is not None else np.nan,
         "games_f": 0.0 if np.isnan(games) else games, "u18_played": int(u18gp > 0),
         "u18_ppg": u18pts / u18gp if u18gp > 0 else 0.0, "wjc_played": int(u20gp + mengp > 0),
         "fam_USHL/USNTDP": int(fam == "USHL/USNTDP"), "fam_NCAA": int(fam == "NCAA"),
         "fam_Europe men's": int(fam == "Europe men's"), "fam_Europe junior": int(fam == "Europe junior"),
         "fam_Other NA (HS/Jr A/midget)": int(fam == "Other NA (HS/Jr A/midget)"),
         "center": int(pos_raw == "C"), "right_shot": int(shoots == "R")}
    pred = np.nan
    if rated:
        m = FR["h1"][pos]
        v = (np.array([x[c] for c in m["cols"]], float) - np.array(m["mu"])) / np.array(m["sd"])
        pred = float(m["intercept"] + v @ np.array(m["coef"]))
    return {"rated": rated, "pred": pred, "ds_carry": ds_carry, "d1_missing": d1_missing, "fam": fam, "ds_league": lg,
            "ds_line": None if lg is None else (int(dgp), int(dg), int(da), int(dpts)), "pos": pos}


def page(d, pid):
    f = os.path.join(d, "landing", f"{pid}.json.gz")
    return json.load(gzip.open(f)) if os.path.exists(f) else None


# ---------------------------------------------------------------- drafted classmates (frozen model, in-sample 2005-2019)
last = {}
for p in records:
    if p.get("playerId") and 2005 <= p["draftYear"] <= 2026:
        if p["playerId"] not in last or p["draftYear"] > last[p["playerId"]]["draftYear"]:
            last[p["playerId"]] = p
drafted_ids = {p["playerId"] for p in records if p.get("playerId")}
DR = []
PAGES17 = {}
for pid, p in last.items():
    if p.get("position") == "G":
        continue
    pg = page(C17, pid)
    if pg is None:
        continue
    PAGES17[pid] = pg
    b = date.fromisoformat(p["birthDate"][:10]) if p.get("birthDate") else None
    if b is None:
        DR.append({"pid": pid, "year": p["draftYear"], "overall": p["overallPickNumber"], "rated": False, "pred": np.nan,
                   "pos": "D" if p.get("position") == "D" else "F"}); continue
    r = feat(rows_of(pg, {}), p["draftYear"], b, p.get("position") or "", p.get("shootsCatches"), p.get("height"),
             p.get("weight"))
    DR.append({"pid": pid, "year": p["draftYear"], "overall": p["overallPickNumber"], "rated": r["rated"], "pred": r["pred"],
               "pos": r["pos"]})
DR = pd.DataFrame(DR)
# validation of the own feature assembly: published 2020-2026 predictions (frozen model, out of sample)
pg26 = PAGE[(PAGE.year >= 2020) & (PAGE.pos != "G")].merge(DR[DR.year >= 2020], on=["year", "pid"], how="outer", indicator=True)
both = pg26[pg26._merge == "both"]
rr = both[both.rated_x.astype(bool)]
VAL = {"page_rows_2020_26": int((PAGE.year >= 2020).sum() - (PAGE[(PAGE.year >= 2020)].pos == "G").sum()),
       "only_one_side": int((pg26._merge != "both").sum()),
       "rated_flag_diff": int((both.rated_x.astype(bool) != both.rated_y.astype(bool)).sum()),
       "max_abs_pred_diff": float((rr.pred_log_pick - rr.pred).abs().max())}
print("validation vs published 2020-2026:", VAL)


def insert(pred, cls, pid):
    c = DR[(DR.year == cls) & DR.rated & (DR.pid != pid)]
    n = len(c)
    r = 1 + int((c.pred.values < pred).sum())
    if r <= n:
        slot = int(np.sort(c.overall.values)[r - 1]); rnd = int(ROUND[(cls, slot)])
    else:
        slot = rnd = None
    return r, n, (r - 1) / n, slot, rnd


# ---------------------------------------------------------------- population (own)
pop = []
for b in bios:
    if b.get("draftYear") is not None or b["playerId"] in drafted_ids or not b.get("birthDate"):
        continue
    bd = date.fromisoformat(b["birthDate"][:10])
    fe = fe_of(bd)
    if 2005 <= fe <= 2026 and os.path.exists(os.path.join(NEW, "landing", f"{b['playerId']}.json.gz")):
        pop.append(dict(b, fe=fe, bd=bd))
print("population", len(pop), "F", sum(b["positionCode"] != "D" for b in pop), "D", sum(b["positionCode"] == "D" for b in pop),
      "fe range", min(b["fe"] for b in pop), max(b["fe"] for b in pop))
NEWPAGES = {b["playerId"]: page(NEW, b["playerId"]) for b in pop}

# ---------------------------------------------------------------- CS final lists (own)
csl = {}
for f in sorted(os.listdir(CS)):
    if f.startswith("rank_") and (f.endswith("_1.json") or f.endswith("_2.json")):
        y = int(f.split("_")[1])
        for r in json.load(open(os.path.join(CS, f)))["rankings"]:
            if r.get("finalRank") and r.get("birthDate") and r.get("heightInInches") and r.get("weightInPounds"):
                csl.setdefault((nrm(r["lastName"]), r["birthDate"][:10]), {})[y] = (r["heightInInches"], r["weightInPounds"])


def size(b, cls, mode):
    pos = "D" if b["positionCode"] == "D" else "F"
    if mode == "off":
        st = FR["feature_stats"]
        return st["height"][pos][0], st["weight"][pos][0], "dev mean"
    ys = csl.get((nrm(b["lastName"]), b["birthDate"][:10]), {})
    cand = sorted((abs(y - cls), y) for y in ys if b["fe"] <= y <= b["fe"] + 3)
    if cand:
        y = cand[0][1]
        return ys[y][0], ys[y][1], f"CS {y}"
    return b["height"] - 1, b["weight"] - 10, "NHL adj"


def reason(rows, cls):
    seas = [r for r in rows if r["season"] in (cls - 1, cls - 2) and r["group"] != "TOURNAMENT"]
    if not seas:
        return "no row"
    fg = 0
    for s in (cls - 1, cls - 2):
        for g, v in L.season_by_group(rows, s).items():
            if factor(g, v[4]) is not None:
                fg = max(fg, v[0])
    return "only no-factor/unmapped" if fg == 0 else "under 10"


def rate_all(lmap, mode="main", offsets=(0, 1, 2)):
    out = []
    for b in pop:
        rows = rows_of(NEWPAGES[b["playerId"]], lmap)
        pos_raw = {"C": "C", "L": "LW", "R": "RW", "D": "D"}[b["positionCode"]]
        for k in offsets:
            cls = b["fe"] + k
            h, w, src = size(b, cls, mode)
            r = feat(rows, cls, b["bd"], pos_raw, b.get("shootsCatches"), h, w)
            rec = {"pid": b["playerId"], "k": k, "cls": cls, "rated": r["rated"], "size_src": src, "pred": r["pred"],
                   "fam": r["fam"], "ds_carry": r["ds_carry"], "ds_league": r["ds_league"], "ds_line": r["ds_line"],
                   "gp": GP[b["playerId"]], "posg": "D" if b["positionCode"] == "D" else "F", "fe": b["fe"]}
            if r["rated"]:
                rk, n, pct, slot, rnd = insert(r["pred"], cls, b["playerId"])
                rec.update(rank=rk, n_class=n, pct=pct, slot=slot, round=rnd)
            else:
                rec["reason"] = reason(rows, cls)
            out.append(rec)
    R = pd.DataFrame(out)
    R["band"] = pd.cut(R.fe, [2004, 2009, 2014, 2022], labels=["2005-2009", "2010-2014", "2015-2022"]).astype(str)
    R["career"] = R.gp.map(lambda g: "100-199" if 100 <= g <= 199 else "200-399" if 200 <= g <= 399 else "400+" if g >= 400
                           else None)
    return R


def rb(r):
    return "after" if r is None or pd.isna(r) else "R1-2" if r <= 2 else "R3-4" if r <= 4 else "R5-7"


def summ(R):
    rt = R[R.rated]
    q = rt.pct.quantile([.25, .5, .75]).round(2).tolist() if len(rt) else [None] * 3
    c = Counter(rb(x) for x in rt["round"])
    return {"n": len(R), "not_rated": int((~R.rated).sum()), "med": q[1], "iqr": [q[0], q[2]],
            "R1-2": c["R1-2"], "R3-4": c["R3-4"], "R5-7": c["R5-7"], "after": c["after"]}


GPG = (("all", 1), ("100+", 100), ("200+", 200), ("400+", 400))


def table(R, k):
    Rk = R[R.k == k]
    t = {}
    for lab, lo in GPG:
        g = Rk[Rk.gp >= lo]
        t[lab] = summ(g)
        for pg_ in "FD":
            t[f"{lab} {pg_}"] = summ(g[g.posg == pg_])
        for bd in ("2005-2009", "2010-2014", "2015-2022"):
            t[f"{lab} {bd}"] = summ(g[g.band == bd])
    return t


# ---------------------------------------------------------------- baseline (own selection)
B = PAGE[(PAGE.pos != "G") & PAGE.rated.astype(bool) & PAGE.year.between(2005, 2022)].copy()
B["n"] = B.groupby("year").pid.transform("count")
B["pct_pub"] = (B.rating_rank - 1) / (B.n - 1)
birth = {p["playerId"]: date.fromisoformat(p["birthDate"][:10]) for p in records if p.get("playerId") and p.get("birthDate")}
B["fe"] = B.pid.map(lambda p: fe_of(birth[p]))
B = B[B.fe.between(2005, 2022)].copy()
B["gp"] = B.pid.map(lambda p: GP.get(p, 0))
B["career"] = B.gp.map(lambda g: "100-199" if 100 <= g <= 199 else "200-399" if 200 <= g <= 399 else "400+" if g >= 400
                       else None)
B["band"] = pd.cut(B.fe, [2004, 2009, 2014, 2022], labels=["2005-2009", "2010-2014", "2015-2022"]).astype(str)
B["posg"] = np.where(B.pos == "D", "D", "F")
B["first_time"] = B.fe == B.year
Dr = DR[DR.rated & DR.year.between(2005, 2022)].copy()
Dr["rk"] = Dr.groupby("year").pred.rank(method="first")
Dr["pct_in"] = (Dr.rk - 1) / (Dr.groupby("year").pid.transform("count") - 1)
B = B.merge(Dr[["year", "pid", "pct_in"]], on=["year", "pid"], how="left")
B["pct_mix"] = [((Dr[(Dr.year == r.year) & (Dr.pid != r.pid)].pred.values < r.pred_log_pick).sum())
                / len(Dr[(Dr.year == r.year) & (Dr.pid != r.pid)]) for r in B.itertuples()]
# check: page round vs records round
rd_bad = sum(int(ROUND.get((r.year, r.overall), -1) != r.round) for r in B.itertuples())
print("baseline rows", len(B), "first_time", int(B.first_time.sum()), "page round != records round:", rd_bad,
      "pct_in missing:", int(B.pct_in.isna().sum()))


def wmed(v, w):
    o = np.argsort(v, kind="mergesort")
    v, w = np.asarray(v)[o], np.asarray(w)[o]
    cw = np.cumsum(w)
    return float(v[np.argmax(cw >= 0.5 * cw[-1] - 1e-12)])


def cmp(U, Bb, careers, col, seed, nboot=2000):
    u = U[U.career.isin(careers)]
    b = Bb[Bb.career.isin(careers) & Bb[col].notna()]
    key = lambda d: list(zip(d.posg, d.band, d.career))  # noqa: E731
    us, bs = {}, {}
    for kk, v in zip(key(u), u.pct.values):
        us.setdefault(kk, []).append(v)
    for kk, v in zip(key(b), b[col].values):
        bs.setdefault(kk, []).append(v)
    common = [kk for kk in us if kk in bs]
    dropped = sum(len(us[kk]) for kk in us if kk not in bs)

    def st(uu, bb):
        uv = np.concatenate([uu[kk] for kk in common])
        bv = np.concatenate([bb[kk] for kk in common])
        bw = np.concatenate([np.full(len(bb[kk]), len(uu[kk]) / len(bb[kk])) for kk in common])
        mu, mb = wmed(uv, np.ones(len(uv))), wmed(bv, bw)
        return mu, mb, mu - mb
    mu, mb, d = st(us, bs)
    rng = np.random.default_rng(seed)
    bo = []
    for _ in range(nboot):
        uu = {kk: rng.choice(np.array(us[kk]), len(us[kk])) for kk in common}
        bb = {kk: rng.choice(np.array(bs[kk]), len(bs[kk])) for kk in common}
        bo.append(st(uu, bb)[2])
    lo, hi = np.quantile(bo, [.025, .975])
    return {"n_u": sum(len(us[kk]) for kk in common), "n_b": sum(len(bs[kk]) for kk in common), "dropped": dropped,
            "med_u": round(mu, 4), "med_b": round(mb, 4), "diff": round(d, 4), "lo": round(float(lo), 3), "hi": round(float(hi), 3)}


CMPG = (("100-199", ("100-199",)), ("200-399", ("200-399",)), ("400+", ("400+",)), ("200+", ("200-399", "400+")),
        ("100+", ("100-199", "200-399", "400+")))


def comparisons(R, Rm, nboot=2000, seed=777, sens=True):
    U0 = R[(R.k == 0) & R.rated & R.career.notna()]
    Um = Rm[(Rm.k == 0) & Rm.rated & Rm.career.notna()] if Rm is not None else None
    Bft = B[B.first_time]
    res = {}
    for lab, cs_ in CMPG:
        for bn, bb, ba in (("all rounds", Bft, B), ("rounds 3-7", Bft[Bft["round"] >= 3], B[B["round"] >= 3])):
            r = {"main": cmp(U0, bb, cs_, "pct_pub", seed, nboot)}
            if sens:
                r["in_sample"] = cmp(U0, bb, cs_, "pct_in", seed, nboot)
                r["mixed"] = cmp(U0, bb, cs_, "pct_mix", seed, nboot)
                if Um is not None:
                    r["size_off"] = cmp(Um, bb, cs_, "pct_pub", seed, nboot)
                r["incl_overage"] = cmp(U0, ba, cs_, "pct_pub", seed, nboot)
            res[f"{lab} vs {bn}"] = r
    return res


# ---------------------------------------------------------------- main
R = rate_all(LMAP, "main")
Rm = rate_all(LMAP, "off", offsets=(0,))
R.to_csv(os.path.join(OUT, "PRIVATE_audit_per_player.csv"), index=False)

# compare with run/per_player.csv
PP = pd.read_csv(os.path.join(STUDY, "run", "per_player.csv"))
M = PP.merge(R, on=["pid", "k"], suffixes=("_run", "_aud"))
rated_diff = int((M.rated_run.astype(bool) != M.rated_aud.astype(bool)).sum())
mr = M[M.rated_run.astype(bool) & M.rated_aud.astype(bool)]
CHK = {"rows_matched": len(M), "rated_diff": rated_diff, "max_pred_diff": float((mr.pred_run - mr.pred_aud).abs().max()),
       "rank_diff": int((mr.rank_run != mr.rank_aud).sum()), "n_class_diff": int((mr.n_class_run != mr.n_class_aud).sum()),
       "round_diff": int(((mr.round_run.fillna(-1)) != (mr.round_aud.fillna(-1))).sum()),
       "size_src_diff": int((M.size_src_run.str.startswith("CS") != M.size_src_aud.str.startswith("CS")).sum()),
       "cs_year_diff": int(((M.size_src_run.str.startswith("CS")) & (M.size_src_run != M.size_src_aud)).sum())}
print("run vs audit per player:", CHK)

nums = {"validation": VAL, "per_player_check": CHK}
for k in (0, 1, 2):
    nums[f"table_Y0+{k}"] = table(R, k)
nums["table5_size_off"] = {lab: summ(Rm[Rm.gp >= lo]) for lab, lo in GPG}
nums["not_rated_Y0"] = dict(Counter(R[(R.k == 0) & ~R.rated].reason))
nums["not_rated_Y0+1"] = dict(Counter(R[(R.k == 1) & ~R.rated].reason))
nums["not_rated_Y0+2"] = dict(Counter(R[(R.k == 2) & ~R.rated].reason))
nums["size_src_Y0_rated"] = dict(Counter(R[(R.k == 0) & R.rated].size_src.map(lambda s: "CS" if s.startswith("CS") else s)))
nums["table7"] = {f: summ(g) for f, g in R[(R.k == 0) & R.rated].groupby("fam")}
# no draft-season row but rated (famgrp falls to 'Other NA')
nums["Y0_rated_without_ds_row"] = int(((R.k == 0) & R.rated & R.ds_league.isna()).sum())
nums["Y0_rated_ds_carry"] = int(((R.k == 0) & R.rated & (R.ds_carry == 1)).sum())
# table 6
W = R[R.rated].pivot_table(index="pid", columns="k", values="pct").dropna()
t6 = {}
for lab, lo in GPG:
    w = W[W.index.map(lambda p: GP[p] >= lo)]
    t6[lab] = {"n": len(w), "m0": round(w[0].median(), 3), "m1": round(w[1].median(), 3), "m2": round(w[2].median(), 3),
               "c1": round((w[1] - w[0]).median(), 3), "c2": round((w[2] - w[0]).median(), 3)}
nums["table6_undrafted"] = t6
# table 6 drafted reference: first-eligible-class draftees, rounds 3-7, classes 2005-2022, rated in own class
ref = []
for pid, p in last.items():
    if p.get("position") == "G" or not p.get("birthDate") or (p.get("roundNumber") or 0) < 3 or pid not in PAGES17:
        continue
    bd = date.fromisoformat(p["birthDate"][:10])
    if not (fe_of(bd) == p["draftYear"] <= 2022):
        continue
    if not bool(DR[(DR.pid == pid)].rated.iloc[0]):
        continue
    rows = rows_of(PAGES17[pid], {})
    for k in (0, 1, 2):
        r = feat(rows, p["draftYear"] + k, bd, p.get("position") or "", p.get("shootsCatches"), p.get("height"), p.get("weight"))
        if r["rated"]:
            ref.append({"pid": pid, "k": k, "pct": insert(r["pred"], p["draftYear"] + k, pid)[2]})
ref = pd.DataFrame(ref).pivot_table(index="pid", columns="k", values="pct").dropna()
t6r = {}
for lab, lo in GPG:
    w = ref[ref.index.map(lambda p: GP.get(p, 0) >= lo)]
    t6r[lab] = {"n": len(w), "m0": round(w[0].median(), 3), "m1": round(w[1].median(), 3), "m2": round(w[2].median(), 3),
                "c1": round((w[1] - w[0]).median(), 3), "c2": round((w[2] - w[0]).median(), 3)}
nums["table6_drafted_ref"] = t6r
nums["compare"] = comparisons(R, Rm)
json.dump(nums, open(os.path.join(OUT, "audit_numbers.json"), "w"), indent=1, default=str)
print(json.dumps({k: nums[k] for k in ("not_rated_Y0", "size_src_Y0_rated", "Y0_rated_without_ds_row", "Y0_rated_ds_carry")},
                 default=str))
for k in ("all", "100+", "200+", "400+"):
    print("Y0", k, nums["table_Y0+0"][k])
for k, v in nums["compare"].items():
    print(k, {s: (x["med_u"], x["med_b"], x["diff"], x["lo"], x["hi"], x["n_u"], x["n_b"]) for s, x in v.items()})

# ---------------------------------------------------------------- label map sensitivity (Y0 only, main size)
ALT = {
    "no_map": {},
    "contested_flipped": {**{k: v for k, v in LMAP.items() if k not in ("CHL T1", "Jugend-BL", "German-5", "CSHL")},
                          "GMHL": "NA midget/prep/junior B", "MDHL": "NA midget/prep/junior B",
                          "Jugend-BL": "Germany junior"},
    "CHL_T1_unmapped": {k: v for k, v in LMAP.items() if k != "CHL T1"},
    "CSHL_unmapped": {k: v for k, v in LMAP.items() if k != "CSHL"},
    "GMHL_MDHL_mapped": {**LMAP, "GMHL": "NA midget/prep/junior B", "MDHL": "NA midget/prep/junior B"},
    "Jugend_BL_unmapped": {k: v for k, v in LMAP.items() if k != "Jugend-BL"},
    "German5_unmapped": {k: v for k, v in LMAP.items() if k != "German-5"},
    "DHL_Cup_mapped": {**LMAP, "DHL Cup": "Czech U20"},
    "all_contested_other_way": {**{k: v for k, v in LMAP.items() if k not in ("CHL T1", "CSHL", "German-5")},
                                "Jugend-BL": "Germany junior", "GMHL": "NA midget/prep/junior B",
                                "MDHL": "NA midget/prep/junior B", "DHL Cup": "Czech U20"},
}
sens = {}
for name, lm in ALT.items():
    Ra = rate_all(lm, "main", offsets=(0,))
    c = comparisons(Ra, None, nboot=500, seed=99, sens=False)
    base0 = R[R.k == 0].set_index("pid")
    a0 = Ra.set_index("pid")
    changed = int(((base0.rated != a0.rated) | ((base0.pred - a0.pred).abs() > 1e-12)).sum())
    sens[name] = {"changed_players_Y0": changed, "not_rated": int((~Ra.rated).sum()),
                  "med_all": summ(Ra)["med"], "med_200": summ(Ra[Ra.gp >= 200])["med"],
                  "200+ vs R3-7": c["200+ vs rounds 3-7"]["main"], "200+ vs all": c["200+ vs all rounds"]["main"],
                  "100+ vs R3-7": c["100+ vs rounds 3-7"]["main"]}
    print(name, sens[name])
nums["label_map_sensitivity"] = sens
json.dump(nums, open(os.path.join(OUT, "audit_numbers.json"), "w"), indent=1, default=str)

# ---------------------------------------------------------------- not-rated reconciliation (recon 40 vs run 17) + size extras
R_nomap = rate_all({}, "main")
nums["not_rated_without_label_map"] = {f"Y0+{k}": dict(Counter(R_nomap[(R_nomap.k == k) & ~R_nomap.rated].reason))
                                       for k in (0, 1, 2)}
y0n, y0m = R_nomap[R_nomap.k == 0].set_index("pid"), R[R.k == 0].set_index("pid")
nums["recon40_to_run17"] = dict(Counter(
    f"{y0n.loc[p, 'reason']} -> {'rated' if y0m.loc[p, 'rated'] else y0m.loc[p, 'reason']}" for p in y0n.index[~y0n.rated]))
no_any = sum(1 for b in pop if not [r for r in L.season_rows(NEWPAGES[b["playerId"]]) if r["season"] == b["fe"] - 1])
no_dom = sum(1 for b in pop if not [r for r in L.season_rows(NEWPAGES[b["playerId"]])
                                    if r["season"] == b["fe"] - 1 and r["group"] != "TOURNAMENT"])
nums["Y0_draft_season_no_row_any"], nums["Y0_draft_season_no_domestic_row"] = no_any, no_dom
Rc = rate_all({k: v for k, v in LMAP.items() if k not in ("Czech3", "Czechia4")}, "main").set_index(["pid", "k"])
Rb = R.set_index(["pid", "k"])
nums["czech3_czechia4_unmapped_rows_changed"] = int(((Rb.rated != Rc.rated) | ((Rb.pred - Rc.pred).abs() > 1e-12)).sum())
nums["czech3_czechia4_unmapped_rank_changes"] = int((Rb["rank"].fillna(-1) != Rc["rank"].fillna(-1)).sum())
dh, dw = [], []
for pid, p in last.items():
    b = bios_by.get(pid)
    if b and 2005 <= p["draftYear"] <= 2022 and p.get("height") and p.get("weight") and b.get("height") and b.get("weight") \
            and p.get("position") != "G":
        dh.append(b["height"] - p["height"]); dw.append(b["weight"] - p["weight"])
nums["size_medians_drafted"] = [float(np.median(dh)), float(np.median(dw)), len(dh)]
rt = R[(R.k == 0) & R.rated]
yr = rt.size_src.map(lambda s: int(s[3:]) if s.startswith("CS") else -1)
nums["Y0_CS_own_year"], nums["Y0_CS_later_year"] = int((yr == rt.cls).sum()), int((yr > rt.cls).sum())
nums["Y0_median_by_size_source"] = {("CS" if k else "NHL adj"): round(float(v), 3)
                                    for k, v in rt.groupby(rt.size_src.str.startswith("CS")).pct.median().items()}
mm = rt.merge(Rm[Rm.rated][["pid", "pct"]], on="pid", suffixes=("", "_off"))
nums["size_off_moves"] = {"earlier": int((mm.pct_off < mm.pct).sum()), "later": int((mm.pct_off > mm.pct).sum()), "n": len(mm)}
nums["Y0_rated_200plus_carried"] = int(rt[rt.gp >= 200].ds_carry.sum())
json.dump(nums, open(os.path.join(OUT, "audit_numbers.json"), "w"), indent=1, default=str)
for k in ("not_rated_without_label_map", "recon40_to_run17", "Y0_draft_season_no_row_any", "Y0_draft_season_no_domestic_row",
          "czech3_czechia4_unmapped_rows_changed", "czech3_czechia4_unmapped_rank_changes", "size_medians_drafted",
          "Y0_CS_own_year", "Y0_CS_later_year", "Y0_median_by_size_source", "size_off_moves", "Y0_rated_200plus_carried"):
    print(k, nums[k])
