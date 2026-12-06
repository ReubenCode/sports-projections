# MLB pitcher Marcel + five improvement candidates. Pre-registration (2026-12-05, written before any projection is graded on a test season)

Pitcher companion to `mlb_projections/rnd_mlb_marcel_statcast_20261205/` (hitters). Research only; nothing ships.

**What I have seen before writing this:** league pitching totals by season 2015-2026 (BF, outs, HR, SO, BB, H, ER, R; they
match `mlb_hitting.csv` exactly: BF = PA, same HR/SO/R; league ERA 2019 4.51, 2022 3.97, 2026 4.18), the 2025-26 lines of
Skenes, Skubal, Ohtani (data check), Savant pitcher-file blanks/ranges, the count of 2026 Rays pitcher rows, and Tango's
published 2012 pitcher Marcels (used only to pin down his rules, below). The hitter study's results (all of them). No pitcher
projection has been computed or graded for any season.

## Data
- `~/sql_practice/mlb/mlb_pitching.csv` (`mlb_projections/fetch_pitching.py`; MLB Stats API, one row per player-season,
  traded players combined, `outs` from the API and ip = outs / 3, checked against the "5.1 = 5 1/3" string for every row),
  `savant_expected_pitching.csv` (join on season + player_id). CSVs only, never the DuckDB file.
- **Pitcher** = primary position P or TWP. Position players pitching (primary C/IF/OF/DH) are dropped from league averages,
  history and grading (Tango: "Removed nonpitchers pitching totals").
