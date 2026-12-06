# Do goalies have a weak side? Handedness and shot side (R&D 2026-12-05)

Owner's question: "There's no way every goalie is just average. Did we ever consider left- vs right-handed goalies, or
left-handed goalie vs right-handed skaters, or where the shot is taken from?" First time handedness has been tested here.

**Short answer: handedness and shot side matter for the SHOOTER and the shot, not as a lasting trait of the goalie.**
- **Right-catching goalies are no different.** 13 of 221 goalies, 4.5% of shots on goal. Save % .902 vs .906 for
  regular (left-catching) goalies, and both allow the goals their shots predict (goals/xG 0.999 vs 1.000).
- **The glove side is not the weak side.** Shots taken from the goalie's glove side and from his blocker side go in at
  the same rate against what shot quality predicts (goals/xG 1.024 vs 1.024; difference 0.000, 95% CI -0.019 to +0.020).
- **The off-wing shot is the real effect, and it belongs to the shooter.** A left-handed shooter firing from the right
  side (or a right-handed shooter from the left, the one-timer side) scores about **8% more than location and shot type
  predict** (goals/xG 1.066 vs 0.986 from the strong side). That holds for left- and right-catching goalies alike, so it
  is not a goalie weakness. It is likely something the xG model misses, such as one-timers or pre-shot movement (not
  tested); it could also be shooter skill or shot selection. (Quoted on goals vs expected; the raw save % gap, .904 vs
  .933, mostly reflects shot quality.)
- **A goalie's own weak side is mostly luck.** For 1,000+ shot seasons, a goalie's glove-vs-blocker split and his
  same-vs-opposite-hand split barely repeat from one season to the next (year-to-year r +0.06 and +0.10, both inside
  what chance produces). That can't separate zero from a weak real signal: at most about 1 in 6 of a one-season side
  split is real. Exception: on 500+ shot seasons the hand split does repeat a little (r +0.13, p .008), with no other
  check agreeing. If a side skill exists, it needs **at least ~2,700 shots and most likely 5,000+** in the split
  before signal equals noise (several full seasons), against ~2,100 for overall goals saved above expected.
