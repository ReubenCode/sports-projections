#!/usr/bin/env python3
"""EXPLORATORY (owner question 12/17, run 12/18 after the preregistered test read; not evidence for any preregistered call).

Question (owner): do higher draft picks get more NHL opportunity (games, ice time) than lower picks who produce the same?
"Look at the first rounds, see how much they average their first three years of ice time, and do the same for the 2nd, 3rd,
etc rounds." Measures the 'opportunity head start' caveat of exploratory/trickle_down.md.

    PE_DRAFT_CACHE=~/nhl_draft_data/cache \
    ~/MLB2026_venv311/bin/python exploratory/icetime_by_round.py

Reads (read-only, no network): ../page_ratings_2005_2026.csv (frozen back-test ratings, round, gp7, used as-is),
records_draft_<Y>.json (round structure, birth dates) and landing/<pid>.json.gz (NHL + AHL regular-season rows) from
$PE_DRAFT_CACHE. Writes exploratory/icetime_by_round.md and exploratory/icetime_by_round.csv.
"""
import gzip
import json
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
import study as S  # noqa: E402  (reads PE_DRAFT_CACHE at import)
from trickle_down import proj_round  # noqa: E402

L = S.L
CACHE = S.CACHE
SEED = 20261218
NBOOT = 2000
DEV = list(range(2005, 2020))
LAST_FULL = 2025          # last complete NHL season (2025-26); 2026-27 is in progress
SCHED = {2012: 48, 2019: 70, 2020: 56}   # season start year -> games per team (lockout / COVID); else 82
K_MIN, K_GP = 300.0, 20.0                # shrinkage weights: 300 NHL minutes, 20 NHL games
RGROUPS = ["1", "2", "3", "4", "5-7"]    # Part B round groups; reference = round 3

METHOD = """## Method (fixed before any result was computed; script and this section committed before the first run)

**Players.** The 2,857 rated skaters of classes 2005-2019 (frozen back-test ratings, `page_ratings_2005_2026.csv`), the same set
as trickle_down.md and the disagreement scorecard. Goalies excluded. Actual round = the round the team drafted him in. Stats-
projected round = trickle_down.py's `proj_round` (k-th by `rating_rank` within the class gets the k-th actual pick of the set;
projected round = that pick's real round). Position F/D from the page file.

**NHL seasons.** Player landing pages, rows with gameTypeId 2 and league NHL. A season played for two or more teams is combined:
games, points and shots summed; minutes = sum over team rows of games x avgToi ('mm:ss'); TOI per game = minutes / games (games-
weighted). Coverage of avgToi (missing, zero, unparseable) and of season rows summing above 84 games is reported. Season =
start year (2015 = 2015-16). Season Y = the season starting in the draft year. 2026-27 (in progress) is never used.
Schedule length per season: 82, except 2012-13 48, 2019-20 70 (teams played 68-71), 2020-21 56.

**Part A (descriptive, the owner's table).** By actual round 1-7, for all skaters, forwards, defensemen:
- (i) share who played any NHL regular-season game in seasons Y..Y+2 (first three seasons after the draft) and Y..Y+6 (7).
- (ii) **Reached-NHL set:** debut season (first season with an NHL game) in Y..Y+6, and debut+2 <= 2025 (three complete seasons;
  this drops 2018-19 class debuts in 2024-25 or 2025-26, count reported). Window = debut season + the next two seasons (a season
  with no NHL games counts as 0 games). Per round: n; average NHL games per season (window games / 3); average TOI per game (mean
  over players of each player's games-weighted window TOI); average total NHL minutes in the window; points per game and points
  per 60 pooled (sum of points / sum of games or minutes, so one-game players do not dominate); also games as % of schedule.
- Same (ii) table by stats-projected round (all skaters) as a third view.
- 95% CIs: class-cluster bootstrap (resample the 15 classes with replacement, 2,000 reps, seed 20261218).

**Part B (the head start, among the reached-NHL set).**
- **B1, same window.** Outcomes over the three-season window: total NHL games (G3), TOI per game (T3), total minutes (M3).
  OLS on: round group dummies (1, 2, 4, 5-7; reference round 3); production over the same window: points per 60, points per
  game, shots per 60, each shrunk toward the position average (rate = (count + K x prior) / (exposure + K), K = 300 minutes or
  20 games; prior = position pooled rate in the set, held fixed); AHL points per game before the debut season (AHL seasons before
  debut, only when 20+ AHL games, else 0 with a 'no AHL' indicator); age at debut (Oct 1 of the debut season minus birth date);
  defenseman indicator; schedule games in the window; draft-class fixed effects. Plain units: coefficient of round 1 (vs round 3)
  = extra games over three seasons / extra minutes per game / extra total minutes at the same measured production.
  Variants: (a) actual round; (b) actual round replaced by log2(overall pick) (per doubling of the pick number); (c) stats-
  projected round groups instead of actual; (d) both actual and projected round groups in one model. Separately for F and D
  (actual round only). CIs: class-cluster bootstrap (2,000 reps, refit each draw).
- **B2, prospective (production measured before the outcome).** Reached-NHL set with 10+ games in the debut season. Outcomes:
  NHL games and total minutes in debut+1 and debut+2; TOI per game in those seasons (players with 1+ game there). Controls:
  debut-season shrunk points per 60, points per game, shots per 60, debut-season games, AHL, age, position, schedule games in
  the two seasons, class fixed effects. Debut-season TOI is NOT a control (it is itself opportunity). Same round coding and CIs.
- **Matched view.** B2 set. Strata = position x within-position quintile of debut-season shrunk points per 60 x era (classes
  2005-2011 / 2012-2019). Comparisons: round 1 vs round 2, round 1 vs rounds 3-7, round 2 vs rounds 3-7. Per stratum with both
  groups: mean difference in next-two-season games (and minutes); averaged with weights = the later group's n in the stratum.
  Mean debut points per 60 of the two matched groups shown as a balance check. Class-cluster bootstrap CIs (strata fixed).

**Part C (adjusted trickle-down; all 2,857, actual vs stats-projected round, rounds as in trickle_down.py).**
- Production index: points per 60 over seasons Y..Y+6 (pooled over the window) divided by the position mean among players with
  100+ gp7 (gp7 from the page file). Same for points per game.
- C-reg (reference): regular = 200+ gp7, the trickle_down outcome: steepness (round-1 rate / rounds 5-7 rate) and concentration
  (share in rounds 1-2), recomputed here.
- C1 (everyone, trickle format): "producing NHLer" = 100+ gp7 AND points-per-60 index at or above the position median among
  100+ gp7 players. Steepness and concentration per ranking.
- C2 (established players only: 100+ gp7): mean points-per-60 index and points-per-game index by round per ranking; gradient =
  round 1 minus rounds 5-7 mean index; ordering = -Spearman(round, index). As a same-population comparison: -Spearman(round, gp7)
  on the same 100+ gp7 players.
- Gap = actual minus stats (paired, same bootstrap draws). Class-cluster bootstrap CIs.

**Reading rules (fixed now).**
- B1/B2 "head start at equal production": the round-1 vs round-3 coefficient CI excludes 0 (above 0 = more games / ice time for
  round 1). Reported for games, TOI per game and minutes separately. "No clear head start" if the CI includes 0.
- "Our projected round carries an opportunity effect": in model (d) the projected round-1 vs round-3 CI excludes 0. Teams never
  saw our projection, so a nonzero value would mean the projection picks up talent the production controls miss, not favour.
- Matched view: same wording, CI of the weighted difference in next-two-season games excludes 0.
- C "gap shrinks on production": on the 100+ gp7 players, (actual minus stats ordering on gp7) minus (actual minus stats ordering
  on points-per-60 index) has a CI above 0. "Gap closes" if additionally the actual-minus-stats ordering on the index has a CI
  including 0. "Gap does not shrink" if the paired CI includes 0. Also reported: C1 vs C-reg concentration gaps (descriptive).
- Selection: B uses only players who reached the NHL; it measures how much play they got once there, not who got called up.
  Part A(i) shows the call-up margin, which mixes talent and opportunity and cannot be split here."""

