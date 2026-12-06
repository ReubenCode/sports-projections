# Sprint speed and the wOBA-xwOBA gap: pre-registration (2026-12-05, written before any tuning or test run)

Research only; nothing ships. Follows `mlb_projections/rnd_mlb_marcel_statcast_20261205/PREREG.md` (the hitter study) and reuses its
code unchanged (`marcel_lib.py`, `out/settings.json`, imported from the main checkout path).

**What I have seen before writing this:** the two RESULTS.md files named in the task (gap repeats r ~.31 and fast runners beat xwOBA;
Statcast blend beta .6/Ka 600 as a single idea, beta .4/Ka 2400 inside the greedy combined; Simpson hurt by it), the fetched sprint
file's size (12 seasons, ~550 rows each, 100% of 100+ PA Savant rows join), and Simpson's 2025/2026 speed (29.6 / 29.5 ft/s).
I have NOT computed any gap-vs-speed correlation, fit, or projection with speed.

## Data
- `~/sql_practice/mlb/sprint_speed.csv` from `mlb_projections/fetch_sprint_speed.py` (Savant leaderboard, min 10 competitive runs, 2015-2026).
  Join on season + player_id (MLBAM, same id as `savant_expected.csv`). Gap = xwOBA - wOBA from `savant_expected.csv` (sign flipped
  vs the Rays study's wOBA - xwOBA; positive = underperformed). CSVs only.
- Speed for a projection season t: for each of t-1, t-2, t-3 the player's sprint speed that season (missing = not used).

## Step 1: descriptive (all seasons 2015-2026 except 2020 pairs; no projection, no test grading)
Player-seasons with 300+ PA. (a) Pearson r gap vs speed, pooled and by season. (b) Mean gap by speed fifth (fifths cut within season).
(c) Year-to-year r of the gap (consecutive seasons, both 300+ PA, no pair across 2020), then the same r after removing speed:
residual of each season's gap from a pooled linear fit gap ~ speed (centred), r of residual(t) vs residual(t+1). (d) r of gap(t+1) with
speed(t) (speed alone as the predictor) vs r of gap(t+1) with gap(t). Reported as is, no pass rule.

## Step 2: test
**Speed model f.** f(speed) = a + b x (speed - mean speed), PA-weighted OLS of gap on speed, Savant rows with speed and gap, seasons
**2018-2023 only** (mean speed from the same rows). Linear fixed in advance (fifths in step 1 show the shape; no refit after seeing
test). Missing speed: f = 0.

**Projection (wOBA only).** For target t with history t-1..t-3, w = 5/4/3, wP_i = w_i x Savant PA_i (zero if Savant blank), gap_i = xwOBA - wOBA,
f_i = f(speed_i) (0 if missing):
  G = sum wP_i (gap_i - f_i) / (sum wP_i + Ka),   E = sum wP_i f_i / (sum wP_i + Ka)
  speed blend = base + beta x G + delta x E
with `base` the study's own wOBA from the same structure. delta = beta is exactly the study's plain blend (G + E = plain gap term).
delta > beta credits the speed part more than the noise part. (beta, Ka, delta) tuned **on 2018-2023 targets only**:
beta 0..1.5 step .1, Ka in {0, 300, 600, 1200, 2400}, delta 0..1.5 step .1; minimum PA-weighted wOBA SSE.
Two structures, each tuned separately:
 - **Primary (P): base = Marcel** (the study's single-idea a_statcast, whose plain version is beta .6, Ka 600). Compared against
   Marcel and against the plain blend.
 - **Secondary (S): base = the hitter study's amendment/greedy combined without Statcast** (MiLB m=1.0, fitted aging; its stored
   settings), with its plain Statcast (beta .4, Ka 2400) as the comparison.
Plain blends use the study's stored settings, not re-tuned (so the speed blend has one more free parameter; stated, not hidden).
Reproduction check before the test read: my code's plain blend and greedy on tuning must match the study's tuning numbers.

**Test (read once, after the code and tuning output are committed):** targets 2024 (from <=2023), 2025, 2026, same graded population,
PA weights, wOBA, as the hitter study. Player-bootstrap 95% CI (2,000 resamples, seed 7, the three seasons of a player move together).
Reported: pooled and per-season RMSE change of speed blend vs plain blend, and vs Marcel; same for the **fastest fifth** of graded
hitters (speed fifth cut within each test season over graded rows with a projection-time speed, using only t-1..t-3 speeds), the
slowest fifth, the middle, and hitters with no speed history; bias by fifth.
**Pass rule (P, vs plain blend, wOBA):** pooled RMSE change CI entirely below zero and no season worse than +1.0%. Fast-fifth result
is reported as a **secondary** (not part of the rule); with fifths x 2 structures x 2 comparisons, no multiple-test correction. "Fixes
the blend for fast hitters" requires the fast-fifth interval below zero and the fast-fifth bias nearer zero than the plain blend's.

## Step 3: Simpson and fast Rays
2027 projections from <=2026 (2026 Rays non-pitchers, 50+ PA): Marcel, plain blend, speed blend (P), plus greedy plain vs speed (S);
columns include speed, weighted gap, f, and the speed term. Illustration, not graded.

## Audit
Fresh Sonnet agent: recompute headline from the folder + CSVs, check join and leakage (f and tuning use <=2023 only; projection speeds
use only t-1..t-3), check this file's hash against its commit.
