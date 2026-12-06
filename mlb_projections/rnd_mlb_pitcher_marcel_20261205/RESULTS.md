# MLB pitcher Marcel, and five ways to beat it (R&D 2026-12-05)

Pitcher companion to the hitter study (`../rnd_mlb_marcel_statcast_20261205/`). Answer key for the author's MLB projections
plan; he will rebuild it himself. Research only; nothing ships.

**Short answer**
- **Tango's pitcher Marcel crushes the naive baselines.** On 2024-2026 its ERA error is **53% lower than "last season's ERA"**
  and **36% lower than a plain 3-year ERA**. Same story for FIP (-43% / -32%), K% (-23% / -15%), BB%, HR% and BABIP. All
  intervals are well clear of zero.
- **The combined model beats Marcel on ERA by 2.0%** [95% CI 1.1-2.9%], every test season (-1.7 / -2.4 / -1.9%). That is
  small, and it should be: a pitcher's ERA is mostly luck, and ERA RMSE stays near 1.46 runs whatever you do.
- **Two ideas carry it, both about not trusting ERA:**
  - **(b) Project ERA from the components (FIP), not from past ERA:** -1.4% [-2.1, -0.7]. Tuning chose full weight on FIP.
  - **(c) Statcast xwOBA-allowed gap:** -1.4% [-2.1, -0.7]. In exploratory splits (not preregistered) it helps
    starters (-2.8%) and pitchers with long records (-4.1% for 600+ weighted IP, 283 rows) more than relievers.
- **Per-component regression passes, barely:** ERA -0.4% [-0.7, -0.04], K% -1.7%. Tuning kept **K% at 100 weighted IP**
  of league average (Marcel uses 268) and pushed HR and ER to 600. That is the lesson in numbers: **K% sticks, HR and
  BABIP don't.** As built, it makes BABIP worse (+2.8%), a side effect of the per-out setup (section 4).
- **Two fail.** Fitted aging (+0.2% on ERA, worse; tuning switched it off for every component). Starter/reliever regression
  targets: tuning chose rho = 0 (no change at all).

Research only. **Blind-audited 12/5: SOUND WITH FIXES** (details at the end).

## How it was tested

- Rules written and hashed first: `PREREG.md` / `PREREG.sha256` (commit `84b6b165`, 19:14 UTC). Code committed (`a4143ebd`) before the single
  test run; the tuning-only output (`out/derive_only.txt`) was written before that commit but `out/` is git-ignored, so it
  was force-added later (the auditor confirmed from file times and an identical tuning section in `out/run_study.txt`). No amendment was needed.
- **Data:** `mlb_projections/fetch_pitching.py` -> `~/sql_practice/mlb/mlb_pitching.csv` (MLB Stats API, 2015-2026, one row per
  pitcher-season, traded pitchers combined, 9,836 rows) and `savant_expected_pitching.csv` (Savant xwOBA/xERA allowed).
  Innings come from the API's `outs`; the "5.1 = 5 1/3" string parses to the same outs on every row (0 mismatches).
  **Sanity:** league BF, HR, SO and R match `mlb_hitting.csv` exactly in every season (e.g. 2019: 186,517 BF, 6,776 HR);
  league ERA 2015 3.96, 2019 4.51, 2022 3.97, 2026 4.18; Skenes 2025 = 187.2 IP, 216 K, 41 ER (1.97 ERA).
- **Pitchers only** (primary position P or TWP). Position players pitching in blowouts are removed, as Tango did.
- **Tango's pitcher Marcel**, from `tangotiger.net/archives/stud0346.shtml` (comment #28: "Weights are 3/2/1", "used IP
  instead of PA. Change '200' to 25 for relievers and 60 for starters (or something in between ... based on GS/G)";
  "The ERA column is a 50/50 split between the mER column and bsrER") plus numbers backed out of his **published 2012 pitcher
  Marcels** (`tango_check.py`, 893-894 pitchers matched by name to 2009-2011 Stats API lines):
  - **Regression = 268 IP of league average, in 3/2/1-weighted IP.** His reliability column = wIP / (wIP + K) implies a
    median K of 266.8 (IQR 263-270); with 268, 92% of his reliabilities match exactly and 99.9% within .01. (The post itself
    never gives the pitcher number; read it as 2 x 134 IP.)
  - **IP forecast** 0.5 IP1 + 0.1 IP2 + 25 to 60 by GS/G: mine vs his differ by 0.6 IP on average (corr .999).
  - **Age step in the "good" direction:** strikeouts x (1 + .006 a year under 29 / -.003 over), walks, homers, hits and runs
    divided by it. His strikeout rates match mine at every age (his/mine 1.00 for <=25 and >=34).
  - His walk, HR and ER rates sit 2-4% below mine (a bit more for older pitchers). Most likely his step 6, "rebaseline to last
    year's league", which I did not reproduce (the hitter study didn't either). Correlations with his numbers: SO .99, H .99,
    BB .98, ER .96, HR .95.
  - ERA = 50% Marcel'd ER rate + 50% BaseRuns component ERA (his bsrER formula isn't published; standard BaseRuns used).