PLAIN = """## Plain-English answer (written after reading the results below; method committed first, commit 00c64dc8)

**Mostly yes. Once they reach the NHL, high picks get more games and somewhat more ice time than lower picks who score at the
same rate: clear in the same-window model and the matched view, but not in the stricter prospective model that also controls
debut-season games (below). At the same points per 60, points per game, shots per 60, AHL scoring, age and position, a round-1 pick plays about
30 more NHL games over his first three NHL seasons (about 10 a season; 95% CI +20 to +38) and about 0.7 more minutes a game
(+0.3 to +1.1), about 465 more NHL minutes in total, than a round-3 pick. A round-2 pick: about 17 more games and 0.6 more
minutes a game. Rounds 4-7 are treated about the same as round 3 (CIs include 0). Both known biases push these numbers DOWN
(auditor's note): players never called up are excluded (late picks who did reach the NHL cleared a higher bar), and the scoring
controls depend on ice time (power play, top-six minutes inflate high picks' points), so they absorb part of the head start.
Unseen skills (defence, size, role) push the other way. Exploratory; no causal certainty.**

- **The owner's table (2,857 skaters drafted 2005-2019; first three NHL seasons = debut season + next two):**

| round | played an NHL game within 3 seasons of the draft | within 7 | reached NHL (n) | NHL games / season | ice time / game | total NHL minutes | points / game | points / 60 |
|---|---|---|---|---|---|---|---|---|
| 1 | 79% | 95% | 416 | 41.3 | 15.2 | 2,036 | 0.45 | 1.66 |
| 2 | 34% | 69% | 288 | 29.5 | 13.6 | 1,339 | 0.33 | 1.30 |
| 3 | 17% | 52% | 196 | 23.0 | 12.6 | 991 | 0.32 | 1.34 |
| 4 | 15% | 42% | 170 | 23.6 | 12.6 | 979 | 0.29 | 1.25 |
| 5 | 9% | 32% | 126 | 22.4 | 12.4 | 958 | 0.33 | 1.40 |
| 6 | 7% | 29% | 111 | 23.8 | 12.1 | 964 | 0.29 | 1.29 |
| 7 | 5% | 21% | 84 | 24.8 | 12.5 | 1,053 | 0.31 | 1.31 |

  Read it like this: once in the NHL, round-2 to round-7 players score at about the same rate (1.25-1.40 points per 60), but
  round-2 players get about 30 games a season and rounds 3-7 about 23-25. Round 1 scores more (1.66) AND plays far more (41).
  Forwards and defensemen show the same shape (tables below; defensemen rounds 5-7 have only 29-40 players each).
- **Matched view (players with 10+ debut-season games, paired by position, era and debut-season points per 60):** over the
  next two seasons a round-1 pick plays 27 more games (CI +20 to +36) and 627 more minutes than a rounds 3-7 player with the
  same debut scoring rate; round 1 vs round 2: +16 games; round 2 vs rounds 3-7: +12 games.
- **Stricter version, committed prospective model B2(a) (also controls for debut-season games, which are themselves
  opportunity already given):** round 1 vs round 3 = +7.8 games over the next two seasons, CI -5.8 to +21.2: by the fixed rule,
  **no clear head start beyond the debut season**. Without that control (added after the first run, labelled post-hoc, not
  used for any call): +15 games (+2 to +29), +0.9 minutes a game. One reading of the pair (an interpretation, not a finding):
  much of the head start is given early, in the debut season, and then carries forward.
- **Our stats-projected round (teams never saw it):** with the teams' round in the same model, our projected round adds little
  to games or ice time per game (projected round 1 vs 3: +8 games, CI -1 to +18; +0.1 min, CI -0.1 to +0.3); total minutes +162
  (CI +27 to +323), and projected rounds 5-7 also show +15 games, so there is no clean "higher projection = more play" pattern.
  By the fixed rule: no opportunity effect on games or TOI; minutes borderline. The teams' round effect stays about +30 games.
- **Adjusted trickle-down.** Gap = teams' rounds minus our stats-projected rounds; for the ordering measure (higher = the
  rounds sort players better), a negative gap means our rounds sort better. On "NHL regular" (200+ games, which needs
  opportunity), the teams' rounds were far steeper than ours (round 1 / rounds 5-7: 14.7x vs 7.8x). Among the 763 players who
  reached 100+ games, ordered by points per 60 (position-adjusted), the gap shrinks and our rounds sort at least as well as the
  teams' rounds: ordering teams 0.23 vs stats 0.28, gap -0.049 (CI -0.096 to -0.005, borderline); round 1 minus rounds 5-7:
  stats +0.23 vs teams +0.15. On games for the same 763 the gap is +0.031, so the shrink test is +0.031 - (-0.049) = +0.081
  (CI +0.04 to +0.12): by the fixed rule, **gap shrinks**. On points per game the two are level (CI includes 0).
  An outcome that still needs 100 games ("producing NHLer") keeps most of the gap (+9.2 points concentration vs +9.5 on
  regulars), as expected if games are the channel. Part of the stats' edge on points per 60 is the same head start: teams keep lower-scoring
  first-rounders long enough to reach 100 games, which lowers the teams' round-1 average among the 763.
- **Bottom line:** a big part of why teams' first-rounders "make it" more often than our projected first-rounders is that teams
  give their first-rounders more games: about 10 more a season at the same scoring (same-window and matched views; the
  stricter prospective model shows no clear extra beyond the debut season). Judged on scoring rate once there, our projected
  rounds sort players at least as well as the teams' rounds. Both biases make the head-start estimate a likely lower bound. This does not prove favouritism: coaches also see
  defence, size and role that points miss."""

