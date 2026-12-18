#!/usr/bin/env python3
"""NHL draft research tables (2026-12-17) from build_dataset.py's cache: writes e_computed_tables.md. No network calls.

Outcome = NHL regular-season games in the first 7 seasons after the draft (season start years Y..Y+6 for a June-Y draft),
classes 2005-2019 (the 2019 class's 7th season is 2025-26, complete). 'Regular' = 200+ GP in that window; 400+ and NHL
points per game (players with 100+ GP) are secondary. League mapping, the draft-season league rule and duplicate-row
handling live in draft_lib.py (see its docstring).

    ~/MLB2026_venv311/bin/python analyze_dataset.py
"""
import os
from collections import Counter

import numpy as np
import pandas as pd

import draft_lib as L
from draft_lib import md, pct

HERE = os.path.dirname(os.path.abspath(__file__))
RNG = np.random.default_rng(20261217)


def f2(x):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.2f}"


def oe(d):
    """observed regulars, expected from slot, O/E."""
    o, e = d["reg"].sum(), d["exp_reg"].sum()
    return f"{pct(o, len(d))}", f"{100 * e / len(d):.0f}%" if len(d) else "-", f"{o / e:.2f}" if e > 0 else "-"


def round_group(r):
    return "R1" if r == 1 else "R2" if r == 2 else "R3" if r == 3 else "R4-7"


