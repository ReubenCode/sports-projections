# MLB bat speed: does it repeat, does it predict next year's power, do added mph stay? (R&D 2026-12-10; blind audit done, see AUDIT.md)

Research only; nothing ships. Rules hashed first (`PREREG.md`, sha256 `a417942b...1efe8` in `PREREG.sha256`, commit `7870be0d`, alone);
code + coverage counts + a smoke run with every player-season stat permuted within season committed next (`735f45d8`); then one real run
(`analyze.py`, 35 s, 214 MB). Files: `extract.py` (raw day files -> `~/sql_practice/statcast_slim/<year>.parquet`, outside the repo),
`analyze.py` (every number below), `out/` (force-added; git-ignored repo-wide): `results.txt` = full printout, `player_seasons.csv`
(3,027 MLB player-seasons 2023-26 with every quantity), `q1_r.csv`, `q1_cutoffs.csv`, `q2_test.csv`, `q3.csv`, `coverage.txt`,
`results_smoke.txt`.

## Plain-English summary
- **Bat tracking exists from 2023-07-14** (second half of 2023, ~42% of that season's swings), then 2024 from April 3 (97% of swings
  after April), 2025 and 2026 (97%). Swing length, attack angle and swing path tilt start on the same rows. So there are three season
  pairs (2023-24, 2024-25, 2025-26) and one of them has only half a season of bat speed.
- **Q1. Bat speed is one of the stickiest hitter numbers we have measured.** Same hitters, consecutive seasons (300+ PA and 150+ competitive
  swings both years, 2024-25 and 2025-26 pooled, 393 pairs / 242 hitters): bat speed repeats at **r = .93**, against **.83 for average
  exit velocity, .81 hard-hit %, .77 barrel % and .63 ISO**. Every gap is clear of zero (bat speed minus exit velocity +.10 [+.07, +.14]).
  For scale, strikeout rate repeats at .83 on our skill-vs-luck page. Swing length (.94) and swing path tilt (.93) are as sticky; attack
  angle .87; 90th-percentile exit velocity .89.
- **Q2. No: this year's bat speed alone does not predict next year's ISO better than this year's exit velocity (pre-registered rule: FAIL,
  a tie).** On the one test pair (2025 -> 2026, 194 hitters, fitted on 2024 -> 2025), the bat-speed-only line missed next-year ISO by
  .0399 against .0395 for the exit-velocity-only line (bias-removed RMSE; bat speed 1.2% worse, interval -5% to +7%). HR/PA: bat speed
  1.3% better, a tie. xwOBA on contact: 4.8% worse, a tie.
- **Secondary / exploratory: bat speed adds to average exit velocity.** Both together beat exit velocity alone on HR/PA and xwOBAcon in the test and are borderline for ISO (ISO -2.4%,
  CI upper bound just touching 0; HR/PA -3.6%; xwOBA on contact -5.3%) and on the 2023-24 check. On top of this year's own stat plus exit
  velocity it still helps HR/PA (-1.7%) and xwOBA on contact (-3.4%), not ISO (-1.2%, tie). **It adds nothing on top of 90th-percentile
  exit velocity** (ISO -0.3%, HR/PA -0.9%, xwOBAcon +0.1%, all ties): EV90 already carries what bat speed knows about power. These are
  secondary reads (12 comparisons in all), no correction.
- **Q3. Hitters who add bat speed partly keep it (pre-registered wording; most of a measured add is still there a year later, but the lasting share of real change is only .66).** Hitters who gained 1+ mph (vs the league change that year; 91 cases, average +1.6 mph)
  gave back only 0.24 mph the next year: **85% [72, 98] kept**. Across everyone, 81% [73, 91] of a measured change is still there a year
  later. If no change were lasting we would expect ~51%; if every real change lasted, 98% (the season average is measured to ~0.16 mph,
  so noise is only ~6% of the variance of the change). The lasting share of real change is **.66 [.47, .85]: "partly kept"** by the pre-registered
  wording (one hundredth short of "mostly kept", and the interval is wide). Hitters who lost 1+ mph regained a little (kept 76% of the drop).
- **What this data can't tell:** one test season (the CI covers which hitters, not which season); three pairs in all, one with
  half-season tracking; whether the bat tracking itself changed between seasons; why hitters gained (training, health, approach, a hurt
  prior year); anything about hitters who lost their jobs (they drop out of the pairs). Correlations, not causes.

