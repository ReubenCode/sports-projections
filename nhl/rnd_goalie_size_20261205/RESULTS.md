# Does a goalie's height or weight help project his save %? (R&D 2026-12-06)

Owner's question: "We tested goalie age, but what about height and weight?" Owner's hypothesis (agreed going in): any
effect would matter mostly for goalies with little NHL history (rookies, backups, AHL call-ups), where goalie Marcel
mostly regresses toward league average.

**Short answer: no. Height and weight do not help, not even for goalies with little NHL history.**
- **Goalies have grown a lot, but height barely separates NHL goalies now.** The average NHL goalie went from 5'11" in
  1990-91 to 6'3" in 2025-26 (games-weighted listed heights). Inside the NHL, an extra inch goes with about
  **+.0003 save %**, and the 95% interval includes zero (-.0003 to +.0008; 1,529 goalie-seasons, 312 goalies, 2010-26).
  Weight, weight-for-height and BMI show the same: small, inside noise.
- **The owner's hypothesis does not hold.** Using height (or height + weight-for-height) as the starting point Marcel
  regresses toward made low-history goalies' projections **no better (tied)** (+0.28% and +0.09% RMSE, both intervals
  cross zero), and changed nothing for the full set (0.00%, -0.13%). Among low-history goalie-seasons the raw relation
  even leans the wrong way (-.0003 per inch, interval -.0009 to +.0004). Rookies: height added nothing beyond "rookies
  start below league average" (+0.64%, -0.09%).
