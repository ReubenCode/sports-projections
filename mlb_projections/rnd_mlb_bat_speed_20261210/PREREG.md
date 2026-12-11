# MLB bat speed: does it repeat, does it predict next year's power, do added mph stay? Pre-registration (2026-12-10, written before any outcome is read)

Research only; nothing ships. Owner-approved R&D 12/10 (bat_speed row of `docs/mlb_statcast_test_ideas_2026-12-08.md`). Format follows
`mlb_projections/rnd_speed_fade_why_20261208/` and `rnd_mlb_marcel_statcast_20261205/`; the year-to-year r framing follows the live page
`mlb-app/src/app/research/mlb/is-babip-luck` (Pearson r between year one and year two, same player, minimum PA both seasons).

**What I have seen before writing this:** the column list of the day files, and the structural counts printed by `extract.py --coverage`
(swings per season and month, share of swings carrying `bat_speed` / `attack_angle`, descriptions of rows that carry `bat_speed`). Nothing
else. I have NOT computed any player-level bat speed, exit velocity, ISO, correlation, fit or change. Coverage seen:
- **Bat tracking starts 2023-07-14.** 2023: 144,734 of 341,264 swings tracked (0% March-June, 62% July, 95% Aug-Oct). 2024: from
  2024-04-03 (Seoul series + March games untracked), 87.8% in April, 96-98% after; 317,009 of 340,421. 2025: 97.4% (330,422). 2026: 97.4%
  (331,816). `swing_length`, `attack_angle`, `swing_path_tilt` exist on the same rows as `bat_speed` in all four seasons.
- `bat_speed` appears only on swing descriptions (foul, hit_into_play, swinging_strike, foul_tip, swinging_strike_blocked, foul_bunt,
  missed_bunt, bunt_foul_tip, 1 swinging_pitchout); never on takes. Checked swings are not swings in this data.

## Data
- Pitch-level Statcast, regular season (`game_type` R) 2023-2026, reduced by `extract.py` (DuckDB, 2 threads) to
  `~/sql_practice/statcast_slim/<year>.parquet` (outside the repo; deduplicated on game_pk + at_bat_number + pitch_number).
- `~/sql_practice/mlb/mlb_hitting.csv` (MLB Stats API season lines, traded players combined): PA, AB, 2B, 3B, HR, age. Join on season +
  player_id = Statcast `batter`.
- Seasons: 2023 (second half only for bat tracking, full season for everything else), 2024, 2025, 2026. Consecutive pairs: 2023->24,
  2024->25, 2025->26. Triplets: 2023-24-25, 2024-25-26.

## Per player-season quantities
- **Swing** = description in {swinging_strike, swinging_strike_blocked, foul, foul_tip, hit_into_play, swinging_pitchout, foul_pitchout}
  and not a bunt (foul_bunt, missed_bunt, bunt_foul_tip excluded; hit_into_play excluded if `des` contains "bunt"). Tracked = bat_speed set.
