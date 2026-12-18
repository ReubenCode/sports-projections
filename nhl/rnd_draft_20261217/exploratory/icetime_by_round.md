# EXPLORATORY: do higher draft picks get more NHL games and ice time at the same production? (NHL draft 2005-2019)

**EXPLORATORY.** Owner question 12/17, method committed then computed 12/18, after the preregistered test read (PREREG s9). Not evidence for any preregistered call. Not for the page or posts without a blind audit. Script: `exploratory/icetime_by_round.py`; all cells: `exploratory/icetime_by_round.csv`.

## Plain-English answer (written after reading the results below; method committed first, commit 00c64dc8)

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
  defence, size and role that points miss.

## Caveats

- **EXPLORATORY.** Chosen and run after the preregistered test read (PREREG s9). Not evidence for P1/P2/P3.
- **Development classes** (2005-2019), the classes the rating was built on.
- **Coaches see things we don't:** defense, size, faceoffs, penalty killing, attitude. A 'round effect at the same points' can
  be favour for the high pick OR real value the points don't show. No causal certainty.
- **Selection:** players never called up have no NHL production and are not in Part B. Late-round players who did reach the NHL
  had to clear a higher bar, so they are likely better than their points show; that pushes the measured round effect DOWN.
  Opportunity also creates points (power play, top-six linemates), and controlling for points absorbs some of the head start;
  that also pushes it DOWN. Unseen skills that teams drafted for push it UP.
- avgToi on the player pages is a season average; per-game ice time and power-play time are not in this data.
- Short seasons (2012-13, 2019-20, 2020-21) lower games per season; the schedule control and class effects absorb most of it.

## Method (fixed before any result was computed; script and this section committed before the first run)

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
  Part A(i) shows the call-up margin, which mixes talent and opportunity and cannot be split here.

## Data coverage

- NHL regular-season rows for the 2,857 skaters: 10787; avgToi missing 0, zero with games 0, unparseable 0; player pages missing 0.
- Seasons split between teams (2+ NHL rows in one season): 734, combined games-weighted; combined seasons above 84 games: 2.
- Reached the NHL within 7 seasons: 1407; with three complete NHL seasons after the debut (the Part A(ii) / B set): 1391; dropped for an incomplete window (2018-19 classes debuting 2024-25 or later): 16.

## Part A: by actual round

### A(i): share who played any NHL game, first 3 and first 7 seasons after the draft

| pos | round | n drafted | any NHL game, seasons Y..Y+2 (95% CI) | any NHL game, Y..Y+6 (95% CI) |
|---|---|---|---|---|
| all | 1 | 437 | 79% (73-85) | 95% (92-98) |
| all | 2 | 420 | 34% (29-39) | 69% (64-75) |
| all | 3 | 390 | 17% (13-21) | 52% (47-57) |
| all | 4 | 411 | 15% (11-19) | 42% (36-46) |
| all | 5 | 402 | 9% (6-13) | 32% (27-36) |
| all | 6 | 393 | 7% (5-10) | 29% (24-33) |
| all | 7 | 404 | 5% (3-7) | 21% (18-24) |
| F | 1 | 286 | 84% (78-89) | 95% (91-98) |
| F | 2 | 260 | 36% (30-41) | 70% (66-75) |
| F | 3 | 249 | 15% (10-21) | 51% (44-59) |
| F | 4 | 261 | 17% (12-22) | 41% (37-46) |
| F | 5 | 244 | 11% (6-16) | 36% (29-42) |
| F | 6 | 254 | 8% (5-11) | 33% (27-39) |
| F | 7 | 234 | 5% (3-7) | 23% (17-28) |
| D | 1 | 151 | 70% (59-80) | 96% (91-99) |
| D | 2 | 160 | 30% (23-37) | 68% (58-77) |
| D | 3 | 141 | 20% (13-27) | 53% (46-60) |
| D | 4 | 150 | 13% (8-18) | 42% (34-51) |
| D | 5 | 158 | 6% (3-9) | 26% (21-32) |
| D | 6 | 139 | 5% (2-9) | 22% (17-28) |
| D | 7 | 170 | 5% (1-8) | 19% (15-23) |

### A(ii): reached the NHL within 7 seasons; their first three NHL seasons (debut + next two), by actual round