- **It does not help projection.** None of the four goalie-specific ideas (catch-hand prior, side adjustment, hand
  adjustment, goalie's own split per shot) beat the 12/5 goalie Marcel or the plain per-shot baseline; the tuning seasons
  already chose "use no split" for three of them. The one test that passed (league matchup factors per shot, -0.04% log
  loss) passed because of the off-wing and center-shot corrections to xG; a version with no goalie information at all
  does as well, and side of ice alone carries most of it (exploratory). That is an xG-model improvement, not a goalie trait.

Research only. Nothing ships from this. Blind-audited 12/5: PASS WITH FIXES (`AUDIT.md`; wording fixes applied, no
number changed).

## How it was tested

- **Rules first.** `PREREG.md` hashed (`PREREG.sha256`) and committed `5c02b18d` (2026-12-05 23:13 ET) before any shot
  outcome was computed. The 12/5 Marcel baseline was then reproduced (`--reproduce`: derive RMSE .01169, test RMSE
  **.01308** on the same 246 goalie-seasons and 215,538 shots). Study code and the derive-only output were committed
  `b0d63ecd` (23:37 ET) before the single test read (`out/run_study.txt`, 23:40 ET). `PREREG_ADDENDUM.md` (written
  after the test, disclosed here) lists implementation details: one undefined case in the G2/G3 multiplier (prior xG but
  zero prior goals) was set to "no adjustment" before the test read; it changes no graded number (both tuned to "no
  split"). Nothing in the plan changed.
- **Data.** Cached api-web play-by-play 2017-18..2025-26, 946,769 unblocked non-empty-net, non-penalty-shot attempts
  with coordinates and a goalie in net (668,884 shots on goal). xG = the 12/5 model refit on 2017-18..2022-23
  (coefficients match `xg_fit.json` exactly), scaled per season to league goals. Handedness from api-web
  `shootsCatches` for 2,187 players: all shooters and goalies in the study shots are covered (one id with no hand
  appears in two blocked shots only).
- **Geometry, and its limit.** Public play-by-play has where the shot was **taken**, not where it entered the net, so
  "glove side" means the side of the ice the shot came from (shots within 3 ft of the middle are "center"). Which side
  is the attacker's left was set from data, not assumed: left-shot defensemen take 73% of their point shots on one side,
  right-shot defensemen 22% (derive seasons; every season 72-74% / 19-24%). Cross-check: Ovechkin (right shot) takes 63%
  of his attempts from the attacker's left, 25% from the right. The goalie faces the shooter, so a regular (left-catching)
  goalie's glove side is the attacker's right.
- **Measures.** Save % on shots on goal, and **goals / xG** (1.00 = as many goals as the shots' location, type, rebound,
  rush and strength predict). Goals / xG is the fair comparison, because side and shooter change shot quality. All
  Part A CIs are goalie-cluster bootstraps (2,000 resamples, seed 7).

## Part A. League facts, 2017-18..2025-26

| Split | Group | Goalies | Shots on goal | Save % [95% CI] | Goals / xG [95% CI] |
|---|---|---|---|---|---|
| Goalie catch hand | Left (regular) | 208 | 638,605 | .9058 [.9044, .9072] | 1.000 [0.986, 1.014] |
| | Right | 13 | 30,279 | .9024 [.8972, .9078] | 0.999 [0.948, 1.068] |
| | **Right - left** | | | **-.0033 [-.0090, +.0022]** | **-0.001 [-0.054, +0.067]** |
| Shot origin vs goalie's glove | Glove side | 220 | 275,914 | .9205 [.9190, .9219] | 1.024 [1.006, 1.041] |
| | Center (within 3 ft) | 214 | 116,499 | .8321 [.8291, .8350] | 0.951 [0.933, 0.969] |
| | Blocker side | 219 | 276,471 | .9218 [.9202, .9233] | 1.024 [1.005, 1.043] |
| | **Glove - blocker** | | | **-.0013 [-.0028, +.0003]** | **+0.000 [-0.019, +0.020]** |
| Shooter vs goalie hand | Same hand | 221 | 402,219 | .9043 [.9029, .9056] | 0.990 [0.977, 1.003] |
| | Opposite hand | 220 | 266,665 | .9077 [.9059, .9094] | 1.016 [0.997, 1.035] |
| | **Same - opposite** | | | **-.0034 [-.0048, -.0019]** | **-0.025 [-0.042, -0.009]** |
| Shooter's side | Off-wing | 220 | 222,688 | .9044 [.9026, .9060] | 1.066 [1.048, 1.084] |
| | Strong side | 220 | 329,697 | .9325 [.9311, .9338] | 0.986 [0.969, 1.004] |
| | **Off-wing - strong** | | | **-.0281 [-.0297, -.0265]** | **+0.079 [+0.060, +0.099]** |

More detail (full table in `out/run_study.txt`, `out/part_a.csv`):
- **Off-wing holds everywhere:** forwards +0.078 [+0.056, +0.101], defensemen +0.080 [+0.037, +0.126], at 5v5 +0.077
  [+0.054, +0.100]. Off-wing shots by shooters whose hand is opposite the goalie's catch hand (for a regular goalie: right-
  handed shooters from the left side, the "Ovechkin spot") have the highest rate: goals/xG **1.101 [1.072, 1.130]**
  (84,705 shots on goal) vs 1.044 [1.024, 1.064] for same-hand off-wing shots.
- **The same-vs-opposite-hand gap is a shooter effect, not a matchup.** For regular goalies, right-handed shooters beat
  xG by more than left-handed ones (goals/xG 1.019 vs 0.989, gap +0.031 [+0.015, +0.047]). If it were a hand-vs-hand
  matchup, the gap would flip for right-catching goalies. It does not: right-handed shooters also beat right-catching
  goalies by more (1.047 vs 0.972; 13 goalies, wide CI). So right-handed shooters score a little more than xG expects,
  whoever is in net.
- **Save % by side is misleading on its own.** Same-hand shots have a lower raw save % (-.0034), but most of that is the
  shot mix. Center shots have the lowest save % (.832) because they are the most dangerous; against xG they go in 5%
  less than predicted (something the xG model gets wrong at the middle of the ice; the cause was not tested).
- **Right-catching goalies' glove side:** for the 13 right-catching goalies the blocker side looks weaker (goals/xG
  1.059 vs 0.982 glove), but the CI crosses zero ([-0.157, +0.002] for glove - blocker) and it rests on 13 goalies.
  For left-catching goalies glove vs blocker is +0.004 [-0.017, +0.024].

