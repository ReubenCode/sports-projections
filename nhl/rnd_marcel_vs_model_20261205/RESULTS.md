# NHL Marcel at the season level (R&D 2026-12-05)

Question: how good is Tom Tango's Marcel (weighted 5/4/3 seasons, regressed toward the league average, small age step) for
NHL skaters' shots, goals and points per game, and does splitting goals into shots x regressed shooting % beat it?

Blind-audited 12/5 (independent recompute from the primary inputs): every number reproduced, no leakage found; verdict
SOUND WITH FIXES (wording). Season-level part of a larger study; the game-level part used private code and is not included.

## Part B: season level, NHL Marcel

**Data.** Season lines 2010-11..2025-26 (`~/sql_practice/nhl/nhl_skaters.csv`, read as a CSV; the 2026-27 partial
season is never read). Graded: skaters who played in the target season and the season before. Grades are per game,
weighted by games played.

**How Marcel was set (target seasons 2013-14..2022-23 only).**
- Regression amount K, in "weighted games" of league average (a full 82-game player has 12 x 82 = 984):

| Stat | Forwards K | Defense K | Same as adding this many games of last season |
|---|---|---|---|
| Shots/game | 40 | 40 | 8 (F) / 8 (D) |
| Goals/game | 105 | 160 | 21 (F) / 32 (D) |
| Points/game | 50 | 50 | 10 (F) / 10 (D) |

  Shots barely need regressing; they are a stable skill. Goals need the most: a goal is a shot plus luck.
- Age step, peak **27** (an assumption, not derived; MLB Marcel uses 29) with Tango's MLB sizes (+0.6% per year under
  27, -0.3% per year over). It lowered the error a little for all three stats, so it stays.
- Era step (scale old seasons to last season's league rate): kept for goals and points; not for shots (it did not
  help in 2013-23). Part A, derived through 2025-26, does use it for shots.

**Test seasons 2023-24, 2024-25, 2025-26 pooled** (2,351 player-seasons, 999 players; nothing here was used to pick
anything):

| Stat | Method | MAE | RMSE | Bias | Correlation |
|---|---|---|---|---|---|
| Shots/game | **Marcel** | **0.300** | **0.379** | +0.131 | **0.878** |
| | Marcel, no age | 0.306 | 0.387 | +0.132 | 0.873 |
| | 3-year average | 0.321 | 0.415 | +0.117 | 0.856 |
| | Last season | 0.308 | 0.406 | +0.074 | 0.864 |
| Goals/game | **Marcel** | **0.0568** | **0.0753** | +0.008 | **0.830** |
| | 3-year average | 0.0613 | 0.0858 | +0.004 | 0.793 |
| | Last season | 0.0685 | 0.0969 | +0.002 | 0.756 |
| Points/game | **Marcel** | **0.112** | **0.144** | +0.015 | **0.871** |
| | 3-year average | 0.120 | 0.157 | +0.007 | 0.851 |
| | Last season | 0.126 | 0.165 | +0.003 | 0.843 |

Marcel minus last season (player bootstrap, 95%): shots RMSE -0.027 [-0.040, -0.015]; goals -0.022 [-0.027, -0.016];
points -0.021 [-0.025, -0.016]. **Improvement over last season (RMSE): shots 7%, goals 22%, points 12%.** (The shots figure is conservative: the
headline row skips the era step, which helps on 2025-26.)
Marcel has the lower RMSE in every test season, for forwards and for defense (one MAE exception: last season edges it on shots in 2025-26, 0.286 vs 0.289). The 5/4/3 weighting matters: the plain 3-year
average is worse than Marcel everywhere and, for shots, worse than last season alone.

**The shots bias is large (+0.13 a game).** League shots per skater-game fell from 1.74 (2022-23) to 1.55 (2025-26).
Any method built on past seasons projects too many. Scaling old seasons to last season's league rate cuts it (2025-26
bias +0.13 → +0.06; RMSE 0.368 → 0.345), but that step did not help in the 2013-23 seasons it was chosen on, so the
headline row does not use it.

### The improvement test: goals = Marcel shots x regressed shooting %

Shooting % = career, each season scaled to last season's forward or defense league rate, plus 300 shots of league
average (the 12/5 Lightning study's method; this version uses only seasons before the target).

| Goals/game, test pooled | MAE | RMSE | Bias | Correlation |
|---|---|---|---|---|
| Plain Marcel | 0.0568 | 0.0753 | +0.008 | 0.830 |
| Shots x sh% (300 shots) | 0.0566 | 0.0744 | +0.013 | 0.839 |
| Shots x sh% (no regression) | – | 0.0866 (mean of seasons) | | 0.790 |

Split minus plain (player bootstrap, 95%): MAE -0.0002 [-0.0013, +0.0009], RMSE -0.0009 [-0.0022, +0.0004].
Forwards and defense alike: both intervals cross zero.
**Verdict: the split does not clearly beat plain Marcel on goals.** It ranks players slightly better (correlation
0.839 vs 0.830) but inherits the shots bias. Regressing the shooting % is the part that matters: without it the
split is much worse (RMSE 0.087). 150 or 600 shots instead of 300 changes almost nothing.


## What this means

- **Marcel is a strong, cheap baseline for season-level projections.** It beats "last season only" by 7% (shots), 22%
  (goals) and 12% (points). Shots barely need regressing (a stable skill); goals need the most (a goal is a shot plus luck).
- Splitting goals into Marcel shots x regressed shooting % does not clearly beat plain Marcel on goals (it ranks players
  slightly better but inherits the shots bias). The follow-up study `nhl/rnd_season_improvements_20261205` tests more ideas.

## Caveats

- **Out of sample.** K, age and era were picked on 2013-23 only; the 300-shot shooting-% amount came from the 12/5 Lightning
  study, which used data through 2025-26 (including the test seasons; its curve was flat from 200 to 500).
- **The age step** uses peak 27 with Tango's MLB sizes, not fitted for hockey (the follow-up study fits a hockey curve).
- **Who counts.** Only players who also played the season before are graded.
- **League shot rate fell** from 1.74 (2022-23) to 1.55 (2025-26) shots per skater-game, so every past-season method projects
  too many shots (+0.13 a game); scaling old seasons to last season's league rate cuts it about in half.

## Reproduce

```
cd nhl/rnd_marcel_vs_model_20261205
python part_b_season.py > out/part_b_stdout.txt   # season-level study; also writes out/marcel_K.json
```
Data: season lines from `mlb_projections/fetch_nhl.py` (NHL stats API) in DATA_DIR. Every number above is in
`out/part_b_stdout.txt` and the `out/part_b_*.csv` summaries.