| pos | actual round | n | games/season | % of schedule | TOI/game (min) | total NHL minutes | points/game | points/60 |
|---|---|---|---|---|---|---|---|---|
| all | 1 | 416 | 41.3 (38.8 to 43.7) | 53% (51-55) | 15.2 (14.9 to 15.5) | 2036 (1898 to 2181) | 0.45 (0.42 to 0.49) | 1.66 (1.55 to 1.77) |
| all | 2 | 288 | 29.5 (27.5 to 31.6) | 38% (36-41) | 13.6 (13.4 to 13.9) | 1339 (1252 to 1440) | 0.33 (0.31 to 0.35) | 1.30 (1.24 to 1.36) |
| all | 3 | 196 | 23.0 (19.5 to 27.0) | 29% (25-34) | 12.6 (12.2 to 13.2) | 991 (832 to 1185) | 0.32 (0.29 to 0.36) | 1.34 (1.22 to 1.49) |
| all | 4 | 170 | 23.6 (21.1 to 25.9) | 31% (27-34) | 12.6 (12.2 to 13.0) | 979 (856 to 1099) | 0.29 (0.26 to 0.32) | 1.25 (1.15 to 1.37) |
| all | 5 | 126 | 22.4 (18.6 to 26.0) | 29% (24-33) | 12.4 (11.8 to 13.0) | 958 (765 to 1150) | 0.33 (0.28 to 0.39) | 1.40 (1.20 to 1.60) |
| all | 6 | 111 | 23.8 (20.3 to 26.7) | 31% (26-35) | 12.1 (11.5 to 12.8) | 964 (793 to 1124) | 0.29 (0.26 to 0.32) | 1.29 (1.17 to 1.43) |
| all | 7 | 84 | 24.8 (18.6 to 30.2) | 32% (24-39) | 12.5 (11.8 to 13.1) | 1053 (789 to 1283) | 0.31 (0.25 to 0.35) | 1.31 (1.07 to 1.50) |
| F | 1 | 271 | 43.2 (39.7 to 47.1) | 55% (52-60) | 14.0 (13.6 to 14.3) | 1964 (1787 to 2166) | 0.51 (0.48 to 0.55) | 2.03 (1.93 to 2.12) |
| F | 2 | 183 | 29.6 (26.1 to 32.9) | 38% (34-42) | 11.8 (11.5 to 12.1) | 1181 (1028 to 1322) | 0.36 (0.34 to 0.39) | 1.64 (1.54 to 1.73) |
| F | 3 | 123 | 24.7 (19.7 to 28.7) | 31% (25-36) | 11.1 (10.6 to 11.6) | 964 (754 to 1145) | 0.35 (0.30 to 0.40) | 1.59 (1.41 to 1.78) |
| F | 4 | 108 | 25.4 (22.6 to 28.0) | 33% (29-36) | 11.1 (10.7 to 11.6) | 944 (810 to 1077) | 0.31 (0.27 to 0.36) | 1.52 (1.39 to 1.66) |
| F | 5 | 86 | 22.3 (19.4 to 24.8) | 29% (25-32) | 11.2 (10.7 to 11.6) | 864 (724 to 990) | 0.36 (0.30 to 0.44) | 1.68 (1.44 to 1.96) |
| F | 6 | 82 | 21.4 (18.2 to 24.8) | 28% (24-32) | 10.8 (10.4 to 11.4) | 766 (639 to 913) | 0.32 (0.29 to 0.35) | 1.61 (1.50 to 1.72) |
| F | 7 | 52 | 25.5 (16.1 to 33.4) | 33% (21-44) | 11.2 (10.2 to 12.1) | 999 (607 to 1322) | 0.36 (0.28 to 0.42) | 1.65 (1.36 to 1.87) |
| D | 1 | 145 | 37.7 (33.6 to 42.1) | 49% (44-54) | 17.5 (17.0 to 18.1) | 2172 (1889 to 2474) | 0.33 (0.30 to 0.36) | 1.04 (0.94 to 1.13) |
| D | 2 | 105 | 29.2 (25.3 to 33.0) | 38% (33-44) | 16.7 (16.1 to 17.2) | 1615 (1370 to 1843) | 0.27 (0.24 to 0.30) | 0.87 (0.80 to 0.95) |
| D | 3 | 73 | 20.2 (14.7 to 27.5) | 26% (19-34) | 15.1 (14.4 to 16.2) | 1038 (724 to 1483) | 0.27 (0.20 to 0.32) | 0.95 (0.75 to 1.10) |
| D | 4 | 62 | 20.5 (16.0 to 24.7) | 27% (21-32) | 15.2 (14.5 to 15.9) | 1040 (796 to 1277) | 0.24 (0.20 to 0.27) | 0.84 (0.73 to 0.93) |
| D | 5 | 40 | 22.7 (15.4 to 30.0) | 29% (20-38) | 15.1 (13.7 to 16.2) | 1160 (770 to 1592) | 0.27 (0.20 to 0.34) | 0.94 (0.73 to 1.15) |
| D | 6 | 29 | 30.6 (21.2 to 39.8) | 40% (27-53) | 15.7 (14.7 to 16.9) | 1526 (1016 to 2068) | 0.23 (0.19 to 0.27) | 0.82 (0.73 to 0.90) |
| D | 7 | 32 | 23.6 (16.8 to 30.0) | 30% (21-38) | 14.6 (13.4 to 15.5) | 1141 (786 to 1483) | 0.22 (0.18 to 0.25) | 0.82 (0.69 to 0.94) |