**Public data points (plain English, with n):**
1. "Off-wing shots, a lefty shooting from the right side or a righty from the left, go in about 8% more often than their
   location and shot type predict. From the strong side they go in about 1% to 2% less." (2017-18 to 2025-26, 222,688 vs
   329,697 shots on goal; goals vs expected 1.066 vs 0.986.)
2. "Right-handed shooters firing from the left side against a regular left-catching goalie (the Ovechkin spot) beat
   expected goals by about 10%." (84,705 off-wing opposite-hand shots on goal, 1.101, 95% CI 1.072-1.130; mostly
   righties vs left-catchers.)
3. "The glove side is not a goalie's weak side. Shots from the glove side and the blocker side go in exactly as often as
   their quality predicts (1.024 vs 1.024), and right-catching goalies (4.5% of shots, 13 goalies) stop pucks at the same
   rate against expected as everyone else." (275,914 vs 276,471 shots on goal.)

## Part B. Is a goalie's weak side a lasting skill or luck?

Split = save % above expected on one side minus the other (goals saved above expected per shot on goal). Chance = 1,000
permutations shuffling the side (or hand) label among each goalie-season's own shots (keeps his overall level and every
shot's xG, removes any split skill). 2017-18..2025-26.

| Split | Goalie-seasons | SOG in split (mean) | sd observed vs chance (p) | True sd | Shots for signal = noise | Year-to-year r (chance 95%), p | Split-half r (chance 95%), p |
|---|---|---|---|---|---|---|---|
| Glove - blocker, 1,000+ SOG | 302 (95 goalies) | 1,168 | .0174 vs .0159 (p .015) | .0072 | **5,391** (at least 2,652) | +0.059 (±0.144), p .19 (178 pairs) | +0.088 (-.114, +.120), p .08 |
| Glove - blocker, 500+ | 555 (133) | 912 | .0194 vs .0191 (p .36) | .0029 | 33,330 (at least 4,420) | +0.030 (±0.093), p .27 (395) | -0.004, p .54 |
| Same - opposite hand, 1,000+ | 302 (95) | 1,413 | .0163 vs .0161 (p .34) | .0029 | 41,596 (at least 5,506) | +0.095 (-.141, +.154), p .10 (178) | -0.003, p .53 |
| Same - opposite hand, 500+ | 555 (133) | 1,105 | .0195 vs .0194 (p .39) | .0024 | 61,192 (at least 5,112) | **+0.129** (-.112, +.101), **p .008** (395) | +0.031, p .24 |
| Reference: overall goals saved above expected, 1,000+ | 302 | all shots | .0100 vs luck .0078 | .0063 | **2,057** | +0.114 (178) | |

"At least" = from the upper end of the goalie-bootstrap 95% interval on the true variance.

**Read:** mostly luck. Only two of the twelve checks (spread, year to year, split half; four splits) clear chance, and they do not agree with each other:
- Glove/blocker splits of 1,000+ shot seasons spread a little more than chance (true sd ~.007), but the split does not
  carry to next season (r +0.06) and the 500+ shot version shows nothing. Something real but **not a goalie trait** fits
  best: a team's defensive habits or the home rink's scorer placing shots slightly to one side would both widen one
  season's split without following the goalie.
- The hand split repeats a little year to year on 500+ seasons (r +0.13, p .008) but shows no extra spread and no
  within-season (split-half) signal. With twelve checks, one p of .008 is weak evidence; teammates and rink also persist.
- Even the most generous reading (true sd .0072, 5,400 shots for signal = noise) means one starter season (~1,200 shots
  in the split) is about 18% signal. Overall goals saved above expected reaches the same point at ~2,100 shots, so a
  goalie's side split is about 2.6 times noisier (at least 1.3 times on the conservative bound) than the overall number
  that already barely projects.

