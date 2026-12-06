# Points/game vs Marcel: role and teammates. Pre-registration (2026-12-05, written before any candidate touches a test season)

Question: can NHL points/game beat Marcel at the season level by modelling the coach-driven role (ice time, power-play
time, on-ice scoring) and the teammates/team around the player? Research only; nothing ships from this.

Background (`nhl/rnd_season_improvements_20261205/`, audited): shots and goals beat Marcel; points did not (combined
-1.3% [-3.6, +1.2], 2025-26 +2.5%). The PP split there overfit (tuning chose ~0 regression on PP points per game) and
separate Marcel assists tied. **Known test results I build on (so they are not new evidence):** ice time x rate for
points -1.2% (passed), hockey aging for points -1.4% (marginal pass), and the exploratory "ice time x rate + hockey aging,
no PP split" -2.0% [-3.5, -0.6] (2025-26 +0.2%), which the season study chose *after* seeing the test. Reference R below
is that model, so every new idea is also graded against R: beating Marcel by riding R is not a new finding.

## Data (only seasons before the target feed any projection; 2026-27 is never read)
- Season lines `~/sql_practice/nhl/nhl_skaters.csv` (CSV, 2010-11..2025-26): gp, goals, assists, points, pp_points,
  toi_per_gp_min, teams (chronological list).
- NHL stats API season reports, 2010-11..2025-26 (`fetch_stats.py`, cached raw): per player-season on-ice goals for by
  strength (EV/PP/SH), EV/PP/SH TOI, PP TOI, primary and secondary assists (all strengths); team goals for and games.
- The season study's combined goals model and its pieces (TOI/game projection 3/1/0 K F15/D20, hockey aging curves
  lambda 0.75), rebuilt by re-running its `build_ixg.py` + `run_study.py` unchanged (the 2017-18..2019-20 play-by-play
  cache it needs was refetched with its own `fetch_pbp_old.py`). Rebuild must reproduce its published test RMSEs
  (Marcel points 0.1440, combined goals 0.0724, combined points 0.1421) before anything here is graded.
- **No shift data.** The gamecenter play-by-play has no on-ice skater lists (checked: goal events carry only scorer and
  assisters). Shift charts would be ~11,000 polite requests (3+ hours), beyond this study's budget, so linemate-level
  teammate quality (idea b as posed) is NOT tested; b is adapted to roster-level teammate quality (below). On-ice goals
  for come from the stats API's season aggregates, which need no shifts.

## Seasons, population, grading (same as the season study)
- Tuning (derive) target seasons **2013-14..2022-23**; anything needing the combined goals model (xG priors) can only
  be graded on derive targets **2020-21..2022-23** and says so. Test **2023-24, 2024-25, 2025-26 pooled**, read once.
- Graded: skaters with gp > 0 in the target and the season before; the same 2,351 test player-seasons for every method.
  Per game, weighted by target games played: MAE, RMSE, bias, r; pooled and per test season; All, F, D.