### A(ii) by our stats-projected round (all skaters; teams never saw this ranking)

| pos | stats-projected round | n | games/season | % of schedule | TOI/game (min) | total NHL minutes | points/game | points/60 |
|---|---|---|---|---|---|---|---|---|
| all | 1 | 369 | 40.4 (37.4 to 43.6) | 52% (49-55) | 15.0 (14.6 to 15.3) | 2010 (1842 to 2200) | 0.47 (0.44 to 0.50) | 1.70 (1.57 to 1.81) |
| all | 2 | 269 | 28.6 (25.7 to 31.7) | 37% (34-41) | 13.7 (13.3 to 14.1) | 1287 (1145 to 1449) | 0.34 (0.31 to 0.37) | 1.35 (1.23 to 1.48) |
| all | 3 | 201 | 25.8 (22.3 to 29.6) | 33% (29-38) | 13.2 (12.9 to 13.6) | 1153 (999 to 1313) | 0.36 (0.32 to 0.40) | 1.46 (1.30 to 1.62) |
| all | 4 | 179 | 24.2 (20.3 to 28.0) | 31% (27-36) | 12.6 (12.1 to 13.1) | 1020 (840 to 1200) | 0.28 (0.26 to 0.31) | 1.20 (1.11 to 1.32) |
| all | 5 | 137 | 25.8 (21.5 to 29.9) | 33% (28-38) | 12.5 (11.8 to 13.2) | 1076 (876 to 1296) | 0.30 (0.27 to 0.33) | 1.30 (1.16 to 1.43) |
| all | 6 | 117 | 26.0 (21.6 to 31.1) | 34% (28-40) | 12.8 (11.9 to 13.7) | 1148 (900 to 1447) | 0.31 (0.27 to 0.35) | 1.27 (1.13 to 1.40) |
| all | 7 | 119 | 25.2 (21.2 to 29.2) | 33% (27-38) | 12.4 (11.8 to 13.1) | 1055 (861 to 1257) | 0.28 (0.26 to 0.31) | 1.22 (1.12 to 1.33) |

## Part B: at the same production, do higher picks play more?

Reached-NHL set with three complete seasons: n = 1391 (age at debut imputed with the mean for 0). Coefficients are differences from a round-3 pick at the same shrunk points/60, points/game, shots/60, AHL scoring, age, position, schedule and class.

### B1(a): actual round, all skaters, same 3-season window

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, 3 seasons | round 1 | 1391 | +29.5 (+20.3 to +38.3) |
| NHL games, 3 seasons | round 2 | 1391 | +16.9 (+7.5 to +28.6) |
| NHL games, 3 seasons | round 4 | 1391 | +5.0 (-7.3 to +18.9) |
| NHL games, 3 seasons | round 5-7 | 1391 | +5.6 (-5.4 to +16.3) |
| TOI per game (min) | round 1 | 1391 | +0.70 (+0.28 to +1.07) |
| TOI per game (min) | round 2 | 1391 | +0.63 (+0.21 to +1.03) |
| TOI per game (min) | round 4 | 1391 | +0.17 (-0.25 to +0.56) |
| TOI per game (min) | round 5-7 | 1391 | +0.30 (-0.16 to +0.73) |
| total NHL minutes, 3 seasons | round 1 | 1391 | +465 (+326 to +586) |
| total NHL minutes, 3 seasons | round 2 | 1391 | +283 (+131 to +455) |
| total NHL minutes, 3 seasons | round 4 | 1391 | +57 (-142 to +267) |
| total NHL minutes, 3 seasons | round 5-7 | 1391 | +107 (-68 to +275) |

