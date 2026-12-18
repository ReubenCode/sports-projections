#!/usr/bin/env python3
"""EXPLORATORY (owner question 12/17, run 12/18 after the preregistered test read; not evidence for any preregistered call).

Question: after round 1 the frozen stats rating drifts far from the real draft order. Is that because scouting adds the most
there (Central Scouting still tracks the real picks in rounds 3-7), or because late rounds are noisy for everyone (Central
Scouting fades too)?

    PE_DRAFT_CACHE=~/nhl_draft_data/cache \
    PE_DRAFT_RANKINGS=~/nhl_draft_data/central_scouting_raw_b \
    ~/MLB2026_venv311/bin/python exploratory/scouts_vs_stats_by_round.py

Reads (read-only, no network): ../page_ratings_2005_2026.csv (frozen stats ratings + labels, used as-is), records_draft_<Y>.json
from $PE_DRAFT_CACHE (birth dates for the join, round structure), rank_<Y>_<1|2>.json from $PE_DRAFT_RANKINGS, and the frozen
Central Scouting mapping in ../frozen/frozen_dev.json. Join and NA/International merge reuse study.py's css_join / css_predict.
Writes exploratory/scouts_vs_stats_by_round.md and exploratory/scouts_vs_stats_by_round.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, STUDY)
import study as S  # noqa: E402  (study.py reads PE_DRAFT_CACHE / PE_DRAFT_RANKINGS at import)

SEED = 20261218
NBOOT = 2000
NPERM = 200
YEARS = range(2008, 2027)
ERAS = {"all 2008-2026": range(2008, 2027), "2008-2019": range(2008, 2020), "2020-2026": range(2020, 2027),
        "2023-2026 (prereg test window)": range(2023, 2027)}
BANDS = ["top 10", "rest of round 1", "round 2", "rounds 3-4", "rounds 5-7"]

METHOD = """## Method (fixed before any result was computed; script committed before its first run)

- **Classes** 2008-2026 (Central Scouting final lists available). **Skaters only** (goalies dropped).
- **Stats order:** the frozen stats rating exactly as on the page (`page_ratings_2005_2026.csv`, used as-is: leave-one-class-out
  back-test ratings for 2008-2019, frozen model for 2020-2026). Order = `rating_rank`.
- **Central Scouting (CS) order:** final rank on the North American (list 1) or International (list 2) skater list, joined to
  drafted players with study.py's `css_join` (birth date + normalised full name; fallback birth date + last name when unique).
  The two lists are merged into one class order exactly as the study's CS benchmark does (`css_predict` with the frozen dev
  mapping): predicted log pick = 0.804 + 0.860 log(NA rank) or 2.066 + 0.731 log(International rank), sorted ascending. Within a
  list the order is the CS rank itself; the mapping only decides how the two lists interleave (e.g. International #1 sits
  between NA #4 and #5). That interleave was fit on 2008-2019 picks (in-sample for those classes): a small edge for CS there.
- **Player set (same for both orders):** drafted skaters with a stats rating AND a CS final rank. Coverage (drafted skaters
  without a CS final rank) is reported per round. Unranked players are split into "midterm rank only" (on a CS list, dropped
  before the final) and "not on a CS list" by running the same join against every list entry.
- **Projected slot** (as the page does it, but within this set): in each class sort the set's actual overall picks; the player
  at position k of an order gets the k-th of those picks. Projected round = the real round of that pick.
- **Bands by ACTUAL pick:** top 10 (picks 1-10); rest of round 1 (pick 11 to the end of round 1: 30, 31 or 32 picks by year);
  round 2; rounds 3-4; rounds 5-7.
- **Per band and order:** median |projected slot - actual pick|; % projected in the same round; % within one round;
  within-band Spearman of order vs actual pick, per class then averaged over classes with 5+ players in the band (range
  restriction: inside a band the spread of picks is narrow, so these are low for every order and only comparable across orders
  within a band, not across bands).
- **Random-order baseline (reference):** the same metrics for a random order of the same set, mean over 200 permutations per
  class. This is what "pure noise" looks like in each band.
- **Paired comparison per band:** CS minus stats, for (a) mean paired difference |CS slot - pick| - |stats slot - pick| in
  picks, (b) difference of median gaps, (c) difference in % same round. Also (d) ratio of median gaps CS / stats.
  95% CI from a cluster bootstrap resampling classes with replacement, 2,000 reps, seed 20261218.
  Negative (a)-(b), positive (c), ratio < 1 = CS closer.
- **Eras:** all 2008-2026; 2008-2019; 2020-2026; 2023-2026 shown separately (the preregistered test window).
- **Unranked late picks:** drafted skaters in rounds 3-7 with no CS final rank vs those with one: where the page's stats order
  places them (page projection: slot among ALL rated skaters of the class, k = rating_rank), median projected slot, % projected
  in rounds 1-2 / 3-4 / 5-7, % same round, median gap.
- **Reading rule (fixed now):** "scouting adds most late" if in rounds 3-4 and 5-7 the CS gap is clearly smaller than the
  stats gap (CI of (a) below 0) AND CS's relative advantage there (ratio (d), and (c)) is at least as large as in round 2;
  "noisy for everyone" if CS's late-round gaps approach the random baseline and the CS-vs-stats ratio moves toward 1; mixed
  otherwise."""


PLAIN = """## Plain-English answer (EXPLORATORY; written after reading the results below; wording corrected per the blind audit
`AUDIT_scouts_vs_stats.md`, no number changed)

