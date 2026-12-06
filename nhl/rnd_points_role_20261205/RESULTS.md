# Points/game vs Marcel: role and teammates (R&D 2026-12-05)

Question: the season study (`nhl/rnd_season_improvements_20261205/`) beat Marcel on shots and goals but not on points
(-1.3% [-3.6, +1.2]). Can points/game beat Marcel by modelling the coach-driven role (ice time, power-play time,
on-ice scoring) and the teammates/team around the player?

**Short answer: points can beat Marcel by about 2-2.7%. Most of that is ice time and hockey aging, which the season
study had already found. The new role ideas add only 0.25-0.7% on top, and neither of the two leading ideas passes in
a way that holds up.**
- **Reference R** (ice time x points per minute x hockey aging, the season study's model picked *after* it saw the
  test) is **-2.0% to -2.2% vs Marcel**. That is the bulk of the gain, and it is not new evidence.
- **On-ice assists (A):** goals from the combined goals model, plus assists from on-ice goals for x assist share.
  It is the **best in both runs: -2.6% / -2.7% vs Marcel**, and 0.5-0.7% better than R. It fails the "adds beyond R"
  rule in the first run and passes it in the corrected run.
- **Power-play role done right (C):** PP minutes kept separate from PP points per minute. It is
  **-2.5% / -2.25% vs Marcel** and 0.25-0.3% better than R. It passes rule 2 in the first run and fails it narrowly in
  the corrected run. Its gain over R comes from forwards only.
- **Teammate quality (B, roster level):** tuning gave it zero weight, so it is identical to R. No signal.
- **Team context (D):** tiny weight; tied with R or slightly worse. Fail.
- **Combined models:** about 2.2-2.3% better than Marcel, and no clear gain over R.
- Below the 3-8% ZiPS/Steamer yardstick. Research only; nothing ships from this.

**Why two runs (audit finding).** The first and only preregistered test read (18:40 UTC) had an undocumented bug in
the hockey aging. The code's `attach()` helper keeps the "age the rate was earned at" from its first call, and here the
first call was the 3/1/0 ice-time piece. The season study weights that age 5/4/3. The prereg says the aging is "frozen
from the season study", so the 5/4/3 run (`--age-543`, all settings re-tuned on the tuning seasons only) is the
faithful version of the prereg. It was run after the test had been seen, but no setting was chosen with test
knowledge. Both runs are reported. The verdicts for A and C swap between them, so **neither result is robust**. What
does hold in both runs: A and C each beat R by a few tenths of a percent, B and D add nothing, and every candidate
beats Marcel. The corrected R reproduces the season study's exploratory number exactly (-2.0%, 2025-26 +0.2%).

## How it was tested
- Rules written and hashed first (`PREREG.md`, `PREREG.sha256`, 17:59 UTC, hash verified by the audit). Code committed
  (`7086c34c`) before the single test read (18:40 UTC); results committed after (`03a5b639`). A derive-only debug run
  used a stand-in file (Marcel in place of the season-study projections) and stopped before the test seasons.
- **Tuning:** target seasons 2013-14..2022-23. A and A0 use the season study's combined goals model, which needs
  play-by-play xG priors. So their points can only be graded on tuning targets 2020-21..2022-23; their assists piece is
  tuned on 2013-22 assists. **Test:** 2023-24..2025-26 pooled. Same 2,351 player-seasons as the season study (played
  that season and the one before), per game, weighted by games played.
- **Comparators:**
  - **M = Part B Marcel**, reproduced exactly (0.1440).
  - **S = the season study's combined points model** (PP split + ice time x rate + hockey aging), 0.1421; its combined
    goals model is 0.0724. Both rebuilt by re-running its code unchanged: stdout identical to the committed
    `out/run_study.txt`, `xg_fit.json` byte-identical.
  - **R = reference** = projected ice time x points per minute (Marcel per minute, K F1100/D1300 minutes as first run,
    F1000/D1200 corrected) x hockey aging. R's structure was chosen by the season study after it saw the test, so every
    candidate is R plus one change and is also graded against R.
- **Pass rules:**
  1. *Beats Marcel:* the player-bootstrap 95% interval (2,000 resamples, seed 7) of the pooled RMSE change is entirely
     below zero, and no test season is more than 1% worse than Marcel.
  2. *Adds beyond R:* the same test against R.
  - PASS = both.