- **Graded:** pitchers with >= 1 BF in the target season and >= 1 MLB BF in the three before. ERA and FIP weighted by
  target-season IP, rates by BF (BABIP by balls in play). FIP uses one fixed constant (3.169 = 2015-23 league ERA - raw FIP).
  Test: 2024, 2025, **2026 (main)**, each from earlier seasons only: 1,960 pitcher-seasons, 960 pitchers, 115,600 IP.
- **Tuning seasons 2018-2023 targets only.** Pass rule: pooled 2024-26 ERA RMSE change with a player-bootstrap 95% CI entirely
  below zero (2,000 resamples, seed 7) and no test season more than 1% worse.

## 1. Marcel vs naive baselines (test seasons)

| Stat | Marcel RMSE | Last season | 3-yr unweighted | Marcel vs last [95% CI] | Marcel vs 3-yr [95% CI] |
|---|---|---|---|---|---|
| **ERA** (IP-wtd) | **1.485** | 3.129 | 2.305 | **-52.5%** [-64.7, -38.2] | **-35.6%** [-43.5, -27.1] |
| FIP | **0.977** | 1.723 | 1.430 | -43.3% [-50.4, -34.9] | -31.7% [-40.9, -21.8] |
| K% | **.0415** | .0539 | .0490 | -23.0% [-26.4, -19.1] | -15.3% [-18.4, -12.0] |
| BB% | **.0241** | .0361 | .0300 | -33.2% [-37.4, -28.6] | -19.8% [-24.0, -15.7] |
| HR% | **.0125** | .0189 | .0160 | -33.9% [-37.5, -30.2] | -21.6% [-25.1, -18.3] |
| BABIP | **.0404** | .0645 | .0539 | -37.3% [-40.3, -34.4] | -25.0% [-28.1, -22.0] |

Marcel wins every season and every stat. Its ERA bias is small (-0.03 pooled; +0.09 / -0.08 / -0.10 by season).

