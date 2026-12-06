# Sprint speed and the wOBA-xwOBA gap (R&D 2026-12-05; audit status at the bottom)

Research only; nothing ships. Rules were hashed first (`PREREG.md` / `PREREG.sha256`, commit `8eebea54`); the code and tuning-only output were
committed (`4e2fc0c4`) before the single test run. Files: `desc.py` (step 1), `run_speed.py` (steps 2-3), `out/`. Fetcher:
`mlb_projections/fetch_sprint_speed.py` -> `~/sql_practice/mlb/sprint_speed.csv` (Savant leaderboard, 2015-2026, min 10 runs; every 100+ PA
Savant row joins). Gap here = **xwOBA - wOBA** (positive = underperformed; fast runners are negative).

## Short answer
- **Speed explains a small part of the gap, and only a sliver of the part that repeats.** r(gap, speed) = -0.18 over 3,036 player-seasons
  (R2 3%). The fastest fifth beats its xwOBA by .006 wOBA, the slowest fifth trails it by .004. The gap's year-to-year r is .313;
  after taking out speed it is .292. Speed's line accounts for about 10% of the covariance between one year's gap and the next.
  Most of what repeats is not speed.
- **The speed effect is fading.** r(gap, speed) by season: -.23 to -.33 in 2015-2019, -.13 to -.18 in 2021-2024, **-.065 (2025) and -.058 (2026).**
  A line fitted on 2018-2023 (-.0027 wOBA per ft/s) therefore over-credits speed in the test years. (Why it fades is not tested here;
  Statcast's own xwOBA may now account for speed on some batted balls. Unverified.)
- **The preregistered test FAILS.** Adding the speed credit to the Statcast blend on top of Marcel: **+0.06% [-0.18, +0.29]** vs the plain blend
  (wOBA RMSE, 2024-26, 1,649 player-seasons). It is also not better than plain vs Marcel (-2.57% vs -2.63%).
- **For fast hitters it is worse, not better:** fastest fifth **+1.47% [+0.56, +2.29]** vs the plain blend, in all three seasons (+1.6 / +1.8 / +1.1).
  The slowest fifth improves (-1.89% [-2.55, -1.26]) because the same line also cancels the plain blend's upward pull on slow hitters. Net zero.
- **Tuning chose "give the speed-explained part of the gap zero weight" (delta = 0)**, the direction of the hypothesis, and it gained only
  -0.32% on 2018-2023. In 2024-26 the fast hitters' wOBA fell back toward their xwOBA, so ignoring their gap over-projected them
  (fastest-fifth bias +.0115 vs the plain blend's +.0091).
- **Secondary (not the prereg pass rule; no multiple-test correction):** on the greedy combined model (MiLB + fitted aging) the speed credit gives
  **-0.40% [-0.60, -0.21]** vs its plain blend (every season negative: -0.55 / -0.38 / -0.27) and -0.95% [-1.49, -0.35] for the fastest fifth.
  Real but tiny (about .0001 wOBA RMSE); it does not rescue the primary result and I would not call it a finding without a second look.
- **Simpson (2027 wOBA):** Marcel .308, plain blend .294, speed blend .297 (greedy structure: .297 / .290 / .291). His 2026: wOBA .305, xwOBA .263,
  gap -.042 at 29.5 ft/s. The speed credit gives back only .003 of the .014 the blend takes away, so **the blend still markedly lowers him.**

## 1. Descriptive (`out/desc.txt`; 300+ PA, 2015-2026)
| speed fifth (within season) | n | mean speed | wOBA | xwOBA | gap (xwOBA - wOBA) |
|---|---|---|---|---|---|
| 1 slowest | 613 | 25.1 | .3255 | .3294 | +.0039 |
| 2 | 602 | 26.5 | .3291 | .3301 | +.0010 |
| 3 | 607 | 27.3 | .3250 | .3243 | -.0007 |
| 4 | 602 | 28.0 | .3230 | .3195 | -.0035 |
| 5 fastest | 612 | 29.0 | .3207 | .3145 | -.0062 |

Gap sd is .019 wOBA; the whole fastest-to-slowest spread (.010) is half a standard deviation. Pairs (t, t+1), both 300+ PA, none across 2020 (n = 1,819):
r(gap t, gap t+1) .313; after removing the speed line from each year .292; speed(t) alone predicts next year's gap with r -.159 (R2 .025)
vs last year's gap alone .098; both .108. Within speed fifths the gap repeats at .26-.35, so fast and slow hitters both have repeating
gaps that speed does not explain (contact style, batted-ball profile; not tested).

## 2. Test (2024-26 targets; `out/run_speed.txt`)
Speed line f(speed) = +.0006 - .00274 x (speed - 27.17) (PA-weighted, 2018-2023 only). Tuned on 2018-2023: P (base Marcel) beta .6, Ka 600,
delta 0 (same beta/Ka as the study's plain blend, speed part given zero weight); S (greedy base) beta .5, Ka 2400, delta 0. Reproduction of the
study's tuning RMSEs matched exactly (Marcel .03964, plain .03882, greedy .03785 -> .03767).

wOBA RMSE change, pooled [95% player-bootstrap CI] | by season 2024 / 2025 / 2026:

| group (rows) | speed vs plain blend (P) | plain vs Marcel (P) | speed vs Marcel (P) | speed vs plain blend (S, secondary) |
|---|---|---|---|---|
| all (1,649) | **+0.06% [-0.18, +0.29]** (-0.06 / +0.09 / +0.16) | -2.63% [-3.72, -1.56] | -2.57% [-3.65, -1.49] | -0.40% [-0.60, -0.21] |
| fastest fifth (315) | **+1.47% [+0.56, +2.29]** (+1.6 / +1.8 / +1.1) | -4.89% [-6.80, -2.78] | -3.50% [-5.34, -1.42] | -0.95% [-1.49, -0.35] |
| fourth (314) | +0.94% [+0.57, +1.30] | -1.79% [-3.92, +0.43] | -0.86% [-3.12, +1.50] | -0.36% [-0.79, +0.07] |
| middle (313) | +0.28% [+0.15, +0.42] | -1.92% | -1.64% | -0.09% |
| second (314) | -0.49% [-0.74, -0.23] | -3.88% | -4.35% | -0.44% |
| slowest fifth (316) | -1.89% [-2.55, -1.26] | -1.32% [-3.70, +1.38] | -3.18% [-5.31, -0.69] | -0.21% [-0.65, +0.27] |
| no speed history (77) | 0 (identical) | +0.50% | +0.50% | 0 |

Fifths are cut within each test season on the graded rows' speed at projection time (weighted mean of t-1..t-3). Bias (projection - actual, wOBA),
fastest fifth: Marcel +.0107, plain blend +.0091, speed blend +.0115; the greedy models -.0040 / -.0047 (plain) / -.0035 (speed), so they already run low.
Pass rule (P, vs plain blend: CI wholly below zero, no season worse than +1%): **FAIL** (CI top +0.29). "Fixes the blend for fast hitters" (fast-fifth
CI below zero and bias nearer zero): **No** for P (worse, CI above zero); only the secondary greedy structure shows a small improvement.

## 3. Simpson and the fast Rays (2027 wOBA from <=2026; `out/rays_2027.csv`)
| hitter | 2026 PA | speed (ft/s) | Marcel | plain blend | speed blend | greedy | greedy+plain | greedy+speed |
|---|---|---|---|---|---|---|---|---|
| Jonny DeLuca | 370 | 29.5 | .3054 | .2872 | .2901 | .2898 | .2815 | .2812 |
| **Chandler Simpson** | 612 | 29.5 | .3079 | .2939 | .2971 | .2973 | .2903 | .2905 |
| Ryan Vilade | 278 | 28.5 | .3103 | .3147 | .3160 | .2920 | .2936 | .2946 |
| Jake Fraley | 97 | 28.3 | .3067 | .2993 | .3005 | .2885 | .2854 | .2853 |
| Cedric Mullins | 502 | 28.2 | .2936 | .2832 | .2844 | .2821 | .2766 | .2760 |
| Taylor Walls | 433 | 28.0 | .2760 | .2690 | .2698 | .2711 | .2677 | .2674 |

Simpson's gap (-.042 in 2026) is about seven times what the speed line explains at his speed (-.006 expected), so most of it is unexplained by
speed under this model; crediting speed moves him only .003 (main) or .000 (greedy). Whether his gap repeats (contact quality, ground-ball
profile) is the question this test cannot answer. Illustration only; he is one hitter.

## What this means
- Speed is a real but small, shrinking part of the gap. A speed term is not a fix for Simpson-type hitters; they look like cases where the gap is
  mostly something else that repeats (his 2025 gap was zero, his 2026 gap -.042: one year, a trend, or luck).
- Do not add a linear speed credit to the production blend. If revisited, fit it on rolling recent seasons (the gap-speed correlation falls from about -.3 in 2015-19 to about -.06 in 2025-26).
- The plain Statcast blend itself stays as the hitter study left it (-2.6% on Marcel, -1.7% on greedy).

## Caveats
- Single linear speed line; no age, no batted-ball profile. 2025-26 slope near zero, so the test is mostly a test of whether the old line
  generalises, and it did not.
- Tuning delta hit the grid's lower edge (0); delta < 0 was not allowed (not preregistered).
- Ka = 0 with no Savant history gives a zero gap term here; the study's code gave NaN there (never chosen there).
- 7+ cells in the table share the same 744 players; read the secondary S result as a lead, not a result.

## Blind audit
Fresh Sonnet agent, 12/5: **SOUND WITH FIXES.** Recomputed descriptive numbers, the join (no duplicates, 100% of 100+ PA rows, no season off-by-one), leakage (f and tuning use <=2023; projection speeds only t-1..t-3), the headline from test_rows.csv (+0.06%, fast fifth +1.47%, Simpson rows) and the prereg hash and commit order. Its bootstrap CIs differ from mine by up to 0.08 points (different draws), so read CIs as approximate (seed 7). Fix applied: the 2015-19 range. Notes: (1) f was fit on 2018-2023 gaps, so for tuning targets 2018-2022 it saw the target year; the tuning gain is slightly flattered, but delta = 0 and the test is clean. (2) With delta = 0 the final speed blend is just Marcel + beta x (gap - f(speed)), no separate speed term.