### B1(b): per doubling of the overall pick number

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, 3 seasons | log2 pick | 1391 | -7.5 (-8.9 to -6.1) |
| TOI per game (min) | log2 pick | 1391 | -0.08 (-0.12 to -0.02) |
| total NHL minutes, 3 seasons | log2 pick | 1391 | -123 (-143 to -103) |

### B1(c): stats-projected round instead of actual

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, 3 seasons | proj 1 | 1391 | +18.0 (+9.6 to +27.0) |
| NHL games, 3 seasons | proj 2 | 1391 | +8.5 (-2.5 to +20.1) |
| NHL games, 3 seasons | proj 4 | 1391 | +8.5 (-8.4 to +23.7) |
| NHL games, 3 seasons | proj 5-7 | 1391 | +10.7 (-0.1 to +20.3) |
| TOI per game (min) | proj 1 | 1391 | +0.28 (+0.07 to +0.51) |
| TOI per game (min) | proj 2 | 1391 | +0.35 (+0.04 to +0.65) |
| TOI per game (min) | proj 4 | 1391 | -0.05 (-0.36 to +0.27) |
| TOI per game (min) | proj 5-7 | 1391 | +0.14 (-0.16 to +0.44) |
| total NHL minutes, 3 seasons | proj 1 | 1391 | +318 (+184 to +466) |
| total NHL minutes, 3 seasons | proj 2 | 1391 | +136 (-31 to +316) |
| total NHL minutes, 3 seasons | proj 4 | 1391 | +128 (-138 to +357) |
| total NHL minutes, 3 seasons | proj 5-7 | 1391 | +178 (+13 to +323) |

### B1(d): actual and projected round in one model

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, 3 seasons | round 1 | 1391 | +30.5 (+20.2 to +40.1) |
| NHL games, 3 seasons | round 2 | 1391 | +18.1 (+8.6 to +29.5) |
| NHL games, 3 seasons | round 4 | 1391 | +3.7 (-8.4 to +17.7) |
| NHL games, 3 seasons | round 5-7 | 1391 | +2.0 (-10.8 to +14.2) |
| NHL games, 3 seasons | proj 1 | 1391 | +7.7 (-0.9 to +17.5) |
| NHL games, 3 seasons | proj 2 | 1391 | +2.6 (-8.0 to +13.6) |
| NHL games, 3 seasons | proj 4 | 1391 | +9.7 (-7.0 to +24.2) |
| NHL games, 3 seasons | proj 5-7 | 1391 | +14.8 (+3.0 to +25.3) |
| TOI per game (min) | round 1 | 1391 | +0.69 (+0.24 to +1.09) |
| TOI per game (min) | round 2 | 1391 | +0.61 (+0.17 to +1.03) |
| TOI per game (min) | round 4 | 1391 | +0.17 (-0.26 to +0.57) |
| TOI per game (min) | round 5-7 | 1391 | +0.28 (-0.20 to +0.73) |
| TOI per game (min) | proj 1 | 1391 | +0.09 (-0.13 to +0.34) |
| TOI per game (min) | proj 2 | 1391 | +0.23 (-0.09 to +0.54) |
| TOI per game (min) | proj 4 | 1391 | -0.03 (-0.34 to +0.29) |
| TOI per game (min) | proj 5-7 | 1391 | +0.19 (-0.11 to +0.48) |
| total NHL minutes, 3 seasons | round 1 | 1391 | +466 (+304 to +609) |
| total NHL minutes, 3 seasons | round 2 | 1391 | +298 (+142 to +465) |
| total NHL minutes, 3 seasons | round 4 | 1391 | +40 (-153 to +248) |
| total NHL minutes, 3 seasons | round 5-7 | 1391 | +53 (-148 to +244) |
| total NHL minutes, 3 seasons | proj 1 | 1391 | +162 (+27 to +323) |
| total NHL minutes, 3 seasons | proj 2 | 1391 | +47 (-113 to +220) |
| total NHL minutes, 3 seasons | proj 4 | 1391 | +148 (-115 to +366) |
| total NHL minutes, 3 seasons | proj 5-7 | 1391 | +239 (+65 to +391) |

