# Can we beat NHL Marcel at the season level? Pre-registration (2026-12-05, written before any candidate touches a test season)

Owner's question: "can we beat Marcel at the season level, the way ZiPS/Steamer beat it in baseball (3-8%)?"
Research only. Nothing ships from this; no site, model, grading or crontab change.

## Baseline (fixed, not re-tuned)
The Part B Marcel of `nhl/rnd_marcel_vs_model_20261205/` exactly (`part_b_season.py`, `marcel.py`, `out/marcel_K.json`):
5/4/3 weights on the three prior seasons, regression K (games of positional league average) shots F40/D40, goals F105/D160,
points F50/D50; Tango age step peak 27 on all three; era step (past seasons rescaled to last season's positional league
rate) on goals and points, not shots. Before any candidate is computed on a test season, the baseline is recomputed by this
study's code and must reproduce the published pooled test RMSE (shots 0.379, goals 0.0753, points 0.144, 2,351
player-seasons). If it does not, stop and fix the code first.

## Data, seasons, grading (same as Part B)
- Season lines: `~/sql_practice/nhl/nhl_skaters.csv` (read as CSV), seasons 2010-11..2025-26. 2026-27 is never read.
- **Tuning (derive) target seasons: 2013-14..2022-23 only.** Every setting of every candidate (K, weights, age-curve
  strength, xG model, shot-quality K's) is chosen there. **Test: 2023-24, 2024-25, 2025-26**, read once per candidate.
- Graded players: played in the target season and the season before (gp > 0 in both). Same 2,351 player-seasons for every
  method. Targets: shots/game, goals/game, points/game. Grades weighted by target-season games played: MAE, RMSE, bias,
  weighted correlation; per test season and pooled; All, forwards, defense.
- Tuning objective: games-weighted squared error pooled over the derive seasons, K's per position group (F, D).

## Pass rule (per candidate, per stat it changes; judged on All skaters)
**PASS** if both:
1. Pooled 2023-26 RMSE (candidate minus Marcel) has a player-bootstrap 95% CI entirely below zero (2,000 resamples of
   players, all of a player's test seasons move together, seed 7, as Part B), and
2. In no single test season is the candidate's RMSE worse than Marcel's by more than 1.0% (relative).
Otherwise FAIL (point estimate >= 0 is reported as "worse or tied"; CI crossing 0 with a negative point as "no clear gain").
The size is reported as % RMSE change vs Marcel, set against the owner's 3-8% baseball yardstick. About 13 candidate x
stat tests are run; no multiple-comparison correction, so a single marginal pass is read with that in mind.

## Candidates (each changes one thing; everything else = baseline)
1. **Era for shots.** Baseline already era-adjusts goals and points, so C1 only changes shots: past seasons rescaled to
   last season's league shot rate, shots K re-tuned with it. *Not blind:* Part B already saw that this step did not help
   on 2013-23 (so the derive seasons predict a fail) and that it lowered 2025-26 shots RMSE (0.368 -> 0.345). Run because
   the owner asked; reported with that caveat.
2. **Ice time as the role signal** (shots, goals, points). Project TOI/game Marcel-style (season weights chosen from
   {5/4/3, 6/3/1, 3/1/0}, K_toi games of positional league TOI, grid 0..60 step 5; tuned on TOI error), project the
   per-60 rate separately (5/4/3 weights on TOI minutes, K_rate minutes of positional league per-60 rate, grid 0..8000
   step 100, era step iff the baseline uses it for that stat), multiply, then the baseline age step.
3. **Power-play split** (goals, points; no PP shots in the data, so not shots). Non-PP (goals - pp_goals; points -
   pp_points) and PP (pp_goals; pp_points) projected separately, each with its own K (grid 0..400 step 5) and its own
   era-adjusted league rate; the PP part's season weights chosen from {5/4/3, 6/3/1, 3/1/0} (PP role is coach-driven);
   sum, then the baseline age step.
4. **Hockey-fitted aging** (shots, goals, points). Delta method on consecutive-season pairs with the later season <=
   2022-23 (no test data), gp >= 20 both seasons, by position group and stat, rates divided by that season's positional
   league rate; d(a) = sum(h * r_next) / sum(h * r_prev) by age in the later season (h = harmonic mean of games; ages
   clamped to 20..37), log d smoothed by a 3-age moving average weighted by h. Cumulative curve C(a). Multiplier =
   exp(lambda * (log C(age_target) - log C(age_base))), age_base = the 5/4/3 x games weighted age of the seasons used.
   Replaces Tango's peak-27 step. lambda (0..1.5 step 0.25; shrinks the curve for the delta method's survivor bias) and
   K re-tuned jointly on derive.
5. **Shot quality, ixG** (goals). xG = logistic regression on unblocked, non-empty-net, non-penalty-shot attempts
   (distance, log distance, angle, shot type, rebound, rush, strength: the 11/19 `build_pbp.py` design) **fit on
   2017-18..2022-23 shots only**, applied to every season. Player-season ixG = sum of his xG. Goals/game = baseline
   Marcel shots/game x q x s x f, where q = xG per shot on goal (5/4/3, K_q shots of positional league xG/SOG, each
   season rescaled to last season's league xG/SOG), s = last season's positional league goals/xG, f = finishing (goals
   / league-normalised xG, 5/4/3, + K_f xG of league-average finishing). K_q in {0,25,50,100,200,400,800,inf}, K_f in
   {0,5,10,20,40,80,160,320,inf} (inf = pure xG). Play-by-play exists from 2017-18 (2020-21..2025-26 cached; 2017-18..
   2019-20 fetched for this study), so **K_q, K_f are tuned on derive targets 2020-21, 2021-22, 2022-23 only** (full
   three-season xG priors). Players with no matched attempts get the league q and f = 1. If the old-season fetch fails,
   tuning uses what exists and the result is labelled underpowered.
6. **Assists separately** (points). Points/game = baseline Marcel goals/game + Marcel assists/game (own K, grid 0..400 step
   5, era, Tango age step).

## Combined model (structure chosen on derive seasons, then tested once)
A candidate enters the combination for a stat if it lowered that stat's derive-season RMSE vs the baseline (any amount).
Assembly: TOI x rate (if 2) for each projected piece; era (1) for shots; goals = shots x q x s x f (if 5) else PP split (if 3);
points = goals + assists (if 6; the assists piece PP-split if 3) else PP split (if 3); hockey aging (if 4) else Tango.
All K's of the combined structure are re-tuned on derive seasons with the same grids (coordinate descent, 2 passes);
the C4 lambda and the C2 TOI settings are kept from their own tuning. The combined model is graded with the same pass rule.
A "best of the test-passers" combination, if reported at all, is labelled as chosen with test knowledge.

## Also reported
Per-candidate derive-season RMSE (what the tuning saw), test MAE/RMSE/bias/r per season and pooled, F/D split, bootstrap
CIs, and the Lightning players' 2025-26 projections from Marcel vs the combined model (illustration only).