**Why the gap is bigger than for hitters (-29% wOBA):** pitcher lines are smaller samples (a reliever's 60 IP is ~250 BF,
under half a hitter's season), and ERA and BABIP are much noisier than wOBA, so regressing to the league average matters more.
Year-to-year r for pitchers with 400+ BF in back-to-back seasons (<=2023, n 557): **K% .75, BB% .56, ERA .28, HR% .22,
BABIP .21.** The BF of league average you would add to a single season to get the right shrinkage: K% 224, BB% 518, ERA
1,735, HR% 2,351, BABIP 2,466. That is the pitcher version of the phase-1 lesson.

## 2. Each idea vs Marcel (test seasons pooled)

RMSE change vs Marcel, negative = better. By season = 2024 / 2025 / 2026. "No bias" = after removing each method's own
average error within each season.

| Idea (tuned settings) | Stat | Tuning (2018-23) | **Test change [95% CI]** | By season | No bias | Verdict |
|---|---|---|---|---|---|---|
| a. Per-component regression (K in weighted IP: SO 100, BB 150, HR 600, ER 600, H 268, BF/out 600) | **ERA** | -0.30% | **-0.37%** [-0.68, -0.04] | -0.6 / -0.2 / -0.4 | -0.3% | **PASS (marginal)** |
| | FIP | -0.94% | -0.56% [-1.02, -0.08] | -0.4 / -0.7 / -0.6 | -0.6% | pass |
| | K% | -3.40% | -1.71% [-2.87, -0.51] | -2.0 / -1.3 / -1.9 | -2.1% | pass |
| | HR% | -0.71% | -0.39% [-0.97, +0.16] | | | no clear gain |
| | BABIP | +2.61% | +2.79% [+2.14, +3.47] | | | worse |
| b. ERA from components (pure FIP, lam 1.0) | **ERA** | -1.43% | **-1.37%** [-2.08, -0.67] | -1.5 / -1.3 / -1.3 | -1.3% | **PASS** |
| c. Statcast xwOBA gap (beta 28, K_a 1,000 PA) | **ERA** | -1.14% | **-1.36%** [-2.06, -0.69] | -0.6 / -1.6 / -1.7 | -1.3% | **PASS** |
| d. Fitted aging (tuned lam 0 everywhere = no age step) | **ERA** | +0.00% | +0.15% [-0.08, +0.39] | +0.4 / -0.2 / +0.2 | +0.2% | FAIL (worse or tied) |
| | K% | +0.35% | +0.75% [+0.25, +1.25] | | | worse |
| e. Starter/reliever regression target (tuned rho 0) | **ERA** | 0.00% | 0.00% | | | FAIL (tuning chose no change) |
| **Combined (greedy)** | **ERA** | -2.04% | **-2.00%** [-2.94, -1.08] | -1.7 / -2.4 / -1.9 | -1.9% | **PASS** |
| | FIP | -0.87% | -0.45% [-1.01, +0.12] | +0.2 / -1.1 / -0.4 | -0.2% | no clear gain |
| | K% | -3.25% | **-2.06%** [-3.12, -0.93] | -2.5 / -1.9 / -1.8 | -1.6% | pass |
| | BB% | -1.47% | -0.34% [-1.18, +0.55] | | | no clear gain |
| | HR% | -0.81% | -0.51% [-1.10, +0.07] | | | no clear gain |
| | BABIP | +2.43% | +2.55% [+1.74, +3.40] | | | worse |

b and c touch only ERA. 5 single ideas + 1 combined = 6 primary tests, ~30 secondary cells, no multiple-comparison correction.
Tuning and test agree closely for every idea, which is the best sign the tuning did not overfit.

### Full grades, ERA (test pooled, IP-weighted)

| Method | MAE | RMSE | Bias | Correlation | RMSE, no bias |
|---|---|---|---|---|---|
| Last season | 1.553 | 3.129 | +0.205 | .083 | 3.120 |
| 3-yr unweighted | 1.311 | 2.305 | +0.093 | .111 | 2.302 |
| **Marcel** | .987 | 1.485 | -0.031 | .212 | 1.483 |
| a. Per-component K | .984 | 1.480 | -0.015 | .208 | 1.478 |
| b. ERA from FIP | .966 | 1.465 | -0.047 | .250 | 1.463 |
| c. Statcast | .974 | 1.465 | +0.033 | .249 | 1.463 |
| d. Fitted aging | .994 | 1.488 | -0.017 | .209 | 1.485 |
| **Combined** | .967 | **1.456** | +0.001 | **.271** | **1.454** |

A correlation of .27 between projected and actual ERA is what ERA allows: most of a season's ERA is not predictable from the
three before it. FIP is easier (Marcel corr .36). Every other stat: `out/run_study.txt`; verdicts: `out/test_verdicts.csv`.

### What the combined model is

Greedy forward selection on tuning ERA (preregistered this time, learned from the hitter study): **b** (ERA = projected FIP)
-> **a** (per-component K) -> **c** (Statcast, re-tuned to beta 16, K_a 4,000: half the weight once ERA already comes from
FIP) -> **d** (lam .25 on strikeouts only) -> **e** (rho .25). The last two each moved tuning ERA by under 0.05%; they are in
the model only because the rule says "any gain". So in practice: **ERA = Marcel's FIP with K%-friendly regression, nudged
by the Statcast gap.**

## 3. Where the gain comes from (exploratory, splits on prior history)

ERA RMSE change vs Marcel [95% CI]:

| Group | Rows | Marcel ERA RMSE | b. FIP | c. Statcast | Combined |
|---|---|---|---|---|---|
| Prior starters (GS/G >= .5) | 703 | 1.21 | -2.4% [-3.8, -1.0] | -2.8% [-4.2, -1.4] | **-3.5%** [-5.5, -1.6] |
| Prior relievers | 1,257 | 1.78 | -0.7% [-1.4, 0.0] | -0.5% [-1.1, +0.2] | -1.1% [-2.0, -0.2] |
| Light history (<200 weighted IP) | 834 | 1.97 | -1.0% | -1.3% | -1.9% [-3.1, -0.8] |
| Middle (200-600) | 843 | 1.44 | -1.6% | -0.5% | -1.5% [-3.1, +0.1] |
| Heavy (600+, about two full seasons as a starter) | 283 | 1.00 | -1.9% [-4.1, +0.5] | **-4.1%** [-6.5, -1.5] | **-3.8%** [-6.7, -0.7] |
| Target IP >= 100 (picked on the outcome) | 369 | 0.88 | -3.2% | -3.0% | -3.5% [-7.1, +0.2] |

- **The gain is in starters and long track records.** For relievers it is about 1%: their ERAs are so noisy that nothing beats
  "regress hard to the league".
- **Statcast does the most for established pitchers** (-4.1% for 600+ weighted IP): with lots of batted balls, the gap between
  xwOBA and wOBA allowed looks more like defence and sequencing luck than pitcher skill (a reading, not tested here).
- Fitted aging hurt FIP for heavy-history pitchers (+1.7%) and 100+ IP pitchers (+2.2%).

**IP forecast (Marcel's 0.5 / 0.1 / +25-60):** for pitchers who did pitch the next year, Marcel and "same IP as last season"
tie (MAE 31 vs 32 IP). For 100+ IP pitchers Marcel is a bit better (MAE 50-58 vs 53-59) but **+31 to +33 IP too high on average**
(injuries). Counting every projected pitcher (about 45% of them throw no MLB pitch the next year), **"same IP as last season"
beats Marcel** (MAE 21.5-23.2 vs 34.5-34.7) and Marcel is +24 IP high: its +25-60 IP floor goes to pitchers who never return.
Playing time was not a test candidate.

## 4. What helped, what didn't, why

**ERA from FIP (b).** Tuning chose the top of the grid: pure FIP, no weight on past ERA at all. Past ERA (even regressed)
adds nothing that strikeouts, walks and homers don't already carry; the rest is defence, sequencing and BABIP luck. Tango
himself (comment #34): "The best way would be some combination of past ERA, component ERA, DIPS/FIP". The data says: all FIP.
The BaseRuns component ERA did not help (it carries the hit totals, which include BABIP luck).

**Statcast (c).** Savant's xwOBA-allowed vs wOBA-allowed gap, shrunk toward zero with 1,000 weighted PA, at about 28 ERA
runs per wOBA point. A pitcher whose xwOBA ran higher than his wOBA was helped by his fielders or luck, and his ERA goes up.
Savant's xERA itself was not used: it has absurd values on tiny samples (up to 7,985).

**Per-component regression (a).** Strikeouts need far less regression than Marcel's 268 IP (100), walks a bit less (150), home
runs and earned runs far more (600). Per-component K won K% (-1.7%) and nudged ERA and FIP; but it made BABIP and hits per BF
worse, because components are per out and the BF-per-out denominator got K 600 while hits kept 268. A per-BF version would
avoid that (not tested; would need a new preregistration).

**Fitted aging (d), failed.** The delta-method curves have a strong one-way drift: ER per out rises 89% from age 21 to 37
(log +0.64), HR about 100%. Most of that is regression to the mean and survivor bias: a pitcher keeps his job after a lucky season, then his
next season is worse at every age. Tuning set lam = 0 (no aging) for every component; even that is slightly worse than
Tango's gentle step (+0.15%), so Tango's step is worth keeping.

**Role (e), no change.** League rates do differ by role (2023 K%: starters 22.1%, relievers 23.7%), but Marcel's regression
target is already the player's own 3/2/1 x outs-weighted league average, and the role-mixed target moved tuning ERA by less
than 0.01%. Tuning chose rho = 0.

## 5. Rays 2027 (illustration, from <=2026; `out/rays_2027.csv`, `rays_2027.py`)

2026 Tampa Bay pitchers with 15+ Rays IP (team splits from the Stats API, `rays_2026_pitchers.csv`). 2026 columns are the
full season (traded pitchers: both teams). Marcel vs the combined model. "40-man" = on the Rays 40-man roster in the Stats
API today (12/5/2026, `rays_40man_20261205.csv`); "no" does not mean gone (free agents can re-sign).

| Pitcher | Age 2027 | 2026: IP / ERA / FIP / K% | Marcel IP | ERA Marcel / combined | FIP Marcel / combined | K% Marcel / combined | 40-man |
|---|---|---|---|---|---|---|---|
| Nick Martinez | 36 | 180.0 / 3.10 / 4.03 / 15.1 | 154 | 3.81 / 4.17 | 4.14 / 4.13 | 17.4 / 16.4 | no |
| Drew Rasmussen | 31 | 172.0 / 2.67 / 2.88 / 26.0 | 156 | 3.01 / 3.66 | 3.46 / 3.49 | 23.9 / 23.5 | yes |
| Ian Seymour | 28 | 132.2 / 4.21 / 4.16 / 28.7 | 108 | 4.03 / 3.81 | 4.01 / 3.84 | 26.3 / 26.9 | yes |
| Shane McClanahan | 30 | 118.0 / 3.36 / 3.57 / 21.8 | 119 | 3.62 / 4.17 | 3.87 / 3.98 | 21.9 / 21.5 | yes |
| Griffin Jax | 32 | 112.1 / 3.53 / 3.83 / 25.3 | 93 | 3.73 / 3.59 | 3.62 / 3.53 | 26.4 / 27.1 | yes |
| Steven Matz | 36 | 80.1 / 5.49 / 5.09 / 17.8 | 80 | 4.40 / 4.43 | 4.49 / 4.39 | 19.4 / 18.4 | yes |
| Kevin Kelly | 29 | 73.2 / 2.44 / 3.09 / 22.6 | 66 | 3.60 / 3.98 | 3.89 / 3.86 | 22.2 / 21.3 | yes |
| Bryan Baker | 32 | 62.1 / 1.44 / 3.14 / 25.8 | 63 | 3.44 / 3.87 | 3.85 / 3.77 | 24.9 / 25.2 | yes |
| Casey Legumina (2TM) | 30 | 71.2 / 3.77 / 4.03 / 18.0 | 68 | 4.34 / 4.21 | 4.21 / 4.26 | 21.0 / 20.7 | yes |
| Cole Sulser | 37 | 56.1 / 4.31 / 3.70 / 23.7 | 57 | 4.07 / 3.97 | 4.00 / 3.93 | 22.4 / 22.7 | no |
| Freddy Peralta (2TM) | 31 | 169.0 / 4.42 / 4.35 / 21.4 | 162 | 3.88 / 4.08 | 4.14 / 4.11 | 24.0 / 24.1 | no |
| Jesse Scholtens | 33 | 47.2 / 4.34 / 6.02 / 17.7 | 55 | 4.51 / 4.56 | 4.84 / 4.58 | 20.8 / 20.4 | no |
| Garrett Cleavinger | 33 | 41.1 / 4.79 / 4.19 / 29.8 | 52 | 3.97 / 3.94 | 4.11 / 3.93 | 26.4 / 28.1 | yes |
| Cam Booser | 35 | 41.0 / 1.98 / 3.00 / 29.6 | 49 | 3.82 / 4.02 | 4.21 / 4.00 | 23.9 / 24.4 | yes |
| Mason Englert | 27 | 39.1 / 5.95 / 6.30 / 21.2 | 52 | 4.58 / 4.25 | 4.48 / 4.26 | 22.3 / 22.1 | yes |
| Hunter Bigge | 29 | 19.1 / 6.98 / 4.57 / 16.5 | 37 | 4.22 / 4.51 | 4.35 / 4.47 | 21.7 / 21.1 | no |
| Chris Roycroft (3TM) | 30 | 38.1 / 6.57 / 6.93 / 15.3 | 46 | 5.15 / 4.86 | 4.93 / 4.94 | 19.5 / 19.0 | no |
| Joe Boyle | 27 | 19.0 / 5.21 / 3.06 / 25.9 | 65 | 4.28 / 4.24 | 4.04 / 4.22 | 24.1 / 24.8 | yes |
| Craig Kimbrel (3TM) | 39 | 46.0 / 4.50 / 4.19 / 20.4 | 49 | 4.35 / 4.29 | 4.34 / 4.27 | 22.7 / 23.7 | no |
| Tyler Wells (2TM) | 32 | 72.0 / 2.38 / 3.45 / 26.0 | 67 | 3.47 / 3.92 | 3.96 / 3.86 | 23.3 / 23.1 | yes |
| Yoendrys Gómez (2TM) | 27 | 67.0 / 4.30 / 4.47 / 21.9 | 68 | 4.34 / 4.70 | 4.49 / 4.59 | 22.0 / 21.9 | no |

(IP in baseball notation: 132.2 = 132 2/3. FIP here uses one fixed constant, 3.169, so it reads a little off FanGraphs' season FIP. The remaining 2026 Rays pitchers,
under 15 Rays IP, are in the CSV.)

- **Rasmussen (2.67 ERA):** Marcel 3.01, combined 3.66. Marcel keeps half of his ERA history; the combined model ignores ERA
  and starts from his projected FIP (3.49), then adds Statcast: his xwOBA allowed ran .024 above his wOBA allowed over
  2024-26, so his fielders and luck helped. Same pattern for **Baker** (1.44 ERA on a 3.14 FIP) and **Booser** (1.98 on 3.00).
- **McClanahan:** Marcel 3.62, combined 4.17. Largest Statcast gap on the staff (+.045: hit harder than his results).
- **Seymour (4.21 ERA, 28.7 K%):** the other direction. The combined model likes his strikeouts (K% regressed less:
  26.9% vs Marcel 26.3%), so ERA 3.81 vs Marcel's 4.03.
- **Martinez (36):** 3.10 ERA on a 4.03 FIP with a 15% K rate. Combined 4.17. He is not on the 40-man today.

## Caveats

- **ERA is mostly noise**, so the 2% RMSE gain is small in runs (negative in every test season; the pooled interval excludes zero; no per-season intervals):
  1.485 -> 1.456 IP-weighted. For FIP the combined model is not clearly better (-0.45%, interval crosses zero).
- **Tango match is close, not exact.** SO rates, reliabilities and IP forecasts match his 2012 file; walk/HR/ER rates sit 2-4%
  lower in his (probably his unreproduced step 6 rebaseline). His bsrER formula is unpublished (standard BaseRuns used).
- **One all-MLB league average.** Tango's 2004 pitchers used "last league pitched in" (AL/NL ERA gap ~.2-.3 before the
  universal DH). Not reproduced; it only matters for 2015-2021 history seasons.
- **Savant's x-stats are today's formula**, fit on league-wide batted balls that may include later seasons (a league mapping,
  not player outcomes): a small leak in Statcast's favour. 2015 Statcast missed some batted balls.
- **Fitted aging curves** use seasons <= 2023 (overlapping the tuning targets); survivor bias not corrected.
- **The player bootstrap covers player-to-player noise**, not season-to-season swings (only 3 test seasons).
- **Graded = pitchers with MLB history in the prior three seasons.** Rookies are not projected (no minor-league pitching data yet).
- **No park or defence adjustment** (Marcel has none; the Rays' defence and park are in their pitchers' ERAs).

## Blind audit (12/5, fresh agent, own code from the CSVs): SOUND WITH FIXES

- **Recomputed independently and matched:** 1,960 graded rows; Marcel ERA RMSE 1.4854, last 3.1292, 3-yr 2.3053; Marcel vs
  last/3-yr on ERA, FIP, K%, BB%, HR% (all within 0.1 pt); FIP constant 3.1692; b -1.37%, c -1.36%, a -0.37%, combined -2.00%
  (its rebuild skipped the lam .25 strikeout aging step, so its by-season combined numbers differ by up to 0.24 pt). Tuning
  picks for b and c reproduced (FIP lam 1.0; beta 28, K_a 1,000).
- **Data:** IP string vs outs 0 mismatches on 9,836 rows; no duplicate player-seasons; league totals equal the hitting file
  every season; four pitcher lines spot-checked against the live API.
- **Prereg:** hash matches; PREREG committed before code and results; code matches the prereg on every point checked.
- **Leakage:** none that reaches the test seasons. Tuning-only overlaps (disclosed): FIP constant pooled 2015-2023 and aging
  curves through 2023 overlap the tuning targets; aging still tuned to lam 0. Positions are today's primary position.
- **Tango:** 268 weighted IP and the age direction re-derived from his 2012 file (Kershaw by hand: 1279 / (1279 + 268) = .83);
  comment #28 quotes confirmed.
- **Fixes applied:** `out/` force-added to git (it is git-ignored); "interval excludes zero in every season" reworded (pooled CI
  only); ER aging drift corrected 64% -> 89%; IP paragraph now says "same as last season" beats Marcel over all projected
  pitchers; exploratory subsets labelled in the short answer; causal wording on the Statcast gap softened; AL/NL baseline
  caveat added; 893/894 match count reconciled.