def main():
    df, unmapped, _ = L.build()
    df = df[df["loaded"] == True].copy()  # noqa: E712
    df["reg"] = (df["gp7"] >= 200).astype(int)
    df["reg400"] = (df["gp7"] >= 400).astype(int)
    df["exp_reg"] = L.slot_expectation(df, "reg")
    df["slot"] = [L.slot_bucket(o, r) for o, r in zip(df["overall"], df["round"])]
    df["rg"] = df["round"].map(round_group)
    df["ds_ppg20"] = np.where(df["ds_gp"] >= 20, df["ds_ptspg"], np.nan)
    df.loc[df["pos"] == "G", "ds_ppg20"] = np.nan
    sk = df[df["pos"] != "G"]
    allp = [p for p in L.load_picks(2005, 2026)]
    out = ["# E. Computed tables: NHL draft classes 2005-2019", "",
           "Script: `analyze_dataset.py` (+ `draft_lib.py`) on `build_dataset.py`'s cache (records.nhl.com draft lists + "
           "api-web player pages, fetched 2026-12-17). Replaces the first draft of this file and C's computed section. "
           "Blind-audited 12/17 (AUDIT_E_F.md: SOUND WITH FIXES; every recomputed table matched); fixes applied.", "",
           "## 0. Data and rules", "",
           f"- Picks 2005-2026 in records.nhl.com: {len(allp)}. Classes 2005-2019: {sum(1 for p in allp if p['draftYear'] <= 2019)} rows, "
           f"of which 2 are FORFEIT rows (no player) and {len(df.attrs['dropped_first_selections'])} are the first, lapsed selection "
           f"of a player drafted twice (dropped; his later selection is kept): "
           + "; ".join(f"{n} {y} #{o}" for n, y, o in df.attrs["dropped_first_selections"]) + ".",
           f"- Players analysed: {len(df)} (F {sum(df.pos == 'F')}, D {sum(df.pos == 'D')}, G {sum(df.pos == 'G')}); every one has a "
           "career page. F = C/LW/RW and the 163 picks listed as F, C/LW, C/RW or LW/RW.",
           f"- Outcome: NHL regular-season games in the first {L.WINDOW} seasons after the draft (season start years Y..Y+6). "
           "'Regular' = 200+ GP in that window. The window contains short seasons: 2012-13 (48 games, classes 2006-12) and "
           "2019-20/2020-21 (about 70 and 56 games, classes 2013-19), so 200 GP is slightly harder for the later classes.",
           "- Draft season = the regular season ending in the draft year (2014-15 for 2015). Its league = the non-tournament "
           "league with the most games that season. International events (U18 worlds, Hlinka, WJC, men's worlds, Olympics, "
           "select camps, club cups) are never a player's league; they feed separate tournament fields used in f_predictors.md. "
           "All USNTDP rows (USHL schedule + U-18/U-17 schedule, or the USDP/NTDP season total) are one 'USNTDP' line. "
           "Old/new labels of one league in the same season (e.g. 'Sweden-2' and 'HockeyAllsvenskan') are not summed. "
           "PPG tables need 20+ games in that league.",
           "- 'Expected 200+' = the rate predicted from draft slot alone (logistic on log pick and its square, fitted per position "
           "on all 2005-2019 picks); O/E above 1 = the group beat its draft slots.", ""]

    # 1. hit rates by slot -------------------------------------------------------------------------------------------
    for grp, label in (("ALL", "all positions"), ("F", "forwards"), ("D", "defensemen"), ("G", "goalies")):
        rows = []
        for b in L.SLOT_ORDER:
            xs = df[(df.slot == b) & ((df.pos == grp) if grp != "ALL" else True)]
            n = len(xs)
            if not n:
                continue
            k = xs.reg.sum()
            lo, hi = L.wilson(k, n)
            p100 = xs[(xs.gp7 >= 100) & (xs.pos != "G")]
            ppg = (p100.pts7 / p100.gp7).median() if len(p100) else np.nan
            rows.append([b, n, pct((xs.gp7 >= 1).sum(), n), pct((xs.gp7 >= 100).sum(), n),
                         f"{pct(k, n)} ({max(0, 100 * lo):.0f}-{100 * hi:.0f})", pct(xs.reg400.sum(), n), f"{xs.gp7.mean():.0f}",
                         f"{len(p100)}: {f2(ppg)}" if grp != "G" else "-", pct((xs.gp_career >= 200).sum(), n)])
        out += [f"## 1{'abcd'[['ALL', 'F', 'D', 'G'].index(grp)]}. Hit rates by draft slot, {label}", "",
                md(["Slot", "n", "1+ GP", "100+", "200+ (95% CI)", "400+", "avg GP (7 seasons)",
                    "100+ GP players: n: median NHL PPG", "200+ career to date"], rows), ""]
    rows = []
    for b in L.SLOT_ORDER:
        a = df[(df.slot == b) & (df.year <= 2011) & (df.pos != "G")]
        c = df[(df.slot == b) & (df.year >= 2012) & (df.pos != "G")]
        rows.append([b, f"{len(a)}: {pct(a.reg.sum(), len(a))}", f"{len(c)}: {pct(c.reg.sum(), len(c))}"])
    out += ["## 1e. Skaters: 200+ GP by slot, classes 2005-11 vs 2012-19", "",
            "Round 1 grew from 30 to 31-32 picks after 2017 expansions; slot buckets are by pick number.", "",
            md(["Slot", "2005-11 (n: 200+)", "2012-19 (n: 200+)"], rows), ""]

    # 2. debut timing by draft-season league ---------------------------------------------------------------------------
    rows = []
    lg_n = df.ds_league.value_counts()
    for lg in lg_n.index:
        if lg_n[lg] < 40:
            continue
        for grp in ("F", "D", "G"):
            xs = df[(df.ds_league == lg) & (df.pos == grp)]
            if len(xs) < (15 if grp != "G" else 12):
                continue
            deb = xs.debut_after.dropna() + 1
            o, e, r = oe(xs)
            rows.append([lg, grp, len(xs), pct(len(deb), len(xs)), f"{deb.median():.0f}" if len(deb) else "-",
                         f"{deb.quantile(.25):.0f}-{deb.quantile(.75):.0f}" if len(deb) else "-", f"{xs.overall.mean():.0f}",
                         o, e, r])
    out += ["## 2. Draft-season league: time to NHL debut and regulars", "",
            "Debut season 1 = the season starting the autumn after the draft. Median/IQR among those who debuted within 7 seasons. "
            "Leagues with 40+ draftees; rows with 15+ players (12+ for goalies).", "",
            md(["Draft-season league", "Pos", "n", "Debuted within 7", "Median debut season", "IQR", "avg pick", "200+ GP",
                "expected 200+ (slot)", "O/E"], rows), ""]
    rows = []
    for fam, xs in sk.groupby("ds_family"):
        if len(xs) < 30:
            continue
        deb = xs.debut_after.dropna() + 1
        o, e, r = oe(xs)
        rows.append([fam, len(xs), pct(len(deb), len(xs)), f"{deb.median():.0f}", f"{xs.overall.mean():.0f}", o, e, r])
    out += ["### 2b. Same, skaters by league family", "",
            md(["Family", "n", "Debuted within 7", "Median debut season", "avg pick", "200+ GP", "expected (slot)", "O/E"],
               sorted(rows, key=lambda r: -r[1])), ""]

    # 3. PPG benchmarks -------------------------------------------------------------------------------------------------
    BENCH = ["OHL", "WHL", "QMJHL", "USHL", "USNTDP", "NCAA", "US high school/prep", "Canadian junior A", "Sweden J20",
             "Finland U20", "Russia junior (MHL)", "Czech U20", "SHL", "HockeyAllsvenskan", "Liiga", "KHL"]
    rows = []
    for lg in BENCH:
        for grp in ("F", "D"):
            for rg in ("R1", "R2", "R3", "R4-7"):
                xs = sk[(sk.ds_league == lg) & (sk.pos == grp) & (sk.rg == rg)].ds_ppg20.dropna()
                if len(xs) < 8:
                    if len(xs):
                        rows.append([lg, grp, rg, len(xs), "n<8", f2(xs.median()), "n<8"])
                    continue
                rows.append([lg, grp, rg, len(xs), f2(xs.quantile(.1)), f2(xs.median()), f2(xs.quantile(.9))])
    out += ["## 3. Draft-season points per game by league, position and round (20+ GP in that league)", "",
            "What drafted players scored in their draft season. Raw PPG: compare within a league only (see f_predictors.md for "
            "league factors). USNTDP PPG includes its U-18 schedule (NCAA and international opponents) with the USHL games. "
            "US high school/prep PPG sums high-school games and Upper Midwest Elite League (autumn league) games of the same "
            "season, so it mixes two competitions.", "",
            md(["League", "Pos", "Round", "n", "p10", "median", "p90"], rows), ""]

    # 4a. PPG of players who became regulars ------------------------------------------------------------------------------
    rows = []
    for lg in BENCH:
        for grp in ("F", "D"):
            xs = sk[(sk.ds_league == lg) & (sk.pos == grp) & sk.ds_ppg20.notna()]
            reg = xs[xs.reg == 1]
            if len(reg) < 5:
                continue
            low = reg.sort_values("ds_ppg20").iloc[0]
            rows.append([lg, grp, len(reg), f"{f2(low.ds_ppg20)} ({low['name']}, {low.year} #{low.overall})",
                         f2(reg.ds_ppg20.quantile(.1)), f2(reg.ds_ppg20.median()), f2(xs[xs.reg == 0].ds_ppg20.median()),
                         pct(len(reg), len(xs))])
    out += ["## 4a. Draft-season PPG of players who became regulars (200+ GP in 7 seasons)", "",
            "The lowest scorer who still became a regular is named so the floor can be checked by hand.", "",
            md(["League", "Pos", "n regulars", "lowest (player)", "p10", "median", "median of non-regulars", "share regular"],
               rows), ""]

    # 4b. share regular by PPG band within family, split by round --------------------------------------------------------
    FAMS = [L.FAM_CHL, L.FAM_USHL, L.FAM_NTDP, L.FAM_NCAA, L.FAM_USHS, L.FAM_JRA, L.FAM_EUJR, L.FAM_EUTOP, L.FAM_EU2]
    out += ["## 4b. Share who became regulars by draft-season PPG band, within league family, split by round", "",
            "Bands = quartiles of draft-season PPG among that family's drafted players of that position (halves if fewer than "
            "80 players). Cells: n: share with 200+ GP. Higher scorers go earlier and get more chances, so compare within a "
            "round column.", ""]
    for grp in ("F", "D"):
        rows = []
        for fam in FAMS:
            xs = sk[(sk.ds_family == fam) & (sk.pos == grp) & sk.ds_ppg20.notna()]
            if len(xs) < 30:
                continue
            k = 4 if len(xs) >= 80 else 2
            edges = np.unique(np.quantile(xs.ds_ppg20, np.linspace(0, 1, k + 1)))
            band = pd.cut(xs.ds_ppg20, edges, include_lowest=True)
            for iv, b in xs.groupby(band, observed=True):
                cells = []
                for rg in ("R1", ("R2", "R3"), "R4-7"):
                    c = b[b.rg.isin(rg if isinstance(rg, tuple) else (rg,))]
                    cells.append(f"{len(c)}: {pct(c.reg.sum(), len(c))}" if len(c) else "-")
                rows.append([fam, f"{max(0, iv.left):.2f}-{iv.right:.2f}", len(b), pct(b.reg.sum(), len(b))] + cells)
        out += [f"### {'Forwards' if grp == 'F' else 'Defensemen'}", "",
                md(["Family", "PPG band", "n", "200+ all", "Round 1", "Rounds 2-3", "Rounds 4-7"], rows), ""]

    # 4c. rank correlations by family ------------------------------------------------------------------------------------
    rows = []
    for fam in FAMS:
        for grp in ("F", "D"):
            xs = sk[(sk.ds_family == fam) & (sk.pos == grp) & sk.ds_ppg20.notna()]
            if len(xs) < 40:
                continue
            rows.append([fam, grp, len(xs), f"{L.spearman(xs.ds_ppg20, xs.gp7):.2f}", f"{L.spearman(-xs.overall, xs.gp7):.2f}",
                         f"{L.spearman(xs.ds_ppg20, -xs.overall):.2f}"])
    out += ["## 4c. Rank correlation with NHL games (7 seasons), by family", "",
            "Spearman. 'Earlier pick' = minus overall pick. The pick already contains what scouts saw in the scoring.", "",
            md(["Family", "Pos", "n", "draft-season PPG vs GP", "earlier pick vs GP", "PPG vs earlier pick"], rows), ""]

    # 5. birth quarter -----------------------------------------------------------------------------------------------------
    from datetime import date
    allb = [p for p in L.load_picks(2005, 2025) if p.get("birthDate")]
    qc = Counter((date.fromisoformat(p["birthDate"][:10]).month - 1) // 3 + 1 for p in allb)
    days = {1: 90.25, 2: 91, 3: 92, 4: 92}
    rows = []
    for q in (1, 2, 3, 4):
        xs = sk[sk.quarter == q]
        fe = xs[xs.first_eligible == True]  # noqa: E712
        o, e, r = oe(xs)
        o2, e2, r2 = oe(fe)
        rows.append([f"Q{q}", qc[q], pct(qc[q], len(allb), 1), f"{100 * days[q] / 365.25:.1f}%", len(xs),
                     f"{fe.age_sep15.mean():.2f}", pct((xs['round'] == 1).sum(), len(xs)), f"{xs.overall.mean():.0f}", o, e, r,
                     f"{len(fe)}: {o2} / {e2} = {r2}"])
    out += ["## 5. Calendar birth quarter (relative age)", "",
            f"Picks 2005-2025 with a birth date: {len(allb)} (all have one). Outcome columns = skaters, classes 2005-2019. "
            "Under the Sept 15 cutoff, Q4 (Oct-Dec) first-time eligibles are the OLDEST in their draft class; Q1 over-representation "
            "is the youth-hockey (Jan 1) relative age effect.", "",
            md(["Quarter", "picks 2005-25", "share", "even-spread share", "skaters 2005-19", "mean age Sept 15 (first-time elig.)",
                "R1 share", "avg pick", "200+", "expected (slot)", "O/E", "first-time eligible only: n: 200+ / exp = O/E"], rows), ""]

    # 6. age within class + first-time vs older ----------------------------------------------------------------------------
    fe = sk[sk.first_eligible == True].copy()  # noqa: E712
    cuts = fe.age_sep15.quantile([1 / 3, 2 / 3]).values
    fe["third"] = np.where(fe.age_sep15 < cuts[0], "youngest third", np.where(fe.age_sep15 < cuts[1], "middle third", "oldest third"))
    rows = []
    for t in ("youngest third", "middle third", "oldest third"):
        xs = fe[fe.third == t]
        o, e, r = oe(xs)
        rows.append([t, f"{xs.age_sep15.min():.2f}-{xs.age_sep15.max():.2f}", len(xs), pct((xs['round'] == 1).sum(), len(xs)),
                     f"{xs.overall.mean():.0f}", o, e, r])
    lp = np.log(fe.overall.values)
    res = []
    for grp in ("F", "D"):
        d = fe[fe.pos == grp]
        lpd = np.log(d.overall.values)
        X = np.column_stack([np.ones(len(d)), lpd, lpd ** 2, d.age_sep15.values - 18.5])
        b, cov, _ = L.logit_fit(X, d.reg.values)
        se = np.sqrt(cov[3, 3])
        res.append(f"{grp}: odds ratio per year OLDER at the same slot = {np.exp(b[3]):.2f} (95% CI {np.exp(b[3] - 1.96 * se):.2f}-"
                   f"{np.exp(b[3] + 1.96 * se):.2f}), n={len(d)}")
    out += ["## 6a. Age within the draft class (first-time-eligible skaters, age on Sept 15 of the draft year)", "",
            "Thirds by age; 'expected' from slot. Production is added in f_predictors.md (the age question is answered there).", "",
            md(["Age third", "age range", "n", "R1 share", "avg pick", "200+", "expected (slot)", "O/E"], rows), "",
            "Continuous (logistic, 200+ GP on log pick, log pick squared and age): " + "; ".join(res) + ".", ""]
    sk2 = sk.copy()
    sk2["elig"] = np.where(sk2.first_eligible, "first-time eligible",
                           np.where(sk2.age_sep15 < 20, "1 year older", np.where(sk2.age_sep15 < 21, "2 years older", "3+ years older")))
    rows = []
    for rg in ("R1", "R2", "R3", "R4-7", "all"):
        for el in ("first-time eligible", "1 year older", "2 years older", "3+ years older"):
            xs = sk2[(sk2.elig == el) & ((sk2.rg == rg) if rg != "all" else True)]
            if len(xs) < 5:
                continue
            o, e, r = oe(xs)
            rows.append([rg, el, len(xs), o, e, r, f"{xs.gp7.mean():.0f}"])
    out += ["## 6b. First-time eligible vs older draftees (skaters)", "",
            "'1 year older' = 19 on Sept 15 of the draft year (passed over once, or a late-birthday European).", "",
            md(["Round", "Group", "n", "200+", "expected (slot)", "O/E", "avg GP"], rows), ""]

    # 7. size ----------------------------------------------------------------------------------------------------------------
    rows = []
    hb = {"F": [(0, 70, "under 5'10\""), (70, 72, "5'10\"-5'11\""), (72, 74, "6'0\"-6'1\""), (74, 76, "6'2\"-6'3\""), (76, 99, "6'4\"+")],
          "G": [(0, 73, "under 6'1\""), (73, 75, "6'1\"-6'2\""), (75, 77, "6'3\"-6'4\""), (77, 99, "6'5\"+")]}
    hb["D"] = hb["F"]
    for grp in ("F", "D", "G"):
        for lo, hi, lab in hb[grp]:
            xs = df[(df.pos == grp) & (df.height >= lo) & (df.height < hi)]
            if len(xs) < 10:
                continue
            o, e, r = oe(xs)
            rows.append([grp, lab, len(xs), f"{xs.overall.mean():.0f}", pct((xs['round'] == 1).sum(), len(xs)), o, e, r])
    out += ["## 7a. Height at the draft vs becoming a regular", "",
            "Draft-time height from records.nhl.com.", "",
            md(["Pos", "Height", "n", "avg pick", "R1 share", "200+", "expected (slot)", "O/E"], rows), ""]
    rows = []
    for grp in ("F", "D"):
        xs0 = df[df.pos == grp]
        edges = np.quantile(xs0.weight, [0, .25, .5, .75, 1])
        for iv, xs in xs0.groupby(pd.cut(xs0.weight, edges, include_lowest=True), observed=True):
            o, e, r = oe(xs)
            rows.append([grp, f"{iv.left:.0f}-{iv.right:.0f} lb", len(xs), f"{xs.overall.mean():.0f}", o, e, r])
    out += ["## 7b. Weight at the draft (quartiles) vs becoming a regular", "",
            md(["Pos", "Weight", "n", "avg pick", "200+", "expected (slot)", "O/E"], rows), ""]

    # 8. team drafting persistence -------------------------------------------------------------------------------------------
    exp = {o: df[(df.overall - o).abs() <= 5].gp7.mean() for o in range(1, df.overall.max() + 1)}
    t = df.copy()
    t["fr"] = t.team.replace({"PHX": "ARI", "ATL": "WPG"})
    t = t[~t.fr.isin(["VGK", "SEA"])].copy()
    t["gae"] = t.gp7 - t.overall.map(exp)
    t["half"] = np.where(t.year <= 2011, 0, 1)
    teams = sorted(t.fr.unique())

    def team_stats(gae):
        s = pd.DataFrame({"fr": t.fr.values, "half": t.half.values, "gae": gae}).groupby(["fr", "half"]).gae.sum().unstack()
        s = s.reindex(teams)
        return s[0].values, s[1].values

    a, b = team_stats(t.gae.values)
    obs_rho = L.spearman(a, b)
    obs_sd = (np.std(a), np.std(b))
    # null: shuffle team labels among picks of the same class and round (each team keeps its number of picks per round)
    keys = (t.year.astype(str) + "-" + t["round"].astype(str)).values
    idx_by_key = {k: np.where(keys == k)[0] for k in np.unique(keys)}
    rhos, sds = [], []
    fr = t.fr.values.copy()
    for _ in range(2000):
        perm = np.arange(len(t))
        for ix in idx_by_key.values():
            perm[ix] = RNG.permutation(ix)
        g = t.gae.values[perm]
        s = pd.DataFrame({"fr": fr, "half": t.half.values, "gae": g}).groupby(["fr", "half"]).gae.sum().unstack().reindex(teams)
        rhos.append(L.spearman(s[0].values, s[1].values))
        sds.append((np.std(s[0].values) + np.std(s[1].values)) / 2)
    rhos, sds = np.array(rhos), np.array(sds)
    p_rho = (np.sum(rhos >= obs_rho) + 1) / (len(rhos) + 1)
    n_picks = t.groupby(["fr", "half"]).size().unstack().reindex(teams)
    tab = sorted(zip(teams, a, b, n_picks[0].values, n_picks[1].values), key=lambda r: -(r[1] + r[2]))
    out += ["## 8. Do some teams draft better? Games above slot expectation, 2005-11 vs 2012-19", "",
            "Expected GP for a pick = mean 7-season GP of all 2005-19 picks within 5 slots. Franchises: PHX/ARI merged, ATL/WPG "
            f"merged (relocation 2011); Vegas and Seattle excluded (no 2005-11 picks). n = {len(teams)} franchises.",
            f"- Rank correlation of a team's total games-above-expectation, 2005-11 vs 2012-19: **{obs_rho:.2f}**. "
            f"Null (team labels shuffled among picks of the same class and round, 2,000 times): mean {rhos.mean():.2f}, "
            f"95% range {np.quantile(rhos, .025):.2f} to {np.quantile(rhos, .975):.2f}; one-sided p = {p_rho:.2f}.",
            f"- Spread of team totals: observed SD {obs_sd[0]:.0f} (2005-11) and {obs_sd[1]:.0f} (2012-19) games vs "
            f"{sds.mean():.0f} expected from luck alone (95% range {np.quantile(sds, .025):.0f}-{np.quantile(sds, .975):.0f}). "
            "If teams differed a lot in skill, the observed spread would sit well above the luck range.",
            "- Power: with 30 franchises only strong persistence (rho above about 0.37) could be detected; this is no evidence of "
            "a lasting team drafting advantage, not proof that none exists. Expected GP for 2005 picks 223-230 uses 2005 picks "
            "only (no later class goes past pick 217); negligible.", "",
            md(["Team", "2005-11 GP above exp.", "2012-19", "picks 2005-11", "picks 2012-19"],
               [[tm, f"{x:+.0f}", f"{y:+.0f}", n0, n1] for tm, x, y, n0, n1 in tab]), ""]

    # 9-10. late-round hits and top-10 picks with the fewest games ----------------------------------------------------------------------------------
    hits = df[df["round"] >= 3].sort_values("gp7", ascending=False).head(30)
    rows = [[h["name"], h.year, h["round"], h.overall, h.pos_raw, h.ds_league, f2(h.ds_ppg20), int(h.gp7), int(h.gp_career)]
            for _, h in hits.iterrows()]
    out += ["## 9. Biggest late-round hits (round 3+, by GP in the first 7 seasons)", "",
            md(["Player", "Class", "Rd", "Pick", "Pos", "Draft-season league", "DS PPG", "GP 7 seasons", "GP career"], rows), ""]
    for nm in ("Jamie Benn", "Mark Stone", "Ondrej Palat", "Johnny Gaudreau"):
        x = df[df["name"] == nm]
        if len(x):
            x = x.iloc[0]
            out.append(f"- {nm}: {x.year} round {x['round']} #{x.overall}, {x.ds_league} {f2(x.ds_ppg20)} PPG, {int(x.gp7)} GP in 7 seasons.")
    miss = df[df.overall <= 10].sort_values("gp7").head(20)
    rows = [[m["name"], m.year, m.overall, m.pos_raw, m.ds_league, f2(m.ds_ppg20), int(m.gp7), int(m.gp_career)]
            for _, m in miss.iterrows()]
    zero = df[(df["round"] == 1) & (df.gp7 == 0)]
    out += ["", "## 10. Top-10 picks with the fewest NHL games", "", "### Top-10 picks with the fewest games in 7 seasons", "",
            "Note: Luc Bourdon (2005 #10) died in May 2008 and Alexei Cherepanov (2007 #17, in the "
            "0-GP list) died in October 2008.", "",
            md(["Player", "Class", "Pick", "Pos", "Draft-season league", "DS PPG", "GP 7 seasons", "GP career"], rows), "",
            f"### Round-1 picks with 0 NHL games in 7 seasons: {len(zero)} of {sum(df['round'] == 1)}", "",
            "; ".join(f"{z['name']} ({z.year} #{z.overall}, {z.pos_raw}, {z.ds_league})" for _, z in zero.sort_values("overall").iterrows()),
            ""]

    out += ["## Notes", "",
            f"- Draft-season or D-1 league labels not mapped to a league group (row counts): {sorted(unmapped.items(), key=lambda kv: -kv[1]) or 'none'}.",
            "- Goalie outcome: 200 GP in 7 seasons is a starter's workload, so goalie hit rates are low at every slot; career-to-date "
            "200+ is shown alongside.", ""]
    open(os.path.join(HERE, "e_computed_tables.md"), "w").write("\n".join(out))
    print(f"wrote e_computed_tables.md ({len(df)} players)")


if __name__ == "__main__":
    main()
