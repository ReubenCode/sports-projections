#!/usr/bin/env python3
"""EXPLORATORY (owner question 12/17, run 12/18 after the preregistered test read; not evidence for any preregistered call).

Question (owner): group skaters by the round OUR stats projection put them in. Do our round-1 projections become NHL players far
more often than our round-2, round-3 ... projections, the way teams' actual rounds do? Same for Central Scouting.

    PE_DRAFT_CACHE=~/nhl_draft_data/cache \
    PE_DRAFT_RANKINGS=~/nhl_draft_data/central_scouting_raw_b \
    ~/MLB2026_venv311/bin/python exploratory/trickle_down.py

Reads (read-only, no network): ../page_ratings_2005_2026.csv (frozen ratings, gp5/gp7, used as-is), records_draft_<Y>.json and
landing/<pid>.json.gz from $PE_DRAFT_CACHE (round structure, birth dates, career NHL points), rank_<Y>_<1|2>.json from
$PE_DRAFT_RANKINGS and ../frozen/frozen_dev.json (Central Scouting join + merge via study.py css_join / css_predict).
Writes exploratory/trickle_down.md and exploratory/trickle_down.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
import study as S  # noqa: E402  (reads PE_DRAFT_CACHE / PE_DRAFT_RANKINGS at import)
from scouts_vs_stats_by_round import round_of  # noqa: E402

L = S.L
L.CACHE = S.CACHE
SEED = 20261218
NPERM = 1000
NBOOT = 2000
DEV = list(range(2005, 2020))
CSY = list(range(2008, 2020))
PRE = [2020, 2021]           # 5-season window complete (2020-21..2024-25, 2021-22..2025-26)
TOO_EARLY = [2022]           # window 2022-23..2026-27 still open (2026-27 in progress)
R = 7

METHOD = """## Method (fixed before any result was computed; script and this section committed before the first run)

**Players (main).** Drafted skaters of classes 2005-2019 with a frozen back-test stats rating (`page_ratings_2005_2026.csv`,
label "back-test": each class rated by the model refit on the other 14 classes). Same set as the disagreement scorecard
(2,857). Goalies excluded.

**Rankings compared (same players):**
- **Actual:** the round the team drafted him in.
- **Stats:** projected round from the projected-slot method (scouts_vs_stats_by_round.py / disagreement_scorecard.py): within each
  class, sort the set's actual overall picks; the k-th player by `rating_rank` gets the k-th pick; projected round = that pick's
  real round. So every ranking puts exactly as many players in each round of a class as the teams did; only WHO differs.
- **Central Scouting (CS), 2008-2019:** final North American / International skater rank merged into one class order by the
  study's frozen mapping (`css_join` + `css_predict`). Only on the CS-ranked subset (rated skaters with a CS final rank); on that
  subset the stats and actual rounds are recomputed within the subset and shown side by side.
- **Random baseline:** the class order shuffled 1,000 times (seed 20261218), same slot method. Shows what "no information" looks
  like: every round gets roughly the overall rate.