CAVEATS = """## Caveats

- **EXPLORATORY.** Chosen and run after the preregistered test read (PREREG s9). Not evidence for P1/P2/P3.
- **Development classes** (2005-2019), the classes the rating was built on.
- **Coaches see things we don't:** defense, size, faceoffs, penalty killing, attitude. A 'round effect at the same points' can
  be favour for the high pick OR real value the points don't show. No causal certainty.
- **Selection:** players never called up have no NHL production and are not in Part B. Late-round players who did reach the NHL
  had to clear a higher bar, so they are likely better than their points show; that pushes the measured round effect DOWN.
  Opportunity also creates points (power play, top-six linemates), and controlling for points absorbs some of the head start;
  that also pushes it DOWN. Unseen skills that teams drafted for push it UP.
- avgToi on the player pages is a season average; per-game ice time and power-play time are not in this data.
- Short seasons (2012-13, 2019-20, 2020-21) lower games per season; the schedule control and class effects absorb most of it."""


def toi_min(s):
    try:
        parts = [int(x) for x in str(s).split(":")]
    except ValueError:
        return None
    if len(parts) == 2:
        return parts[0] + parts[1] / 60
    if len(parts) == 3:
        return parts[0] * 60 + parts[1] + parts[2] / 60
    return None


def sched(y):
    return SCHED.get(y, 82)