- Bootstrap: 2,000 player resamples (all of a player's test seasons together), seed 7. The audit of the season study
  noted this misses season-level swings, so per-season results are always shown next to it.
- **Team assignment.** A player's team in the target season = the first team listed for him that season ("opening
  team"). This is target-season information that is mostly known before opening night (offseason moves), but for a
  player who joined a team mid-season it is not; it is flagged as a mild leak in B and D and a sensitivity row uses
  his last team of the prior season instead (pure pre-season info).

## Comparators
- **M = Marcel** (Part B, unchanged: 5/4/3, K F50/D50 games, era step, Tango age peak 27). Must reproduce 0.1440.
- **S = season-study combined points** (PP split + ice time x rate + hockey aging), rebuilt unchanged. 0.1421.
- **R = reference** = projected TOI/game (season study, frozen) x points per minute (Marcel per minute: 5/4/3 on TOI,
  era step, K_r minutes of positional league rate, grid 0..8000 step 100, per F/D) x hockey points aging (lambda 0.75,
  frozen). K_r re-tuned on derive 2013-22. Test-informed in structure (see above).

## Candidates (each = R with one change; K's tuned per F/D on derive seasons, coordinate descent, 2 passes)
**A. Goals + assists from on-ice scoring.** points/game = G + Ast.
  G = the season study's combined goals model (combined shots x xG per shot x finishing; frozen; it passed: -4.0%).
  Ast = TOI_proj/game x onGF x (P + Sec) x hockey assists aging (lambda 0.75, frozen), where
  onGF = on-ice goals for (all strengths) per on-ice minute, Marcel per minute (5/4/3 on TOI, era step, K_gf minutes of
  positional league rate, grid 0..20000 step 250); P = primary assists per on-ice goal for, Sec = secondary assists per
  on-ice goal for, each Marcel over on-ice goals for (5/4/3, no era, K_p and K_s on-ice goals of positional league
  share, grid 0..1000 step 10). K_gf, K_p, K_s tuned jointly on assists/game error over derive 2013-22.
  Derive points RMSE of A (vs M and R) is reported on 2020-22 only (G needs xG priors).
  **A0 (attribution only, same pass rule):** G + R-style assists (TOI_proj x assists per minute, K tuned like K_r,
  hockey assists aging). A vs A0 isolates the on-ice decomposition; A0 vs R isolates the better goals model.
**B. Teammate quality (roster level, adapted).** points/game = R x (TQ_new / TQ_old)^beta.
  TQ(team T, season s, excluding player i) = sum_j w_j r_j / sum_j w_j over the other skaters whose opening team in s
  is T; r_j = j's R-style projected points per minute for s divided by his positional league rate (built only from
  seasons before s; no-history players = 1.0); w_j = j's projected TOI/game for s x min(gp_j in s-1, 82), no-history
  players gp 10. TQ_new = TQ(opening team in y, y). TQ_old = his own 5/4/3 x TOI weighted mean over seasons y-1..y-3
  of TQ(his opening team in s, s) -- the environment his past rate was earned in. beta in 0..1.5 step 0.1.
**C. Power-play role done right.** points/game = (TOI_proj - PPTOI_proj) x nonPP points per nonPP minute
  + PPTOI_proj x PP points per PP minute, then hockey points aging.
  PPTOI_proj = PP TOI/game, Marcel per game with the era step (= share of league PP time), weights chosen from
  {5/4/3, 6/3/1, 3/1/0}, K_pt games of positional league PP TOI/game (grid 0..300 step 5), tuned on PP TOI/game error
  (derive 2013-22; heavy regression allowed). nonPP rate: Marcel per nonPP minute, 5/4/3, era, K1 (0..8000 step 100).
  PP rate: Marcel per PP minute, 5/4/3, era, K2 PP minutes (0..3000 step 25). K1, K2 tuned on points error.
  nonPP TOI floored at 0.
**D. Team context.** points/game = R x (P(T_new) / H_i)^beta. Team scoring rel_s(T) = team goals for per game in s /
  league goals for per game in s. P(T) = 1 + rho (rel_{y-1}(T) - 1), rho in 0..1 step 0.1 (regression of team
  scoring). H_i = his 5/4/3 x TOI weighted mean of rel_s(his opening team in s) over y-1..y-3. beta in 0..1.5 step 0.1.
  Franchise moves: WPG 2011-12 <- ATL, UTA 2024-25 <- ARI; expansion VGK 2017-18 / SEA 2021-22 get rel 1.
  Sensitivity (B and D): T_new = his last team of y-1 instead of the opening team (reported, not a verdict).

## Combined model (structure from derive seasons only, then tested once)
Base = the lowest derive points RMSE among R, C and A on targets 2020-21..2022-23 (the window all three share).
B and/or D multiply the base if each lowered derive points RMSE vs R on 2013-22; their beta/rho re-tuned on top of the
base (on 2020-22 if the base is A, else 2013-22). Graded with the same rules.

## Pass rules (All skaters, points/game; ~8 tests, no multiple-comparison correction)
1. **Beats Marcel** (season-study rule): pooled RMSE minus Marcel has a 95% player-bootstrap CI entirely below zero,
   and no single test season is more than 1.0% (relative) worse than Marcel.
2. **Adds beyond R**: pooled RMSE minus R has a CI entirely below zero, and no test season >1.0% worse than R.
Verdict PASS = both. A candidate passing 1 but not 2 is reported as "beats Marcel only through R". Each result is
also shown vs S, per season, F/D, and with each method's overall (pooled GP-weighted) bias removed.
