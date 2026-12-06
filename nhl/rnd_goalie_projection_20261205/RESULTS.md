# How well can an NHL goalie's save % be projected? (R&D 2026-12-05)

Author's question: how well can next season's save % be projected, and how much should one season be trusted?
(Context: year-to-year save % r ~0.38 for 1,000+ shots; Vasilevskiy's 2026-27 save % looks low.)

**Short answer: barely, and one season deserves little trust.**
- **Goalie Marcel projects next season's save % only a little better than calling everyone league average:** test RMSE
  .01308 vs .01327 (1.5% better, and the 95% interval crosses zero). Pure luck alone (the shots a goalie faces) leaves an
  RMSE of .01014 even if we knew every goalie's true talent exactly. Of the error above that luck floor, Marcel removes
  about 7% compared with league average (15% once each method's overall bias is taken out).
- **How much to trust one season:** for projecting **next** season, a season counts as half signal only at about
  **4,500 shots** (Marcel's tuned K, in last-season shots; 5,300 by the year-to-year covariance). Within a season, the
  shots where talent spread equals luck spread are **~2,100** (500+ shot seasons; 2,700 on 1,000+). The gap means talent
  (or the team in front of the goalie) changes from year to year. In practice: a starter's single 1,700-shot season gets
  **~28%** of its distance from league average believed; three straight 1,700-shot seasons ~48%.
- **The author's r ~0.38 is consistent with pooling across eras.** Pooled 2010-11..2025-26 (1,000+ shots both years, 329
  pairs) the raw year-to-year r is 0.376. In every narrower window tested it is 0.21-0.27, and measured against each
  season's league average it is 0.19-0.21 in every window (exploratory, windows chosen after the test; the author's own
  window and method are unknown, so this is a plausible reconstruction, not a proven cause). League save % fell from .915 (2015-16) to .896 (2025-26), so pooled raw
  numbers correlate because both years share the era.
- **Nothing beat Marcel at ranking goalies.** Two ideas passed the rule, but both only by lowering the overall level
  (league save % kept falling): **era trend -3.2%** and **aging -1.4%** (marginal). With each method's bias removed,
  era trend is a tie (.01261 vs .01264) and aging is worse (.01271). Shot quality (goals saved above expected) tied
  (+0.03%). The signal-vs-noise K was worse (+1.0%). The combined model failed (-2.9%, interval crosses zero,
  2023-24 +2.9% worse).
- **Vasilevskiy:** his 2026-27 .901 is **not** low against what a projection expected. The league is at .892 so far
  (.896 last season), so he is +.010 above league. Marcel projected him at +.006 above league before the season (his
  .921 and .912 of the last two seasons pulled back toward average). Relative to the league he is +.004 ahead of his
  projected edge, 0.25 of one luck sd (.014 at 486 shots); in raw terms .901 vs .902 projected before the season.
  Goals saved above expected so far: +2.3 (all 486 of his shots; sd about 7 goals, so neutral). Read: believe about 13%
  of any gap at 486 shots; rest-of-season estimate **.898-.902** (.898 if the league stays at its .892 so far, .902 if
  it returns to last season's .896; 80% range over the next 1,000 shots about .884-.916). What looks low is mostly the
  league level and the expected fall-back from his two big seasons, not a slump; the "league" part depends on the
  early-season league level holding.

Research only. Nothing ships from this. **Blind-audited 12/5 (fresh agent, own code from the CSV): SOUND WITH FIXES.**
Every headline number recomputed matched (Marcel K 22,400, test RMSE .01308, league .01327, last season .02000, career
.01789, floor .01014, era trend .01266, K_sn 2,125, r .268/.376, all Vasilevskiy/Hildeby numbers); no leakage found;
prereg hashes and commit order hold. The fixes were wording (applied below). Not recomputed by the audit: candidates c,
d, the combined model, K_cov.

## How it was tested

- Rules written and hashed first: `PREREG.md` (19:12 UTC, commit `a0f4f99e`) before any projection was computed.
  `PREREG_ADDENDUM.md` (hashed, commit `dd1c792d`, after a derive-only run and before any test season was graded) fixed
  two defects: (A1) the signal-vs-noise K was in raw shots while Marcel's formula adds K to 5/4/3-weighted shots, so
  candidate a uses 5 x K_sn (the as-written version is reported too); (A2) the K grid was widened from 0..20,000 to
  0..100,000 because the baseline and K_g landed on the 20,000 edge. The code was committed before the single test read. The derive-only run that exposed the two defects used code not yet
committed; it builds no test row (`--derive-only` stops before `frame(..., TEST)`), but that rests on the code, not the
repo history.
- **Data:** `~/sql_practice/nhl/nhl_goalies.csv` (read as CSV), 2010-11..2025-26. Birth dates from api-web
  (`fetch_birthdates.py`, all 317 goalies found). Play-by-play 2017-18..2026-27 from the cached api-web files; play-by-play
  shots on goal match the CSV shots against to within 3% for every goalie with 100+ shots in every season.
- **Baseline: goalie Marcel.** Each prior season's save % minus that season's league save %, weighted 5/4/3 x shots
  against, regressed toward zero by K, added to last season's league save %. K tuned on targets 2013-14..2022-23:
  **K = 22,400 weighted shots = 4,480 last-season-equivalent shots** (one season counts 5x its shots in the sum).
- **Graded:** goalies who faced shots in the target season and the season before (246 test goalie-seasons, 215,538
  shots). Every grade is weighted by target-season shots against.
- **Test:** 2023-24, 2024-25, 2025-26, read once. **Pass rule:** RMSE better than Marcel with a goalie-bootstrap 95%
  interval fully below zero (2,000 resamples, seed 7) and no test season more than 1% worse.

## Headline: test seasons pooled (All goalie-seasons)

| Method | RMSE | Change vs Marcel [95% CI] | By season 23-24 / 24-25 / 25-26 | Bias | RMSE, bias removed | Verdict |
|---|---|---|---|---|---|---|
| Luck floor (perfect talent knowledge) | .01014 | | | | | |
| **Marcel** (K 4,480 shots) | **.01308** | | | +.0034 | .01264 | baseline |
| a. Signal-vs-noise K (2,125 derived, 2,100 used) | .01321 | +1.0% [-0.2, +2.2] | +1.5 / +0.3 / +1.4 | +.0037 | .01270 | FAIL (no gain; tie within noise) |
| a. as written (unit error) | .01390 | +6.3% [+2.4, +10.2] | +10.4 / +2.7 / +6.7 | +.0039 | .01333 | FAIL (worse) |
| b. Era trend (phi 1.25) | .01266 | **-3.2%** [-5.0, -1.4] | -0.4 / -3.2 / -5.2 | +.0011 | .01261 | PASS (level only) |
| c. Shot quality (GSAx) | .01308 | +0.0% [-0.7, +0.8] | +0.3 / +0.1 / -0.3 | +.0035 | .01262 | FAIL (tied) |
| d. Aging (lambda 0.5) | .01290 | **-1.4%** [-2.6, -0.1] | +0.9 / -0.8 / -3.6 | +.0022 | .01271 | PASS (marginal, level only) |
| Combined (b + c + d) | .01271 | -2.9% [-5.7, +0.2] | +2.9 / -2.4 / -7.4 | -.0001 | .01270 | FAIL (no clear gain) |

The combined model's failure is weak evidence either way: shot quality (c) entered it on a tie (derive .01327 vs .01328),
so its structure was tuned on c's short window (3 seasons, 245 rows, incl. 56-game 2020-21). It has the smallest bias of
any method (-.0001) and swings from +2.9% (2023-24) to -7.4% (2025-26).
| League average (reference) | .01327 | +1.5% [-0.7, +3.8] | +2.7 / +2.5 / -0.4 | +.0026 | .01302 | reference |
| Last season (reference) | .02000 | +52.9% | +66.9 / +37.9 / +56.6 | +.0035 | .01970 | reference |
| Career, raw (reference) | .01789 | +36.8% | +42.2 / +26.3 / +42.7 | +.0071 | .01643 | reference |

Goalies with 1,000+ shots in the test season (104 rows): Marcel .00991 (floor .00806), era trend .00974, aging .00991,
shot quality .00991, combined .00998. Weighted correlation of Marcel with the actual save %: 0.33 (All), 0.35 (1,000+).
Unweighted, for the 76 goalies with 1,000+ shots both years: last season r 0.22, Marcel r 0.45.

**Last season's raw save % is a bad projection** (53% worse than Marcel): it carries all of last year's luck and none
of the regression. Raw career is not much better (37% worse): it ignores the era and still under-regresses.

About 6 tests, no multiple-comparison correction. Per-row numbers: `out/test_rows.csv` (git-ignored, regenerated);
grades `out/test_grades.csv`, verdicts `out/test_verdicts.csv`, full log `out/run_study.txt`.

## How much to trust one season (the K's)

| Measure | Data | Shots where signal = noise |
|---|---|---|
| Within a season: true-talent sd .0062 vs luck | goalie-seasons 2010-11..2022-23, 500+ shots (730) | **2,125** |
| Same, 1,000+ shots (talent sd .0055) | 408 seasons | 2,696 |
| Year-to-year persistent talent (sd .0039) | 253 consecutive pairs, 1,000+ both | 5,327 |
| Marcel tuned for next season (RMSE) | targets 2013-14..2022-23 | **4,480** last-season shots (22,400 weighted) |
| In-season, around the preseason projection (talent sd .0051) | derive goalie-seasons 1,000+ shots | **3,184** |

So luck dominates: a 1,500-shot season has a luck sd of about .0077 against a talent spread of about .006, and the
part of that talent that carries to next season is smaller still (.004). Using the within-season K for next season
(candidate a) trusted one season too much: no gain (+1.0%, interval -0.2 to +2.2, a tie within noise).

**Trust shares (Marcel):** one 1,000-shot season alone 18%; one 1,700-shot season 28%; three 1,700-shot seasons 48%.
**In-season (K 3,200):** 486 shots 13%, 1,000 shots 24%, a full 1,800-shot season 36%.

**Empirical check of the in-season K** (play-by-play, every 1,000+ shot goalie-season split at the game where he reached
486 shots, Vasilevskiy's count; predicting the rest of that season, weighted by rest-of-season shots):

| Window | Goalie-seasons | Preseason Marcel only | Blend K 3,184 | Start only | Best K on a grid |
|---|---|---|---|---|---|
| 2017-18..2022-23 | 192 | .01190 | .01198 | .01625 | 2,000-3,000 (.01198) |
| 2023-24..2025-26 | 104 | .01246 (on last season's level); .01193 on the league-so-far level | **.01177** | .01595 | 3,000 (.01177) |

The check supports a blend K anywhere from about 1,500 to 8,000 (the curve is flat there) and cannot pick within that
range; the derived 3,184 sits inside it. 2017-22 is partly in-sample (K0 and K_in were tuned on those seasons); only
2023-26 is out of sample. The 1,000+ shot filter uses full-season totals, so goalies benched after a bad start are left
out. The first 486 shots alone are a poor guide (RMSE .016). In 2017-22 plain preseason Marcel beat every blend (.01190
vs .01198 at best); in 2023-26 the blend won, mostly because the
blend uses the league's current level (league save % fell during those seasons).

## What helped, what didn't, why

- **Era trend (b): a bet on the league, not a read on goalies.** It continues the last two years' league change (phi
  1.25 was picked on the derive seasons, where save % drifted down from .915 to .904). Every goalie's projection moves
  by about the same amount (sd of the shift .0004), so all of the gain is the overall level; bias removed it ties
  Marcel. It pays only while league save % keeps falling, like the shots era step in the 12/5 skater study.
- **Aging (d): mostly level and selection.** The delta-method curve declines at almost every age, including 21-23
  (goalies who keep their job after a good season fall back the next year, so the curve picks up regression to the mean
  as well as age). The fitted shift is 0 under 25, -.0014 at 28-30 and -.0028 at 34+. It cut the 34+ bias from
  +.0023 to -.0005, but with each method's bias removed it is worse than Marcel (.01271 vs .01264). 2023-24 was 0.9% worse
  (just inside the rule). Read it as "projections should sit lower", not as a goalie aging curve.
- **Shot quality (c): no help.** Goals saved above expected per shot is less stable year to year (r 0.11, 178 pairs,
  1,000+ shots both) than plain save % vs league (r ~0.20). The shot quality a goalie faces is stable (r 0.46) but small
  (sd .0046) and is mostly the team. Tuning chose heavy regression on both (K_g 20,200, K_q 8,000), so it ended up almost
  identical to Marcel. Its tuning window was only three seasons (2020-21..2022-23, 245 goalie-seasons; 56-game 2020-21
  included).
- **Signal-vs-noise K (a): too trusting.** It treats a season's signal as fully persistent; next season needs about
  twice as much regression.

## Lightning 2026-27 (first read of 2026-27; illustration)

League save % so far .8916 (25,130 shots), .8958 in 2025-26. Projections from 2023-24..2025-26 with Marcel (the combined
model failed). Play-by-play: 463 cached 2026-27 games, which hold all of both goalies' shots so far.

| | Vasilevskiy (32) | Hildeby (25) |
|---|---|---|
| 2026-27 so far | 486 shots, .9012 (+.0097 vs league) | 177 shots, .8644 (-.0272) |
| Last three seasons vs league | -.0037 (1,477 sh), +.0212 (1,716), +.0165 (1,483) | -.0219 (156), +.0184 (548) |
| Preseason Marcel | .9020 on last season's level = +.0061 vs league | .8973 = +.0014 |
| Luck sd at his shot count | .0141 | .0234 |
| Start vs projection | +.0036 = **+0.25 sd** | -.0286 = -1.22 sd |
| Share of the gap to believe | 486 / (3,184 + 486) = **13%** | 5% |
| Rest-of-season true save % | **.8982** (+.0066 on the 2026-27 league so far; .9024 if the league returns to .8958) | .8915 (league average) |
| 80% range over the next 1,000 shots | .884 - .912 (luck alone +/-.012) | .877 - .906 |
| Goals saved above expected so far (sd ~7 goals at 486 shots) | +2.3, neutral (shot quality faced slightly easier than average, +.005) | -4.8 |

**Vasilevskiy read:** the number looks low only next to his own past (.915-.925 in 2017-23, in a .904-.912 league)
and his last two seasons (.921, .912). Two things explain it, and neither is him slumping: the league is about .004 lower
than last season and about .015-.02 below his 2017-23 years, and Marcel expected his +.017/+.021 seasons to fall back
(his 2023-24 was below league). Against the projection (league-relative) he is slightly ahead, well inside luck, and his goals saved above
expected (+2.3) is neutral at this sample. Nothing to believe in the start; the projection barely moves (+.0005).
**Hildeby:** a poor start, but 177 shots is mostly noise (one luck sd = .023); believe ~5% of it; project him at league
average.

## Doubts and caveats

- **Marcel only uses three seasons.** Vasilevskiy's eleven seasons, mostly well above league, are not in his projection
  beyond 2023-26. A longer, more heavily regressed career prior was not tested; it is the obvious next idea for elite
  veterans.
- **Both passes are level effects** that only pay while league save % keeps falling. Neither ranks goalies better.
- **The aging curve is contaminated by selection** (decline at every age); the delta method was not corrected for it.
- **Test is three seasons, 246 goalie-seasons, 106 distinct goalies.** The bootstrap resamples goalies only; it does not
  cover season-to-season swings (the combined model was +2.9% in 2023-24 and -7.4% in 2025-26).
- **Team defence is in the save %.** Shot quality faced (play-by-play xG) is the only team control; screens, pre-shot
  movement and cross-ice passes are not in the xG model. The xG model over-predicts goals in recent seasons (scaled to
  league goals per season, 0.91 in 2025-26).
- **2026-27 numbers are as of the cached data** (CSV 25,130 shots; play-by-play 463 games).

## Reproduce

```
cd nhl/rnd_goalie_projection_20261205
python fetch_birthdates.py                        # inputs/goalie_birthdates.csv (committed)
python build_gsax.py   > out/build_gsax.txt       # goalie-game SOG/GA/xGA from cached play-by-play
python run_study.py --derive-only                 # stops before the test seasons
python run_study.py    > out/run_study.txt        # derive, test, empirical check, Lightning view
python diagnostics.py  > out/diagnostics.txt      # exploratory, chosen after the test
```
`build_gsax.py` reads the caches in the main checkout (`nhl/rnd_season_improvements_20261205/cache_pbp/` 2017-20,
`nhl/rnd_shots_goalies_st_20261119/cache_pbp/` 2020-27) and refits the 12/5 xG model on 2017-18..2022-23 (coefficients
match `xg_fit.json` exactly).
