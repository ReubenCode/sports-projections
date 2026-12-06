# How well can a goalie's save % be projected for next season? Pre-registration (2026-12-05, written before any projection is computed)

Owner's question: how well can next season's save % be projected, and how much should one season be trusted? (Owner's
context: year-to-year save % r ~0.38 for 1,000+ shots against; Vasilevskiy's 2026-27 save % is low so far.)
Research only. Nothing ships from this; no site, model, grading or crontab change. Nothing has been computed when this
file is hashed: only league save % by season (a sanity read of the CSV) and the Lightning goalies' 2026-27 rows were seen.

## Data
- Season lines `~/sql_practice/nhl/nhl_goalies.csv` (read as CSV, never the DuckDB file), 2010-11..2025-26 for the study.
  The 2026-27 partial season is read only in the Lightning view at the end, after the test.
- Save % = saves / shots_against. League save % of a season = sum saves / sum shots against over all goalies.
- Ages: birth dates from api-web `player/{id}/landing` (`fetch_birthdates.py`); age = age on Feb 1 of the season.
- Play-by-play (api-web, cached, 2017-18..2026-27) for the shot-quality candidate only (`build_gsax.py`).

## Who is graded, how
- Graded goalie-seasons: shots against > 0 in the target season AND in the season before. Same rows for every method.
- Target: the target season's raw save %. Every grade is weighted by target-season shots against: weighted MAE, RMSE,
  bias, weighted correlation; per test season and pooled; for All and for goalie-seasons with 1,000+ shots against.
- **Tuning (derive) target seasons: 2013-14..2022-23** (three prior seasons exist from 2010-11). Every setting is chosen
  there by minimising shots-weighted squared error pooled over those targets. **Test: 2023-24, 2024-25, 2025-26**, read
  once, after the code is committed.
- Also reported (not pass/fail): the binomial noise floor sqrt(sum n*p(1-p)/n / sum n) with p = the target season's league
  save % (the RMSE a perfect knowledge of every goalie's true talent would still have), the share of the reducible error
  (MSE above that floor) each method removes vs Marcel, and RMSE with each method's own pooled bias removed.

## Reference methods (not candidates)
League average (last season's league save %), last season's raw save %, career raw save % (all prior seasons in the file,
shots-weighted, no regression, no era). And the year-to-year correlation of save % for goalies with 1,000+ shots in
both seasons (owner's ~0.38), on 2010-11..2022-23 pairs.

## Baseline: goalie Marcel
dev_i = save %_i - league save %_i for each of the three prior seasons, weights 5/4/3 (Y-1/Y-2/Y-3) times shots against:
  proj = lgsv_{Y-1} + sum(w_i * n_i * dev_i) / (sum(w_i * n_i) + K)
(regression toward the league level by K shots of league-average save %; the era step is "deviations from each season's
league, placed on last season's league level"). No age step. K tuned on derive targets, grid 0..20,000 step 100.

## Candidates (each changes one thing; everything else = baseline)
a. **Signal-vs-noise K.** K_sn = mean p(1-p) / var_true, where var_true = var(dev) - mean(p(1-p)/n) over goalie-seasons
   2010-11..2022-23 with 500+ shots against (unweighted, p = that season's league save %): the shot count at which a
   season's signal equals its noise. Used as K in the baseline formula. The 1,000+ version and a year-to-year covariance
   version (cov of consecutive-season devs, 1,000+ both seasons) are reported alongside, not tested.
b. **Era trend.** League level = lgsv_{Y-1} + phi * (lgsv_{Y-1} - lgsv_{Y-3}) / 2 (continue the last two years' trend,
   damped), phi grid 0..1.5 step 0.25, tuned jointly with K on derive targets. (League save % fell .9070 -> .8959 from
   2021-22 to 2025-26; in 2013-22 it was nearly flat, so the derive seasons may pick phi = 0. That is the honest test.)
c. **Shot quality (goals saved above expected).** From play-by-play: for each goalie-season, SOG faced (shots on goal +
   goals with him in net, no penalty shots, no shootout), goals against, and xGA = sum of xG on the unblocked,
   non-penalty-shot attempts against him, xG from the 12/5 model design (`nhl/rnd_season_improvements_20261205/build_ixg.py`,
   refit here on the same 2017-18..2022-23 shots: no test-season shot is in the fit; the coefficients must match that
   study's `xg_fit.json`), scaled per season so league xGA = league GA. Then dev = q + g exactly, with
   g = (xGA - GA)/SOG (goals saved above expected per shot: skill) and q = (1 - xGA/SOG) - league (1 - xGA/SOG)
   (shot quality faced: mostly the team). Projection = lgsv_{Y-1} + g regressed by K_g + q regressed by K_q, each 5/4/3 x
   SOG: proj = lg + sum(w n g)/(sum w n + K_g) + sum(w n q)/(sum w n + K_q). K_g grid 0..20,000 step 100;
   K_q in {0, 250, 500, 1000, 2000, 4000, 8000, 16000, inf} (inf = everyone faces league-average shot quality).
   **Shorter tuning window: derive targets 2020-21, 2021-22, 2022-23 only** (the only targets with three prior seasons of
   play-by-play). The baseline re-tuned on the same three targets is reported next to it. Graded on raw save % like
   every method. A prior season whose SOG faced in play-by-play differs from the CSV shots against by more than 3% for a
   goalie is still used (the play-by-play is the shot-quality source); the match rate is printed.
d. **Goalie aging.** Delta method on consecutive-season pairs (later season <= 2022-23, 300+ shots against both seasons):
   by age in the later season (clamped 21..38), d(a) = sum(h * (dev_next - dev_prev)) / sum(h), h = harmonic mean of the
   two shot counts; smoothed by a 3-age moving average weighted by sum h; cumulative C(a). Projection += lambda *
   (C(age_target) - C(age_base)), age_base = the 5/4/3 x shots weighted age of the prior seasons used. lambda grid
   0..1.5 step 0.25, tuned jointly with K on derive targets. A goalie without a birth date gets no age step.

## Combined model (structure chosen on derive seasons, then tested once)
A candidate enters if it lowered its derive-season RMSE vs the baseline on the same targets (any amount). K's of the
combined structure are re-tuned (coordinate descent, 2 passes) on derive targets (2020-22 if c is in, else 2013-22);
phi and lambda are kept from their own tuning. Graded with the same pass rule.

## Pass rule (per candidate; judged on All goalie-seasons)
**PASS** if both: (1) pooled 2023-26 weighted RMSE (candidate minus Marcel) has a goalie-bootstrap 95% CI entirely below
zero (2,000 resamples of goalies, all of a goalie's test seasons move together, seed 7), and (2) in no single test season
is the candidate's RMSE worse than Marcel's by more than 1.0% (relative). Otherwise FAIL ("worse or tied" if the point
estimate >= 0, "no clear gain" if the CI crosses 0). About 5 tests, no multiple-comparison correction. Save % is
noise-dominated (a 1,500-shot season has a luck sd of ~.0077), so gains in RMSE % will be small by construction; the
share-of-reducible-error number is the readable size.

## Lightning 2026-27 view (after the test; illustration)
For every 2026-27 Tampa Bay goalie (Vasilevskiy, Dennis Hildeby): preseason projection from the combined model if it
passes, else Marcel (both from 2023-24..2025-26 priors). In-season update: rest-of-season dev =
(K_in * preseason_dev + n * dev_so_far) / (K_in + n), dev_so_far vs the 2026-27 league save % so far, n = his 2026-27
shots. K_in = mean p(1-p) / var(true talent around the preseason projection), the latter = shots-weighted mean over derive
goalie-seasons with 1,000+ shots of [(sv - proj - bias)^2 - p(1-p)/n] (inf if <= 0). Reported: his luck sd at his shot
count, how many sd his start sits from the preseason projection, the share of his gap from projection to believe
(n / (K_in + n)), and an 80% range for his save % over 1,000 more shots.
**Empirical check of K_in (reported, not pass/fail):** play-by-play goalie-seasons 2017-18..2022-23 with 1,000+ SOG:
split at the game where he reaches 486 SOG (Vasilevskiy's count); predict the rest-of-season save % by (i) preseason
Marcel only, (ii) the K_in blend, (iii) the start only; shots-weighted RMSE. Repeated on 2023-24..2025-26.
Also: Vasilevskiy's 2026-27 goals saved above expected from the cached play-by-play games (partial season, labelled).
