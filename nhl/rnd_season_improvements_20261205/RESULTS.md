# Can we beat NHL Marcel at the season level? (R&D 2026-12-05)

Author's question: "can we beat Marcel at the season level, the way ZiPS/Steamer beat it in baseball (3-8%)?"

**Short answer: yes for shots and goals, barely for points.**
- **Shots/game:** the combined model is **6.1% better than Marcel** as measured (RMSE, 95% interval 4.7-7.4%). About
  half of that is level, not skill: league shots fell ~11% over the test seasons and the hockey aging curve projects
  lower. With each method's overall bias removed the gain is **about 3.3%**, the low end of the ZiPS/Steamer 3-8%. On
  the tuning seasons the gain was 4.0%; by test season -3.5 / -7.8 / -7.2%, so the headline leans on 2024-25 and 2025-26.
- **Goals/game:** **4.0% better** (3.0-5.1%). Also inside the range.
- **Points/game:** **1.3% better, not clearly** (the interval crosses zero, and 2025-26 got worse). It fails the rule.
- Two ideas did most of the work: **hockey's own aging curve** (players fade sooner and faster than baseball's curve
  says) and **ice time as the role signal**. Shot quality (xG) helped goals. Splitting out the power play and
  projecting assists on their own did not help.

Research only. Nothing ships from this. **Blind-audited 12/5: SOUND WITH FIXES** (independent recompute matched to 4
digits: baseline 0.3791, ice time -1.7%, aging -5.0%, combined shots -6.1%, goals -4.0%; no leakage found; the
fixes are the wording below). The 95% intervals resample players only; they don't cover season-to-season swings
(3 test seasons). Prereg integrity: the hash and commit order hold; the test seasons were first read in the same run
that produced these results, after the code was committed (an earlier read can't be ruled out from the repo, and
none was found).

## How it was tested

- Rules written and hashed first: `PREREG.md` / `PREREG.sha256` (15:39 UTC, before any candidate saw a test season).
  The code was committed before the single test read (`d3151130`).
- **Baseline:** the exact Part B Marcel from `nhl/rnd_marcel_vs_model_20261205/` (5/4/3 weights, its K's, Tango age
  step peak 27, era step on goals and points). Recomputed here and matched to the digit: shots 0.379, goals 0.0753,
  points 0.144 on the same 2,351 player-seasons.
- **Tuning:** every setting chosen on target seasons 2013-14..2022-23 only. The xG settings (candidate 5) were tuned on
  2020-21..2022-23, the only seasons with three earlier seasons of play-by-play.
- **Test:** 2023-24, 2024-25, 2025-26 pooled. 2,351 player-seasons (skaters who played that season and the one
  before). Graded per game, weighted by games played.
- **Pass rule:** RMSE better than Marcel with a player-bootstrap 95% interval fully below zero, and no single test
  season more than 1% worse.
- **The combined model's recipe was picked from the tuning seasons only:** every idea that helped there went in.

## Headline: each idea vs Marcel (test seasons pooled)

RMSE change vs Marcel (negative = better), with the 95% interval. "By season" = 2023-24 / 2024-25 / 2025-26.

