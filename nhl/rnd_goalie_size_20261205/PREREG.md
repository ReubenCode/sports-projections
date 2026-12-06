# Goalie height and weight: do they help project save %, mostly for goalies with little NHL history? Pre-registration (2026-12-06)

Owner's question: "We tested goalie age, but what about height and weight?" Owner's hypothesis (agreed going in): any effect
matters mostly for goalies with little NHL history (rookies, backups, goalies moving up from the AHL), where goalie Marcel
just regresses toward league average; for established starters their own save % history should dominate.
Expected traps (reported, not hidden): restriction of range (nearly all NHL goalies are about 6'1"-6'6"), listed weights
being stale (one listing, rarely updated), survivor bias (short goalies who make the NHL may be better at other things).

Background: 12/5 goalie Marcel (`nhl/rnd_goalie_projection_20261205/`): K 22,400 weighted (= ~4,480 last-season shots),
test RMSE .01308 on 246 goalie-seasons / 215,538 shots; era, aging, shot-quality candidates did not rank goalies better.
12/5 handedness study (`nhl/rnd_goalie_handedness_20261205/`): catch hand / side splits = luck.
Research only. Nothing ships; no site, model, grading or crontab change. Nothing from the betting models is read.
**When this file is hashed, nothing has been computed for this study.** Looked at so far: the api-web landing format for
three ids (one defenceman by mistake, Dennis Hildeby, Andrei Vasilevskiy: field names and their season rows, incl. their
already-published NHL lines) and the stats-REST `goalie/bios` format for three seasons (Markstrom, Vasilevskiy and one other
goalie: same height/weight in every season = one current/final listing, no history). No height or weight has been related
to any save %.

## Data
- **Season lines:** `~/sql_practice/nhl/nhl_goalies.csv` read as CSV (never DuckDB), seasons 2010-11..2025-26, exactly as
  the 12/5 study (save % = saves / shots against; league save % = sum saves / sum shots against). 2026-27 is not used.
- **Bio + minor-league lines:** api-web `player/{id}/landing` for every goalie in the CSV (`fetch_landing.py`, <=4
  requests/s, 3 retries with backoff, resumable, raw JSON cached git-ignored in `cache/landing/`). Extracted to committed
  `inputs/goalie_bio.csv` (player_id, name, heightInInches, weightInPounds, birthDate, shootsCatches, position) and
  `inputs/goalie_league_seasons.csv` (every `seasonTotals` row: season, league, gameTypeId, GP, shots against, goals
  against, save %). **Coverage asserted:** every CSV goalie must have a height and a weight; missing ids are listed and
  the run stops if any graded goalie lacks one.
- **Field inspection (format only, seen before hashing):** AHL rows (`leagueAbbrev` = "AHL", `gameTypeId` 2 = regular
  season) carry gamesPlayed, shotsAgainst, goalsAgainst, savePctg; KHL/European junior rows often lack shotsAgainst.
  **AHL candidate decision: feasible.** AHL shots = shotsAgainst; if shotsAgainst is missing but savePctg and goalsAgainst
  exist, shots = GA / (1 - savePctg) (exact back-out, rounded); if neither, the row is dropped and counted. The share of
  AHL goalie-seasons (2007-08..2024-25, goalies in the CSV) with usable shots is printed; **if it is below 90%, the AHL
  candidates are dropped** (reported as not feasible). Only AHL is used (no ECHL, KHL, SHL, NCAA, junior: no consistent
  shots and translation).
- **AHL league level:** api-web has no AHL league totals, and the AHL goalies in the landing data are only goalies who
  reached the NHL (a selected sample). So an AHL season is measured against **the NHL league save % of the same season**
  (dev_A = AHL save % - NHL league save %); the systematic AHL-vs-NHL gap is absorbed by a tuned constant. No future
  information enters (no reference built from who later reached the NHL).
- **Season history of height/weight (Part A, games-weighted):** stats REST `goalie/bios` per season 1990-91..2025-26
  (gameTypeId 2), fields height, weight, gamesPlayed, cached git-ignored. These are the same current/final listings
  (checked above), so this measures **who played**, not how a goalie's listing changed.
- **Play-by-play goals saved above expected (Part A only):** the 12/5 handedness study's `out/shots.pkl` (main checkout,
  read-only; 12/5 xG refit on 2017-18..2022-23, season-scaled so league xG = league goals). Goalie-season g =
  (scaled xGA - GA) / SOG over unblocked, non-empty-net, non-penalty-shot attempts with coordinates and a goalie in net
  (the handedness `load_shots` filter), 2017-18..2025-26.
- Size variables: H = height (in), Wt = weight (lb), BMI = 703 Wt / H^2, **weight-for-height** WfH = Wt - (a0 + a1 H) with
  a0, a1 from an unweighted OLS of weight on height over all CSV goalies (one row per goalie; uses no save % at all).