def load():
    rounds, birth = {}, {}
    for y in DEV:
        recs = json.load(open(os.path.join(CACHE, f"records_draft_{y}.json")))["data"]
        rounds[y] = {int(p["overallPickNumber"]): int(p["roundNumber"]) for p in recs}
        for p in recs:
            if p.get("playerId") and p.get("birthDate"):
                birth[(y, int(p["playerId"]))] = p["birthDate"][:10]
    pg = pd.read_csv(os.path.join(STUDY, "page_ratings_2005_2026.csv"))
    pg = pg[pg.year.isin(DEV) & (pg.label == "back-test")].copy().reset_index(drop=True)
    assert len(pg) == 2857 and not pg.duplicated("pid").any()
    pg["proj"] = proj_round(pg, "rating_rank", rounds).values
    cov = {"rows": 0, "toi_missing": 0, "toi_zero": 0, "toi_bad": 0, "multi_team_seasons": 0, "season_gp_over_84": 0,
           "no_page": 0}
    nhl, ahl = {}, {}
    for i, (pid, y) in enumerate(zip(pg.pid, pg.year)):
        f = os.path.join(CACHE, "landing", f"{int(pid)}.json.gz")
        if not os.path.exists(f):
            cov["no_page"] += 1; nhl[pid] = {}; ahl[pid] = {}; continue
        d = json.load(gzip.open(f))
        if (y, int(pid)) not in birth and d.get("birthDate"):
            birth[(y, int(pid))] = d["birthDate"][:10]
        ns, as_, cnt = {}, {}, {}
        for s in d.get("seasonTotals", []):
            if s.get("gameTypeId") != 2:
                continue
            sy = s["season"] // 10000
            gp = s.get("gamesPlayed") or 0
            if s.get("leagueAbbrev") == "NHL":
                cov["rows"] += 1
                cnt[sy] = cnt.get(sy, 0) + 1
                t = s.get("avgToi")
                m = toi_min(t) if t is not None else None
                if t is None:
                    cov["toi_missing"] += 1
                elif m is None:
                    cov["toi_bad"] += 1
                elif m == 0 and gp > 0:
                    cov["toi_zero"] += 1
                if m is not None:
                    assert 0 <= m < 40, (pid, t)
                a = ns.setdefault(sy, {"gp": 0, "pts": 0, "shots": 0, "min": 0.0, "gp_toi": 0})
                a["gp"] += gp; a["pts"] += s.get("points") or 0; a["shots"] += s.get("shots") or 0
                if m:
                    a["min"] += gp * m; a["gp_toi"] += gp
            elif s.get("leagueAbbrev") == "AHL":
                a = as_.setdefault(sy, {"gp": 0, "pts": 0})
                a["gp"] += gp; a["pts"] += s.get("points") or 0
        cov["multi_team_seasons"] += sum(1 for v in cnt.values() if v > 1)
        cov["season_gp_over_84"] += sum(1 for v in ns.values() if v["gp"] > 84)
        nhl[pid] = {k: v for k, v in ns.items() if k <= LAST_FULL}
        ahl[pid] = as_
    pg["birth"] = [birth.get((y, int(p))) for y, p in zip(pg.year, pg.pid)]
    return pg, rounds, nhl, ahl, cov


def window(seas, ys):
    g = sum(seas.get(y, {}).get("gp", 0) for y in ys)
    p = sum(seas.get(y, {}).get("pts", 0) for y in ys)
    sh = sum(seas.get(y, {}).get("shots", 0) for y in ys)
    mi = sum(seas.get(y, {}).get("min", 0.0) for y in ys)
    gt = sum(seas.get(y, {}).get("gp_toi", 0) for y in ys)
    return g, p, sh, mi, gt


def build_players(pg, nhl, ahl):
    rows = []
    for r in pg.itertuples():
        seas = nhl[r.pid]
        y = r.year
        played = sorted(s for s, v in seas.items() if v["gp"] > 0)
        debut = played[0] if played else None
        g3a = window(seas, range(y, y + 3))[0]
        g7a = window(seas, range(y, y + 7))[0]
        g7, p7, s7, m7, gt7 = window(seas, range(y, y + 7))
        row = {"pid": r.pid, "name": r.name, "year": y, "pos": r.pos, "round": int(r.round), "overall": int(r.overall),
               "proj": int(r.proj), "gp7_page": r.gp7, "any3": g3a > 0, "any7": g7a > 0, "debut": debut,
               "w7_gp": g7, "w7_pts": p7, "w7_min": m7, "w7_gp_toi": gt7}
        if debut is not None and debut <= y + 6:
            row["reached"] = True
            row["full"] = debut + 2 <= LAST_FULL
            if row["full"]:
                W = range(debut, debut + 3)
                g, p, sh, mi, gt = window(seas, W)
                row.update(G3=g, P3=p, S3=sh, M3=mi, GT3=gt, T3=(mi / gt if gt else np.nan),
                           sched3=sum(sched(z) for z in W))
                g1, p1, sh1, mi1, gt1 = window(seas, [debut])
                row.update(G1=g1, P1=p1, S1=sh1, M1=mi1)
                N = range(debut + 1, debut + 3)
                gn, pn, shn, mn, gtn = window(seas, N)
                row.update(GN=gn, MN=mn, TN=(mn / gtn if gtn else np.nan), schedN=sum(sched(z) for z in N))
                pre = [v for s, v in ahl[r.pid].items() if s < debut]
                ag, ap = sum(v["gp"] for v in pre), sum(v["pts"] for v in pre)
                row["ahl_ppg"] = ap / ag if ag >= 20 else 0.0
                row["no_ahl"] = 0.0 if ag >= 20 else 1.0
                b = r.birth
                if isinstance(b, str) and b:
                    bd = date.fromisoformat(b)
                    row["age_debut"] = (date(debut, 10, 1) - bd).days / 365.25
                else:
                    row["age_debut"] = np.nan
        else:
            row["reached"] = False
            row["full"] = False
        rows.append(row)
    return pd.DataFrame(rows)


def shrink(count, expo, prior, k):
    return (count + k * prior) / (expo + k)


def boot_idx(years, rng):
    yrs = np.array(sorted(set(years)))
    return [rng.choice(yrs, len(yrs), replace=True) for _ in range(NBOOT)]


def by_class(df):
    return {y: g.index.values for y, g in df.groupby("year")}


def resample(df, draw, groups):
    return np.concatenate([groups[y] for y in draw if y in groups])


def ci(a):
    a = np.asarray(a, float)
    return np.nanquantile(a, 0.025), np.nanquantile(a, 0.975)


def fmt_ci(v, lo, hi, d=1, pct=False, sign=False):
    if pct:
        return f"{100 * v:.0f}% ({100 * lo:.0f}-{100 * hi:.0f})"
    s = "+" if sign else ""
    return f"{v:{s}.{d}f} ({lo:{s}.{d}f} to {hi:{s}.{d}f})"