### B1(a) forwards only

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, 3 seasons | round 1 | 905 | +27.3 (+12.1 to +43.1) |
| NHL games, 3 seasons | round 2 | 905 | +14.2 (+1.9 to +28.9) |
| NHL games, 3 seasons | round 4 | 905 | +7.5 (-8.4 to +26.2) |
| NHL games, 3 seasons | round 5-7 | 905 | -0.6 (-13.5 to +13.1) |
| TOI per game (min) | round 1 | 905 | +0.64 (+0.19 to +1.13) |
| TOI per game (min) | round 2 | 905 | +0.44 (+0.12 to +0.81) |
| TOI per game (min) | round 4 | 905 | +0.19 (-0.20 to +0.62) |
| TOI per game (min) | round 5-7 | 905 | +0.24 (-0.20 to +0.67) |
| total NHL minutes, 3 seasons | round 1 | 905 | +378 (+186 to +578) |
| total NHL minutes, 3 seasons | round 2 | 905 | +196 (+33 to +393) |
| total NHL minutes, 3 seasons | round 4 | 905 | +85 (-134 to +338) |
| total NHL minutes, 3 seasons | round 5-7 | 905 | -9 (-175 to +168) |

### B1(a) defensemen only

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, 3 seasons | round 1 | 486 | +30.2 (+14.5 to +46.2) |
| NHL games, 3 seasons | round 2 | 486 | +19.1 (-0.5 to +37.5) |
| NHL games, 3 seasons | round 4 | 486 | -0.6 (-19.2 to +15.1) |
| NHL games, 3 seasons | round 5-7 | 486 | +16.4 (-7.7 to +39.9) |
| TOI per game (min) | round 1 | 486 | +0.66 (+0.07 to +1.17) |
| TOI per game (min) | round 2 | 486 | +0.75 (-0.06 to +1.44) |
| TOI per game (min) | round 4 | 486 | +0.06 (-0.75 to +0.69) |
| TOI per game (min) | round 5-7 | 486 | +0.32 (-0.71 to +1.22) |
| total NHL minutes, 3 seasons | round 1 | 486 | +572 (+296 to +844) |
| total NHL minutes, 3 seasons | round 2 | 486 | +368 (+19 to +691) |
| total NHL minutes, 3 seasons | round 4 | 486 | -3 (-331 to +273) |
| total NHL minutes, 3 seasons | round 5-7 | 486 | +294 (-120 to +705) |

B2 set (10+ games in the debut season): n = 729.

### B2(a): prospective, actual round (debut-season production -> next two seasons)

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, next 2 seasons | round 1 | 729 | +7.8 (-5.8 to +21.2) |
| NHL games, next 2 seasons | round 2 | 729 | +4.1 (-9.1 to +18.5) |
| NHL games, next 2 seasons | round 4 | 729 | -4.3 (-20.5 to +12.2) |
| NHL games, next 2 seasons | round 5-7 | 729 | -4.3 (-20.1 to +11.6) |
| TOI per game, next 2 seasons | round 1 | 686 | +0.60 (-0.08 to +1.32) |
| TOI per game, next 2 seasons | round 2 | 686 | +0.35 (-0.38 to +1.10) |
| TOI per game, next 2 seasons | round 4 | 686 | -0.44 (-1.09 to +0.29) |
| TOI per game, next 2 seasons | round 5-7 | 686 | -0.22 (-0.84 to +0.40) |
| total NHL minutes, next 2 seasons | round 1 | 729 | +162 (-53 to +382) |
| total NHL minutes, next 2 seasons | round 2 | 729 | +88 (-138 to +332) |
| total NHL minutes, next 2 seasons | round 4 | 729 | -98 (-348 to +155) |
| total NHL minutes, next 2 seasons | round 5-7 | 729 | -71 (-336 to +185) |