The derive-only run (2017-22 seasons, `out/derive_only.txt`) told the same story: hand split year-to-year r +0.25 on
1,000+ seasons (p .008) there, side split not persistent (+0.02). The hand-split persistence faded with the 2023-26 seasons
added (+0.10, p .10).

## Part C. Does it help projection?

### Next-season save % (graded exactly as the 12/5 study)

Same 246 test goalie-seasons, RMSE weighted by shots, Marcel K 22,400. Tuned on targets 2018-19..2022-23 only.

| Method | RMSE | Change vs Marcel [95% CI] | By season 23-24 / 24-25 / 25-26 | Bias | RMSE, bias removed | Verdict |
|---|---|---|---|---|---|---|
| **Marcel (12/5, reproduced)** | **.01308** | | .01114 / .01383 / .01425 | +.0034 | .01264 | baseline |
| C1 catch-hand prior (right-catchers -.005) | .01307 | -0.06% [-0.70, +0.66] | +0.52 / +0.10 / -0.60 | +.0032 | .01268 | FAIL (no clear gain; worse bias removed) |
| C2s side-split adjustment | .01308 | 0.00% (identical) | 0 / 0 / 0 | +.0034 | .01264 | FAIL (tuned to "no adjustment") |
| C2h hand-split adjustment | .01308 | 0.00% (identical) | 0 / 0 / 0 | +.0034 | .01264 | FAIL (tuned to "no adjustment") |

1,000+ shot goalie-seasons (104): Marcel .00991, C1 .00994, C2s/C2h .00991.

- **C1:** tuning put right-catching goalies .005 below the league prior (22 right-catcher rows among 390 tuning rows).
  On the test it was a coin flip (CI -0.7% to +0.7%) and worse once bias is removed.
- **C2s / C2h:** a goalie's split can only change his season number through the mix of shots he will face, and that mix
  barely moves (average change in the glove-minus-blocker share 0.03, hand share 0.05). Every finite shrinkage was worse
  on the tuning seasons (K 0: .01272 / .01278 vs Marcel .01265), so the tuning chose "no split" and the candidates equal
  Marcel. This was expected in the prereg; the per-shot check below is the sharper test.

### Per-shot goal probability (preregistered game-level check)

336,353 test shots (2023-24..2025-26), 22,565 goals, 132 goalies. Baseline B = xG x last season's scale x the goalie's
regressed goals/xG from his prior three seasons (K_R 1,280 xG, tuned). Metric: mean per-shot log loss; goalie bootstrap.

| Method | Log loss | Change vs B [95% CI] | By season 23-24 / 24-25 / 25-26 | Goalie-game GA MAE | Verdict |
|---|---|---|---|---|---|
| B baseline | .224788 | | .222332 / .221968 / .230134 | 1.3306 | baseline |
| G1 league matchup factors (12 cells) | .224693 | **-0.000095 [-0.000149, -0.000042]** (-0.04%) | -2.4e-5 / -7.1e-5 / -1.9e-4 | 1.3311 | PASS (an xG fix, see below) |
| G2 goalie's own side split | .224788 | 0 (tuned to "no split") | 0 / 0 / 0 | 1.3306 | FAIL (tied) |
| G3 goalie's own hand split | .224788 | 0 (tuned to "no split") | 0 / 0 / 0 | 1.3306 | FAIL (tied) |

- **G2 / G3:** on the tuning seasons every amount of trust in a goalie's own split made predictions worse (side split at
  K 5: .22138 vs .22069; even at K 1,280 it was still a hair worse), so the tuned model ignores it. A goalie's past
  weak side does not predict where his next goals go in.
- **G1 passed the rule, but it is not about goalies (exploratory, `diagnostics.py`, chosen after the test).** Swapping
  G1's cells for versions with less goalie information:

