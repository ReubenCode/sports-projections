# Points/game vs Marcel: real linemates (5v5 shift charts). Pre-registration (2026-12-05, before any test read)

Question: do a player's actual linemates (who he is on the ice with at 5v5) improve the season-level points/game
projection beyond R (ice time + hockey aging) and the role ideas (A on-ice assists, C PP role) of
`nhl/rnd_points_role_20261205/`? Research only; nothing ships from this.

Background (audited studies, so not new evidence): R = TOI_proj x points/min x hockey aging is -2.0% vs Marcel
(corrected run; chosen by the season study after it saw the test). A (-2.67%, -0.69% vs R) and C (-2.25%, -0.25% vs R)
add a few tenths over R with verdicts that flip on an aging detail. Roster-level teammates (B) tuned to zero weight.
Linemates were untested because play-by-play has no on-ice lists; shift charts now exist.

## Data (only seasons before the target feed any projection; 2026-27 is never read)
- Season lines `~/sql_practice/nhl/nhl_skaters.csv` (as the earlier studies): gp, points, pp_points, toi_per_gp_min, age.
- Shift charts `nhl/cache_shiftcharts/<season>/` (NHL stats API), 2017-18..2025-26 regular season. Games the API has no
  chart for (a block at the end of 2024-25) are filled from the official HTML time-on-ice reports with the merged
  fallback `nhl/scouting_reports/nhl_data.py` (polite); games with neither are dropped from the on-ice sums (rates are
  per minute / per on-ice goal, so a dropped game only lowers exposure). Counts printed by season.
- Play-by-play caches (2017-20 season-study folder, 2020-26 rnd_shots_goalies_st). 5v5 events = situationCode 1551.
- `build_onice.py`: per-second on-ice matrix from shifts; 5v5 seconds = 5 skaters + goalie for both teams by shift counts;
  an event at second T is credited to the skaters on the ice in second T-1 (shift ending at the goal = on; coming on at
  that second = off). Per skater-season: 5v5 TOI, on-ice 5v5 GF, GA, xGF, xGA (season study's xG design, refit on the
  same 2017-23 rows; per-season xG totals must match its xg_fit.json), individual 5v5 goals / primary / secondary
  assists, pbp points (all strengths), last team; per team-season pairs: shared 5v5 seconds for every two skaters.
- Data checks printed before anything is graded: on-ice 5v5 goals with 5 skaters per side (expect > 98%), scorer in the
  on-ice set (expect > 99%), pbp points vs season-line points, games with no chart by season.
- Stats-API season reports (`../rnd_points_role_20261205/fetch_stats.py`, refetched politely) for PP TOI (C pieces).
- Season-study outputs rebuilt by re-running `build_ixg.py` + `run_study.py` unchanged (done: printouts identical).

## Seasons, population, grading (same as the points study)
- **Tuning targets 2018-19..2022-23** (shifts + pbp start 2017-18, so a 2018-19 target has one prior shift season and a
  2019-20 target two; 2019-20 and 2020-21 are short seasons; stated). **Test 2023-24, 2024-25, 2025-26 pooled, read once.**
- Graded rows: the points study's population (gp > 0 in target and prior season): the same 2,351 test rows.
  Per game, weighted by target games played: MAE, RMSE, bias, r, RMSE with each method's own pooled bias removed;
  pooled and per test season; All, F, D. Bootstrap: 2,000 player resamples, seed 7 (`season_lib.boot_diff`).
- **Pass rules** (as the points study): (1) beats Marcel: 95% interval of the pooled RMSE change entirely below zero and
  no test season more than 1% worse than Marcel; (2) adds beyond R: the same test vs R. PASS = both.
  Also reported, no pass rule: vs A and vs C (corrected run). ~5 tests, no multiple-comparison correction (stated).
- Split reported for every candidate: players whose target-season opening team differs from their last team of T-1
  (team changers; the split uses target info for grading only, never for a projection).

## Comparators (frozen, reproduced first)
- **M** Marcel (Part B), must reproduce 0.1440 on the 2,351 rows.
- **R** corrected reference (points study `--age-543`): TOI_proj x Marcel points/min (K F1000 / D1200 min, era step)
  x hockey points aging (lambda 0.75, age-at-earning weighted 5/4/3). Must reproduce RMSE 0.1412 (-2.00% vs M).
- **A, C** from the points study corrected run (re-run unchanged; must reproduce its printout).