- Components, counted per out (Marcel's own denominator is IP): BF, SO, BB (incl. IBB), IBB, HBP, HR, H, 2B, 3B, ER, R,
  SF, SH, CI. Per-BF rates are ratios of these (K% = SO/BF etc.).
- Derived: K% = SO/BF, BB% = BB/BF, HR% = HR/BF, HBP% = HBP/BF, **BABIP** = (H - HR) / (BF - SO - BB - HBP - HR - SH - CI)
  (= (H-HR)/(AB-SO-HR+SF)), **ERA** = 9 ER / IP, **FIP** = (13 HR + 3 (BB + HBP) - 2 SO) / IP + **one fixed constant**
  (league ERA minus league raw FIP, pooled 2015-2023), the same constant every season so FIP is a pure function of components.

## Baseline: Tango's pitcher Marcel (no tuning)
Sources: tangotiger.net/archives/stud0346.shtml (comment #28: "the exact same process" as hitters with "Weights are 3/2/1",
"used IP instead of PA. Change '200' to 25 for relievers and 60 for starters (or something in between for part-time starters
based on GS/G)", non-pitchers' pitching removed; #28: "The ERA column is a 50/50 split between the mER column and bsrER
columns") and the published 2012 pitcher Marcels (tangotiger.net/marcel/marcel2012.zip), from which the unstated numbers were
backed out against 2009-2011 Stats API lines (894 pitchers matched by name):
- **Weights 3/2/1** (t-1, t-2, t-3), MLB only.
- **Regression: 268 IP of league average in 3/2/1-weighted IP units** (= 804 weighted outs). Backed out of the 2012
  reliability column, reliability = wIP / (wIP + K): median implied K 266.8 IP, IQR 263.7-269.5 (rounded reliabilities);
  with K = 268 my reliabilities match his to the rounding. (Read as 2 x 134 IP; in BF the implied K is wider, 1,114-1,188.)
  The league average is the player's own: each season's pitcher-only per-out rate weighted by 3/2/1 x his outs that season.
- **Age:** factor f = 1 + (29 - age) x .006 under 29, x .003 over 29 (the sign fix from the hitter post's comments), age in t =
  age in latest row + years since. For pitchers it is applied **in the good direction**: SO per out x f; BB, IBB, HBP, HR, H,
  2B, 3B, ER, R per out / f; BF per out, SF, SH, CI unaged. (Checked on the 2012 file: young pitchers' projected SO rate sits
  ~3% above the unaged regressed rate and their H rate ~3% below; old pitchers the reverse.)
- **ERA = 50/50 of (a) the Marcel ER rate and (b) a component ERA** from BaseRuns on the projected components:
  A = H + BB + HBP - HR, B = (1.4 TB - .6 H - 3 HR + .1 (BB + HBP)) x 1.02, C = outs, D = HR (TB = H + 2B + 2 x 3B + 3 HR),
  runs = A B / (B + C) + D; component ER = runs x (league ER / league BaseRuns) of season t-1. Tango's exact bsrER formula is not
  published; this is the standard BaseRuns and is fixed here.
- **IP forecast** = 0.5 IP(t-1) + 0.1 IP(t-2) + c, c = 25 + 35 x (GS/G over t-1..t-3). (2012 file: mean c 25.1 for GS/G = 0,
  60.0 for GS/G = 1, 42.7 near .5.)
- Not reproduced: Tango's step 6 "rebaseline to last year's league average" (the hitter study did not either; the era
  candidate there tested it and it hurt). Noted as a difference.
- Naive baselines: **last season** (rates/ERA in t-1; if 0 outs/BF, the latest of t-2, t-3) and **3-year unweighted** (sums
  over t-1..t-3). Not regressed, not aged.

## Graded population and metrics
- Graded: pitchers with BF >= 1 in target season t and >= 1 MLB BF in t-1..t-3. Same rows for every method.
- Per-BF rates K%, BB%, HR%, HBP%, H/BF and BABIP weighted by target-season BF (BABIP by target BIP); **ERA and FIP weighted by
  target-season IP** (rows with 0 outs drop out of these). RMSE, MAE, bias, weighted correlation; per target season and pooled.
- **Bias-removed RMSE** (each method's own weighted mean error removed within each target season). IP forecast MAE reported.
- Subsets (secondary, exploratory): starters/relievers by prior role (GS/G over t-1..t-3 >= .5), prior history (weighted IP).

## Seasons
- **Tuning targets 2018-2023 only**; fitted curves use seasons <= 2023. 2020 (60 games) as is.
- **Test targets 2024 (from <=2023), 2025 (from <=2024), 2026 (from <=2025; main test)**, read once in one run after the code
  and tuning output are committed.

## Pass rule (per candidate, primary metric = ERA RMSE weighted by IP, all graded pitchers)
PASS if both: (1) pooled 2024-26 ERA RMSE change vs Marcel has a player-bootstrap 95% CI entirely below zero (2,000 resamples
of players, a player's test seasons move together, seed 7), and (2) in no single test season is the candidate's ERA RMSE worse
than Marcel's by more than 1.0% (relative). Otherwise FAIL ("no clear gain" if the point estimate is negative, "worse or tied"
if not). FIP RMSE and the component rates the candidate targets get the same CI as secondary results. ERA is very noisy
(a 60-IP reliever's ERA has a chance SD near 1.2 runs), so expect small relative gains; ~7 primary tests, ~30 secondary cells,
no multiple-comparison correction.

## Candidates (each changes one thing; everything else = Marcel)
**a. Component-specific regression.** Each per-out component gets its own K_c (3/2/1-weighted IP of average) from
{25, 50, 100, 150, 200, 268, 400, 600, 900, 1200, 1800, 2700}, tuned on that component's per-BF error (BF-weighted; BF per
out and ER/R tuned on their own per-out error, IP-weighted). Expected: SO sticks (small K), H on balls in play and HR don't.
Also reported: year-to-year r and implied K for K%, BB%, HR%, BABIP (consecutive seasons, both >= 400 BF, <= 2023).

**b. ERA from components (FIP-style), not ERA itself.** Projected ERA = lam x FIP_proj + (1 - lam) x Marcel ERA, where FIP_proj
is the fixed-constant FIP of the Marcel components; lam in 0..1 step .1, tuned on ERA. A second variant replaces FIP_proj by the
BaseRuns component ERA alone (lam on that instead); the better of the two on tuning ERA is "b". (lam = 0 is Marcel.)

**c. Statcast blend.** For each prior season, gap g = Savant xwOBA - wOBA allowed (bounded; xERA has absurd values on tiny
samples, so it is not used directly). G = sum(w_i PA_i g_i) / (sum(w_i PA_i) + K_a), w = 3/2/1, PA = Savant PA, blank =
zero weight. Projected ERA += beta x G; beta in 0..40 step 2 (ERA runs per wOBA point; ~30 would be "full" replacement), K_a in
{0, 250, 500, 1000, 2000, 4000}. Tuned on ERA. FIP unchanged. Leakage note: Savant's x-stats use today's formula.

**d. Fitted aging (delta method).** Consecutive-season pairs (later season <= 2023, both >= 100 BF), per-out component rates
relative to that season's league rate, d(a) = sum(h r_next) / sum(h r_prev) by age in the later season (h = harmonic mean of
the two seasons' outs; ages clamped 21..38), log d smoothed by a 3-age h-weighted moving average, cumulative curve C(a).
Multiplier = exp(lam_c (log C(age_t) - log C(age_base))), age_base = 3/2/1 x outs weighted age. Replaces Tango's step for
SO, BB, HR, H, HBP, ER, R, 2B, 3B (BF per out follows from those, kept unaged as in Marcel). lam_c in 0..1.5 step .25 per
component, tuned on that component (per-BF error; ER/R on per-out error).

**e. Role (starter vs reliever).** Each season's league rates are split into a starter pool (GS/G >= .5 that season) and a
reliever pool. The player's regression target = rho x role-mixed league rate (s x starter + (1 - s) x reliever, s = his
3/2/1 x outs weighted GS/G) + (1 - rho) x Marcel's all-pitcher rate; rho in {0, .25, .5, .75, 1}, tuned on ERA.
Relievers strike out more batters per BF than starters, so regressing a reliever to the all-pitcher average under-projects him.

## Combined model (chosen on tuning seasons only, then tested once)
Learned from the hitter study (where the per-component assembly rule hurt wOBA): **greedy forward selection on tuning ERA
RMSE** over the five candidates, each with its own tuned settings; at each step the candidate's settings are re-tuned inside
the current structure (a: K_c per component; b: lam and variant; c: beta, K_a; d: lam_c; e: rho); stop when no candidate lowers
tuning ERA RMSE. Assembly order when several enter: e (regression target) -> a (K_c) -> d (aging) -> b (ERA from components)
-> c (Statcast). Graded with the same pass rule.

## Also reported
Rays illustration (not a test): 2027 projections from <=2026 for 2026 Rays pitchers (team = Tampa Bay Rays from the Stats API
team split; traded players listed if they pitched for Tampa Bay in 2026), Marcel vs combined, with IP forecasts.