| Factor cells (same recipe as G1) | Log-loss change [95% CI] | Catch-L goalies | Catch-R goalies |
|---|---|---|---|
| Off-wing / strong / center only (no goalie information) | -8.8e-5 [-13.6e-5, -3.7e-5] | -8.7e-5 | -10.4e-5 |
| Shooter hand x side of ice (no goalie information) | **-10.5e-5** [-15.6e-5, -5.5e-5] | -10.4e-5 | -13.3e-5 |
| Goalie catch hand x side of ice (side of ice; no shooter information) | -9.4e-5 [-12.7e-5, -6.3e-5] | -10.7e-5 | +8.6e-5 |
| G1: catch hand x side vs glove x same/opposite hand | -9.5e-5 [-14.9e-5, -4.2e-5] | -10.3e-5 | +2.6e-5 |

  The shooter-only version does at least as well as G1, and G1 makes right-catching goalies' shots slightly worse. The
  catch hand x side row has no shooter data yet gains nearly as much: side of ice alone carries the signal. The gain is
  the xG model missing off-wing shots (+7%) and over-rating center shots (-3%); goalie handedness adds nothing.
  It is also tiny: goalie-game goals-against MAE is no better (1.3311 vs 1.3306). Worth a look in the next xG refit
  (a shooter-hand x side feature), not as a goalie adjustment.

## What helped, what didn't, why

- **Nothing about the goalie's hand helped.** Right-catchers allow what their shots predict; glove and blocker sides
  are equal; a goalie's own side or hand split is mostly luck and every amount of trust in it hurt on the tuning seasons.
- **Shot side matters for the shooter.** Off-wing shots, especially right-handed shooters from the left side, beat xG by
  7-10%. That is likely something the xG model misses, such as one-timers or pre-shot movement (not tested; it could
  also be shooter skill or shot selection). It belongs in the shot model, and it would
  slightly change every goalie's goals saved above expected (goalies who face more off-wing shots look a little worse
  than they are today).
- **Why the season projection cannot use a split:** a goalie's side mix barely changes from year to year, so any split
  is already inside his overall save %.

## Doubts and caveats

- **Shot origin is not shot placement.** A shot from the glove side can go blocker side. True glove/blocker placement
  needs tracking or charting data (not public here), and that is where a real goalie weakness would show if it exists.
- **Right-catching goalies are few:** 13 goalies, 4.5% of shots on goal. Their CIs are wide (goals/xG -0.054 to +0.067
  vs left-catchers).
- **Center band is arbitrary** (3 ft); shots near the middle carry most goals and are left out of the side splits.
- **Team and rink are in every split.** Defensive systems and scorer location habits can widen splits without being the
  goalie. The permutation null removes luck only.
- **xG has no handedness or pre-shot movement,** which is exactly why off-wing shots beat it. It also over-predicts goals
  in recent seasons (scale 0.91 in 2025-26), handled by the per-season scaling.
- **Twelve Part B checks and six Part C tests, no multiple-comparison correction.** One Part B p of .008 should be read
  in that light. The goalie bootstrap does not cover season-to-season swings.
- **2026-27 is not used.**

## Reproduce

```
cd nhl/rnd_goalie_handedness_20261205
~/MLB2026_venv311/bin/python build_shots.py > out/build_shots.txt          # per-shot table + xG (asserts the 12/5 fit)
~/MLB2026_venv311/bin/python fetch_handedness.py > out/fetch_handedness.txt  # cache/handedness.csv (git-ignored), api-web
~/MLB2026_venv311/bin/python run_study.py --reproduce > out/reproduce.txt  # 12/5 Marcel .01308 (asserted)
~/MLB2026_venv311/bin/python run_study.py --derive-only > out/derive_only.txt   # no test-season outcome read
~/MLB2026_venv311/bin/python run_study.py > out/run_study.txt              # single test read, then Parts A and B
~/MLB2026_venv311/bin/python diagnostics.py > out/diagnostics.txt          # exploratory, chosen after the test
```
Reads the play-by-play caches in the main checkout (`nhl/rnd_season_improvements_20261205/cache_pbp/` 2017-20,
`nhl/rnd_shots_goalies_st_20261119/cache_pbp/` 2020-26) and `~/sql_practice/nhl/nhl_goalies.csv`; reuses the 12/5
`build_ixg.py` features and the 12/5 `run_study.py` Marcel code unchanged. Outputs: `out/test_season.csv`,
`out/test_shot.csv`, `out/part_a.csv`, `out/part_b.csv` (git-ignored, regenerated), logs in `out/*.txt`.