# ---------------------------------------------------------------- Part A
def part_a(P, draws, out, csv):
    groups = {k: by_class(P[m]) for k, m in [("all", P.pos.notna()), ("F", P.pos == "F"), ("D", P.pos == "D")]}
    out += ["## Part A: by actual round", "", "### A(i): share who played any NHL game, first 3 and first 7 seasons after the draft",
            ""]
    rows = []
    for pk in ["all", "F", "D"]:
        sub = P if pk == "all" else P[P.pos == pk]
        for rd in range(1, 8):
            m = sub[sub["round"] == rd]
            v3, v7 = m.any3.mean(), m.any7.mean()
            b3, b7 = [], []
            for dr in draws:
                ix = resample(P, dr, groups[pk])
                bb = P.loc[ix]
                bb = bb[bb["round"] == rd]
                b3.append(bb.any3.mean()); b7.append(bb.any7.mean())
            rows.append([pk, rd, len(m), fmt_ci(v3, *ci(b3), pct=True), fmt_ci(v7, *ci(b7), pct=True)])
            csv.append({"part": "A(i)", "pos": pk, "ranking": "actual", "round": rd, "n": len(m), "any3": round(v3, 4),
                        "any3_lo": round(ci(b3)[0], 4), "any3_hi": round(ci(b3)[1], 4), "any7": round(v7, 4),
                        "any7_lo": round(ci(b7)[0], 4), "any7_hi": round(ci(b7)[1], 4)})
    out += [L.md(["pos", "round", "n drafted", "any NHL game, seasons Y..Y+2 (95% CI)", "any NHL game, Y..Y+6 (95% CI)"], rows), ""]


def a2_stats(m):
    if len(m) == 0:
        return [np.nan] * 7
    return [len(m), (m.G3 / 3).mean(), (m.G3 / m.sched3).mean(), m.T3.mean(), m.M3.mean(),
            m.P3.sum() / m.G3.sum(), 60 * m.P3.sum() / m.M3.sum()]


def part_a2(R, draws, out, csv, col, label, poss=("all", "F", "D")):
    names = ["n", "games/season", "% of schedule", "TOI/game (min)", "total NHL minutes", "points/game", "points/60"]
    rows = []
    for pk in poss:
        sub = R if pk == "all" else R[R.pos == pk]
        groups = by_class(sub)
        for rd in range(1, 8):
            m = sub[sub[col] == rd]
            v = a2_stats(m)
            bs = []
            for dr in draws:
                bb = sub.loc[resample(sub, dr, groups)]
                bs.append(a2_stats(bb[bb[col] == rd]))
            bs = np.array(bs, float)
            cells = [pk, rd, int(v[0]) if len(m) else 0]
            rec = {"part": f"A(ii) {label}", "pos": pk, "ranking": label, "round": rd, "n": int(v[0]) if len(m) else 0}
            for j, (nm, d) in enumerate(zip(names[1:], [1, 0, 1, 0, 2, 2]), start=1):
                lo, hi = ci(bs[:, j])
                if nm == "% of schedule":
                    cells.append(fmt_ci(v[j], lo, hi, pct=True))
                else:
                    cells.append(fmt_ci(v[j], lo, hi, d=d))
                rec[nm] = round(v[j], 4); rec[nm + " lo"] = round(lo, 4); rec[nm + " hi"] = round(hi, 4)
            rows.append(cells)
            csv.append(rec)
    out += [L.md(["pos", f"{label} round", *names], rows), ""]


# ---------------------------------------------------------------- Part B
def design(df, cov, rcol, extra_round=None, pick=False):
    cols, names = [], []
    if pick:
        cols.append(np.log2(df.overall.values)); names.append("log2 pick")
    else:
        for g in [x for x in RGROUPS if x != "3"]:
            cols.append(rgroup(df[rcol]).eq(g).values.astype(float)); names.append(f"{rcol} {g}")
    if extra_round:
        for g in [x for x in RGROUPS if x != "3"]:
            cols.append(rgroup(df[extra_round]).eq(g).values.astype(float)); names.append(f"{extra_round} {g}")
    for c in cov:
        cols.append(df[c].values.astype(float)); names.append(c)
    for y in DEV[1:]:
        cols.append((df.year.values == y).astype(float)); names.append(f"class {y}")
    cols.append(np.ones(len(df))); names.append("const")
    return np.column_stack(cols), names


def rgroup(s):
    return s.map(lambda r: "5-7" if r >= 5 else str(int(r)))


def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b


def fit_boot(df, ycol, cov, rcol, draws, extra_round=None, pick=False):
    d = df[df[ycol].notna()].copy()
    X, names = design(d, cov, rcol, extra_round, pick)
    y = d[ycol].values.astype(float)
    b = ols(X, y)
    groups = by_class(d)
    pos_of = {ix: k for k, ix in enumerate(d.index)}
    bs = []
    for dr in draws:
        ix = resample(d, dr, groups)
        rows = [pos_of[i] for i in ix]
        bs.append(ols(X[rows], y[rows]))
    return names, b, np.array(bs), len(d)


