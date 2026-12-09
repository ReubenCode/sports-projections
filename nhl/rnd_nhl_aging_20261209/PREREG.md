# When do NHL skaters peak, and when do they start to fall off? Career aging curves, F and D (R&D 2026-12-09) — pre-registration

Research only, descriptive. No model, rule, page, cron or box change. Written and committed (with `PREREG.sha256`) before
`build.py` / `analyze.py` exist and before any curve of this study is computed. Sibling studies of today (inside a shift,
inside a game) are context only; their numbers are not used.

**Prior knowledge, disclosed.** I have read `nhl/rnd_season_improvements_20261205/RESULTS.md`: its survivors-only delta-method
curve (all situations, per game, 2010-23, >= 20 GP, no survivorship correction) peaked at about 24-25 for shots and fell about
3% a year at 28-29 and 6-9% a year in the mid-30s. Tier B below reuses the same season file, so it is NOT independent of that
result; Tier A (5v5 from shift charts, per 60, walk-forward xG) is new. No other aging number for these data has been seen.

## Question
For forwards (C/L/R) and defencemen (D) separately: at what age are a skater's results highest (peak), and at what age do they
start to fall (decline start)? Per metric, with bootstrap 95% CIs over players; how much a survivorship correction moves them;
whether 2017-21 and 2021-26 agree.