| # | Idea | Stat | RMSE change [95% CI] | By season | Verdict |
|---|---|---|---|---|---|
| 1 | Era step for shots | shots | **-3.1%** [-3.7, -2.3] | +0.2 / -3.6 / -6.3 | PASS (see note) |
| 2 | Ice time x per-60 rate | shots | **-1.7%** [-2.5, -1.0] | -2.0 / -1.5 / -1.6 | PASS |
| 2 | Ice time x per-60 rate | goals | **-1.6%** [-2.2, -1.1] | -1.5 / -1.7 / -1.7 | PASS |
| 2 | Ice time x per-60 rate | points | **-1.2%** [-1.8, -0.7] | -1.3 / -1.1 / -1.2 | PASS |
| 3 | Power-play split | goals | -0.4% [-1.1, +0.3] | -0.6 / -0.9 / +0.2 | FAIL (no clear gain) |
| 3 | Power-play split | points | +0.3% [-1.1, +2.2] | -0.3 / -0.7 / +1.9 | FAIL (worse) |
| 4 | Hockey aging curve | shots | **-5.0%** [-6.0, -4.0] | -2.0 / -6.9 / -6.3 | PASS |
| 4 | Hockey aging curve | goals | -0.8% [-1.9, +0.2] | -0.6 / -2.0 / 0.0 | FAIL (no clear gain) |
| 4 | Hockey aging curve | points | **-1.4%** [-2.8, -0.2] | -1.7 / -3.5 / +0.7 | PASS (marginal) |
| 5 | Shot quality (xG) | goals | **-2.1%** [-3.0, -1.3] | -3.6 / -2.2 / -0.5 | PASS |
| 6 | Assists on their own | points | +0.2% [-0.1, +0.4] | 0.0 / +0.1 / +0.5 | FAIL (worse) |
| | **Combined** | **shots** | **-6.1%** [-7.4, -4.7] | -3.5 / -7.8 / -7.2 | **PASS** |
| | **Combined** | **goals** | **-4.0%** [-5.1, -3.0] | -4.2 / -4.7 / -3.1 | **PASS** |
| | **Combined** | **points** | -1.3% [-3.6, +1.2] | -2.2 / -4.4 / +2.5 | FAIL |

**Note on idea 1:** not blind, and it lost on the tuning seasons (+0.3% worse there), so the combined model left it
out. Part B had already seen it help in 2025-26. It helps only when the league's shot rate is moving; from 2013 to
2023 it was flat, from 2023 to 2026 it fell about 11%. That is a bet on the trend continuing, not a skill.

About 13 idea-by-stat tests were run with no correction for that. Most passes are far from the line; the one to read
with care is aging for points (interval ends at -0.2%).

### Full grades, test seasons pooled (All skaters)

| Stat | Method | MAE | RMSE | Bias | Correlation |
|---|---|---|---|---|---|
| Shots/game | Marcel | 0.2996 | 0.3791 | +0.131 | 0.878 |
| | 1 Era | 0.2875 | 0.3675 | +0.098 | 0.879 |
| | 2 Ice time | 0.2945 | 0.3725 | +0.133 | 0.884 |
| | 4 Aging | 0.2809 | 0.3602 | +0.088 | 0.882 |
| | **Combined** | **0.2775** | **0.3560** | +0.091 | **0.886** |
| Goals/game | Marcel | 0.0568 | 0.0753 | +0.008 | 0.830 |
| | 2 Ice time | 0.0560 | 0.0741 | +0.008 | 0.836 |
| | 3 PP split | 0.0566 | 0.0750 | +0.007 | 0.832 |
| | 4 Aging | 0.0558 | 0.0747 | -0.000 | 0.831 |
| | 5 xG | 0.0558 | 0.0738 | +0.011 | 0.840 |
| | **Combined** | **0.0545** | **0.0724** | +0.007 | **0.844** |
| Points/game | Marcel | 0.1120 | 0.1440 | +0.015 | 0.871 |
| | 2 Ice time | 0.1112 | 0.1423 | +0.017 | 0.874 |
| | 3 PP split | 0.1114 | 0.1445 | +0.014 | 0.869 |
| | 4 Aging | 0.1093 | 0.1420 | -0.002 | 0.874 |
| | 6 Assists | 0.1124 | 0.1443 | +0.015 | 0.870 |
| | Combined | 0.1083 | 0.1421 | -0.003 | 0.873 |

**Forwards vs defense** (RMSE change of the combined model): shots F -6.4% / D -5.2%; goals F -3.8% / D -5.1%;
points F -1.5% / D -0.9% (both intervals cross zero). xG helped defensemen most (-3.6% on its own). Ice time helped
forwards more than defense (shots D interval [-2.0, +0.02] crosses zero). Every split is in `out/test_verdicts.csv`.

### What the combined model is