- **Why it fails:** restriction of range (88% of shots are faced by goalies 6'1"-6'6"; sd of goalie height 1.9 in), so
  even the tuned effect moves a low-history goalie's projection by about **.0005** (sd), against a luck spread for
  those goalies' seasons about 25 times larger (.012). Survivor bias (a 6'0" goalie who reached the NHL had to be good at something else) and
  one stale listing per goalie (no season history exists) both push any real effect toward zero.
- **Recent AHL time: a borderline pass, and the gain is the level.** Starting goalies with recent AHL shots a bit
  below league (and partly at their translated AHL save %) passed the 12/5 rule on the full set: **-0.89%** (95% CI
  -1.78% to -0.07%), combined with size **-1.13%** (-1.97% to -0.31%). With each method's overall bias removed the
  gains shrink to -0.14% and -0.36% (intervals cross zero, exploratory), and the version with no AHL save % at all
  ("recent AHL time only") does as well before bias removal and nothing after. League save % kept falling in 2023-26,
  so any change that lowers projections looks good. It did **not** pass on the low-history subgroup it was meant for
  (-0.88%, CI -2.45% to +0.49%). Read: a level effect, not a better ranking of goalies. The pass is fragile: across 10
  bootstrap seeds the upper end of B3's interval sat within 0.1 point of zero (-0.01% to -0.11%). And a plain control
  that shifts EVERY goalie's prior by the same -.0020 (tuned on the derive seasons, no AHL information) does better:
  test RMSE .01280, -2.1% vs Marcel (exploratory, blind audit).

Research only. Nothing ships from this. **Blind-audited 12/6: PASS WITH FIXES** (`AUDIT.md`; every headline number
reproduced; wording fixes and the same-shift control applied, no graded number changed).

## How it was tested

- **Rules first.** `PREREG.md` hashed (`PREREG.sha256`, 05:04:15 UTC) and committed `f5f8bef6` (2026-12-06 00:04:18 ET)
  before any size or AHL data was fetched (first landing file written 00:04:45 ET) and before any number was computed.
  Before hashing, only the api-web field format was looked at (three ids, incl. two goalies' already-published NHL lines)
  and the stats-REST bios format (same listing in every season).
- **Baseline reproduced first:** `--reproduce` gives the 12/5 goalie Marcel derive RMSE .01169 (753 rows) and test RMSE
  **.01308** on the same 246 goalie-seasons / 215,538 shots (asserted).
- **Derive-only, then one test read.** `PREREG_ADDENDUM.md` (hashed, written after the derive-only run, before the test
  read) lists six implementation details; no rule, window, grid or pass rule changed (AHL seasons before 2010-11 cannot
  get a level and are never needed; the Part A low-history split counts pre-2010 NHL shots from api-web; the one-row-per-
  goalie fit uses goalies with 1,000+ shots; the play-by-play filter is stated in code; the rookie rule's redundant CSV
  check; the rookie bootstrap). Code, inputs and the derive-only output were committed `44fa0bfd` (00:11:05 ET); the single
  test read (`out/run_study.txt`) ran at 00:11:20 ET. `diagnostics.py` (00:11:56 ET) is exploratory, chosen after the test.
- **Data.** Season lines `~/sql_practice/nhl/nhl_goalies.csv` 2010-11..2025-26 (as 12/5). Heights, weights and every
  league-season line (incl. AHL) from api-web `player/{id}/landing` for all 317 CSV goalies: **coverage 317/317, no
  missing height or weight**; api-web NHL shots equal the CSV for 100% of 1,529 goalie-seasons. AHL regular-season rows
  2007-08..2024-25: 98.7% have shots against (18 rows / 499 games have none and are dropped; no back-out needed), so the
  AHL candidate was feasible (preregistered bar: 90%). Season history of heights: stats-REST `goalie/bios` 1990-91..
  2025-26 (561 goalies, 3,068 goalie-seasons; no 2004-05). Goals saved above expected: the 12/5 handedness study's
  play-by-play shots (2017-18..2025-26, season-scaled xG).
- **Grading (exactly 12/5).** Next-season save % RMSE weighted by target-season shots; goalie bootstrap 2,000 resamples,
  seed 7. Full-set pass = CI fully below zero and no test season more than 1% worse. **Low-history subgroup**
  (preregistered primary test of the owner's hypothesis): fewer than 2,000 NHL shots in the three prior seasons; pass =
  CI fully below zero and lower RMSE in at least 2 of 3 test seasons. Rookies are a separate set with their own baseline.
- **How the candidates work: a better prior, not a bonus.** Marcel's formula is unchanged (K 22,400 weighted shots); only
  the point it regresses toward moves: proj = league + (K x mu + sum of 5/4/3 x shots x dev) / (5/4/3-weighted shots + K).
  A starter with three 1,700-shot seasons keeps ~48% weight on his own record and moves about half as much as a goalie with
  no recent history.
  B1: mu = b x (height - last season's shot-weighted league height). B2: + c x weight-for-height (weight minus the weight
  expected for his height: 4.42 lb per inch). B3: goalies with AHL shots in the last three seasons get mu = a + t x their
  AHL save % vs NHL league (regressed by K_A AHL shots). B4 = B2 + B3. Tuned on targets 2013-14..2022-23.

## Part A. Descriptive facts

**Goalies got taller.** Games-weighted listed height of NHL goalies (stats-REST bios, regular season):

| Season | Goalies | Mean height | Mean weight | Share of games by 6'0" or shorter | By 6'4"+ |
|---|---|---|---|---|---|
| 1990-91 | 77 | 71.1 in (5'11") | 185 lb | 76% | 4% |
| 1995-96 | 78 | 71.9 | 191 | 56% | 5% |
| 2000-01 | 89 | 72.4 | 194 | 50% | 4% |
| 2005-06 | 91 | 73.1 | 197 | 32% | 6% |
| 2010-11 | 87 | 73.8 | 201 | 13% | 13% |
| 2015-16 | 92 | 74.7 | 204 | 6% | 28% |
| 2020-21 | 98 | 74.6 | 203 | 11% | 31% |
| 2025-26 | 98 | **74.9 in (6'3")** | 203 | **9%** | **40%** |

Shot-weighted, 2010-11 -> 2025-26 (CSV goalies): 73.84 -> 74.91 in, **+1.07 in (goalie-bootstrap 95% CI +0.50 to
+1.64)**; goalies 6'4"+ faced 13% of shots in 2010-11 and **39%** in 2025-26; goalies 6'2" or shorter 73% -> 39%.
Weight rose with height to about 206 lb in 2016-17..2018-19 (shot-weighted) and has eased to about 202 lb since, while height kept
rising (a leaner build or stale listings; the data cannot tell which). Every season row: `out/run_study.txt` A1.

**Restriction of range.** 312 goalies who played 2010-11..2025-26: height mean 74.4 in, sd **1.9 in**, 5th-95th
percentile 71-78 in (min 70, max 79); **84% of goalies and 88% of shots faced are 6'1"-6'6"**. Weight mean 199 lb, sd 15,
5th-95th 176-223. Height and weight correlate 0.55.

**Raw relation to save % (goalie-seasons 2010-11..2025-26, save % minus that season's league, weighted by shots):**

| Height | Goalies | Goalie-seasons | Shots | Save % vs league [95% CI] |
|---|---|---|---|---|
| 6'1" or shorter | 104 | 460 | 316,341 | -.0003 [-.0023, +.0012] |
| 6'2" | 73 | 384 | 300,167 | -.0008 [-.0025, +.0005] |
| 6'3" | 55 | 279 | 207,941 | -.0006 [-.0032, +.0015] |
| 6'4" | 35 | 182 | 159,225 | +.0028 [-.0005, +.0053] |
| 6'5" | 25 | 126 | 94,687 | -.0002 [-.0045, +.0024] |
| 6'6"+ | 20 | 98 | 73,853 | +.0008 [-.0040, +.0042] |

| Fit (save % per unit) | Goalie-seasons (goalies) | Slope [95% CI] |
|---|---|---|
| Height, per inch | 1,529 (312) | **+.00025 [-.00027, +.00078]** |
| Weight, per 10 lb | 1,529 (312) | +.00039 [-.00018, +.00102] |
| Weight-for-height, per 10 lb | 1,529 (312) | +.00033 [-.00028, +.00105] |
| BMI, per unit | 1,529 (312) | +.00020 [-.00027, +.00075] |
| Height + weight-for-height together | 1,529 (312) | +.00025 / +.00032 per 10 lb (both CIs cross 0) |
| Height, 1,000+ shot seasons | 513 (124) | +.00037 [-.00023, +.00095] |
| Height, **low-history** (< 2,000 prior-3 NHL shots, rookies incl.) | 858 (277) | **-.00026 [-.00089, +.00041]** |
| Height, established (>= 2,000) | 671 (137) | +.00059 [-.00007, +.00127] |
| Height, one row per goalie (1,000+ shots, unweighted) | 168 | +.00042 [-.00024, +.00110] |
| Height on goals saved above expected per shot (play-by-play 2017-26) | 897 (221) | +.00009 [-.00060, +.00080] |

Every interval includes zero. The largest point estimate (+.0004 per inch) would be about +.002 between a 6'1" and a
6'6" goalie, smaller than one season's luck for a starter (~.008). Against shot quality (goals saved above expected),
height shows nothing (+.0001 per inch). The low-history estimate leans negative, the established one positive: the
opposite of the owner's hypothesis, though neither is distinguishable from zero.

**Stale listings.** Each NHL API holds one height and weight per player: **0 of 561 goalies** have a different listing in
any of the 35 seasons of the stats-REST bios. 39% of listed weights are multiples of 5 and 19% multiples of 10 (about
20% and 10% if exact), so weights are rounded. The youngest birth cohort (2000-04, 40 goalies) is listed lightest
(198 lb vs 201-203 for 1990-99), consistent with draft-day weights that were never updated, or a leaner type.
Survivor bias is not testable here: only goalies who reached the NHL are in the data.

## Part B. Projection (test 2023-24..2025-26, read once)

Tuned on 2013-14..2022-23 (753 goalie-seasons; 348 low-history). Tuned values: B1 b = +.0003 per inch; B2 b = +.0003,
c = +.0002 per 10 lb; B3 a = -.0020, t = 0.70, K_A = 20,000 weighted AHL shots; B3 (AHL time only) a = -.0015;
B4 b = +.0002, c = +.0002, a = -.0020, t = 0.65, K_A = 20,000. Derive RMSE: Marcel .01169, B1 .01169, B2 .01168,
B3 .01163, B4 .01163 (low-history: .01341, .01342, .01343, .01326, .01329). The size candidates were already a tie in
the tuning seasons, and slightly worse for low-history goalies.

**Full set (246 goalie-seasons, 215,538 shots):**

"Bias" = projected minus actual on average (+.0034 = Marcel's projections were about .0034 too high).

| Method | RMSE | Change vs Marcel [95% CI] | By season 23-24 / 24-25 / 25-26 | Bias | RMSE, bias removed | Verdict |
|---|---|---|---|---|---|---|
| Luck floor | .01014 | | | | | |
| **Marcel** | **.01308** | | | +.0034 | .01264 | baseline |
| B1 height prior | .01308 | -0.00% [-0.31, +0.30] | -0.21 / -0.04 / +0.17 | +.0034 | .01263 | FAIL (no clear gain) |
| B2 height + weight-for-height | .01306 | -0.13% [-0.49, +0.23] | -0.41 / -0.16 / +0.09 | +.0034 | .01261 | FAIL (no clear gain) |
| B3 AHL prior | .01296 | **-0.89% [-1.78, -0.07]** | -0.49 / -1.82 / -0.29 | +.0030 | .01262 | borderline PASS (the gain is the level) |
| B3 AHL time only (t = 0; secondary) | .01296 | -0.94% [-1.65, -0.23] | -0.38 / -1.44 / -0.85 | +.0028 | .01265 | reference |
| B4 size + AHL | .01293 | **-1.13% [-1.97, -0.31]** | -0.94 / -2.06 / -0.37 | +.0030 | .01259 | borderline PASS (the gain is the level) |

**Low-history subgroup, the owner's hypothesis (105 goalie-seasons, 63 goalies, 61,653 shots; luck floor .01238):**

| Method | RMSE | Change vs Marcel [95% CI] | By season | RMSE, bias removed | Verdict |
|---|---|---|---|---|---|
| **Marcel** | **.01653** | | | .01622 | baseline |
| B1 height prior | .01658 | +0.28% [-0.28, +0.84] | -0.25 / +0.61 / +0.36 | .01625 | FAIL (worse or tied) |
| B2 height + weight-for-height | .01655 | +0.09% [-0.62, +0.77] | -0.67 / +0.52 / +0.30 | .01622 | FAIL (worse or tied) |
| B3 AHL prior | .01639 | -0.88% [-2.45, +0.49] | +0.39 / -2.32 / -0.22 | .01618 | FAIL (no clear gain) |
| B3 AHL time only (secondary) | .01637 | -0.98% [-2.12, +0.37] | +0.37 / -1.76 / -1.34 | .01624 | reference |
| B4 size + AHL | .01636 | -1.04% [-2.55, +0.22] | -0.36 / -2.13 / -0.25 | .01616 | FAIL (no clear gain) |

**Owner's hypothesis: not supported** (preregistered: a size candidate must pass in the low-history subgroup with a
full-set change <= 0; both size candidates are worse or tied there).

Established goalies (141 rows, no pass rule): B1 -0.24% [-0.62, +0.14], B2 -0.32% [-0.77, +0.15], B3 -0.90%
[-1.88, +0.03], B4 -1.20% [-2.19, -0.26]. 1,000+ target shots (104 rows): Marcel .00991, B1 .00988, B2 .00987,
B3 .00984, B4 .00980. How far each moves projections (shot-weighted sd of the shift, low-history / established):
B1 .00045 / .00028, B2 .00051 / .00034, B3 .00158 / .00069, B4 .00139 / .00069.

**Per season, RMSE:**

| Season | Group | Rows | Marcel | B1 | B2 | B3 | B3 AHL time only | B4 |
|---|---|---|---|---|---|---|---|---|
| 2023-24 | All | 83 | .01114 | .01112 | .01110 | .01109 | .01110 | .01104 |
| | Low-history | 39 | .01393 | .01390 | .01384 | .01398 | .01398 | .01388 |
| 2024-25 | All | 80 | .01383 | .01382 | .01380 | .01357 | .01363 | .01354 |
| | Low-history | 33 | .01954 | .01966 | .01965 | .01909 | .01920 | .01913 |
| 2025-26 | All | 83 | .01425 | .01427 | .01426 | .01420 | .01412 | .01419 |
| | Low-history | 33 | .01679 | .01685 | .01684 | .01675 | .01656 | .01675 |

**Rookie set (separate set: first NHL season, no earlier NHL games; 158 derive rookies, 35 test rookies with 5,066
shots, only 6 with 300+ shots, 27 with recent AHL shots):**

| Method | RMSE | Change [95% CI] | By season | Verdict |
|---|---|---|---|---|
| R0 league average (Marcel with no history) | .02958 | | | baseline (bias +.0126) |
| R-level: league - .0035 (rookies as a group) | .02827 | -4.44% vs R0 [-7.26, -1.43] | -6.03 / -5.14 / -0.05 | reference |
| R1 + height (b +.0004/in) | .02845 | +0.64% vs R-level [-0.39, +1.58] | +1.92 / -0.39 / +0.70 | FAIL (worse or tied) |
| R2 + height + weight-for-height | .02824 | -0.09% vs R-level [-1.38, +1.08] | +1.09 / -0.93 / -0.28 | FAIL (no clear gain) |
| R3 + AHL | .02881 | +1.92% vs R-level [-0.69, +6.13] | -0.65 / +3.57 / +2.57 | FAIL (worse or tied) |

What works for rookies is the plain fact that they start below league average (~.0035 in 2013-23; the 2023-26 rookies
were lower still, bias +.009 after the shift). Height and AHL save % add nothing. 35 rookies is a small test.

## What helped, what didn't, why

- **Height and weight: no help anywhere.** The tuning seasons already found them nearly worthless (b = +.0003 per inch;
  derive RMSE tied), and the test agrees: full set 0.00% / -0.13%, low-history +0.28% / +0.09%, rookies +0.64% / -0.09%.
  Three reasons, in order of size: (1) the effect inside the NHL is small or zero (Part A); (2) restriction of range
  (sd 1.9 in) means even a real per-inch effect barely moves anyone; (3) whatever height buys may already be priced in
  by selection: the short goalies who made the NHL were selected for other strengths.
- **Why low-history goalies were not helped.** In low-history test rows, Marcel overprojected short (6'1" or less,
  -.0026), middle (6'2"-6'3", -.0038) and tall (6'4"+, -.0029) goalies about equally (exploratory, `diagnostics.py`), so
  there was no height pattern for the prior to catch. Their misses are mostly luck (luck floor .01238 of RMSE .01653) and
  the falling league level.
- **AHL prior: a level effect.** In the tuning seasons, low-history goalies with recent AHL time came in .0017 below
  Marcel while the few (29) without recent AHL time were +.0006 above (exploratory), so the prior learned "start recent
  AHL goalies .002 lower". In 2023-26 every group came in below Marcel (league save % kept falling; Marcel's projections were
  about .0034 too high on average), and recent-AHL goalies did no worse than others (-.0030 / -.0042 vs -.0031 / -.0060 without; exploratory). The
  pass comes from lowering about half of the projections (51% of rows, 42% of shots; B4 73%) in a falling league. With bias removed: B3 -0.14% [-0.96, +0.65],
  B4 -0.36% [-1.15, +0.40], AHL time only +0.09% (exploratory). By the preregistered label rule (bias-removed RMSE lower
  than Marcel's) B3 and B4 are not "level only" (.01262 and .01259 vs .01264), but the bias-removed gains are within
  noise. Like era trend and aging on 12/5, this is not a better ranking of goalies.
- **AHL save % itself:** tuning gave it real weight (t = 0.70, heavily regressed: K_A 20,000 weighted AHL shots, so one
  1,000-shot AHL season counts 20%); the "AHL time only" version tested as well before bias removal. The AHL save %
  part was not separately tested for significance; the comparison does not show it adding much.

## Honest limits

- **One listing per goalie.** Heights and weights are current (active) or final (retired) listings, not per-season;
  weights are rounded and probably stale for many goalies. A goalie listed at 185 lb at 20 may play at 200.
- **Survivor bias.** Only NHL goalies are in the data, so the result means "among NHL goalies, size does not separate
  them", not "size does not matter for goaltending". Goalies getting almost four inches taller since 1990 says teams believe
  it matters at the selection stage.
- **Small samples where the hypothesis lives.** 105 low-history test rows (63 goalies) and 35 rookies; their RMSE is
  mostly luck. The intervals rule out a large effect, not a small one.
- **Season swings are not in the CIs.** The bootstrap resamples goalies only. The AHL pass rests on the 2023-26 league
  decline continuing.
- **AHL level.** No AHL league totals in api-web; AHL save % is measured against the same season's NHL league, and the
  AHL sample is only goalies who reached the NHL. ECHL, European and NCAA numbers were not used.
- About 11 pass/fail tests, no multiple-comparison correction.

## Public facts (plain English, with n)

1. "The average NHL goalie is almost four inches taller than in 1990-91: 5'11" then, 6'3" in 2025-26. Goalies 6'0" or
   shorter played 76% of games in 1990-91 and 9% in 2025-26." (Games-weighted listed heights, 561 goalies, 3,068
   goalie-seasons; each goalie's current or final listing.)
2. "Goalies 6'4" or taller faced 13% of NHL shots in 2010-11 and 39% in 2025-26." (CSV goalie-seasons, shots against.)
3. "Inside today's NHL, height barely tells you anything about save %: about +.0003 per inch, statistically
   indistinguishable from zero. 88% of shots are faced by goalies between 6'1" and 6'6"." (1,529 goalie-seasons, 312
   goalies, 2010-11 to 2025-26.)

## Reproduce

```
cd nhl/rnd_goalie_size_20261205
~/MLB2026_venv311/bin/python fetch_landing.py > out/fetch_landing.txt        # api-web landing + stats-REST bios (cache/ git-ignored)
~/MLB2026_venv311/bin/python run_study.py --reproduce > out/reproduce.txt    # 12/5 Marcel, asserts .01308
~/MLB2026_venv311/bin/python run_study.py --derive-only > out/derive_only.txt
~/MLB2026_venv311/bin/python run_study.py > out/run_study.txt                # the single test read + Part A through 2025-26
~/MLB2026_venv311/bin/python diagnostics.py > out/diagnostics.txt            # exploratory, chosen after the test
```
Inputs committed: `inputs/goalie_bio.csv`, `inputs/goalie_league_seasons.csv`, `inputs/bios_by_season.csv`. Part A's
goals-saved-above-expected line reads `nhl/rnd_goalie_handedness_20261205/out/shots.pkl` in the main checkout
(regenerate with that study's `build_shots.py`). Per-row outputs `out/test_rows.csv`, `out/rookie_rows.csv` are
git-ignored and regenerated; grades `out/test_grades.csv`, verdicts `out/test_verdicts.csv`, `out/rookie_verdicts.csv`.