def part_b(R, draws, out, csv):
    R = R.copy()
    R["D"] = (R.pos == "D").astype(float)
    pri = {}
    for pk in ["F", "D"]:
        m = R[R.pos == pk]
        pri[pk] = (m.P3.sum() / m.M3.sum(), m.P3.sum() / m.G3.sum(), m.S3.sum() / m.M3.sum())
    R["p60"] = [60 * shrink(p, mi, pri[po][0], K_MIN) for p, mi, po in zip(R.P3, R.M3, R.pos)]
    R["ppg"] = [shrink(p, g, pri[po][1], K_GP) for p, g, po in zip(R.P3, R.G3, R.pos)]
    R["s60"] = [60 * shrink(s, mi, pri[po][2], K_MIN) for s, mi, po in zip(R.S3, R.M3, R.pos)]
    R["p60_1"] = [60 * shrink(p, mi, pri[po][0], K_MIN) for p, mi, po in zip(R.P1, R.M1, R.pos)]
    R["ppg_1"] = [shrink(p, g, pri[po][1], K_GP) for p, g, po in zip(R.P1, R.G1, R.pos)]
    R["s60_1"] = [60 * shrink(s, mi, pri[po][2], K_MIN) for s, mi, po in zip(R.S1, R.M1, R.pos)]
    nage = int(R.age_debut.isna().sum())
    R["age_debut"] = R.age_debut.fillna(R.age_debut.mean())
    cov1 = ["p60", "ppg", "s60", "ahl_ppg", "no_ahl", "age_debut", "D", "sched3"]
    out += ["## Part B: at the same production, do higher picks play more?", "",
            f"Reached-NHL set with three complete seasons: n = {len(R)} (age at debut imputed with the mean for {nage}). "
            "Coefficients are differences from a round-3 pick at the same shrunk points/60, points/game, shots/60, AHL scoring, "
            "age, position, schedule and class.", ""]
    ylab = {"G3": "NHL games, 3 seasons", "T3": "TOI per game (min)", "M3": "total NHL minutes, 3 seasons",
            "GN": "NHL games, next 2 seasons", "TN": "TOI per game, next 2 seasons", "MN": "total NHL minutes, next 2 seasons"}
    res = {}

    def table(title, df, ys, cov, rcol, extra=None, pick=False, tag=""):
        rows = []
        for yc in ys:
            names, b, bs, n = fit_boot(df, yc, cov, rcol, draws, extra, pick)
            keep = [k for k, nm in enumerate(names) if nm.startswith(("round", "proj", "log2"))]
            for k in keep:
                lo, hi = ci(bs[:, k])
                d = 2 if yc in ("T3", "TN") else (1 if yc in ("G3", "GN") else 0)
                rows.append([ylab[yc], names[k], n, fmt_ci(b[k], lo, hi, d=d, sign=True)])
                csv.append({"part": f"B {tag}", "outcome": yc, "term": names[k], "n": n, "coef": round(b[k], 4),
                            "lo": round(lo, 4), "hi": round(hi, 4)})
                res[(tag, yc, names[k])] = (b[k], lo, hi)
        out.extend([f"### {title}", "", L.md(["outcome", "term (vs round 3)", "n", "difference (95% CI)"], rows), ""])

    table("B1(a): actual round, all skaters, same 3-season window", R, ["G3", "T3", "M3"], cov1, "round", tag="B1a")
    table("B1(b): per doubling of the overall pick number", R, ["G3", "T3", "M3"], cov1, "round", pick=True, tag="B1b")
    table("B1(c): stats-projected round instead of actual", R, ["G3", "T3", "M3"], cov1, "proj", tag="B1c")
    table("B1(d): actual and projected round in one model", R, ["G3", "T3", "M3"], cov1, "round", extra="proj", tag="B1d")
    covp = [c for c in cov1 if c != "D"]
    table("B1(a) forwards only", R[R.pos == "F"], ["G3", "T3", "M3"], covp, "round", tag="B1a-F")
    table("B1(a) defensemen only", R[R.pos == "D"], ["G3", "T3", "M3"], covp, "round", tag="B1a-D")

    B2 = R[R.G1 >= 10].copy()
    cov2 = ["p60_1", "ppg_1", "s60_1", "G1", "ahl_ppg", "no_ahl", "age_debut", "D", "schedN"]
    out += [f"B2 set (10+ games in the debut season): n = {len(B2)}.", ""]
    table("B2(a): prospective, actual round (debut-season production -> next two seasons)", B2, ["GN", "TN", "MN"], cov2,
          "round", tag="B2a")
    table("B2(d): prospective, actual and projected round in one model", B2, ["GN", "TN", "MN"], cov2, "round",
          extra="proj", tag="B2d")
    out += ["POST-RUN SENSITIVITY (added after the first run, not in the committed method): B2(a) controls debut-season games, "
            "which is itself opportunity a high pick already received; the matched view does not. To see how much that control "
            "absorbs, B2(a) is refit without it.", ""]
    table("B2(e) POST-RUN SENSITIVITY: B2(a) without the debut-season games control", B2, ["GN", "TN", "MN"],
          [c for c in cov2 if c != "G1"], "round", tag="B2e-posthoc")

    # matched view
    B2["q"] = B2.groupby("pos").p60_1.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
    B2["era"] = np.where(B2.year <= 2011, 0, 1)
    B2["stratum"] = B2.pos + "-" + B2.q.astype(str) + "-" + B2.era.astype(str)
    comps = [("round 1", [1], "round 2", [2]), ("round 1", [1], "rounds 3-7", [3, 4, 5, 6, 7]),
             ("round 2", [2], "rounds 3-7", [3, 4, 5, 6, 7])]

    def matched(df, early, late, col):
        diffs, wts, bal_e, bal_l = [], [], [], []
        for _, g in df.groupby("stratum"):
            e, l_ = g[g["round"].isin(early)], g[g["round"].isin(late)]
            if len(e) and len(l_):
                diffs.append(e[col].mean() - l_[col].mean()); wts.append(len(l_))
                bal_e.append(e.p60_1.mean()); bal_l.append(l_.p60_1.mean())
        if not wts:
            return np.nan, np.nan, np.nan, 0
        w = np.array(wts, float)
        return float(np.dot(diffs, w) / w.sum()), float(np.dot(bal_e, w) / w.sum()), float(np.dot(bal_l, w) / w.sum()), int(w.sum())

    groups = by_class(B2)
    rows = []
    for en, er, ln, lr in comps:
        for col in ["GN", "MN"]:
            v, be, bl, nl = matched(B2, er, lr, col)
            bs = [matched(B2.loc[resample(B2, dr, groups)], er, lr, col)[0] for dr in draws]
            lo, hi = ci(bs)
            ne = int(B2["round"].isin(er).sum())
            rows.append([f"{en} vs {ln}", ylab[col], f"{ne} / {nl}", f"{be:.2f} vs {bl:.2f}",
                         fmt_ci(v, lo, hi, d=1 if col == "GN" else 0, sign=True)])
            csv.append({"part": "B matched", "outcome": col, "term": f"{en} vs {ln}", "n": nl, "coef": round(v, 4),
                        "lo": round(lo, 4), "hi": round(hi, 4), "bal_early_p60": round(be, 3), "bal_late_p60": round(bl, 3)})
            res[("matched", col, f"{en} vs {ln}")] = (v, lo, hi)
    out += ["### Matched view: same position, same debut-season points/60 quintile, same era", "",
            L.md(["comparison", "outcome", "n early / matched later", "debut points/60 (weighted, early vs later)",
                  "early minus later (95% CI)"], rows), ""]
    return res