### B2(d): prospective, actual and projected round in one model

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, next 2 seasons | round 1 | 729 | +10.4 (-3.9 to +24.8) |
| NHL games, next 2 seasons | round 2 | 729 | +5.7 (-8.0 to +21.3) |
| NHL games, next 2 seasons | round 4 | 729 | -6.1 (-22.2 to +11.1) |
| NHL games, next 2 seasons | round 5-7 | 729 | -7.3 (-24.3 to +10.2) |
| NHL games, next 2 seasons | proj 1 | 729 | -4.1 (-14.5 to +8.9) |
| NHL games, next 2 seasons | proj 2 | 729 | -7.0 (-20.1 to +5.6) |
| NHL games, next 2 seasons | proj 4 | 729 | -1.5 (-20.3 to +15.2) |
| NHL games, next 2 seasons | proj 5-7 | 729 | +4.3 (-8.6 to +18.1) |
| TOI per game, next 2 seasons | round 1 | 686 | +0.52 (-0.14 to +1.24) |
| TOI per game, next 2 seasons | round 2 | 686 | +0.32 (-0.42 to +1.10) |
| TOI per game, next 2 seasons | round 4 | 686 | -0.47 (-1.14 to +0.26) |
| TOI per game, next 2 seasons | round 5-7 | 686 | -0.27 (-0.98 to +0.39) |
| TOI per game, next 2 seasons | proj 1 | 686 | +0.42 (-0.10 to +0.96) |
| TOI per game, next 2 seasons | proj 2 | 686 | +0.26 (-0.31 to +0.71) |
| TOI per game, next 2 seasons | proj 4 | 686 | +0.24 (-0.56 to +0.99) |
| TOI per game, next 2 seasons | proj 5-7 | 686 | +0.38 (-0.23 to +0.98) |
| total NHL minutes, next 2 seasons | round 1 | 729 | +188 (-41 to +416) |
| total NHL minutes, next 2 seasons | round 2 | 729 | +111 (-122 to +378) |
| total NHL minutes, next 2 seasons | round 4 | 729 | -124 (-379 to +145) |
| total NHL minutes, next 2 seasons | round 5-7 | 729 | -120 (-419 to +159) |
| total NHL minutes, next 2 seasons | proj 1 | 729 | -20 (-207 to +198) |
| total NHL minutes, next 2 seasons | proj 2 | 729 | -117 (-326 to +73) |
| total NHL minutes, next 2 seasons | proj 4 | 729 | -15 (-309 to +260) |
| total NHL minutes, next 2 seasons | proj 5-7 | 729 | +80 (-125 to +315) |

POST-RUN SENSITIVITY (added after the first run, not in the committed method): B2(a) controls debut-season games, which is itself opportunity a high pick already received; the matched view does not. To see how much that control absorbs, B2(a) is refit without it.

### B2(e) POST-RUN SENSITIVITY: B2(a) without the debut-season games control

| outcome | term (vs round 3) | n | difference (95% CI) |
|---|---|---|---|
| NHL games, next 2 seasons | round 1 | 729 | +15.3 (+2.4 to +28.7) |
| NHL games, next 2 seasons | round 2 | 729 | +7.7 (-4.0 to +21.8) |
| NHL games, next 2 seasons | round 4 | 729 | +0.8 (-15.8 to +17.4) |
| NHL games, next 2 seasons | round 5-7 | 729 | -0.9 (-15.3 to +13.8) |
| TOI per game, next 2 seasons | round 1 | 686 | +0.88 (+0.22 to +1.56) |
| TOI per game, next 2 seasons | round 2 | 686 | +0.51 (-0.20 to +1.22) |
| TOI per game, next 2 seasons | round 4 | 686 | -0.23 (-0.95 to +0.58) |
| TOI per game, next 2 seasons | round 5-7 | 686 | -0.08 (-0.67 to +0.49) |
| total NHL minutes, next 2 seasons | round 1 | 729 | +299 (+91 to +515) |
| total NHL minutes, next 2 seasons | round 2 | 729 | +154 (-52 to +381) |
| total NHL minutes, next 2 seasons | round 4 | 729 | -4 (-263 to +247) |
| total NHL minutes, next 2 seasons | round 5-7 | 729 | -10 (-252 to +229) |

### Matched view: same position, same debut-season points/60 quintile, same era

