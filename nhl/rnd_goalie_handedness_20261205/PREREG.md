# Goalie handedness and shot side: is there a lasting weak side, and does it help projection? Pre-registration (2026-12-05)

Owner's question: "There's no way every goalie is just average. Did we ever consider left- vs right-handed goalies, or
left-handed goalie vs right-handed skaters, or where the shot is taken from?" Handedness has never been tested here.
Background (12/5 study `nhl/rnd_goalie_projection_20261205/`): goalie talent spread ~.006 save %, one season's luck ~+/-.008,
Marcel K 22,400 weighted = 4,480 last-season shots; shot quality (GSAx) tied Marcel; test Marcel RMSE .01308.
Research only. Nothing ships; no site, model, grading or crontab change. Nothing from the paid betting models is read.
When this file is hashed, no shot outcome has been computed for this study (only the api-web landing format for one
goalie and the cache folder listing were looked at).

## Data
- **Shots:** cached api-web play-by-play (gzipped JSON, read-only, main checkout): 2017-18..2019-20
  `nhl/rnd_season_improvements_20261205/cache_pbp/`, 2020-21..2025-26 `nhl/rnd_shots_goalies_st_20261119/cache_pbp/`.
  2026-27 (partial) is not used. Parser = the 12/5 `build_gsax.py` parser (same attempt types, strength, empty net, penalty
  shots, rebound, rush, shot type, attacked-net rule) plus shooter id, period and the normalised coordinates.
- **Study shots:** unblocked attempts (shot on goal, missed shot, goal), regular season, no shootout, no empty net, no
  penalty shot, with coordinates and a goalie in net (`goalieInNetId`). SOG = shots on goal + goals.
- **xG:** the 12/5 design refit on 2017-18..2022-23 exactly as `build_gsax.py` (asserted: coefficients match
  `nhl/rnd_season_improvements_20261205/xg_fit.json` to 1e-4). Scaled per season so league xG = league goals (Parts A, B,
  season-level C); the shot-level check uses the PRIOR season's scale (prospective).
- **Handedness:** api-web `player/{id}/landing` `shootsCatches` (and `position`) for every shooter and goalie in the study
  shots, cached git-ignored in `cache/handedness.csv` (`fetch_handedness.py`: <=4 requests/s, 3 retries). Coverage is
  asserted; every missing id is listed, and shots with a missing hand are dropped from the hand splits only.
- **Season lines** (season-level C): `~/sql_practice/nhl/nhl_goalies.csv` read as CSV, as in the 12/5 study.

## Geometry (the honest limit)
Public play-by-play gives where the shot was TAKEN, not where it entered the net, so "glove side" is approximated by the
side of the ice the shot came from. Coordinates are normalised so the attacking team shoots at the net at x = +89 by a
180-degree rotation, (x, y) -> (sign*x, sign*y), sign from the 12/5 attacked-net rule (handedness is preserved).
- **Which y-sign is the attacker's left (AL)** is set from data, not assumed, using shot LOCATIONS only (no outcomes),
  derive seasons 2017-18..2022-23: defensemen's unblocked attempts with normalised x < 55 (point shots). Left-shot D play
  the left point. AL = +1 if >= 60% of left-shot D point shots (y != 0) have y > 0 AND <= 40% of right-shot D point shots
  do; AL = -1 for the mirror; otherwise the study stops and reports. Checked per season 2017-18..2025-26 (locations
  only); a season that fails the per-season check is dropped from all side analyses. Cross-check printed: Ovechkin
  (8471214, right shot, one-timers from the left circle) should take most of his shots from the attacker's left.
- **Origin side:** y_al = AL * y_norm. |y_al| <= 3 ft = **center**; y_al > 3 attacker's left; y_al < -3 attacker's right.
- **Goalie's glove side:** the goalie faces the shooter, so the attacker's left is the goalie's right. Catches L (regular
  glove on the left hand): glove side = attacker's RIGHT. Catches R: glove side = attacker's LEFT.