## Data (read only)
- **Tier A, 5v5, 2017-18 .. 2025-26 (9 full seasons, 8 season pairs).** Shift charts `nhl/cache_shiftcharts/<season>/<gid>.json.gz`
  (typeCode 517; HTML fallback via `nhl/rnd_linemates_points_20261205/build_onice.py`, imported), pbp caches via the same module,
  walk-forward xG in `research/rnd_nhl_b2b_how_20261209/cache/shots.pkl` scaled per season so league goals = league xG on
  unblocked non-empty-net attempts (the sibling studies' rule; 2017-18 xG is in-sample, flagged). Games whose attempts do not
  line up 1:1 with shots.pkl, or that lack a shift chart, are dropped and counted. Regular season only. 2026-27 (partial) is
  NOT used: no pair ends in it.
  - 5v5 seconds = both sides exactly 5 skaters + 1 goalie by shift chart; 5v5 events also need official situationCode 1551;
    an event at game second T is credited to the skaters on ice at second T-1 (as the sibling studies).
  - Per player-season: 5v5 TOI; individual 5v5 goals, primary and secondary assists (pbp goal events), individual 5v5 shots
    (shots on goal + goals, the NHL "shots" definition); on-ice 5v5 xGF and xGA; all-strength TOI from shift charts (periods 1-4,
    no shootout) and games with a shift (GP).
- **Tier B, all situations, 2010-11 .. 2025-26 (16 full seasons, 15 pairs).** `~/sql_practice/nhl/nhl_skaters.csv` (NHL stats API
  `skater/summary`, built by the committed `mlb_projections/fetch_nhl.py`; traded players combined): goals, assists, points,
  shots, GP, TOI per GP. Used for the longer-career check. Metrics: points/60, goals/60, shots/60 (all situations), TOI/game.
- **Age** = age on Feb 1 of the season (the `age` column of the season file, from NHL `skater/bios` birth dates). Tier A rows get
  their age by joining (player_id, season) to the season file; unmatched rows are dropped and counted.
- Position group from the season file (D vs everything else = F).

## Metrics
| Metric | Tier | Scale | Primary? |
|---|---|---|---|
| 5v5 points/60 (G + A1 + A2) | A | ratio to the season's league rate for the position group | **primary** |
| 5v5 on-ice xG share = xGF/(xGF+xGA) | A | percentage points (league ~50 by construction) | **primary** |
| TOI per game (all strengths, shift charts) | A | ratio to league (role, not skill) | **primary (role)** |
| 5v5 shots/60 | A | ratio to league | secondary |
| 5v5 goals/60 | A | ratio to league | secondary |
| points/60, goals/60, shots/60, TOI/game (all situations) | B | ratio to league | secondary (long-career check) |

League rate per (season, group) = sum of the stat / sum of minutes over ALL skaters of the group that season (not only
qualifiers). Relative value rel = player rate / league rate. This removes season-to-season scoring changes (trap: league
scoring rose after 2021). xG share is not rescaled (both sides of every event use the same xG model, so the league is ~50).

## Qualifying seasons (minimum TOI, fixed now)
- Tier A rate and share metrics: >= 250 5v5 minutes in the season.
- Tier B rate metrics: >= 20 GP and >= 250 all-situation minutes.
- TOI/game (both tiers): >= 20 GP.
- 2019-20 and 2020-21 (shortened) use the same thresholds; it only changes who qualifies, and they are kept.

## Delta method (survivors, "S")
- A pair = the same player qualifying in season y (age a) and y+1 (age a+1). Weight h = harmonic mean of the two seasons' exposure
  (5v5 minutes for Tier A rates/share, all-situation minutes for Tier B rates, GP for TOI/game).
- Ratio metrics: delta(a -> a+1) = log( sum h*rel_{y+1} / sum h*rel_y ) over the pairs at that age.
  xG share: delta = sum h*(share_{y+1} - share_y) / sum h, in points.
- Smoothing (fixed): 3-age moving average of the deltas weighted by each transition's total h (window shrinks at the ends).
  The unsmoothed curve is reported as a sensitivity.
- Cumulative curve C(a): C(a_lo) = 0, C(a+1) = C(a) + smoothed delta(a -> a+1). Reported as % of peak (ratio metrics:
  100*exp(C - C_peak)) or points below peak (xG share).
- Age range: transitions a -> a+1 for a = 19 .. 37 that have >= 30 survivor pairs in that (tier, group, metric) full sample; the
  curve runs over the longest contiguous run of such transitions that contains 24 -> 25. Pairs outside the run are not used.

## Survivorship correction ("IMP", the headline curve) and the mixed-effects check ("RE")
Why: survivors-only deltas overstate how well players age. A player who falls off loses his job and drops out of the pairs, and a
player who qualified in year y on a lucky season regresses whether or not he stays. Two published-style fixes, chosen for
different assumptions:
1. **IMP — imputed decline for players who leave (Lichtman-style "phantom season").** Every player who qualifies in season y
   (age a, y <= 2024-25 Tier A / 2024-25 Tier B) but does NOT qualify in y+1, for any reason, gets a phantom y+1 value =
   min(his own value in y, R), where R = replacement level = the 10th percentile of all qualified player-season values of that
   (tier, group, metric) pooled over seasons. Phantom weight = harmonic mean of (his exposure in y, the qualifying minimum:
   250 min or 20 GP). Phantom pairs are added to the survivor pairs and the delta curve is rebuilt the same way.
   Logic: had he been better than replacement, he would most likely still have a job. Known bias: injured, retiring-while-good
   and KHL-bound players are imputed a decline they may not have had, so IMP leans toward too much decline, while S leans toward
   too little. **The truth is read as lying between S and IMP**; IMP is the headline because the question is about everyone who
   reached an age, not only the survivors. Sensitivity: R = 25th percentile.
2. **RE — random-intercept model (mixed-effects check).** All qualified player-seasons of the (tier, group, metric), y = rel (or
   share), age as a categorical fixed effect over the curve's age range (ages outside clipped to the end ages), a random intercept
   per player, unweighted, fitted by feasible GLS (variance components by the within / between method of moments, then the
   quasi-demeaned regression; statsmodels is not installed, so this is written by hand and checked on the synthetic data). It uses
   every season of every player, including unpaired ones, and is unbiased if dropping out depends only on what was already
   observed (missing at random); it is biased if players leave because of an unobserved fall in the year they leave.
   Curve = the age effects; ratio metrics are turned into % of peak by dividing by the peak age's fitted level (intercept + effect).

## Peak and decline start (numerical definitions, fixed now)
- **Peak age** = the age where the cumulative curve is highest. If it is the first or last age of the range, it is reported as
  "at the edge" (still rising at the end, or falling from the start) and cannot be read as a peak.
- **Decline start** = the first age after the peak where the curve is >= 5% below peak (ratio metrics) or >= 1.0 point below
  peak (xG share). Also reported: **clear decline** = first age >= 10% / 2.0 points below peak. "Not reached" if never within
  the range.
- **CIs:** player-cluster bootstrap (resample players with replacement; all of a player's pairs and phantom pairs go together;
  R and league rates held fixed), B = 1000 for S and IMP, B = 200 for RE, seed 1, percentile 95% intervals. A draw where the
  decline is "not reached" counts as range end + 1 (shown as "> end").
- Per-year change table: the smoothed % change per age (S and IMP) with CIs, for the content.
- F vs D: difference of peak ages and of decline ages, from independent bootstrap draws (different players), 95% CI.

## Era checks (2017-21 vs 2021-26)
Tier A pairs whose first season is 2017-18 .. 2020-21 (4 pairs: 17>18 .. 20>21) vs 2021-22 .. 2024-25 (4 pairs: 21>22 .. 24>25).
IMP and S curves refit inside each era with the full-sample age range (transitions with < 15 pairs in an era are filled with the
full-sample smoothed delta and flagged). Tier B: first season 2010-11 .. 2016-17 vs 2017-18 .. 2024-25, same way. B = 500.
- "Same" = each era's peak AND decline-start point estimates lie inside the other era's 95% CI.
- "Differs" = neither era's CI contains the other's point estimate (for peak or for decline start).
- Otherwise "unclear".

## Sensitivities (all reported, none replaces the headline)
- Unsmoothed deltas; R = 25th percentile; same-team pairs only (player's teams identical in both seasons; removes team-change
  context); Tier A minimum 500 5v5 minutes instead of 250.

## Reading rules (fixed now)
For each (tier, group, metric), using IMP:
- **Peak readable** if the peak is not at an edge and its 95% CI spans <= 5 ages (upper - lower <= 4).
- **Decline readable** if its 95% CI spans <= 5 ages and the upper end is not "> end".
- **Correction moves it** if IMP and S peak ages differ by >= 2 years, or decline starts by >= 2 years (reported plainly either way).
- **Method-robust** if the S, IMP and RE peak point estimates all lie within 2 years of each other.
- **F vs D differ** only if the bootstrap 95% CI of the difference excludes 0.
- **Answer for a position group (PASS = an answer is stated):** 5v5 points/60 AND 5v5 xG share both have readable peaks under IMP.
  If only one does, the answer is stated for that metric only. **"Can't tell"** for the group if neither primary metric's peak is
  readable, or if S, IMP and RE disagree by more than 3 years on both primary metrics. TOI/game is reported as role and never
  stands in for ability.
- No multiplicity correction: 2 groups x 9 metrics x 3 methods are read; a lone surprising number is weak evidence and said so.
- No causal wording ("fatigue", "skills erode because..."): the curves describe results of players who are on NHL ice at each age.
  Role changes (linemates, PP time, deployment) are part of what the curves measure.

## Synthetic check (before the one real run)
`analyze.py --synth` simulates careers with a known curve (log talent rises 5%/yr to a plateau at 25-27, then falls 2%/yr to 30
and 6%/yr after 30; player talent spread; Poisson noise scaled by minutes; entry ages 18-24) under three dropout schemes:
(a) none (every season observed until a fixed career end): S, IMP and RE must each recover the true peak within 1 year (the true
plateau is 25-27, so 24-28 passes) and the true 5%-below-peak age within 1 year;
(b) the survivor mechanism (a player whose season-(y+1) observed value falls below a cut mostly fails to qualify in y+1 and his
career ends, plus an age-rising random retirement hazard from 31): MUST show S with less decline than truth at peak + 5
(i.e. the simulation reproduces the survivor bias the correction is for). Reported, not required: the error of S, IMP and RE at
each age >= peak, and whether the truth lies between S and IMP;
(c) flat truth, no dropout: no 5% decline reached in >= 80% of bootstrap draws (B = 200) for S.
The RE fitter must also reproduce the within-player (fixed-effects) estimate when the between-player variance is forced large.
If a MUST check fails, the code is fixed and the synth rerun before the real run; the failure is reported.

## Reporting
RESULTS.md: short answer for the owner; key table (peak, decline start, clear decline with CIs, F and D, per metric, S / IMP / RE);
what the correction moves; era comparison; limits in plain words (only good old players stay; role changes with age; no injury
data; 2017-18 xG in-sample; Tier B not independent of the season study); a short content angle (LinkedIn card, no named
players unless the blind audit approves). No "AI", no betting, edge or profit language. The blind audit is run by the main
session after this branch is pushed.