# ---------------------------------------------------------------- Part C
def spearman(a, b):
    return pd.Series(a).rank().corr(pd.Series(b).rank())


def part_c(P, draws, out, csv):
    P = P.copy()
    est = P.gp7_page >= 100
    P["p60_7"] = np.where(P.w7_min > 0, 60 * P.w7_pts / P.w7_min.replace(0, np.nan), np.nan)
    P["ppg_7"] = np.where(P.w7_gp > 0, P.w7_pts / P.w7_gp.replace(0, np.nan), np.nan)
    for c in ["p60_7", "ppg_7"]:
        mu = P[est].groupby("pos")[c].mean()
        P[c + "_idx"] = P[c] / P.pos.map(mu)
    med = P[est].groupby("pos").p60_7_idx.median()
    P["reg"] = (P.gp7_page >= 200).astype(float)
    P["prod"] = (est & (P.p60_7_idx >= P.pos.map(med))).astype(float)
    groups = by_class(P)
    rk = {"actual": "round", "stats": "proj"}

    def steep_conc(df, col, o):
        r = df[col].values
        v = df[o].values
        r1 = v[r == 1].mean(); late = v[r >= 5].mean()
        conc = v[r <= 2].sum() / v.sum()
        return r1 / late, conc

    def c2(df, col, o):
        d = df[df.gp7_page >= 100]
        r = d[col].values
        grad = d[o].values[r == 1].mean() - d[o].values[r >= 5].mean()
        return grad, -spearman(r, d[o].values)

    stats = {}
    for name, fn, outs in [("C-reg / C1", steep_conc, ["reg", "prod"]), ("C2", c2, ["p60_7_idx", "ppg_7_idx", "gp7_page"])]:
        for o in outs:
            for lab, col in rk.items():
                obs = fn(P, col, o)
                bs = np.array([fn(P.loc[resample(P, dr, groups)], col, o) for dr in draws])
                stats[(o, lab)] = (obs, bs)
    # per-round C2 table
    E = P[P.gp7_page >= 100]
    rows = []
    for rd in range(1, 8):
        cells = [rd]
        for lab, col in rk.items():
            m = E[E[col] == rd]
            cells += [len(m), f"{m.p60_7_idx.mean():.2f}", f"{m.ppg_7_idx.mean():.2f}", f"{m.gp7_page.median():.0f}"]
            csv.append({"part": "C2 by round", "ranking": lab, "round": rd, "n": len(m),
                        "p60_idx": round(m.p60_7_idx.mean(), 4), "ppg_idx": round(m.ppg_7_idx.mean(), 4),
                        "median_gp7": m.gp7_page.median()})
        rows.append(cells)
    out += ["## Part C: adjusted trickle-down (actual vs stats-projected round)", "",
            f"### C2: players with 100+ NHL games in 7 seasons (n = {len(E)}): production index by round (1.00 = position "
            "average of this group)", "",
            L.md(["round", "actual: n", "actual: points/60 index", "actual: points/game index", "actual: median gp7",
                  "stats: n", "stats: points/60 index", "stats: points/game index", "stats: median gp7"], rows), ""]
    # summaries
    rows = []
    for o, nm in [("reg", "regular (200+ gp7), all 2,857"), ("prod", "producing NHLer (100+ gp7, points/60 >= pos median)")]:
        for j, sn in [(0, "steepness (round 1 / rounds 5-7)"), (1, "concentration (share in rounds 1-2)")]:
            (oa, ba), (os_, bs_) = stats[(o, "actual")], stats[(o, "stats")]
            dif = ba[:, j] - bs_[:, j]
            pct = j == 1
            f = (lambda v, lo, hi: fmt_ci(v, lo, hi, pct=True)) if pct else (lambda v, lo, hi: fmt_ci(v, lo, hi, d=1))
            fd = (lambda v, lo, hi: f"{100 * v:+.1f} pts ({100 * lo:+.1f} to {100 * hi:+.1f})") if pct else \
                (lambda v, lo, hi: fmt_ci(v, lo, hi, d=1, sign=True))
            rows.append([nm, sn, f(oa[j], *ci(ba[:, j])), f(os_[j], *ci(bs_[:, j])), fd(oa[j] - os_[j], *ci(dif))])
            csv.append({"part": "C summary", "outcome": o, "term": sn, "actual": round(oa[j], 4), "stats": round(os_[j], 4),
                        "gap": round(oa[j] - os_[j], 4), "lo": round(ci(dif)[0], 4), "hi": round(ci(dif)[1], 4)})
    for o, nm in [("gp7_page", "gp7 (games), 100+ gp7 players"), ("p60_7_idx", "points/60 index, 100+ gp7 players"),
                  ("ppg_7_idx", "points/game index, 100+ gp7 players")]:
        for j, sn in [(0, "gradient (round 1 minus rounds 5-7 mean)"), (1, "ordering (-Spearman round vs outcome)")]:
            (oa, ba), (os_, bs_) = stats[(o, "actual")], stats[(o, "stats")]
            dif = ba[:, j] - bs_[:, j]
            d = 0 if (o == "gp7_page" and j == 0) else (2 if j == 0 else 3)
            rows.append([nm, sn, fmt_ci(oa[j], *ci(ba[:, j]), d=d), fmt_ci(os_[j], *ci(bs_[:, j]), d=d),
                         fmt_ci(oa[j] - os_[j], *ci(dif), d=d, sign=True)])
            csv.append({"part": "C summary", "outcome": o, "term": sn, "actual": round(oa[j], 4), "stats": round(os_[j], 4),
                        "gap": round(oa[j] - os_[j], 4), "lo": round(ci(dif)[0], 4), "hi": round(ci(dif)[1], 4)})
    out += ["### C summary: teams' rounds vs our projected rounds (gap = actual minus stats, paired bootstrap)", "",
            L.md(["outcome", "measure", "actual round (95% CI)", "stats round (95% CI)", "gap (95% CI)"], rows), ""]
    # reading rule: shrink test on ordering
    (_, ba_g), (_, bs_g) = stats[("gp7_page", "actual")], stats[("gp7_page", "stats")]
    (oa_p, ba_p), (os_p, bs_p) = stats[("p60_7_idx", "actual")], stats[("p60_7_idx", "stats")]
    (oa_g, _), (os_g, _) = stats[("gp7_page", "actual")], stats[("gp7_page", "stats")]
    shr = (ba_g[:, 1] - bs_g[:, 1]) - (ba_p[:, 1] - bs_p[:, 1])
    v = (oa_g[1] - os_g[1]) - (oa_p[1] - os_p[1])
    lo, hi = ci(shr)
    gp_lo, gp_hi = ci(ba_p[:, 1] - bs_p[:, 1])
    call = "GAP SHRINKS" if lo > 0 else "GAP DOES NOT CLEARLY SHRINK"
    if lo > 0 and gp_lo <= 0 <= gp_hi:
        call += " AND CLOSES (actual minus stats ordering on points/60 includes 0)"
    out += [f"- Shrink test (100+ gp7 players): (actual minus stats ordering on games) minus (actual minus stats ordering on "
            f"points/60 index) = {v:+.3f} (95% CI {lo:+.3f} to {hi:+.3f}): **{call}**.", ""]
    csv.append({"part": "C shrink test", "coef": round(v, 4), "lo": round(lo, 4), "hi": round(hi, 4)})
    return stats