## Windows
- **Part B tuning targets 2013-14..2022-23** (as 12/5). **Test 2023-24, 2024-25, 2025-26, read once**, after the code and
  the derive-only output are committed.
- Exception (owner's brief): `run_study.py --reproduce` first recomputes the 12/5 Marcel (K 22,400, same graded rows) and
  asserts test RMSE .01308 on 246 goalie-seasons / 215,538 shots. This reads the already-published baseline only; no
  candidate exists at that point.
- Part A is descriptive. `--derive-only` computes Part A on 2010-11..2022-23 only (and 1990-91..2022-23 for the bios
  history; play-by-play 2017-18..2022-23) and stops before any test-season outcome. The reported Part A uses everything
  through 2025-26 and is computed in the single full run, after the Part B code is committed.

## Part A. Descriptive (no pass/fail)
A1 **Height over time:** per season 2010-11..2025-26 (CSV): shot-weighted mean height, goalie-count mean, share of shots
   faced by goalies 6'4"+ (76+ in) and 6'2" or shorter (<= 74 in), n goalies. Change 2010-11 -> 2025-26 in shot-weighted
   mean height with a goalie-bootstrap 95% CI (2,000 resamples of goalies, seed 7, within each season's goalies).
   Plus games-weighted mean height and weight by season 1990-91..2025-26 (stats REST bios).
A2 **Spread / restriction of range:** across goalies in the CSV (one row each) and shot-weighted per season: mean, sd,
   5th/25th/50th/75th/95th percentiles, min, max, share of goalies and of shots in 73-78 in (6'1"-6'6"). Same for weight.
A3 **Raw relation to save %:** unit = goalie-season 2010-11..2025-26 with shots > 0; outcome dev = save % - league save %
   of that season; weight = shots against. (i) Height bins <= 73, 74, 75, 76, 77, >= 78 in: shot-weighted dev, goalies,
   goalie-seasons, shots, goalie-bootstrap 95% CI. (ii) Shot-weighted least-squares slope of dev on H (per inch), on Wt
   (per 10 lb), on WfH (per 10 lb), on BMI (per unit), and the two-variable H + WfH fit; each with goalie-bootstrap 95% CI.
   (iii) The H slope repeated on: 1,000+ shot seasons; low-history goalie-seasons (< 2,000 NHL shots in the three prior
   seasons, rookies included) vs established (>= 2,000); and on goals saved above expected per SOG (play-by-play,
   2017-18..2025-26). (iv) Partial check: the H slope with season-level dev averaged per goalie (one row per goalie,
   shot-weighted) so long careers do not dominate.
A4 **Stale weights:** share of listed weights that are multiples of 5 and of 10; mean weight by decade of birth (a listing
   frozen at retirement vs one updated for active goalies); the bios check that every season returns the same listing.
   Survivor bias is discussed, not tested (only goalies who reached the NHL are in the data).

## Part B. Projection (graded exactly as 12/5)
Baseline = 12/5 goalie Marcel, the 12/5 code unchanged (imported from `nhl/rnd_goalie_projection_20261205/run_study.py`):
proj = lg_{Y-1} + sum(w n dev) / (sum(w n) + K0), w = 5/4/3, **K0 = 22,400 fixed** (not re-tuned for any candidate).
Graded rows: shots against > 0 in Y and Y-1 (the 12/5 246 test goalie-seasons; 753 derive rows). RMSE weighted by
target-season shots; also bias, bias-removed RMSE, MAE, the 1,000+ target-shot rows, per test season.

**Candidates change only the prior (what Marcel regresses toward):**
proj = lg_{Y-1} + mu_i + sum(w n (dev - mu_i)) / (sum(w n) + K0) = lg_{Y-1} + (K0 mu_i + sum(w n dev)) / (sum(w n) + K0),
so a goalie with lots of recent shots barely moves and a low-history goalie moves most.
- **B1 height prior:** mu = b (H - Hbar_{Y-1}); Hbar_{Y-1} = shot-weighted mean height of all goalies with shots in Y-1
  (keeps the league level). b grid -0.0030..+0.0030 per inch, step 0.0001.
- **B2 height + weight-for-height prior:** mu = b (H - Hbar_{Y-1}) + c (WfH - WfHbar_{Y-1}) / 10; b grid as B1, c grid
  -0.0030..+0.0030 per 10 lb, step 0.0001, tuned jointly.
- **B3 AHL prior** (if feasible, see Data): N_A = 5/4/3-weighted AHL regular-season shots in Y-3..Y-1 (same weights by
  season as Marcel), D_A = 5/4/3 x shots weighted mean of dev_A over those seasons. mu = 1[N_A > 0] (a + t D_A N_A /
  (N_A + K_A)). Grids: a -0.0100..+0.0050 step 0.0005; t 0..1.00 step 0.05; K_A in {0, 500, 1000, 2500, 5000, 10000,
  20000, 50000} weighted AHL shots. Tuned jointly. Goalies with no recent AHL shots get mu = 0. Reported alongside (not
  pass/fail): the same tuned with t = 0 ("recent AHL time only, no AHL save %"), so the AHL save % part is separable.
- **B4 combined:** built only if B3 and the better size candidate (B1 or B2, lower derive RMSE) each lowered derive RMSE
  vs Marcel. mu = size part + AHL part; parameters re-tuned by coordinate descent (2 passes, same grids) starting from
  each candidate's own optimum. If not built, reported as "not built".
Tuning = minimise shots-weighted RMSE pooled over the 753 derive rows (full set; one parameter set for everyone).
Goalies missing a size value get mu's size part = 0 (expected: none).

**Low-history subgroup (primary test of the owner's hypothesis), fixed now:** graded rows whose goalie faced **fewer
than 2,000 NHL shots in total over the three prior seasons Y-3..Y-1** (CSV; about one starter season or less; the
complement, >= 2,000, is "established"). The test-row count of this subgroup is not known at hashing.

**Pass rules:**
- Full set (as 12/5): PASS if the pooled 2023-26 RMSE change vs Marcel has a goalie-bootstrap 95% CI entirely below zero
  (2,000 resamples of goalies, all a goalie's test rows move together, seed 7) AND no test season worse than Marcel by
  more than 1.0% (relative). Else FAIL ("worse or tied" if the point estimate >= 0, "no clear gain" if the CI crosses 0).
- Low-history subgroup (own rule, small per-season n): PASS if the pooled subgroup RMSE change has a goalie-bootstrap 95%
  CI entirely below zero (same bootstrap, subgroup rows only) AND the candidate's RMSE is below Marcel's in at least 2 of
  the 3 test seasons within the subgroup.
- **The owner's hypothesis is supported** if a size candidate (B1 or B2) passes in the low-history subgroup and its
  full-set pooled change is <= 0. Established-subgroup numbers are reported (no pass/fail).
- "Level only" label: if a pass disappears with each method's own bias removed (bias-removed RMSE not lower than
  Marcel's), it is labelled a level effect, as in 12/5.

**Rookie set (separate set, own baseline):** goalie-seasons in Y with shots > 0 and **no NHL regular-season games in any
earlier season** per api-web `seasonTotals` (NHL, gameTypeId 2; so returning veterans from before 2010 are excluded).
These rows are outside the 246/753 graded sets. Same grading (shots-weighted RMSE, bias, per season; also 300+ shot rows).
- R0 baseline = lg_{Y-1} (Marcel with no history).
- R-level (reference) = lg_{Y-1} + a_R, a_R grid -0.0200..+0.0050 step 0.0005 (rookies as a group vs league).
- R1 height = lg_{Y-1} + a_R + b (H - Hbar_{Y-1}); R2 = R1 + c (WfH - WfHbar_{Y-1}) / 10; R3 AHL = lg_{Y-1} + a_R +
  1[N_A > 0] (a_A + t D_A N_A / (N_A + K_A)) (AHL seasons Y-3..Y-1 only; the rookie season's own AHL games are not used).
  Same grids as B; all parameters of each tuned jointly on derive rookie rows (targets 2013-14..2022-23).
- **Rookie pass rule:** each of R1, R2, R3 vs **R-level** (so a candidate must add information beyond "rookies are below
  average"): bootstrap 95% CI (2,000 resamples of rookies, seed 7) of the pooled RMSE change entirely below zero AND lower
  RMSE than R-level in at least 2 of 3 test seasons. R-level vs R0 is reported with its CI (reference).

About 11 pass/fail tests (B1-B4 x full/low-history, R1-R3); no multiple-comparison correction; nulls are reported as
plainly as passes. Anything tried after the single test read is labelled exploratory. Any change to this plan goes in a
dated, hashed PREREG_ADDENDUM.md, disclosed in RESULTS.md.

## Honest limits stated up front
- Heights and weights are **one listing per player** (current for active goalies, final for retired ones); there is no
  season-by-season history in either NHL API. Weight in particular can be years out of date.
- Restriction of range: if nearly all goalies are 73-78 in, any per-inch effect is estimated from few goalies at the ends.
- Survivor bias: a 6'0" goalie who reached the NHL had to be better at something else; the raw relation inside the NHL is
  not the effect of height on a random goalie.
- Height is mixed with era (taller goalies arrived as league save % moved); dev is measured against each season's league,
  which removes the league level but not who-played-when.
- Low-history goalies face few shots, so their rows carry little weight in a shots-weighted RMSE and their test n is small.
- The AHL comparison level is the NHL league of the same season (no AHL league totals); the selected sample (only goalies
  who reached the NHL) affects the tuned constants, not the inputs.