- **Settings tuned:** C tunes 3 pieces x F/D, A tunes 3 regression amounts x F/D, R one K per group, all on tuning
  seasons only (the audit re-derived every tuned value independently and matched).

## Headline (points/game, All skaters, test seasons pooled)

% RMSE change, 95% player-bootstrap interval. Seasons = 2023-24 / 2024-25 / 2025-26.
**First run = the preregistered single read (aging bug). Corrected = aging as the prereg specifies (5/4/3), re-tuned.**

| Method | Run | vs Marcel [95% CI] | by season vs Marcel | vs R [95% CI] | by season vs R | vs S | Verdict |
|---|---|---|---|---|---|---|---|
| S season-study combined (known) | - | -1.33% [-3.62, +1.15] | -2.2 / -4.4 / +2.5 | | | - | FAIL (known) |
| R reference (test-informed) | first | -2.16% [-3.30, -1.07] | -2.3 / -3.8 / -0.5 | - | - | -0.84% | beats Marcel; not new evidence |
| | corrected | -2.00% [-3.50, -0.58] | -2.3 / -4.0 / +0.2 | - | - | -0.68% | same |
| A0 combined goals + per-minute assists | first | -2.33% [-3.63, -1.04] | -2.8 / -3.5 / -0.8 | -0.17% [-0.65, +0.31] | -0.5 / +0.3 / -0.3 | -1.01% | only through R |
| | corrected | -2.38% [-3.86, -0.94] | -2.8 / -3.7 / -0.6 | -0.39% [-0.92, +0.16] | -0.5 / +0.3 / -0.8 | -1.06% | only through R |
| **A** combined goals + on-ice assists | first | **-2.64%** [-4.00, -1.34] | -2.5 / -4.4 / -1.0 | -0.49% [-1.08, +0.09] | -0.3 / -0.7 / -0.6 | -1.33% | only through R |
| | corrected | **-2.67%** [-4.18, -1.19] | -2.6 / -4.6 / -0.9 | **-0.69%** [-1.32, -0.05] | -0.3 / -0.6 / -1.1 | -1.36% | PASS (narrow) |
| B teammate quality (roster) | both | = R | = R | 0.00% (weight tuned to 0) | 0 / 0 / 0 | | only through R (null) |
| **C** PP role done right | first | **-2.47%** [-3.69, -1.26] | -2.5 / -3.9 / -1.1 | **-0.32%** [-0.60, -0.04] | -0.2 / -0.1 / -0.6 | -1.16% | PASS (narrow) |
| | corrected | -2.25% [-3.81, -0.76] | -2.5 / -4.0 / -0.3 | -0.25% [-0.55, +0.03] | -0.2 / -0.1 / -0.5 | -0.93% | only through R |
| D team context | first | -1.97% [-3.13, -0.88] | -2.0 / -3.6 / -0.3 | +0.20% [+0.04, +0.35] | +0.3 / +0.2 / +0.1 | -0.64% | worse than R; fails rule 2 |
| | corrected | -1.97% [-3.47, -0.53] | -2.3 / -3.9 / +0.2 | +0.03% [-0.02, +0.08] | 0.0 / +0.1 / 0.0 | -0.65% | tied with R; fails rule 2 |
| Combined | first (C x D) | -2.28% [-3.52, -1.07] | -2.2 / -3.7 / -1.0 | -0.12% [-0.47, +0.23] | +0.1 / +0.1 / -0.5 | -0.96% | only through R |
| | corrected (A x D) | -2.23% [-3.79, -0.77] | -2.0 / -4.2 / -0.6 | -0.23% [-0.95, +0.44] | +0.3 / -0.2 / -0.8 | -0.91% | only through R |

**How narrow the passes are.** C's first-run pass has an upper interval end of -0.04%, and two of its three seasons vs
R are about zero (-0.2 / -0.1). A's corrected pass ends at -0.05%. About 8 tests were run per pass with no
correction for multiple comparisons. The independent audit's bootstrap (different seed) gave C vs R [-0.60, -0.03] and
A vs R [-1.08, +0.09] for the first run.