| comparison | outcome | n early / matched later | debut points/60 (weighted, early vs later) | early minus later (95% CI) |
|---|---|---|---|---|
| round 1 vs round 2 | NHL games, next 2 seasons | 261 / 150 | 1.36 vs 1.35 | +16.3 (+8.0 to +24.7) |
| round 1 vs round 2 | total NHL minutes, next 2 seasons | 261 / 150 | 1.36 vs 1.35 | +350 (+184 to +514) |
| round 1 vs rounds 3-7 | NHL games, next 2 seasons | 261 / 318 | 1.37 vs 1.37 | +27.1 (+19.5 to +36.4) |
| round 1 vs rounds 3-7 | total NHL minutes, next 2 seasons | 261 / 318 | 1.37 vs 1.37 | +627 (+483 to +796) |
| round 2 vs rounds 3-7 | NHL games, next 2 seasons | 150 / 318 | 1.37 vs 1.37 | +12.1 (+2.8 to +18.3) |
| round 2 vs rounds 3-7 | total NHL minutes, next 2 seasons | 150 / 318 | 1.37 vs 1.37 | +290 (+134 to +423) |

## Part C: adjusted trickle-down (actual vs stats-projected round)

### C2: players with 100+ NHL games in 7 seasons (n = 763): production index by round (1.00 = position average of this group)

| round | actual: n | actual: points/60 index | actual: points/game index | actual: median gp7 | stats: n | stats: points/60 index | stats: points/game index | stats: median gp7 |
|---|---|---|---|---|---|---|---|---|
| 1 | 338 | 1.10 | 1.17 | 320 | 276 | 1.14 | 1.23 | 334 |
| 2 | 166 | 0.90 | 0.86 | 216 | 152 | 0.95 | 0.92 | 238 |
| 3 | 76 | 0.93 | 0.87 | 196 | 105 | 0.94 | 0.91 | 216 |
| 4 | 71 | 0.90 | 0.83 | 203 | 82 | 0.85 | 0.75 | 172 |
| 5 | 41 | 1.00 | 0.96 | 190 | 59 | 0.89 | 0.82 | 203 |
| 6 | 41 | 0.94 | 0.86 | 189 | 45 | 1.00 | 0.96 | 205 |
| 7 | 30 | 0.90 | 0.81 | 172 | 44 | 0.86 | 0.80 | 206 |

### C summary: teams' rounds vs our projected rounds (gap = actual minus stats, paired bootstrap)

| outcome | measure | actual round (95% CI) | stats round (95% CI) | gap (95% CI) |
|---|---|---|---|---|
| regular (200+ gp7), all 2,857 | steepness (round 1 / rounds 5-7) | 14.7 (10.7 to 22.7) | 7.8 (6.2 to 10.9) | +6.9 (+3.8 to +13.4) |
| regular (200+ gp7), all 2,857 | concentration (share in rounds 1-2) | 75% (71-79) | 66% (61-70) | +9.5 pts (+6.1 to +12.9) |
| producing NHLer (100+ gp7, points/60 >= pos median) | steepness (round 1 / rounds 5-7) | 12.3 (9.5 to 17.3) | 8.2 (6.5 to 11.3) | +4.1 (+1.4 to +7.7) |
| producing NHLer (100+ gp7, points/60 >= pos median) | concentration (share in rounds 1-2) | 74% (70-78) | 64% (60-69) | +9.2 pts (+5.4 to +13.7) |
| gp7 (games), 100+ gp7 players | gradient (round 1 minus rounds 5-7 mean) | 117 (103 to 133) | 105 (90 to 121) | +12 (-8 to +32) |
| gp7 (games), 100+ gp7 players | ordering (-Spearman round vs outcome) | 0.439 (0.385 to 0.494) | 0.408 (0.348 to 0.463) | +0.031 (-0.031 to +0.088) |
| points/60 index, 100+ gp7 players | gradient (round 1 minus rounds 5-7 mean) | 0.15 (0.11 to 0.20) | 0.23 (0.17 to 0.28) | -0.07 (-0.14 to -0.02) |
| points/60 index, 100+ gp7 players | ordering (-Spearman round vs outcome) | 0.232 (0.177 to 0.285) | 0.282 (0.231 to 0.326) | -0.049 (-0.096 to -0.005) |
| points/game index, 100+ gp7 players | gradient (round 1 minus rounds 5-7 mean) | 0.29 (0.22 to 0.36) | 0.37 (0.29 to 0.45) | -0.08 (-0.19 to +0.00) |
| points/game index, 100+ gp7 players | ordering (-Spearman round vs outcome) | 0.275 (0.222 to 0.325) | 0.310 (0.265 to 0.352) | -0.035 (-0.085 to +0.011) |

- Shrink test (100+ gp7 players): (actual minus stats ordering on games) minus (actual minus stats ordering on points/60 index) = +0.081 (95% CI +0.041 to +0.121): **GAP SHRINKS**.