## Linemate quality (pre-season info only)
- rel_j(s) = skater j's R-style projection for season s from seasons before s: Marcel points/min (5/4/3 on TOI, era
  step, R's K) x hockey aging multiplier (lambda 0.75), divided by the positional league rate; no prior NHL season = 1.0.
- LQ_i(s; q) = sum_j sec_ij(s) rel_j(q) / sum_j sec_ij(s), over same-team skaters j (F and D) with shared 5v5 seconds.
- **q_new(T)** = LQ from **T-1 pairs on the player's last T-1 team** with rel_j(T) (linemates' projections for T,
  data <= T-1). Assumes his T-1 deployment carries over; target-season moves are not seen (intended: no target info).
- **q_hist(T)** = sum_s w_s toi5_i(s) LQ_i(s; s) / sum_s w_s toi5_i(s), s in T-1..T-3 (>= 2017-18), weights 5/4/3,
  pairs on all his teams in s, rel_j(s) (linemate quality as it stood when his rate was earned).
- Missing (no pairs) -> multiplier 1.

## Candidates (tuned per F/D on targets 2018-22, coordinate descent 2 passes, grids below)
- **L1r** = R x (q_new / q_hist)^beta. beta in {-0.5, -0.4, ..., 1.5}. (Change in linemate quality vs when he earned it.)
- **L1a** = R x q_new^beta, same grid. (Players on good lines regress to a higher level than Marcel's league mean.)
- **L2** (on-ice decomposition) = [TOI5_proj x GF_proj x IPP_proj + max(TOI_proj - TOI5_proj, 0) x NF_proj] x aging:
  - TOI5_proj: 5v5 minutes per game (per game with a chart), weights 3/1/0, K_t games of positional league rate,
    K_t grid 0..60 step 5, tuned on actual target 5v5 TOI/game.
  - GF_proj (on-ice 5v5 GF per 5v5 minute): per season X_s = (1-omega) GF5 + omega xGF5 x (league GF5/xGF5 in s);
    Marcel 5/4/3 on toi5, era step, regressed with K_g minutes toward prior P = league GF5/min (group, T-1) x q_new^rho.
    omega in {0, .25, .5, .75, 1}; K_g grid 0..20000 step 250; rho grid 0..1.5 step 0.1.
  - IPP_proj = 5v5 points (G + A1 + A2) per on-ice 5v5 GF, Marcel 5/4/3 on GF5, no era, K_i goals of positional league
    IPP, grid 0..300 step 5.
  - NF_proj = non-5v5 points per non-5v5 minute: (season-line points - 5v5 points) / (TOI - toi5), Marcel 5/4/3 on that
    TOI, era step, K_n grid 0..8000 step 100.
  - TOI_proj and aging (points curve, lambda 0.75, age 5/4/3) as R. Shift history only from 2017-18.
  - **L2-0** (diagnostic, graded the same way): L2 with rho fixed at 0. L2 vs L2-0 = the linemate part of L2.
- **L3** = L2 with the non-5v5 piece split as C: PPTOI_proj x PP points/PP min (C's frozen corrected-run weights/K's)
  + max(TOI_proj - TOI5_proj - PPTOI_proj, 0) x other points/other min (Marcel 5/4/3, era, K_o grid 0..8000 step 100).
  (A's on-ice-assists idea is the IPP x on-ice GF core of L2; A's xG goals model is not mixed in: stated.)
- L2/L3 parameters except K_t are tuned jointly on points/game error.

## Stickiness (descriptive, all consecutive season pairs 2017-18 -> 2025-26, before/independent of the test)
Year-to-year Pearson r, F and D, players with >= 20 on-ice 5v5 GF (IPP) or >= 300 5v5 min (others) in both seasons, also
split same team vs changed team: IPP, on-ice GF/60, xGF/60, LQ (with rel measured each season), share of 5v5 linemate
time with the team's top-6 F / top-4 D (by team 5v5 TOI), top linemate the same player (share).

## Illustration
Lightning 2025-26 (Point, Guentzel, Kucherov, Hagel, Cirelli, Hedman, Raddysh): 2024-25 top linemates (shared 5v5 min),
q_new, q_hist, IPP, on-ice GF/60, and M / R / L* projections vs actual. Illustration only.

## Order of work
PREREG hashed and committed -> code committed -> derive-only run (tuning seasons only) -> single test read -> results
committed -> blind audit (fresh agent, own code from raw shifts + pbp) -> fixes.