B and D sensitivity rows (the player's last team of the prior season instead of his opening team): tuning set both to
zero weight, so both equal R. Every split is in `out/test_verdicts.csv` (first run) and `out/test_verdicts_age543.csv`
(corrected); full printouts are `out/run_points.txt` and `out/run_points_age543.txt`.

### Full grades, pooled (All)

| Method | MAE first / corr. | RMSE first / corr. | Bias first / corr. | r first / corr. | vs Marcel, bias removed (first / corr.) |
|---|---|---|---|---|---|
| Marcel | 0.1120 | 0.1440 | +0.015 | 0.871 | - |
| S | 0.1083 | 0.1421 | -0.003 | 0.873 | -0.8% |
| R | 0.1094 / 0.1092 | 0.1409 / 0.1412 | +0.004 / -0.000 | 0.876 / 0.876 | -1.7% / -1.5% |
| A0 | 0.1096 / 0.1092 | 0.1407 / 0.1406 | +0.010 / +0.008 | 0.878 / 0.878 | -2.1% / -2.0% |
| A | 0.1089 / 0.1086 | 0.1402 / 0.1402 | +0.011 / +0.009 | 0.879 / 0.879 | -2.4% / -2.3% |
| C | 0.1092 / 0.1090 | 0.1405 / 0.1408 | +0.005 / +0.001 | 0.877 / 0.877 | -2.0% / -1.7% |
| D | 0.1096 / 0.1092 | 0.1412 / 0.1412 | +0.004 / -0.000 | 0.876 / 0.876 | -1.5% / -1.4% |
| Combined | 0.1094 / 0.1092 | 0.1408 / 0.1408 | +0.005 / +0.008 | 0.877 / 0.878 | -1.8% / -1.9% |

"Bias removed" = each method's own pooled games-weighted bias subtracted, compared with Marcel's bias-removed RMSE
(0.1433). The ranking holds and A stays on top: Marcel's +0.015 bias is part of what everything beats, but not most of
it. Bias by test season swings for every method (first-run R +0.013 / +0.011 / -0.011; Marcel +0.022 / +0.022 /
0.000), a season-level shift no method sees.

**Forwards vs defense** (corrected run; the first run is similar):
- C helps forwards only: -0.37% vs R [-0.65, -0.08] for forwards, +0.12% for defensemen.
- A helps defensemen most: vs Marcel -2.7% [-5.1, -0.6], vs R -1.2% [-2.5, +0.1].
- On the defense split, C, A0, D and the combined model all fail.

**2025-26** (the season that sank the season study's points model): every new candidate is ahead of Marcel in the
first run (A -1.0%, C -1.1%), but by a small margin that depends on the aging detail. In the corrected run R, D and B
are +0.2% and C is only -0.3%. That is one season, so it cannot show the PP-split overfit is gone. A is ahead of
Marcel and of R in all three seasons in both runs.

## What each idea is, and why it did or didn't work

**A. Goals + on-ice assists.**
- Goals = the season study's combined goals model (shots x xG per shot x finishing).
- Assists = projected ice time x on-ice goals for per minute (regressed with 750 minutes of league average) x
  (primary + secondary assists per on-ice goal for). The assist shares are regressed with about 190 / 350-380
  on-ice goals for forwards and 70 / 480-500 for defense; secondary assists get the heavier regression.
- On-ice assists beat Marcel-per-minute assists on the test (assists RMSE 0.1002 vs 0.1014).
- A0 (same goals, plain per-minute assists) adds only -0.2% to -0.4% over R. So the better goals model moves points a
  little, and the on-ice decomposition adds about as much again.
- Best point estimate in both runs. The idea worth keeping in mind.

**C. PP role done right.**
- Points/game = (projected TOI - projected PP TOI) x non-PP points per non-PP minute + projected PP TOI x PP points per
  PP minute, then hockey aging.
- Projected PP TOI/game: weights 3/1/0 with only 10 games of regression. Tuning found PP time is sticky and recent,
  like total ice time.
- PP points per PP minute are regressed with 125-150 (F) / 375-450 (D) PP minutes of league average.
- The season study's split regressed PP points per *game*, and tuning there chose no regression (K 0), which mixed role
  and efficiency and overfit. Splitting role (minutes) from efficiency (per minute) lets efficiency be regressed
  properly.
- The gain is small (0.25-0.3% beyond R), comes from forwards, and is not driven by the heaviest PP players. The audit
  found C vs R is about -0.5% to -1.1% in the lower three PP-time quartiles and +0.2% in the top quartile.

**B. Teammate quality (roster level).**
- With no shift data, the teammate signal was the ice-time-weighted projected scoring rate of the player's
  opening-night teammates, relative to the teammates his past rate was earned with.
- Tuning chose zero weight on 2013-22, even with the opening-team information available: a change in team-wide
  teammate quality carries no information beyond his own rate.
- This is NOT a test of linemates (see Caveats).

**D. Team context.**
- The ratio of the new team's prior-season goals for (relative to league) to the teams he scored for before.
- First run: tuning picked a weight of 0.1, but the gain on the tuning seasons was only 0.03%, and it existed only with
  opening-team information (with the prior-season team, tuning chose zero). That leak-driven 0.03% is what put D into
  both combined models, and the test punished it (+0.2% vs R in the first run).
- Team scoring is already inside the player's own past rate.

## Caveats and doubts
- **R is test-informed.** The headline "points beat Marcel by 2-2.7%" leans on it. What this study adds out of sample
  is 0.25-0.7% beyond R from A or C, and which of them clears the bar depends on an implementation detail.
- **Aging bug, first run** (above). The corrected run was made after the test had been seen. It is prereg-faithful, but
  it is not a blind read.
- **Linemates were not tested.**
  - The gamecenter play-by-play has no on-ice skater lists.
  - Shift charts would take about 11,000 polite requests (3+ hours), beyond this study's budget.
  - B is a roster-level proxy only. A line-level test is the open item if this is revisited; A's on-ice goals for is
    the closest thing here to a linemate signal.
- **Opening team = the first team listed for the target season.**
  - This is mostly known before opening night, but for a player who joined mid-season it is target-season information.
  - B's rosters (who played for each team in the target season) are target-season membership too.
  - B tuned to zero anyway, so this leak cannot explain B.
  - D's tiny tuning-season gain existed only with this information, and that is what put D into the combined models.
  - None of A, A0, C or R uses team information. The audit found no target-season information in their test
    projections.
  - Shared convention with the season study: a player's F/D group (which picks K) comes from the target-season row.
    Negligible.
- **B's teammate history for 2013-14 targets** drops the 2010-11 season (no projections without earlier data).
- **A and A0 grade points on only three tuning seasons** (2020-22, one of them the 56-game 2020-21). The
  combined-model base choice between C and A was decided by 0.00002 RMSE in the first run (C) and went to A in the
  corrected run.
- **The player bootstrap misses season-level swings** (three test seasons), so per-season numbers are shown
  throughout.
- **Who is graded:** only skaters who played the season before. These are per-game rates; games played is not
  projected.
- **Data:**
  - On-ice goals for come from the NHL stats API season aggregates (EV + PP + SH).
  - About 25 fringe skater-seasons a year (1-2 games, 0 points) have nulls, treated as zero.
  - All 2010-11..2025-26 skater-seasons matched the season lines on games played and on assists = primary + secondary.

## Blind audit (12/5, fresh agent, independent code)
**Verdict: SOUND WITH FIXES.**
- **Reproduction:** its own implementation matched R, C, A and A0 row for row (to about 1e-15) and every pooled,
  per-season, F/D and bias-removed number. It re-derived every tuned setting on 2013-22 independently.
- **Leakage:** none found in the test projections.
- **Prereg integrity:** the hash, the commit order and the grids all match the prereg.
- **Fixes applied here:**
  1. The aging deviation: corrected run added, and both runs are reported.
  2. The 2025-26 claim softened.
  3. The D/combined wording: a leak-driven selection, not a tuning-season accident.
  4. C's pass described as narrow and forward-only.
  5. Parameter counts stated.

## Reproduce
```
python3 nhl/rnd_season_improvements_20261205/fetch_pbp_old.py      # 2017-18..2019-20 play-by-play (~45 min, polite)
python3 nhl/rnd_points_role_20261205/fetch_stats.py                # stats-API season reports (~17 min, polite)
cd nhl/rnd_season_improvements_20261205
python build_ixg.py  > /tmp/build_ixg.txt    # unchanged season-study code
python run_study.py  > /tmp/run_study.txt     # writes out/all_projections.csv.gz
cd ../rnd_points_role_20261205
python run_points.py           > out/run_points.txt          # first run (as read at 18:40 UTC)
python run_points.py --age-543 > out/run_points_age543.txt   # corrected aging
```
`--derive-only` stops before the test seasons. Every number above is in the two printouts or the committed CSVs in
`out/`. Caches and per-row CSVs are git-ignored. The refetched 2017-19 play-by-play lives only in this worktree's
season-study folder (git-ignored).