def main():
    pg, rounds, nhl, ahl, cov = load()
    P = build_players(pg, nhl, ahl)
    rng = np.random.default_rng(SEED)
    draws = boot_idx(DEV, rng)
    reached = P[P.reached]
    R = reached[reached.full].copy()
    out = ["# EXPLORATORY: do higher draft picks get more NHL games and ice time at the same production? (NHL draft 2005-2019)",
           "", "**EXPLORATORY.** Owner question 12/17, method committed then computed 12/18, after the preregistered test read "
           "(PREREG s9). Not evidence for any preregistered call. Not for the page or posts without a blind audit. Script: "
           "`exploratory/icetime_by_round.py`; all cells: `exploratory/icetime_by_round.csv`.", "", PLAIN, "", CAVEATS, "",
           METHOD, "", "## Data coverage", "",
           f"- NHL regular-season rows for the 2,857 skaters: {cov['rows']}; avgToi missing {cov['toi_missing']}, zero with games "
           f"{cov['toi_zero']}, unparseable {cov['toi_bad']}; player pages missing {cov['no_page']}.",
           f"- Seasons split between teams (2+ NHL rows in one season): {cov['multi_team_seasons']}, combined games-weighted; "
           f"combined seasons above 84 games: {cov['season_gp_over_84']}.",
           f"- Reached the NHL within 7 seasons: {len(reached)}; with three complete NHL seasons after the debut (the Part A(ii) / "
           f"B set): {len(R)}; dropped for an incomplete window (2018-19 classes debuting 2024-25 or later): "
           f"{len(reached) - len(R)}.", ""]
    csv = []
    part_a(P, draws, out, csv)
    out += ["### A(ii): reached the NHL within 7 seasons; their first three NHL seasons (debut + next two), by actual round", ""]
    part_a2(R, draws, out, csv, "round", "actual")
    out += ["### A(ii) by our stats-projected round (all skaters; teams never saw this ranking)", ""]
    part_a2(R, draws, out, csv, "proj", "stats-projected", poss=("all",))
    part_b(R, draws, out, csv)
    part_c(P, draws, out, csv)
    pd.DataFrame(csv).to_csv(os.path.join(HERE, "icetime_by_round.csv"), index=False)
    open(os.path.join(HERE, "icetime_by_round.md"), "w").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