- **Competitive swing (Savant's definition, bat-tracking leaderboard):** "the fastest 90% of a player's swings, plus any 60+ MPH swings
  resulting in an exit velocity of 90+ MPH". Implemented per player-season on tracked non-bunt swings: bat_speed >= the player-season's
  10th percentile (`quantile_cont` 0.10), OR (bat_speed >= 60 AND launch_speed >= 90). n_comp = count.
- **BS** = mean bat speed of competitive swings (mph). Secondary swing metrics on the same swings: **fast-swing rate** (share >= 75 mph,
  Savant's "fast swing"), **swing length** (ft), **attack angle**, **swing path tilt** (means).
- **Batted balls (BBE)** = `type` X with launch_speed set (all batted balls, bunts included, as Savant's exit-velocity leaderboard).
  **EV** = mean launch speed; **EV90** = 90th percentile of launch speed; **hard-hit %** = share >= 95 mph; **barrel %** = share with
  `launch_speed_angle` 6, per BBE; **xwOBAcon** = mean `estimated_woba_using_speedangle` over BBE that have one (Savant's per-event value;
  the 12/8 fade study found it carries a sprint-speed credit on topped/weak balls; kept as served).
- From the season line: **ISO** = (2B + 2x3B + 3xHR) / AB, **HR/PA**, PA, age.
- Sampling noise of BS: **e2** = sample variance of the player-season's competitive bat speeds / n_comp.

## Q1. Does bat speed repeat year to year, compared with EV, hard-hit %, barrel %, ISO?
- **Primary population:** PA >= 300 in both seasons AND n_comp >= 150 in both seasons (same players for every stat). Primary pairs:
  **2024->25 and 2025->26 pooled** (full-season tracking both years); 2023->24 (half-season tracking in year one) shown separately, and
  all three pooled.
- Statistic: Pearson r of year one vs year two, per stat (BS, EV, hard-hit %, barrel %, ISO; secondary: EV90, HR/PA, xwOBAcon,
  fast-swing rate, swing length, attack angle, swing path tilt). Intervals: 2,000 player bootstrap resamples (all of a player's pairs move
  together), seed 7, 95% percentile; also the difference r(BS) - r(stat) for EV, hard-hit %, barrel %, ISO with the same bootstrap.
- Cutoff table like the BABIP page: PA >= 200 / 300 / 400 / 500 both seasons (with n_comp >= 100 both seasons as a floor for BS), primary pairs.
  Also BS alone at n_comp >= 100 / 200 / 300 / 400 both seasons (no PA rule).
- Descriptive only; no pass rule. Reading note fixed now: r mixes the spread of true talent with sample noise (BS averages ~500-1,000
  swings a season, EV ~300-450 balls), so it ranks stickiness; it is not "x% skill".

## Q2. Does this year's bat speed predict next year's power better than this year's exit velocity?
- **Population:** PA >= 300 in season t and t+1, n_comp >= 150 in t.
- **Fit (train) pair: 2024->2025 only** (both full tracked seasons). **Test pair: 2025->2026, read once.** Secondary (labelled): the same
  fits applied to 2023->24 (a second out-of-time check, half-season bat speed), and fits on 2023->24 + 2024->25 pooled, tested on 2025->26.
- Targets (season t+1): **ISO (primary)**, HR/PA and xwOBAcon (secondary).
- Models, each an unweighted OLS fitted on the train pair, nothing else tuned:
  A: target ~ EV_t. **B: target ~ BS_t.** Secondary: C: ~ EV_t + BS_t; D: ~ target_t (this year's own value); E: ~ target_t + EV_t;
  F: ~ target_t + EV_t + BS_t; G: ~ EV90_t; H: ~ barrel%_t; I: ~ EV90_t + BS_t.
- Metric on the test pair: **bias-removed RMSE** (each model's own mean test error subtracted first, as SOPS 1.4; level shifts between
  seasons hit every model alike), plus raw RMSE and r. Gain = RMSE(A) - RMSE(B) (positive = bat speed better).
  95% CI: 2,000 bootstrap resamples of test players (one row each), seed 7; the fits stay fixed (not refit in the bootstrap).
- **Pass rule (fixed now; primary target ISO only):** Q2 **PASSES** if on the 2025->26 test, model B's bias-removed RMSE for next-year ISO
  is lower than model A's AND the 95% CI of RMSE(B) - RMSE(A) lies entirely below 0. "Tie" if the CI includes 0; "EV better" if the CI
  lies entirely above 0. HR/PA and xwOBAcon get the same rule as secondary reads, not part of the pass. Secondary "adds" reads, same rule:
  C vs A (bat speed on top of EV), F vs E (on top of this year's own stat + EV), I vs G (on top of EV90).
- About 3 targets x 5 comparisons; no multiple-comparison correction; secondary passes are leads, not findings.

## Q3. Do hitters who add bat speed keep it?
- **Population:** n_comp >= 150 in all three seasons of a triplet (t-1, t, t+1); triplets 2023-24-25 and 2024-25-26, pooled (per triplet shown).
- D1 = BS_t - BS_{t-1}, D2 = BS_{t+1} - BS_t, each centred on the population mean of that change within its triplet (removes league drift
  and average aging). Secondary: centred by age group (age in t: <= 25, 26-29, 30-33, 34+) instead.
- **Observed kept share** K_obs = OLS slope of (BS_{t+1} - BS_{t-1}) on D1 = 1 + slope(D2 on D1): the part of a measured add still there a
  year later. Group view: "adders" D1 >= +1.0 mph and "droppers" D1 <= -1.0 mph: mean D1, mean D2, kept fraction.
- **Expected under regression to the mean, computed from the data:**
  - K_noise = 1 - mean(e2_t) / var(D1): every real change lasts; only the sampling noise of season t's average reverts.
  - K_transient = 1 - (var(D1) + mean(e2_t) - mean(e2_{t-1})) / (2 var(D1)) (about .5): real changes exist but none last (each season
    a temporary deviation around a fixed level), plus noise.
  - Real share of the measured change = 1 - (mean(e2_t) + mean(e2_{t-1})) / var(D1).
  - **Lasting share of the real change** phi = (K_obs - K_transient) / (K_noise - K_transient) (under a persistent-plus-temporary model,
    the share of real year-to-year change variance that lasts).
- Player bootstrap (2,000, seed 7) for K_obs, phi, the real share and the group means.
- **Verdict wording, fixed now:** "mostly kept" if phi >= .67 with CI lower bound > .5; "mostly temporary" if phi <= .33 with CI upper
  bound < .5; otherwise "partly kept". If the real share's CI includes 0, "the changes we can measure are noise".

## What this data cannot tell (stated in advance)
- Three season pairs (one with half-season bat tracking), one test pair: a single test season's result can be season-specific; the CI covers
  player sampling, not season-to-season swings.
- Bat tracking started mid-2023 and the measurement may have been refined between seasons (not documented to me); a level shift is absorbed
  by centring/bias removal, a change in noise is not.
- Correlation, not cause: a hitter adding bat speed may also change approach, health or role.
- Selection: Q2/Q3 need playing time in later seasons; hitters who lost their jobs are missing.

## Audit
Run by the main session (fresh agent): recompute the competitive-swing rule, Q1 r's, Q2 test RMSEs and gain, Q3 K_obs and phi from the raw day
files and the CSV; check this file's hash against its commit and that the test pair was read once after the code was committed.