## Data and definitions (PREREG.md has the full rules)
- Pitch-level Statcast, regular season 2023-2026 (`game_type` R; 720,684 / 711,899 / 712,528 / 716,792 pitches; no duplicates), MLB Stats API
  season lines (`~/sql_practice/mlb/mlb_hitting.csv`, traded players combined). All 2,553 player-seasons with a tracked swing matched a season line.
- **Competitive swing** (Savant's bat-tracking leaderboard: "the fastest 90% of a player's swings, plus any 60+ MPH swings resulting in an exit
  velocity of 90+ MPH"), per player-season on tracked, non-bunt swings. Bat speed = mean of competitive swings. Exit velocity, hard-hit
  (95+ mph), barrel (`launch_speed_angle` 6), EV90 and xwOBA on contact (Savant's per-event value) use all batted balls with a launch speed.
  ISO and HR/PA from the season line.
- Sanity: league mean of hitters with 150+ competitive swings 71.3-71.9 mph (sd 2.7) each season; 2024 leaders Stanton 81.2, Cruz 78.5,
  Noel 77.9, Schwarber 77.5; 2026 leaders Caminero 79.4, Walker 79.3, Kurtz 78.2.
- Typical sample (300+ PA): 755-824 competitive swings a full season (346 in 2023's half), 327-347 batted balls.

## Q1. Year-to-year r (same hitter, consecutive seasons; Pearson, the skill-vs-luck page's framing)
Population: 300+ PA and 150+ competitive swings in both seasons. Intervals: 2,000 player bootstrap draws (all of a player's pairs move together).

| stat | 2024-25 + 2025-26 (primary, 393 pairs) | r(bat speed) minus r(stat) | 2023-24 (200) | 2024-25 (199) | 2025-26 (194) | all 3 pairs (593) |
|---|---|---|---|---|---|---|
| **bat speed** | **.928 [.908, .945]** | | .943 | .918 | .939 | .932 |
| avg exit velocity | .830 [.790, .861] | +.099 [+.068, +.136] | .809 | .852 | .843 | .823 |
| hard-hit % | .812 [.765, .850] | +.117 [+.085, +.155] | .781 | .833 | .846 | .802 |
| barrel % | .772 [.719, .817] | +.157 [+.115, +.204] | .802 | .792 | .797 | .781 |
| ISO | .627 [.546, .695] | +.302 [+.235, +.378] | .593 | .653 | .607 | .610 |
| EV90 (90th pct exit velo) | .885 [.855, .908] | | .896 | .899 | .914 | .888 |
| HR/PA | .623 [.553, .686] | | .592 | .649 | .607 | .609 |
| xwOBA on contact | .766 [.701, .818] | | .788 | .774 | .758 | .774 |
| fast-swing rate (75+ mph) | .919 [.897, .938] | | .938 | .911 | .928 | .924 |
| swing length | .940 [.921, .954] | | .937 | .924 | .953 | .938 |
| attack angle | .867 [.834, .895] | | .861 | .850 | .883 | .864 |
| swing path tilt | .931 [.910, .948] | | .941 | .926 | .937 | .934 |

Cutoffs (primary pairs; 100+ competitive swings both seasons as a floor):

| both seasons | pairs | bat speed | exit velo | hard-hit | barrel | ISO | EV90 | HR/PA |
|---|---|---|---|---|---|---|---|---|
| 200+ PA | 528 | .93 | .80 | .78 | .75 | .58 | .87 | .57 |
| 300+ PA | 393 | .93 | .83 | .81 | .77 | .63 | .88 | .62 |
| 400+ PA | 282 | .93 | .83 | .81 | .78 | .63 | .88 | .64 |
| 500+ PA | 170 | .94 | .84 | .83 | .77 | .63 | .90 | .63 |

Bat speed alone by competitive swings both seasons (no PA rule): 100+ .918 (797 pairs), 200+ .921 (653), 300+ .927 (545), 400+ .928 (458).
Bat speed barely moves with the cutoff: with ~800 swings a season the season average is already measured to about 0.14-0.16 mph (sd of the
mean), against a 2.6 mph spread between hitters. Exit velocity and barrel % rise with the cutoff (fewer batted balls than swings, noisier
per event). Reading note (fixed in PREREG): r ranks stickiness; it is not "x% skill", and bat speed is helped by having 2-3x as many
measured events as exit velocity. The 2015-26 ISO r on the skill-vs-luck page is .60 at 300 PA; here .63 on 2024-26 pairs.

## Q2. Does this year's bat speed predict next year's power better than this year's exit velocity?
Fit (ordinary least squares, unweighted) on 2024 -> 2025 (199 hitters: 300+ PA both years, 150+ competitive swings in year one); test once on
2025 -> 2026 (194). Metric: bias-removed RMSE (each line's own average miss in the test season removed). Gain = RMSE(new) - RMSE(base),
negative = the new line is better; 95% CI from 2,000 bootstrap draws of test hitters, fits held fixed.

**Primary (pre-registered pass rule, ISO): bat speed alone vs exit velocity alone.**

| next-year target | exit velo only (A) RMSE / r | bat speed only (B) RMSE / r | B - A | CI | verdict |
|---|---|---|---|---|---|
| **ISO (primary)** | .0395 / .555 | .0399 / .540 | +.0005 (+1.2%) | [-.0020, +.0029] | **tie -> Q2 FAILS** |
| HR/PA | .01123 / .548 | .01109 / .564 | -.00015 (-1.3%) | [-.00084, +.00055] | tie |
| xwOBA on contact | .0352 / .721 | .0369 / .686 | +.0017 (+4.8%) | [-.0012, +.0046] | tie |

Secondary reads (same test pair):

| comparison | ISO | HR/PA | xwOBA on contact |
|---|---|---|---|
| C: exit velo + bat speed vs exit velo alone | -2.4% [-4.8, -0.0] borderline (upper bound touches 0; the audit's own bootstrap crosses it; a tie when fitted on 2 seasons) | -3.6% [-6.3, -1.0] PASS | -5.3% [-8.9, -1.5] PASS |
| F: own stat + exit velo + bat speed vs own stat + exit velo | -1.2% [-2.6, +0.2] tie | -1.7% [-3.5, -0.1] PASS | -3.4% [-6.0, -0.9] PASS |
| I: EV90 + bat speed vs EV90 alone | -0.3% [-0.9, +0.2] tie | -0.9% [-1.8, +0.1] tie | +0.1% [-0.5, +0.8] tie |

(Percent = gain / base RMSE; brackets = the CI of the gain over the base RMSE.)

All lines on the test pair, bias-removed RMSE for ISO / HR/PA / xwOBAcon: A exit velo .0395 / .0112 / .0352; B bat speed .0399 / .0111 / .0369;
C both .0385 / .0108 / .0333; D own stat .0384 / .0109 / .0330; E own + exit velo .0371 / .0105 / .0321; F own + exit velo + bat speed
.0367 / .0104 / .0310; G EV90 .0394 / .0111 / .0331; H barrel % .0382 / .0108 / .0340; I EV90 + bat speed .0393 / .0110 / .0332.
The best line for every target is F (this year's own stat + exit velo + bat speed): next-year ISO r .644.

Robustness (secondary, labelled in PREREG):
- **Same fits applied to 2023 -> 2024** (half-season bat speed in year one, 200 hitters): bat speed vs exit velo again a tie for all three (ISO
  -0.8%, HR/PA -1.3%, xwOBAcon +0.9%); exit velo + bat speed beats exit velo alone on all three (ISO -4.6%, HR/PA -5.1%, xwOBAcon -7.7%);
  EV90 + bat speed vs EV90: ties for ISO and HR/PA, slightly worse for xwOBAcon (+0.6% [+0.0, +1.2]).
- **Fit on 2023-24 + 2024-25 pooled, test 2025-26:** B vs A ties (ISO +1.2%); C vs A: ISO -2.4% now a tie [-5.6, +0.9], HR/PA -3.8% and
  xwOBAcon -5.1% pass.
- In-sample on the training pair, bat speed alone was also slightly worse than exit velo for ISO (+3.0%, tie): the result is not a test-season fluke.
- Context (test pair, year one): r(bat speed, exit velo) .75; r(bat speed, ISO) .56; r(exit velo, ISO) .63. Fitted slopes on 2024 -> 25:
  next-year ISO +.0106 per mph of exit velo, +.0097 per mph of bat speed.

**Why it fails yet adds (a likely reading, not tested here):** bat speed is the steadier number (Q1), but exit velocity also contains how
squarely a hitter makes contact, which is what turns swing speed into hard-hit balls. On its own bat speed is about as good as exit velocity; together they carry different
information. EV90 (the hitter's hardest contact) already contains most of what bat speed adds.

## Q3. Do hitters who add bat speed keep it?
Triplets of seasons (t-1, t, t+1), 150+ competitive swings in all three: 2023-24-25 (261) and 2024-25-26 (292), pooled 553 (337 hitters).
Changes measured against that year's population-average change (removes league drift and average aging). Player bootstrap, 2,000 draws.

| | pooled (primary) | 2023-25 | 2024-26 | pooled, centred by age group |
|---|---|---|---|---|
| sd of the year-one change | 1.02 mph | 0.99 | 1.05 | 1.01 |
| noise sd of a season average (year t / t-1) | 0.16 / 0.19 mph | 0.16 / 0.22 | 0.16 / 0.17 | 0.16 / 0.19 |
| real share of the measured change | .94 [.93, .95] | .93 | .95 | .94 |
| **observed kept share** (slope of 2-year change on 1-year change) | **.81 [.73, .91]** | .78 [.62, .92] | .85 [.74, .96] | .79 [.70, .89] |
| expected if every real change lasts (only noise reverts) | .98 | .97 | .98 | .98 |
| expected if no change lasts (all temporary) | .51 | .51 | .50 | .51 |
| **lasting share of real change (phi)** | **.66 [.47, .85]** | .57 [.24, .88] | .72 [.49, .96] | .61 [.42, .81] |
| verdict (PREREG wording) | partly kept | partly kept | partly kept | partly kept |

Groups (pooled):

| group | n | year-one change | next-year change | kept |
|---|---|---|---|---|
| added 1+ mph | 91 | +1.59 mph | -0.24 [-0.45, -0.03] | **85% [72, 98]** |
| lost 1+ mph | 86 | -1.47 mph | +0.35 [+0.15, +0.59] | 76% [60, 90] |

Read: a measured gain in bat speed is almost all real (the season average is measured to ~0.16 mph), and most of it is still there a year
later; some of it fades, more than measurement noise alone explains (the observed .81 is below the .98 "only noise reverts" line). Losses
come back a little more than gains fade (one possible reason, untested: injury dips recovering), but the two groups' intervals overlap. Centring by age
group changes nothing material. "Kept" here is one more season; nothing about longer horizons.

## Deviations from PREREG
1. `extract.py` (DuckDB) was run before the PREREG for the structural coverage counts the PREREG quotes; it computes no statistic. It was
   rewritten (one day file at a time) after a first attempt hit DuckDB's 2 GB cap; same output definition. Committed with the analysis code.
2. After the smoke run (permuted stats left missing values in places real data has none), `analyze.py` gained a NaN-safe correlation in
   the bootstrap and a guard that drops Q3 rows with a missing bat speed; the real run dropped **0** rows. Both changes were in the
   pre-run commit `735f45d8`.
3. None after the real run. The ISO C-vs-A PASS has an upper bound of -.000004: report it as borderline.

## Caveats
- One test pair, 194 hitters. The Q2 CIs cover which hitters were sampled, not season-to-season swings; 2023-24 agrees but has half-season
  bat speed.
- Savant's competitive-swing rule is re-implemented here, not read from Savant's leaderboard; leaders and league averages look right
  (Stanton 81.2 in 2024), but values may differ slightly from the leaderboard's.
- xwOBA on contact uses Savant's per-event values, which include a sprint-speed credit on topped / weak balls (12/8 fade study).
- Bat speed has more measured events per season than exit velocity; part of its higher r is sample size.
- Selection: Q2 and Q3 need playing time in the later seasons.
- 12 comparisons on the Q2 test pair (3 targets x 4), no multiple-comparison correction; secondary passes are leads, not findings.

## Blind audit
Done 2026-12-10: SOUND WITH FIXES, see `AUDIT.md`. Wording fixed there (Q3 "mostly" -> "partly"; ISO C-vs-A borderline, secondary).