**Outcomes (per player):** regular = 200+ NHL regular-season games in season start years Y..Y+6 (gp7, the study's definition);
played any NHL game (gp7 > 0); 100+ gp7; median gp7; mean career NHL regular-season points per player (all seasons on the cached
player page, 0 for players with no NHL games; career length differs by class, so this column favours older classes equally for
every ranking).

**Per round 1-7 and ranking:** n and each outcome. 95% CIs: class-cluster bootstrap (resample classes with replacement, 2,000 reps,
same seed) for rates and mean points (none for medians); random baseline: mean and 2.5-97.5 percentile range over shuffles.

**Summary numbers per ranking (all, forwards, defensemen):**
- **Steepness:** round-1 regular rate / rounds 5-7 regular rate (pooled rounds 5-7).
- **Concentration:** share of all regulars that the ranking put in its rounds 1-2.
- Paired differences (same bootstrap draws): actual minus stats, and (CS subset) CS minus stats, for both numbers.

**Forwards vs defensemen:** projected rounds are computed on the full class set (as on the page), then rows are split by position.

**Preliminary (short careers):** classes 2020-2021 (frozen model, "not used for fitting"; rated skaters), outcome 100+ NHL GP in
the first 5 seasons (gp5, the H2 outcome), any NHL game in 5 seasons, median gp5, mean career points; same rankings including CS
on its subset. Class 2022: its 5-season window ends with 2026-27 (in progress), so it is reported as too early. With 2 classes,
the cluster bootstrap has only 2 clusters, so CIs there use a player bootstrap within class instead (stated as such).

**Reading rule (fixed now).**
- "Our projection trickles down": the stats ranking's steepness CI lower bound and concentration CI lower bound are both above the
  random baseline's 97.5th percentile. Otherwise "no clear trickle-down".
- "As steep as the teams' rounds": the CI of actual minus stats includes 0 for both numbers; "less steep" if either CI is above
  0 (actual steeper); "steeper" if either is below 0 and neither above. Same wording for CS vs stats.
- Monotone check (descriptive): number of rounds 2-7 whose regular rate is below the previous round's.
- Teams' rounds partly cause their own outcomes (round-1 picks get more NHL chances), so the actual column has a built-in head
  start that the stats and CS columns do not; "as steep as teams" is therefore a high bar."""

PLAIN = """## Plain-English answer (written after reading the results below; method committed first, commit f9f88633)

**Yes, our projection trickles down, clearly, but less steeply than the teams' actual rounds. By the fixed rule it is also
less steep than Central Scouting's (CS) projection for all skaters and forwards: CS puts more of the eventual regulars in its
rounds 1-2 (76% vs 72%; +4.7 points, CI +0.5 to +8.5, lower bound near 0). The round-1 / rounds 5-7 ratio alone is about equal
(CS 8.8x, stats 8.7x). Defensemen: as steep as CS.**

- **The table (2,857 skaters drafted 2005-2019; share who became NHL regulars, 200+ games in 7 seasons):**

| round | teams' actual round | our stats-projected round | random order (no information) |
|---|---|---|---|
| 1 | 62% | 53% | 17% |
| 2 | 24% | 22% | 17% |
| 3 | 9% | 15% | 17% |
| 4 | 9% | 8% | 18% |
| 5 | 5% | 8% | 17% |
| 6 | 5% | 6% | 17% |
| 7 | 3% | 6% | 17% |

  Every ranking has the same number of players in each round (about 390-440); only who is in which round differs. A random
  order gives about 17% in every round: that is what "no information" looks like.
- **How steep.** Round-1 regular rate divided by rounds 5-7: teams 14.7x (CI 10.7-22.2), our stats 7.8x (6.1-10.9), random
  1.0x (0.8-1.3). Share of all regulars placed in rounds 1-2: teams 75%, stats 66%, random 30%. By the rule fixed in advance the
  stats **trickle down** (far above random) and are **less steep than the teams** (actual minus stats: +6.9x, CI +3.8 to +12.4;
  +9.5 points, CI +6.2 to +13.0). Where the stats lose ground: their round 1 has fewer regulars (53% vs 62%), and their rounds
  3 and 5-7 hold more (players the teams took earlier and who made it).
- **Forwards and defensemen both trickle down:** forwards 7.1x / 65% (teams 14.2x / 75%), defensemen 9.3x / 68% (teams 15.3x /
  74%). Both less steep than the teams.
- **Central Scouting, same 1,873 players (2008-2019, CS-ranked):** steepness CS 8.8x vs stats 8.7x (difference +0.1x, CI -2.1
  to +3.0: the same); share of regulars in rounds 1-2 CS 76% vs stats 72% (+4.7 points, CI +0.5 to +8.5; by the rule, stats
  "less steep than CS" on that one number). Teams on that subset: 17.2x and 80%. By position: forwards CS +7.6 points (CI +2.6
  to +12.1), defensemen no difference (-1.7, CI -7.8 to +5.0).
- **The teams' column has a built-in head start.** Draft round partly causes the outcome: a first-rounder gets more ice time,
  call-ups and patience than a seventh-rounder with the same talent. The stats and CS columns get no such help (a player we put
  in round 1 whom a team took in round 5 is handled like a 5th-rounder). So "less steep than the teams" is expected even for a
  ranking as good as the teams'; how much of the gap is the head start cannot be separated here.
- **Preliminary (2020-2021 classes, short careers, 100+ games in 5 seasons):** same shape. Round 1: teams 64%, stats 54%, random
  14%; rounds 1-2 share of 100-game players: teams 93%, stats 74%, random 30%. Short windows magnify the head start (early NHL
  games go to high picks). Defensemen here are too few to read (14-27 per round; the teams had none in rounds 5-7, so their
  steepness is unbounded; the first run printed those D steepness CIs as "nan" and a D call of "as steep", see the note in
  section 3). Class 2022 is too early (its 5-season window ends with 2026-27).
- **Bottom line:** grouping players by our projected round sorts NHL careers strongly (round 1 is 8x round 5-7, random is 1x).
  By the fixed rule it is less steep than the teams' actual rounds (which carry their own head start) and, for all skaters and
  forwards, less steep than Central Scouting's lists: CS concentrates slightly more regulars in rounds 1-2 (+4.7 points, CI
  lower bound near 0), though its round-1 / rounds 5-7 ratio is the same as ours. Defensemen: as steep as CS. Preliminary
  2020-21 defensemen rows: too small to read. Development classes, drafted players only."""

CAVEATS = """## Caveats

