# MLB hitter Marcel + five improvement candidates. Pre-registration (2026-12-05, written before any projection is graded on a test season)

Answer key for the owner's MLB projections plan phases 2-3 (`mlb_projections/PLAN.md`). Research only; nothing ships.
Design follows `nhl/rnd_season_improvements_20261205/PREREG.md`.

**What I have seen before writing this:** league totals by season 2015-2026 (PA, HR, SO; e.g. 2026 K% 22.1, 2025 22.2,
2024 22.6) while profiling the CSVs, the 2026/2025 lines of Caminero, Díaz, Simpson, Ohtani (data check), and the count of
pitcher PA by season. No projection has been computed or graded for any season. No per-player 2024-2026 error has been seen.

## Data
- `~/sql_practice/mlb/mlb_hitting.csv` (MLB, 2015-2026, traded players combined), `milb_hitting.csv` (AAA + AA, no 2020),
  `savant_expected.csv` (join on season + player_id). CSVs only, never the DuckDB file.
- `positions.csv` (this folder, `fetch_positions.py`, MLB Stats API primary position). **Pitcher** = primary position P and
  never 100+ MLB PA in a season (keeps converted position players such as Anthony Gose and Brett Phillips; Ohtani is TWP = hitter).
  Pitchers are dropped from league averages and from the graded population (Tango's Marcel removes pitchers' hitting).
- Components, each per PA: 1B, 2B, 3B, HR, uBB (BB - IBB), IBB, HBP, SO, SF, SH, CI (= PA - AB - BB - HBP - SF - SH, floored at 0).
- Derived: OBP = (H + BB + HBP) / (AB + BB + HBP + SF). **wOBA with one fixed weight set** (FanGraphs 2023: uBB .696,
  HBP .726, 1B .883, 2B 1.244, 3B 1.569, HR 2.004) / (AB + uBB + SF + HBP), the same weights every season, so wOBA is a pure
  function of the components.

## Baseline: Tango's Marcel, exactly (no tuning)
Source checked: tangotiger.net/archives/stud0346.shtml and its comments.
- Seasons t-1, t-2, t-3 weighted 5/4/3 (MLB only).
- Regression: add 1,200 PA (in 5/4/3-weighted PA units; Tango's reliability column, e.g. Abreu .87 = 12 x 685 / (12 x 685 + 1200),
  confirms the unit) of the player's own league average, where that league average is each season's non-pitcher, both-leagues
  rate weighted by 5/4/3 x the player's PA that season.