**Mixed, leaning "late rounds are noisy for everyone". Central Scouting (CS) stays closer to the real pick in every band.
In picks, its lead is about the same from round 2 on. As a share of the stats' gap, its lead is largest in late round 1 and
round 2 and narrows modestly after that.**

- **Both orders fade.** Median gap between projected slot and real pick, stats / CS, all 2008-2026 (same players for both):
  top 10: 4 / 3; rest of round 1: 13 / 8; round 2: 25 / 17; rounds 3-4: 40 / 30; rounds 5-7: 40 / 32 picks. From late round 1 to
  rounds 3-7, CS's gap grows about 4x (8 to 30-32) and the stats' about 3x (13 to 40).
- **CS is closer in every band (every CI excludes zero).** In picks: median gap difference -5 (rest of round 1), -8 (round 2),
  -10 (rounds 3-4), -8 (rounds 5-7); mean paired difference -15, -10, -8, -10. So CS is about 5 picks closer (median) in round 1
  and about 8-10 closer from round 2 on: no late fade in picks. As a ratio, CS median gap / stats = 0.62, 0.68, 0.75, 0.80, and
  the same-round lead is +19, +10, +6, +4 points: the proportional lead narrows modestly. The ratio CIs of adjacent bands overlap.
- **Fixed reading rule: neither branch is fully met.** "Scouting adds most late" is not met (the relative lead is not larger
  late). "Noisy for everyone" is only partly met: CS's late gaps stay well inside a random order's (CS gap / random gap 0.56 in
  rounds 3-4, 0.42 in rounds 5-7), but those are far from the ~0.1 of late round 1. So late rounds are much noisier for
  everyone, and CS keeps a real lead there. Verdict: mixed, leaning "noisy for everyone". Not a clean finding either way.
- **Coverage is itself a finding:** CS final lists hold 98-100% of round 1-2 skaters but only 58% (2008-19) / 72% (2020-26)
  of round-7 skaters; 29% of round 5-7 skaters were not on a CS final list at all. Late in the draft, teams often pick players
  who are not on the public list.
- **Players the CS final lists missed (rounds 3-7, n 542):** the stats also put them late (82% projected in rounds 5-7, median
  projected slot 177 vs real 170), and are about as close for them as for ranked late picks (median gap 36 vs 39). The stats
  did not "see them coming" early.
- **Era:** 2023-2026 (prereg test window) shows a larger CS lead in rounds 3-4 (ratio 0.61, gaps 44 / 27, wide CI); rounds 5-7
  unchanged (0.82).