- **Shooter vs goalie hand:** same-hand = shooter shoots L vs catch-L goalie, or R vs R; else opposite-hand.
- **Off-wing:** a shooter taking the shot from the side opposite his stick hand (left shot from the attacker's right,
  right shot from the attacker's left). Strong side = the same side as his stick hand. Center shots are neither.

## Windows
- **Part C tuning targets: 2018-19..2022-23. Test: 2023-24, 2024-25, 2025-26, read once.**
- Parts A and B are descriptive; their reported numbers use 2017-18..2025-26 and are computed in the same run as the
  single test read, after the Part C code is committed. `--derive-only` computes A and B on 2017-18..2022-23 only and
  stops before any test-season outcome is read.
- Exception (requested by the owner's brief): before any candidate is tuned, `run_study.py --reproduce` recomputes the
  12/5 Marcel baseline (K 22,400, same graded rows) and asserts the published test RMSE .01308 (and derive RMSE). This
  reads test-season save % for the already-published baseline only; no candidate number exists at that point.

## Part A. League-level facts (descriptive, 2017-18..2025-26)
Two measures per group: **save %** on SOG, and **goals / xG** (season-scaled xG, all unblocked attempts in the group;
1.00 = as many goals as the shot locations/types predict). Goals / xG is the primary measure, because the side and
the shooter change shot quality. 95% CIs by goalie-cluster bootstrap (all of a defending goalie's shots move together;
2,000 resamples, seed 7), for each group and for each difference. Groups:
A1 goalie catch hand (L vs R); goalies, goalie-seasons, SOG and share of shots shown.
A2 shooter hand x goalie catch hand (4 cells) and same-hand vs opposite-hand.
A3 origin side relative to the goalie's glove (glove / center / blocker), all goalies and by catch hand.
A4 off-wing vs strong-side shooters (all shooters; forwards; defensemen), and the same split by same/opposite hand.
A5 the A2/A3/A4 headline differences repeated at 5v5 only.

## Part B. Is a goalie's weak side a lasting skill or luck?
Goalie-season split values, in save %-above-expected units: for a group s, g_s = (xGA_s - GA_s) / SOG_s
(xGA season-scaled). **Side split** D_side = g_glove - g_blocker (center excluded). **Hand split**
D_hand = g_same - g_opposite. Reference: the overall g (GSAx per SOG), same procedures.
- Eligible: goalie-seasons with 1,000+ SOG (primary) and 500+ (reported).
- **Chance null by permutation:** within each goalie-season, shuffle the split label (side or hand) across his shots
  (kills any split skill, keeps his overall level and the xG of every shot), 1,000 permutations, seed 7.
- B1 spread: observed variance of D across goalie-seasons vs the permutation null (mean, 95th percentile, p-value);
  true-talent variance = observed - mean permuted; sd_true. Analytic noise (sum xg(1-xg)/SOG^2 per side) also shown;
  goalie-bootstrap 95% CI on var_true (analytic version).
- B2 year to year: Pearson r of D between consecutive seasons (both 1,000+ SOG), vs its permutation null
  (each season shuffled independently): r, null 2.5/97.5%, one-sided p.
- B3 split half: within each goalie-season, games in date order split odd/even; r(D_odd, D_even), Spearman-Brown
  full-season reliability, vs permutation null.
- B4 **shots for signal = noise:** N_sn = mean(noise_var_i x N_i) / var_true, N_i = SOG in the two compared groups. If
  var_true <= 0 (or its CI includes 0) report "no detectable signal" and the lower bound on N_sn from the upper 95% bound
  of var_true. Same for the overall g as a reference.

## Part C. Does it help projection?
### C-season: next-season save %, graded exactly as the 12/5 study
Baseline = 12/5 goalie Marcel, K0 = 22,400 (weighted), its 246 test goalie-seasons, RMSE weighted by target-season shots.
Each candidate changes one thing; K0 stays fixed; the new parameter is tuned on targets 2018-19..2022-23 by shots-weighted
RMSE. Goalies without play-by-play priors (or a hand) get no adjustment.
- **C1 catch-hand prior:** regress toward the league + mu for catch-R goalies (0 for catch L):
  proj = lg + mu + sum(w n (dev - mu)) / (sum w n + K0), mu grid -0.010..+0.010 step 0.0005.
- **C2s side-split adjustment:** the split only matters through the mix of shots he will face, since the overall number
  already contains it: dev = g_bar + Delta * D / 2 with Delta = share_glove - share_blocker of SOG. adj =
  (Delta_next - Delta_past) * D_hat / 2; Delta_past = his 5/4/3 x SOG weighted share over prior pbp seasons (Y-3..Y-1),
  Delta_next = league Delta for goalies of his catch hand in Y-1; D_hat = D_raw * N_eff / (N_eff + K_D), D_raw from
  5/4/3-weighted sums per side, N_eff = 4 / (1/N_glove + 1/N_blocker) (weighted SOG). K_D grid
  {0, 1k, 2k, 5k, 10k, 20k, 50k, 100k, 200k, 500k, 1M, inf} (inf = Marcel). Expected near-null by construction
  (a goalie's side mix barely changes); included because the owner asked; the shot-level check is the sharper test.
- **C2h shooter-hand adjustment:** C2s with Delta = share same-hand - share opposite-hand.
- **Pass rule (as 12/5):** PASS if the pooled 2023-26 RMSE change vs Marcel has a goalie-bootstrap 95% CI entirely below
  zero (2,000 resamples, seed 7, goalies resampled with all their test seasons) AND no test season more than 1.0% worse.
  Also reported: bias, bias-removed RMSE (an idea that "passes" only by moving the overall level is labelled so).

### C-shot: does the matchup improve the goal probability of each shot? (preregistered game-level check)
Test shots: study shots in 2023-24..2025-26 whose goalie and shooter hands are known and whose season passed the
orientation check. Baseline B: p = xg * s_{Y-1} * R_g, s_{Y-1} = prior season's league goals / xG, R_g = (A + K_R) /
(E + K_R), A, E = 5/4/3-weighted goals and season-scaled xG against over the goalie's prior three pbp seasons (R_g = 1
with none). K_R grid {0, 10, 20, 40, 80, 160, 320, 640, 1280, inf} (xG units), tuned on target seasons 2018-19..2022-23
by per-shot log loss. p clipped to [1e-4, 0.99]. Candidates multiply B:
- **G1 league matchup cells:** F_cell, cell = catch hand x origin side (glove/center/blocker) x same/opposite hand
  (12 cells), F = (goals + 50) / (scaled xG + 50) over all shots in seasons 2017-18..Y-1 (expanding, no tuning).
- **G2 goalie's own side split:** phi_s = [(A_s + K_S * r) / (E_s + K_S)] / r for s in {glove, center, blocker}, A_s, E_s
  his 5/4/3-weighted prior goals and scaled xG from side s, r = A / E his overall prior ratio (phi = 1 if E = 0).
  K_S grid {5, 10, 20, 40, 80, 160, 320, 640, 1280, inf} (xG), tuned on 2018-22 targets.
- **G3 goalie's own hand split:** G2 with s in {same-hand, opposite-hand}.
- **Metric:** mean per-shot log loss (Bernoulli; missed shots count as non-goals). Also reported: per goalie-game goals
  against MAE and RMSE (sum of p vs goals), by season.
- **Pass rule:** goalie-bootstrap 95% CI (2,000, seed 7, resampling defending goalies) of the pooled per-shot log-loss
  difference (candidate - B) entirely below zero AND no test season where the candidate's log loss is higher than B's.

Six pass/fail tests (C1, C2s, C2h, G1, G2, G3); no multiple-comparison correction. Anything tried after the test read is
labelled exploratory. Any change to this plan goes in a dated PREREG_ADDENDUM.md, hashed, disclosed in RESULTS.md.

## Honest limits stated up front
Shot origin is not shot placement; the center band is arbitrary (3 ft); right-catching goalies are a small minority, so
catch-hand comparisons rest on few goalies; xG has no handedness or pre-shot movement, so "goals / xG" by group mixes
goalie skill, shooter skill and anything xG misses (e.g. one-timers from the off-wing).