- Age: age in season t = age in his latest season with a row + the years since. Factor = 1 + (29 - age) x .006 under 29,
  1 + (29 - age) x .003 over 29 (the comments fix the original post's sign: "it should be 29 - age"). Applied to every component
  rate ("to everything, except PA and AB"), so literal Marcel also raises a young hitter's SO rate. That is the source; kept.
- PA forecast = 0.5 PA(t-1) + 0.1 PA(t-2) + 200.
- Naive baselines: **last season** (rate in t-1; if 0 PA, the latest of t-2, t-3) and **3-year unweighted** (sum of events / sum of
  PA over t-1..t-3). Neither is regressed or aged.

## Graded population and metrics
- Graded: non-pitcher player-seasons with PA >= 1 in target season t and >= 1 MLB PA in t-1..t-3. Same rows for every method.
- Stats: wOBA, OBP, HR/PA, SO/PA, BB/PA (BB incl. IBB), 1B/PA, 2B/PA, 3B/PA, HBP/PA. Every error weighted by target-season PA.
  RMSE, MAE, bias (projection - actual), PA-weighted correlation. Per target season and pooled.
- **Bias-removed RMSE**: each method's own PA-weighted mean error is subtracted within each target season before RMSE.
- Also reported: Marcel's PA forecast vs actual PA (MAE) and a >= 300 PA subset.

## Seasons
- **Tuning (derive) target seasons: 2018-2023 only** (2018 is the first with three prior seasons in the data). Every setting of
  every candidate is chosen there; fitted curves and translation factors use only seasons <= 2023. 2020 (60 games) is a tuning
  target and a history season as is; pre-2022 seasons include pitchers batting, removed as above.
- **Test target seasons: 2024 (from <=2023), 2025 (from <=2024), 2026 (from <=2025; the main test)**, each projected using only
  seasons before it. Read once, in one run, after the code is committed.

## Pass rule (per candidate, judged on wOBA RMSE, All graded hitters)
PASS if both: (1) pooled 2024-26 RMSE change vs Marcel has a player-bootstrap 95% CI entirely below zero (2,000 resamples of
players, all of a player's test seasons move together, seed 7), and (2) in no single test season is the candidate's wOBA RMSE
worse than Marcel's by more than 1.0% (relative). Otherwise FAIL ("no clear gain" if the point estimate is negative, "worse or
tied" if not). The component the candidate targets is reported with the same CI but is secondary. Roughly 6 primary tests and
~30 secondary cells, no multiple-comparison correction; read single marginal passes with that in mind.

## Candidates (each changes one thing; everything else = Marcel)
**a. Statcast blend.** For each prior season, gap = Savant xwOBA - wOBA (and xBA - BA). Projected wOBA = Marcel wOBA +
beta x G, G = sum(w_i PA_i gap_i) / (sum(w_i PA_i) + K_a), w = 5/4/3. beta in 0..1.5 step 0.1, K_a in {0, 300, 600, 1200, 2400}
(beta = 1, K_a = 1200 is the same as replacing each season's actual wOBA with xwOBA inside Marcel). OBP: + beta_ba x G_ba x AB/OBP-den
with its own beta_ba (same grid, K_a shared choice made separately). Missing Savant season = gap 0. Tuned on wOBA (beta, K_a)
and OBP (beta_ba) error.
Leakage note to report: Savant's xwOBA formula is today's, fit on league-wide batted balls that may include later seasons
(a league mapping, not player outcomes).

**b. Component-specific regression (Steamer-style).** Each component gets its own K_c (weighted-PA units) from
{100, 200, 300, 450, 600, 900, 1200, 1800, 2400, 3600, 4800, 7200}, tuned on that component's PA-weighted squared error.
Also reported for teaching: the year-to-year reliability implied K (K = PA (1 - r) / r on consecutive-season pairs <= 2023).

**c. Era / league-level step.** Each prior season's player rate is rescaled to the latest season's league rate
(x lg(t-1)/lg(i), per component) and regressed toward lg(t-1). K stays 1,200. Not a trend forecast: 2026's own league K% is never used.

**d. Fitted aging (delta method).** Pairs of consecutive seasons, later season <= 2023, both >= 100 PA, non-pitchers, rates
divided by that season's league rate; d(a) = sum(h r_next) / sum(h r_prev) by age in the later season (h = harmonic mean of
the two PAs; ages clamped to 21..38), log d smoothed by a 3-age h-weighted moving average; cumulative curve C(a), per
component. Multiplier = exp(lambda_c (log C(age_t) - log C(age_base))), age_base = 5/4/3 x PA weighted age of the seasons
used. Replaces Tango's step. lambda_c in 0..1.5 step 0.25 per component, tuned on that component.

**e. Minor leagues.** Translation per level (AAA, AA) and component: T = sum(h (r_MLB / lgMLB_s')) / sum(h (r_MiLB / lgLevel_s)),
pairs = MiLB season s >= 100 PA with MLB season s' in {s, s+1} >= 50 PA, s' <= 2023. A MiLB season i in t-1..t-3 enters Marcel
as extra data: rate = T x (r / lgLevel_i) x lgMLB_i, weight m x w_i x PA, m in {0, .1, .2, .3, .5, .7, 1.0} tuned on wOBA.
If the pairs are too thin (< 200 per level) the candidate is documented as not supported. **Secondary, exploratory:** rookies
(no MLB PA in t-1..t-3, MiLB PA there) graded on the test seasons: league average vs MiLB-translated. Not part of any pass rule.

## Combined model (structure chosen on tuning seasons, then tested once)
A candidate enters for a component if it lowered that component's tuning RMSE (for a: if it lowered tuning wOBA RMSE).
Assembly: era-scaled inputs (c) -> MiLB seasons added (e) -> per-component K (b, re-tuned within this structure on the
tuning seasons) -> aging (d, lambda kept from its own tuning, else Tango) -> Statcast gap (a, beta and K_a re-tuned last).
Graded with the same pass rule. A "best of the test-passers" combination, if reported, is labelled as chosen with test knowledge.

## Also reported
Rays illustration (not a test): 2027 projections from <=2026 for 2026 Rays hitters (team = Tampa Bay Rays; traded players show
"2TM" and are listed if found by name), Marcel vs the combined model, with PA forecasts and the cases Marcel handles badly.