Picked on the tuning seasons (every idea that lowered tuning RMSE went in: 2, 3, 4, 5; not 1 or 6):
- **Shots/game** = projected ice time/game x projected shots per minute, then the hockey aging curve.
- **Goals/game** = those shots x the player's xG per shot (regressed) x league goals per xG x his finishing (goals
  vs xG, regressed with 80 xG of average).
- **Points/game** = ice time x (non-power-play points per minute + power-play points per minute), then hockey aging.
  The power-play split is what sank it in 2025-26.

**Exploratory, chosen with test knowledge (not out of sample):** keep only the ideas that passed (era + ice time +
aging for shots, xG for goals, ice time + aging for points, no PP split). K's still tuned on 2013-23. Shots -7.7%
[-9.3, -6.2], goals -4.1% [-5.2, -3.0], points -2.0% [-3.5, -0.6] (2025-26 +0.2%). Treat this as the upper end of what
the test can show, since I picked it after seeing the test.

## What helped, what didn't, why

**Helped**
- **Hockey aging (idea 4).** The delta-method curve peaks at about 24-25, then falls about 3% a year at 28-29, rising
  to 6-9% a year in the mid-30s (shots, forwards: 1.24 at 25, 1.09 at 30, 0.83 at 34, relative to age 20). Marcel's baseball step peaks at 27 and drops only
  0.3% a year. So Marcel projects older players too high: its shots bias is +0.02 a game for 18-23 year-olds and
  **+0.24 for 33+**. The hockey curve cuts the 33+ bias to +0.12 and their RMSE from 0.383 to 0.323. The gain is real
  ranking skill, not just a lower overall level: with the bias removed, aging still lowers shots RMSE 1.9%
  (0.356 -> 0.349). For goals it helps the old players too, but young players get a bit worse, so it nets to a tie.
  Tuning used 75% of the curve's strength (lambda 0.75); the reason was not tested (survivor bias would push the
  other way; a likely cause is applying the curve on top of an already-regressed Marcel). Ages 38+ are held flat at
  the 37 value. Survivor bias (players who drop below 20 games leave the pairs) is not corrected.
- **Ice time (idea 2).** Ice time per game is a sticky, recent signal: the best TOI projection weights last season
  heavily (3/1/0) with little regression (15-20 games). Multiplying it by a separately regressed per-minute rate lets a
  player who moved up the lineup carry his new role. Steady 1.2-1.7% gains every season, every stat.
- **Shot quality (idea 5).** Goals = shots x xG per shot x finishing beats plain goals Marcel by 2.1%, and the gain
  is biggest for defensemen (-3.6%). Finishing needs heavy regression (80 xG of league-average finishing added). Part B's shots x shooting % split tied Marcel; adding where the shots come from is what makes it work.

**Didn't help**
- **Power-play split (idea 3).** Tuning seasons said yes (-0.5% goals, -1.5% points), test said no (+1.9% worse on
  points in 2025-26). Tuning picked no regression at all for power-play points, which fits old PP roles too tightly.
  Coaches change PP units; a split built on last year's unit does not see that coming.
- **Assists on their own (idea 6).** Tied (+0.2%; it also tied on the tuning seasons). Two separately regressed parts
  carry no information that regressing their sum does not; the split only adds a second set of estimates.
- **Era step for shots (idea 1).** Helped on the test, hurt on tuning. It only pays when the league trend continues.
  The combined model still carries a +0.09 shots/game bias for that reason: the NHL's shots per game kept falling
  through 2025-26, and nothing built from past seasons sees that.

## Lightning 2025-26 (illustration only; 27 players, per game)