- **EXPLORATORY.** Chosen and run after the preregistered test read (PREREG s9). Not evidence for P1/P2/P3.
- **Head start for the teams' column.** Draft round partly causes the outcome: a first-rounder gets more ice time, more call-ups
  and more patience than a seventh-rounder with the same talent. The actual-round column carries that built-in head start; the
  stats and CS columns have none (a player the stats put in round 1 but the team took in round 5 is treated like a 5th-rounder).
- **Development classes.** 2005-2019 are the classes the rating was built on. The back-test ratings are leave-one-class-out and
  the fit target was draft order, not careers, but careers of these classes were looked at during development.
- **Drafted players only.** Undrafted players who made the NHL are not in any column.
- CS lists are public and teams may anchor on them; the CS-ranked subset drops the ~18% of drafted skaters CS did not rank (mostly
  late picks) and ~25 known name-match misses (AUDIT_scouts_vs_stats.md). The class bootstrap holds the projections fixed.
- Career points depend on career length (older classes have had longer careers); compare columns within a table, not across eras."""


def load():
    rounds, birth = {}, {}
    for y in DEV + PRE + TOO_EARLY:
        recs = json.load(open(os.path.join(S.CACHE, f"records_draft_{y}.json")))["data"]
        rounds[y] = {int(p["overallPickNumber"]): int(p["roundNumber"]) for p in recs}
        for p in recs:
            if p.get("playerId") and p.get("birthDate"):
                birth[(y, int(p["playerId"]))] = p["birthDate"][:10]
    pg = pd.read_csv(os.path.join(STUDY, "page_ratings_2005_2026.csv"))
    pg = pg[(pg.pos != "G") & (pg.rated == True) & pg.rating_rank.notna()].copy()  # noqa: E712
    assert not pg.duplicated("pid").any()
    pts, miss = [], 0
    for pid in pg.pid:
        d = L.load_landing(int(pid))
        if d is None:
            miss += 1; pts.append(0); continue
        pts.append(sum(s["pts"] for s in L.season_rows(d) if s["abbrev"] == "NHL"))
    pg["career_pts"] = pts
    pg["birth"] = [birth.get((y, p)) for y, p in zip(pg.year, pg.pid)]
    return pg.reset_index(drop=True), rounds, miss


def proj_round(df, order, rounds):
    """Projected round within df (per class): k-th by order gets the k-th smallest actual pick of the class set."""
    out = pd.Series(np.nan, index=df.index)
    for y, g in df.groupby("year"):
        slots = np.sort(g.overall.values)
        k = g[order].rank(method="first").astype(int).values
        out[g.index] = [round_of(rounds[y], int(o)) for o in slots[k - 1]]
    return out.astype(int)


class Cells:
    """Per class x round sums of [n, main, any, mid, pts] for a round assignment; cluster bootstrap + shuffles."""

    def __init__(self, df, main, anyc, mid, gpcol, rounds):
        self.df, self.rounds = df, rounds
        self.years = sorted(df.year.unique())
        self.yi = df.year.map({y: i for i, y in enumerate(self.years)}).values
        self.vals = np.column_stack([np.ones(len(df)), main, anyc, mid, df.career_pts.values]).astype(float)
        self.gp = df[gpcol].values.astype(float)
        self.pos = df.pos.values
        self.byclass = {y: (g.index.values, np.sort(g.overall.values),
                            np.array([round_of(rounds[y], int(o)) for o in np.sort(g.overall.values)]))
                        for y, g in df.groupby("year")}

    def sums(self, rnd, posmask):
        S_ = np.zeros((len(self.years), R, self.vals.shape[1]))
        m = posmask
        np.add.at(S_, (self.yi[m], rnd[m] - 1), self.vals[m])
        return S_

    def shuffles(self, rng, posmasks):
        out = {k: [] for k in posmasks}
        meds = {k: [] for k in posmasks}
        for _ in range(NPERM):
            rnd = np.empty(len(self.df), int)
            for y, (ix, slots, srnd) in self.byclass.items():
                rnd[self.df.index.get_indexer(ix)] = srnd[rng.permutation(len(ix))]
            for k, m in posmasks.items():
                out[k].append(self.sums(rnd, m))
                meds[k].append([np.median(self.gp[m & (rnd == r)]) if (m & (rnd == r)).any() else np.nan
                                for r in range(1, R + 1)])
        return {k: np.array(v) for k, v in out.items()}, {k: np.array(v) for k, v in meds.items()}


def summary(S_):
    """S_: (..., classes, rounds, metrics) summed over classes -> steepness, concentration."""
    t = S_.sum(-3)
    r1 = t[..., 0, 1] / t[..., 0, 0]
    late = t[..., 4:7, 1].sum(-1) / t[..., 4:7, 0].sum(-1)
    conc = t[..., 0:2, 1].sum(-1) / t[..., :, 1].sum(-1)
    return r1 / late, conc


def rates(S_):
    t = S_.sum(-3)
    n = t[..., 0]
    return np.stack([n, t[..., 1] / n, t[..., 2] / n, t[..., 3] / n, t[..., 4] / n], -1)


def q(a):
    a = np.asarray(a, float)
    if np.isinf(a).any():   # steepness undefined (0 in rounds 5-7) in some resamples: no interpolation across inf
        return np.nanquantile(a, [0.025, 0.975], axis=0, method="nearest")
    return np.nanquantile(a, [0.025, 0.975], axis=0)


def fx(x, sign=False):
    if np.isnan(x):
        return "undefined"
    if np.isinf(x):
        return "unbounded (0 in rounds 5-7)" if x > 0 else "-unbounded"
    return f"{x:+.1f}x" if sign else f"{x:.1f}x"


def rmean(a):
    a = np.asarray(a, float)
    k = int(np.isinf(a).sum())
    m = float(np.nanmean(a[np.isfinite(a)]))
    return m, (f" [{k} of {len(a)} shuffles undefined, mean of the rest]" if k else "")


def pc(x):
    return f"{100 * x:.0f}%" if np.isfinite(x) else "-"


def run_set(name, df, rankings, outcome, rounds, rng, boot_kind, csv, out):
    """rankings: {label: round array}. outcome: 'gp7' (dev) or 'gp5' (preliminary)."""
    if outcome == "gp7":
        main, anyc, mid, gpcol = df.gp7 >= 200, df.gp7 > 0, df.gp7 >= 100, "gp7"
        lab = ["regular (200+ gp7)", "any NHL game (7 seasons)", "100+ gp7", "median gp7"]
    else:
        main, anyc, mid, gpcol = df.gp5 >= 100, df.gp5 > 0, df.gp5 >= 200, "gp5"
        lab = ["100+ gp5", "any NHL game (5 seasons)", "200+ gp5", "median gp5"]
    C = Cells(df, main.values, anyc.values, mid.values, gpcol, rounds)
    posmasks = {"all": np.ones(len(df), bool), "F": df.pos.values == "F", "D": df.pos.values == "D"}
    sh, shmed = C.shuffles(rng, posmasks)
    ncls = len(C.years)
    if boot_kind == "class":
        bidx = rng.integers(0, ncls, (NBOOT, ncls))
    obs = {(rk, pk): C.sums(np.asarray(r), pm) for rk, r in rankings.items() for pk, pm in posmasks.items()}
    if boot_kind == "class":
        boots = {k: v[bidx] for k, v in obs.items()}                  # (NBOOT, ncls, R, m)
    else:  # player bootstrap within class (2 classes)
        boots = {}
        for (rk, pk), _ in obs.items():
            r = np.asarray(rankings[rk])
            arr = []
            for b in range(NBOOT):
                ii = np.concatenate([np.where(C.yi == c)[0][rng.integers(0, (C.yi == c).sum(), (C.yi == c).sum())]
                                     for c in range(ncls)])
                m = posmasks[pk][ii]
                S_ = np.zeros((ncls, R, C.vals.shape[1]))
                np.add.at(S_, (C.yi[ii][m], r[ii][m] - 1), C.vals[ii][m])
                arr.append(S_)
            boots[(rk, pk)] = np.array(arr)

    for pk in posmasks:
        rs = rates(sh[pk]); rm, (rlo, rhi) = np.nanmean(rs, 0), q(rs)
        med_rand = np.nanmean(shmed[pk], 0)
        rows = []
        for r in range(R):
            row = [r + 1]
            for rk, rr in rankings.items():
                o = rates(obs[(rk, pk)])[r]
                bl, bh = q(rates(boots[(rk, pk)])[:, r])
                m = posmasks[pk] & (np.asarray(rr) == r + 1)
                med = np.median(C.gp[m]) if m.any() else np.nan
                row.append(f"{pc(o[1])} ({pc(bl[1])}-{pc(bh[1])}), n {int(o[0])}")
                csv.append({"set": name, "pos": pk, "ranking": rk, "round": r + 1, "n": int(o[0]), "main_outcome": lab[0],
                            "main_rate": round(o[1], 4), "main_lo": round(bl[1], 4), "main_hi": round(bh[1], 4),
                            "any_nhl": round(o[2], 4), "any_lo": round(bl[2], 4), "any_hi": round(bh[2], 4),
                            "mid_rate": round(o[3], 4), "mid_lo": round(bl[3], 4), "mid_hi": round(bh[3], 4),
                            "median_gp": med, "mean_career_pts": round(o[4], 2), "pts_lo": round(bl[4], 2),
                            "pts_hi": round(bh[4], 2)})
            row.append(f"{pc(rm[r, 1])} ({pc(rlo[r, 1])}-{pc(rhi[r, 1])})")
            csv.append({"set": name, "pos": pk, "ranking": "random (mean of shuffles)", "round": r + 1, "n": int(rm[r, 0]),
                        "main_outcome": lab[0], "main_rate": round(rm[r, 1], 4), "main_lo": round(rlo[r, 1], 4),
                        "main_hi": round(rhi[r, 1], 4), "any_nhl": round(rm[r, 2], 4), "any_lo": round(rlo[r, 2], 4),
                        "any_hi": round(rhi[r, 2], 4), "mid_rate": round(rm[r, 3], 4), "mid_lo": round(rlo[r, 3], 4),
                        "mid_hi": round(rhi[r, 3], 4), "median_gp": round(med_rand[r], 1),
                        "mean_career_pts": round(rm[r, 4], 2), "pts_lo": round(rlo[r, 4], 2), "pts_hi": round(rhi[r, 4], 2)})
            rows.append(row)
        head = ["round"] + [f"{rk}: {lab[0]} (95% CI)" for rk in rankings] + [f"random: {lab[0]} (95% range)"]
        out += [f"### {name}: {('all skaters' if pk == 'all' else 'forwards' if pk == 'F' else 'defensemen')}, "
                f"{lab[0]} by round", "", L.md(head, rows), ""]
        if pk == "all":
            det = []
            for r in range(R):
                cells = []
                for rk, rr in rankings.items():
                    o = rates(obs[(rk, pk)])[r]
                    m = posmasks[pk] & (np.asarray(rr) == r + 1)
                    cells += [pc(o[2]), pc(o[3]), f"{np.median(C.gp[m]):.0f}", f"{o[4]:.0f}"]
                cells += [pc(rm[r, 2]), pc(rm[r, 3]), f"{med_rand[r]:.0f}", f"{rm[r, 4]:.0f}"]
                det.append([r + 1] + cells)
            dh = ["round"] + [f"{rk}: {x}" for rk in list(rankings) + ["random"]
                              for x in (lab[1], lab[2], lab[3], "career pts / player")]
            out += [f"### {name}: other outcomes by round (all skaters; CIs in the CSV)", "", L.md(dh, det), ""]

        # summary
        srand = summary(sh[pk])
        srow = []
        sb = {}
        for rk in rankings:
            st, cc = summary(obs[(rk, pk)])
            bst, bcc = summary(boots[(rk, pk)])
            sb[rk] = (bst, bcc)
            (sl, shh), (cl, ch) = q(bst), q(bcc)
            srow.append([rk, f"{fx(st)} ({fx(sl)} to {fx(shh)})", f"{pc(cc)} ({pc(cl)}-{pc(ch)})",
                         int(sum(rates(obs[(rk, pk)])[r, 1] < rates(obs[(rk, pk)])[r - 1, 1] for r in range(1, R)))])
            csv.append({"set": name, "pos": pk, "ranking": rk, "round": "summary", "steepness": round(st, 3),
                        "steep_lo": round(sl, 3), "steep_hi": round(shh, 3), "concentration": round(cc, 4),
                        "conc_lo": round(cl, 4), "conc_hi": round(ch, 4)})
        (rsl, rsh), (rcl, rch) = q(srand[0]), q(srand[1])
        srow.append(["random", f"{fx(rmean(srand[0])[0])} ({fx(rsl)} to {fx(rsh)}){rmean(srand[0])[1]}",
                     f"{pc(np.nanmean(srand[1]))} ({pc(rcl)}-{pc(rch)})", "-"])
        csv.append({"set": name, "pos": pk, "ranking": "random (mean of shuffles)", "round": "summary",
                    "steepness": round(rmean(srand[0])[0], 3), "steep_lo": round(rsl, 3), "steep_hi": round(rsh, 3),
                    "concentration": round(float(np.nanmean(srand[1])), 4), "conc_lo": round(rcl, 4), "conc_hi": round(rch, 4)})
        out += [f"### {name}: summary ({'all skaters' if pk == 'all' else 'forwards' if pk == 'F' else 'defensemen'})", "",
                L.md(["ranking", f"steepness: round-1 / rounds 5-7 {lab[0]} rate (95% CI)",
                      f"concentration: share of all {lab[0].split(' (')[0]}s in its rounds 1-2 (95% CI)",
                      "rounds 2-7 below the round before (of 6)"], srow), ""]
        # trickle call + paired differences
        stv = "stats"
        if stv in rankings:
            bst, bcc = sb[stv]
            trick = (q(bst)[0] > rsh) and (q(bcc)[0] > rch)
            calls = [f"- Stats trickle-down ({pk}): **{'TRICKLES DOWN' if trick else 'NO CLEAR TRICKLE-DOWN'}** "
                     f"(steepness CI low {q(bst)[0]:.1f}x vs random high {rsh:.1f}x; concentration CI low {pc(q(bcc)[0])} vs "
                     f"random high {pc(rch)})."]
            for other in [k for k in rankings if k != stv]:
                ost, occ = summary(obs[(other, pk)])
                sst, scc = summary(obs[(stv, pk)])
                dst, dcc = sb[other][0] - bst, sb[other][1] - bcc
                (dl, dh_), (el, eh) = q(dst), q(dcc)
                above = dl > 0 or el > 0
                below = (dh_ < 0 or eh < 0) and not above
                word = ("stats LESS STEEP than " + other) if above else (("stats STEEPER than " + other) if below
                                                                          else ("stats AS STEEP AS " + other + " (CIs include 0)"))
                calls.append(f"- {other} minus stats ({pk}): steepness {fx(ost - sst, True)} ({fx(dl, True)} to {fx(dh_, True)}); "
                             f"concentration {100 * (occ - scc):+.1f} pts ({100 * el:+.1f} to {100 * eh:+.1f}): **{word}**.")
                csv.append({"set": name, "pos": pk, "ranking": f"{other} minus stats", "round": "summary",
                            "steepness": round(ost - sst, 3), "steep_lo": round(dl, 3), "steep_hi": round(dh_, 3),
                            "concentration": round(occ - scc, 4), "conc_lo": round(el, 4), "conc_hi": round(eh, 4)})
            out += calls + [""]


def main():
    df, rounds, miss = load()
    fr = json.load(open(os.path.join(STUDY, "frozen", "frozen_dev.json")))
    rng = np.random.default_rng(SEED)
    out = ["# EXPLORATORY: does the stats projection trickle down by round, like the teams' rounds? (NHL draft 2005-2019)", "",
           "**EXPLORATORY.** Owner question 12/17, method committed then computed 12/18, after the preregistered test read "
           "(PREREG s9). Not evidence for any preregistered call. Not for the page or posts without a blind audit. Script: "
           "`exploratory/trickle_down.py`; all cells with CIs: `exploratory/trickle_down.csv`.", "", PLAIN, "", CAVEATS, "",
           METHOD, ""]
    csv = []

    A = df[df.year.isin(DEV)].copy()
    assert (A.label == "back-test").all() and len(A) == 2857
    out += ["## 1. Main: 2005-2019 rated skaters (2,857), actual round vs stats-projected round", "",
            f"Career points: NHL regular-season points on the cached player pages ({miss} rated skaters without a cached "
            f"page in any set, counted as 0).", ""]
    run_set("2005-2019", A, {"actual": A["round"].values, "stats": proj_round(A, "rating_rank", rounds).values}, "gp7",
            rounds, rng, "class", csv, out)

    B = A[A.year.isin(CSY)].copy()
    B = S.css_join(B, CSY)
    B["cs_pred"] = S.css_predict(fr["css_map"], B)
    Cs = B[B.css_list.notna()].copy()
    out += ["## 2. Central Scouting subset: 2008-2019 rated skaters with a CS final rank "
            f"({len(Cs)} of {len(B)}); all rankings recomputed within the subset", ""]
    run_set("CS subset 2008-2019", Cs, {"actual": Cs["round"].values, "stats": proj_round(Cs, "rating_rank", rounds).values,
                                         "CS": proj_round(Cs, "cs_pred", rounds).values}, "gp7", rounds, rng, "class", csv, out)

    P = df[df.year.isin(PRE)].copy()
    assert (P.label == "not used for fitting").all()
    out += ["## 3. PRELIMINARY (short careers): classes 2020-2021, 100+ NHL GP in 5 seasons", "",
            "Frozen model (not used for fitting). Only 2 classes: CIs are a player bootstrap within class, not a class bootstrap. "
            f"Class 2022: too early (its 5-season window ends with 2026-27, still in progress). n = {len(P)}.", "",
            "Note (display fix after the first run): where a ranking has 0 qualifying players in rounds 5-7 the steepness ratio is "
            "unbounded. The first run interpolated bootstrap percentiles across those infinite values and printed 'nan'; this "
            "version takes the nearest percentile when infinities are present and prints 'unbounded'. That changed the two "
            "defensemen 'actual minus stats' calls in this section from 'as steep' to 'less steep' (teams had no 100-game "
            "defensemen in rounds 5-7) and moved the third decimal of one 2008-2019 defensemen CI (CSV); no other number "
            "changed. The preliminary defensemen rows are too small to read either way.", ""]
    run_set("2020-2021 (preliminary)", P, {"actual": P["round"].values, "stats": proj_round(P, "rating_rank", rounds).values},
            "gp5", rounds, rng, "player", csv, out)
    Pb = S.css_join(P, PRE)
    Pb["cs_pred"] = S.css_predict(fr["css_map"], Pb)
    Pc = Pb[Pb.css_list.notna()].copy()
    out += [f"### 2020-2021 CS subset ({len(Pc)} of {len(P)}; CS mapping out of sample here)", ""]
    run_set("2020-2021 CS subset (preliminary)", Pc,
            {"actual": Pc["round"].values, "stats": proj_round(Pc, "rating_rank", rounds).values,
             "CS": proj_round(Pc, "cs_pred", rounds).values}, "gp5", rounds, rng, "player", csv, out)

    pd.DataFrame(csv).to_csv(os.path.join(HERE, "trickle_down.csv"), index=False)
    open(os.path.join(HERE, "trickle_down.md"), "w").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