- **Audit checks (auditor's own runs, not in this script):** (a) fixing 25 name-match misses by hand (birth date + fuzzy
  name; 16 in rounds 3-7, 9 in rounds 1-2, incl. Stutzle and Despres): only the rounds 5-7 CS median gap moves (32 to 33);
  nothing else changes. (b) 2020-2026 alone, where the frozen NA/International mapping is out of sample: rounds 3-4 stats / CS
  41 / 29, rounds 5-7 40 / 33, so the in-sample mapping does not inflate CS. (c) All rated skaters, unranked players placed
  last (the study's constant): rounds 3-4 41 / 31, rounds 5-7 37 / 28. So the CS lead is larger, not smaller, when the players
  CS did not rank are included.

**Caveats.** CS ranks are public before the draft and teams may anchor on them, so CS agreement partly reflects influence, not
only skill. Nothing here shows that scouts "see" talent. Drafted players only. The shared player set drops the 29% of round
5-7 picks CS did not rank. The direction of that selection effect is unknown: with those players placed last, CS's late lead
grows (audit check c). The NA/International interleave was fit on 2008-2019 picks (in-sample there; audit check b finds no
inflation). About 25 of the 517 "not on a CS list" players are name-match misses (spelling variants, e.g. Voynov/Voinov,
Fast/Fasth). Two are round-1 picks, so round-1 coverage is 99-100% only after the fix. These misses are left in this script
because the join is the study's own (audit check a: no result moves). Within-band Spearman is range-restricted. Late projected
slots are capped at the end of the draft, which compresses gaps for both orders."""


def load_birth_and_rounds():
    birth, rounds = {}, {}
    for y in YEARS:
        recs = json.load(open(os.path.join(S.CACHE, f"records_draft_{y}.json")))["data"]
        rounds[y] = {int(p["overallPickNumber"]): int(p["roundNumber"]) for p in recs}
        for p in recs:
            if p.get("playerId") and p.get("birthDate"):
                birth[(y, int(p["playerId"]))] = p["birthDate"][:10]
    return birth, rounds


def round_of(struct, k):
    if k in struct:
        return struct[k]
    below = [o for o in struct if o <= k]
    return struct[max(below)] if below else None


def band_of(overall, rnd):
    if overall <= 10:
        return "top 10"
    if rnd == 1:
        return "rest of round 1"
    if rnd == 2:
        return "round 2"
    if rnd in (3, 4):
        return "rounds 3-4"
    return "rounds 5-7"


def midterm_only(d):
    """For drafted skaters without a final rank: is there a CS list entry (any, incl. midterm-only) by the same join?"""
    out = pd.Series(False, index=d.index)
    for y in YEARS:
        recs = []
        for cat in (1, 2):
            f = os.path.join(S.RANKINGS, f"rank_{y}_{cat}.json")
            if os.path.exists(f):
                for r in json.load(open(f))["rankings"]:
                    recs.append((r.get("birthDate"), S.norm_name(r.get("firstName", "") + r.get("lastName", "")),
                                 S.norm_name(r.get("lastName", ""))))
        for i in d.index[(d.year == y) & d.css_list.isna()]:
            b, full = str(d.at[i, "birth"])[:10], S.norm_name(d.at[i, "name"])
            last = S.norm_name(str(d.at[i, "name"]).split(" ")[-1])
            hit = [r for r in recs if r[0] == b and r[1] == full] or \
                [r for r in recs if r[0] == b and r[2] == last]
            out[i] = bool(hit)
    return out


def project(d, order_col, rounds):
    """Projected slot within d (one class): k-th player of the order gets the k-th smallest actual pick of d."""
    slots = np.sort(d.overall.values)
    k = d[order_col].rank(method="first").astype(int).values
    po = slots[k - 1]
    pr = np.array([round_of(rounds, int(o)) for o in po])
    return po, pr


def spearman(a, b):
    return S.spearman(np.asarray(a, float), np.asarray(b, float))


def band_metrics(g, slot, prnd):
    gap = np.abs(g[slot].values - g.overall.values)
    rd = np.abs(g[prnd].values - g["round"].values)
    return {"median_gap": float(np.median(gap)), "mean_gap": float(np.mean(gap)), "same_round": float(np.mean(rd == 0)),
            "within1": float(np.mean(rd <= 1))}


def within_band_rho(g, order_col):
    vals = []
    for _, c in g.groupby("year"):
        if len(c) >= 5:
            vals.append(spearman(c[order_col], c.overall))
    return float(np.mean(vals)) if vals else np.nan


def paired_stats(g):
    gc = np.abs(g.cs_slot - g.overall).values
    gs = np.abs(g.st_slot - g.overall).values
    sc = (g.cs_round == g["round"]).values
    ss = (g.st_round == g["round"]).values
    mg_c, mg_s = np.median(gc), np.median(gs)
    return np.array([np.mean(gc - gs), mg_c - mg_s, np.mean(sc) - np.mean(ss), mg_c / mg_s if mg_s else np.nan])


def cluster_boot(g, rng):
    by = {y: c for y, c in g.groupby("year")}
    ys = list(by)
    obs = paired_stats(g)
    bs = np.empty((NBOOT, 4))
    for b in range(NBOOT):
        pick = rng.choice(ys, len(ys))
        bs[b] = paired_stats(pd.concat([by[y] for y in pick]))
    lo, hi = np.nanquantile(bs, [0.025, 0.975], axis=0)
    return obs, lo, hi


def main():
    fr = json.load(open(os.path.join(STUDY, "frozen", "frozen_dev.json")))
    birth, rounds = load_birth_and_rounds()
    pg = pd.read_csv(os.path.join(STUDY, "page_ratings_2005_2026.csv"))
    pg = pg[(pg.pos != "G") & pg.year.isin(YEARS)].copy()
    pg["birth"] = [birth.get((y, p)) for y, p in zip(pg.year, pg.pid)]
    assert pg.birth.notna().all(), "drafted skater without a birth date in the draft records"
    d = S.css_join(pg, YEARS)
    d["cs_pred"] = S.css_predict(fr["css_map"], d)
    d.loc[d.css_list.isna(), "cs_pred"] = np.nan
    d["band"] = [band_of(o, r) for o, r in zip(d.overall, d["round"])]
    d["listed_no_final"] = midterm_only(d)

    # page projection (all rated skaters of a class), for the unranked-late-picks section
    d["pg_slot"], d["pg_round"] = np.nan, np.nan
    for y in YEARS:
        ix = d.index[(d.year == y) & (d.rated == True)]  # noqa: E712
        po, pr = project(d.loc[ix], "rating_rank", rounds[y])
        d.loc[ix, "pg_slot"], d.loc[ix, "pg_round"] = po, pr

    # common set: rated AND CS final rank; projections within the set
    C = d[(d.rated == True) & d.css_list.notna()].copy()  # noqa: E712
    rng = np.random.default_rng(SEED)
    for y in YEARS:
        ix = C.index[C.year == y]
        for lab, col in (("st", "rating_rank"), ("cs", "cs_pred")):
            po, pr = project(C.loc[ix], col, rounds[y])
            C.loc[ix, f"{lab}_slot"], C.loc[ix, f"{lab}_round"] = po, pr
        # random-order baseline: mean metrics over NPERM permutations, stored per player as expected |gap| and P(same round)
        n = len(ix)
        slots = np.sort(C.loc[ix, "overall"].values)
        srounds = np.array([round_of(rounds[y], int(o)) for o in slots])
        act_o, act_r = C.loc[ix, "overall"].values, C.loc[ix, "round"].values
        gaps, same, w1 = np.zeros(n), np.zeros(n), np.zeros(n)
        for _ in range(NPERM):
            p = rng.permutation(n)
            gaps += np.abs(slots[p] - act_o); same += srounds[p] == act_r; w1 += np.abs(srounds[p] - act_r) <= 1
        C.loc[ix, "rnd_gap"], C.loc[ix, "rnd_same"], C.loc[ix, "rnd_w1"] = gaps / NPERM, same / NPERM, w1 / NPERM

    out = ["# EXPLORATORY: do scouts or stats fade after round 1? (NHL draft 2008-2026)", "",
           "**EXPLORATORY.** Owner question 12/17, computed 12/18 after the preregistered test read (PREREG s9: anything chosen "
           "after step 4 is exploratory). Not evidence for any preregistered call (P1, P2, P3). Not for the page or posts without "
           "a blind audit. Script: `exploratory/scouts_vs_stats_by_round.py`; per-band table: `exploratory/scouts_vs_stats_by_round.csv`.",
           "", PLAIN, "", METHOD, ""]

    # ---- coverage ------------------------------------------------------------------------------------------------------
    cov_rows = []
    for era, ys in (("2008-2019", range(2008, 2020)), ("2020-2026", range(2020, 2027))):
        for r in range(1, 8):
            g = d[d.year.isin(ys) & (d["round"] == r)]
            n = len(g)
            ranked = int(g.css_list.notna().sum())
            mid = int((g.css_list.isna() & g.listed_no_final).sum())
            cov_rows.append([era, r, n, int((g.rated == True).sum()), ranked, f"{100 * ranked / n:.0f}%", mid,
                             n - ranked - mid, int(((g.rated == True) & g.css_list.notna()).sum())])  # noqa: E712
    out += ["## 1. Coverage: drafted skaters with a Central Scouting final rank, by actual round", "",
            S.L.md(["Era", "Round", "drafted skaters", "stats-rated", "CS final rank", "% with CS rank", "midterm rank only",
                    "not on a CS list", "in the common set"], cov_rows), "",
            "Not-on-a-list counts include any name/birth-date join misses (same join as the study's benchmark).", ""]

    # ---- per-band table -------------------------------------------------------------------------------------------------
    csv_rows, md_rows, cmp_rows = [], [], []
    for era, ys in ERAS.items():
        E = C[C.year.isin(ys)]
        for band in BANDS:
            g = E[E.band == band]
            if not len(g):
                continue
            ms = band_metrics(g, "st_slot", "st_round")
            mc = band_metrics(g, "cs_slot", "cs_round")
            rho_s, rho_c = within_band_rho(g, "rating_rank"), within_band_rho(g, "cs_pred")
            rnd = {"median_gap": float(np.median(g.rnd_gap)), "same_round": float(g.rnd_same.mean()),
                   "within1": float(g.rnd_w1.mean())}
            obs, lo, hi = cluster_boot(g, rng)
            drafted = d[d.year.isin(ys) & (d.band == band)]
            cov = drafted.css_list.notna().mean()
            csv_rows.append({"era": era, "band": band, "n_common": len(g), "n_classes": g.year.nunique(),
                             "drafted_skaters": len(drafted), "share_with_cs_rank": round(cov, 3),
                             "stats_median_gap": ms["median_gap"], "cs_median_gap": mc["median_gap"],
                             "random_median_gap_approx": round(rnd["median_gap"], 1),
                             "stats_same_round": round(ms["same_round"], 3), "cs_same_round": round(mc["same_round"], 3),
                             "random_same_round": round(rnd["same_round"], 3),
                             "stats_within1": round(ms["within1"], 3), "cs_within1": round(mc["within1"], 3),
                             "random_within1": round(rnd["within1"], 3),
                             "stats_within_band_rho": round(rho_s, 3), "cs_within_band_rho": round(rho_c, 3),
                             "cs_minus_stats_mean_paired_gap": round(obs[0], 1), "ci_lo": round(lo[0], 1), "ci_hi": round(hi[0], 1),
                             "cs_minus_stats_median_gap": round(obs[1], 1), "ci_lo_median": round(lo[1], 1),
                             "ci_hi_median": round(hi[1], 1),
                             "cs_minus_stats_same_round": round(obs[2], 3), "ci_lo_same": round(lo[2], 3),
                             "ci_hi_same": round(hi[2], 3),
                             "ratio_median_gap_cs_over_stats": round(obs[3], 2), "ci_lo_ratio": round(lo[3], 2),
                             "ci_hi_ratio": round(hi[3], 2)})
            md_rows.append([era, band, len(g), f"{100 * cov:.0f}%",
                            f"{ms['median_gap']:g} / {mc['median_gap']:g} / {rnd['median_gap']:.0f}",
                            f"{100 * ms['same_round']:.0f} / {100 * mc['same_round']:.0f} / {100 * rnd['same_round']:.0f}",
                            f"{100 * ms['within1']:.0f} / {100 * mc['within1']:.0f} / {100 * rnd['within1']:.0f}",
                            f"{rho_s:.2f} / {rho_c:.2f}"])
            cmp_rows.append([era, band, len(g), f"{obs[0]:+.1f} ({lo[0]:+.1f} to {hi[0]:+.1f})",
                             f"{obs[1]:+.1f} ({lo[1]:+.1f} to {hi[1]:+.1f})",
                             f"{100 * obs[2]:+.0f} ({100 * lo[2]:+.0f} to {100 * hi[2]:+.0f})",
                             f"{obs[3]:.2f} ({lo[3]:.2f} to {hi[3]:.2f})"])
    pd.DataFrame(csv_rows).to_csv(os.path.join(HERE, "scouts_vs_stats_by_round.csv"), index=False)
    out += ["## 2. Per band (common set: drafted skaters with both a stats rating and a CS final rank)", "",
            "Each cell: stats / Central Scouting / random order (random = mean of 200 shuffles of the same set).", "",
            S.L.md(["Era", "Actual band", "n", "drafted with CS rank", "median gap (picks)", "% same round",
                    "% within 1 round", "within-band Spearman (stats / CS)"], md_rows), "",
            "## 3. Paired comparison, CS minus stats (95% CI, cluster bootstrap over classes, 2,000 reps)", "",
            "Negative gaps / positive same-round / ratio below 1 = Central Scouting closer to the real pick.", "",
            S.L.md(["Era", "Actual band", "n", "mean paired gap diff (picks)", "median gap diff (picks)",
                    "same-round diff (pts)", "median gap ratio CS / stats"], cmp_rows), ""]

    # ---- unranked late picks ----------------------------------------------------------------------------------------------
    late = d[(d["round"] >= 3) & (d.rated == True)]  # noqa: E712
    un_rows = []
    for era, ys in (("2008-2019", range(2008, 2020)), ("2020-2026", range(2020, 2027)), ("all 2008-2026", YEARS)):
        for lab, m in (("no CS final rank", late.css_list.isna()), ("has CS final rank", late.css_list.notna())):
            g = late[m & late.year.isin(ys)]
            pr = g.pg_round.values
            un_rows.append([era, lab, len(g), f"{np.median(g.pg_slot):.0f}", f"{np.median(g.overall):.0f}",
                            f"{100 * np.mean(pr <= 2):.0f}%", f"{100 * np.mean((pr >= 3) & (pr <= 4)):.0f}%",
                            f"{100 * np.mean(pr >= 5):.0f}%", f"{100 * np.mean(pr == g['round'].values):.0f}%",
                            f"{np.median(np.abs(g.pg_slot - g.overall)):.0f}"])
    out += ["## 4. Drafted in rounds 3-7: players the scouts' final lists missed vs players they ranked", "",
            "Page projection here (slot among all rated skaters of the class), since unranked players are outside the common set.", "",
            S.L.md(["Era", "group", "n", "median projected slot", "median actual pick", "stats projects rounds 1-2",
                    "rounds 3-4", "rounds 5-7", "same round as actual", "median gap (picks)"], un_rows), ""]

    open(os.path.join(HERE, "scouts_vs_stats_by_round.md"), "w").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