| Player | GP | Shots act / Marcel / combined | Goals act / Marcel / combined | Points act / Marcel / combined |
|---|---|---|---|---|
| Nikita Kucherov | 76 | 3.04 / 3.38 / 3.16 | 0.58 / 0.43 / 0.42 | 1.71 / 1.48 / 1.35 |
| Brandon Hagel | 71 | 3.01 / 2.43 / 2.47 | 0.51 / 0.36 / 0.38 | 1.04 / 0.93 / 0.92 |
| Jake Guentzel | 81 | 2.72 / 2.98 / 2.77 | 0.47 / 0.44 / 0.44 | 1.09 / 0.97 / 0.89 |
| Brayden Point | 63 | 2.05 / 2.63 / 2.52 | 0.29 / 0.52 / 0.53 | 0.79 / 1.05 / 1.00 |
| Anthony Cirelli | 71 | 1.76 / 1.85 / 1.85 | 0.32 / 0.27 / 0.28 | 0.73 / 0.62 / 0.61 |
| Victor Hedman | 33 | 1.52 / 2.19 / 2.00 | 0.03 / 0.15 / 0.14 | 0.52 / 0.77 / 0.65 |
| Darren Raddysh | 73 | 2.90 / 1.36 / 1.31 | 0.30 / 0.08 / 0.07 | 0.96 / 0.42 / 0.40 |
| Ryan McDonagh | 48 | 0.81 / 1.06 / 0.94 | 0.13 / 0.04 / 0.05 | 0.44 / 0.35 / 0.30 |
| Yanni Gourde | 82 | 1.39 / 1.65 / 1.49 | 0.11 / 0.15 / 0.15 | 0.34 / 0.49 / 0.41 |

Team-wide (27 players): shots RMSE 0.544 -> 0.513, bias +0.070 -> +0.007; goals 0.108 -> 0.106; points 0.202 ->
0.201 but bias -0.011 -> -0.048. The aging curve pulls the 30-plus core down (Kucherov, Guentzel, Hedman, McDonagh,
Gourde), which was right for shots and wrong for Kucherov's points. Neither method saw Raddysh's breakout (2.9 shots,
0.96 points) or Hagel's step up. Full table: `out/lightning_2025_26.csv`.

## Caveats

- **Idea 1 is not blind** (Part B had seen 2025-26). The combined model does not use it.
- **The aging curve was fit on 2010-23 pairs,** the same years K was tuned on. The test seasons are untouched.
- **xG was tuned on three seasons,** one of them the 56-game 2020-21 season. The xG model was fit on 2017-23 shots
  only. It over-predicts 2025-26 goals by about 10% (8,319 xG vs 7,572 goals), which the "league goals per xG" step
  absorbs. 2017-18 and 2018-19 play-by-play have no rink side; the attacked net came from the side a team shot at most
  that period, which matches the official side on 99.8-100% of attempts in 2019-25. Play-by-play shots on
  goal and goals match the season lines in every season 2017-26 (0 players off by more than 3 shots).
- **Who is graded:** only skaters who also played the season before. Rookies are in no row, for any method.
- **Per-game rates, not totals.** Games played (injuries, scratches) is not projected here.
- **The bias problem remains:** every method still over-projects shots (+0.09 a game for the combined model) because
  league shot rates fell through 2025-26.
- **Points miss 2025-26** in both the combined and the PP-split versions. That season is the one to watch if this is
  revisited.

## Reproduce

```
python3 nhl/rnd_season_improvements_20261205/fetch_pbp_old.py          # 2017-18..2019-20 play-by-play (~45 min, polite)
cd nhl/rnd_season_improvements_20261205
python build_ixg.py   > out/build_ixg.txt         # ixG per player-season + xg_fit.json
python run_study.py   > out/run_study.txt         # baseline check, tuning, test, Lightning
python diagnostics.py > out/diagnostics.txt       # exploratory follow-ups (bias, age bands, best-of)
```
`build_ixg.py` reads 2020-21..2025-26 play-by-play from the main checkout's
`nhl/rnd_shots_goalies_st_20261119/cache_pbp/` (`--old-cache` to point elsewhere). `run_study.py --derive-only` stops
before the test seasons. Every number above is in `out/run_study.txt` or `out/diagnostics.txt` (committed). The
per-row CSVs are git-ignored and are regenerated by the scripts.
