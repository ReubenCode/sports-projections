# Goalie reflexes, fatigue and team: what in a goalie's save % is lasting? Pre-registration (2026-12-06)

Owner: "I really want to crack the code on goalies." His theory: reaction time = distance / shot speed, so some goalies may
stop fast-arriving shots better than others. Public play-by-play has no per-shot speed, so this study uses proxies fixed
here. Plus two angles he approved: fatigue/workload, and whether save % follows the goalie or the team when he moves.
Background (all merged and audited): 12/5 goalie Marcel (`nhl/rnd_goalie_projection_20261205/`, K 22,400 weighted, test
RMSE .01308 on 246 goalie-seasons / 215,538 shots; shot quality, aging, era did not rank goalies better); 12/5 handedness
(`nhl/rnd_goalie_handedness_20261205/`: per-shot table + xG, permutation method, side/hand splits = luck); 12/6 size
(height/weight no help). Research only. Nothing ships; no site, model, grading or crontab change. Nothing from the betting
models is read.
**When this file is hashed, no outcome has been computed for this study.** Looked at: the event list and field names of
one 2023-24 play-by-play file (event types, that blocked shots carry no `goalieInNetId`), the CSV column names and the
format of its `teams` field (multi-team seasons are "AAA,BBB", no per-team split), and the handedness study's code and
`out/build_shots.txt` (shot counts per season only).

## Data
- **Shots:** cached api-web play-by-play (read-only, main checkout): 2017-18..2019-20
  `nhl/rnd_season_improvements_20261205/cache_pbp/`, 2020-21..2025-26 `nhl/rnd_shots_goalies_st_20261119/cache_pbp/`.
  2026-27 is not used. The handedness `shots.pkl` has no clock time and no previous-shot fields, so it does not suffice:
  `build_reflex_shots.py` re-parses with the handedness `build_shots.py` parser unchanged plus: game seconds, the
  previous same-team attempt in the same period (time gap, type, normalised coordinates), whether a faceoff, stoppage,
  goal or period start lies between them, and the defending team. **Asserted:** same rows and identical xG as the
  handedness `shots.pkl` (xG = the 12/5 design refit on 2017-18..2022-23, coefficients equal `xg_fit.json`).
- **Study shots** (as the handedness study): unblocked attempts (shot on goal, missed shot, goal), regular season, no
  shootout, no empty net, no penalty shot, with coordinates and a goalie in net. SOG = shots on goal + goals. xG is
  scaled per season so league xG = league goals (descriptive parts and season-level sums); the per-shot test uses the
  PRIOR season's scale.
- **Season lines:** `~/sql_practice/nhl/nhl_goalies.csv` read as CSV, the 12/5 Marcel code imported unchanged.
- **Goalie starts (Part 2):** the starter for a team in a game = `goalieInNetId` of the first unblocked attempt against
  that team in the game. A start's shots = every study shot that goalie faced in that game.
- **Teams (Part 3):** play-by-play per goalie x team x season (SOG, GA, scaled xGA); the CSV has no per-team split.

## Windows
- **Tuning targets 2018-19..2022-23** for every candidate (play-by-play starts in 2017-18, so the first season with a
  prior season of play-by-play and a prior xG scale is 2018-19; 2017-18 serves as history only).
- **Test: 2023-24, 2024-25, 2025-26, read once**, after the code and the derive-only output are committed.
- `run_study.py --reproduce` first recomputes the 12/5 Marcel (K 22,400) and asserts test RMSE .01308 on 246 rows /
  215,538 shots (an already-published number; no candidate exists then).
- `--derive-only` computes every descriptive part on seasons through 2022-23 only, tunes every candidate, and stops
  before any test-season outcome is read. The descriptive tables reported in RESULTS use 2017-18..2025-26 and are
  computed in the single full run, after the test grading.

## Part 1. Reflexes and movement
### Shot classes (fixed now, from types, times and locations only)
- **TIP:** shot type tip-in or deflected.
- **REB (quick rebound):** previous attempt by the same team in the same period was a **shot on goal** (saved), 0-3 s
  earlier, with no faceoff, stoppage, goal or period start between them. (Narrower than the xG model's own rebound flag,
  which counts any attempt incl. blocked/missed within 3 s.)
- **LAT (cross-crease rebound):** a REB whose signed angle from the net centre, theta = atan2(y_n, 89 - x_n) in degrees,
  changed by more than **30 degrees** from the previous shot (same normalised frame).
- **CLOSE-FAST:** slap or snap shot from **25 ft or closer**, not TIP or REB.
- **REFLEX = TIP or REB or CLOSE-FAST. REST = every other study shot.**
- **Time-to-net index** (non-TIP, non-REB shots only): tti = distance / v_rel(type), with assumed relative speeds
  slap 1.00, snap 0.90, wrist 0.80, backhand 0.65, wrap-around and other 0.60. No public per-shot speed exists in this
  data; these are relative ranks (slap > snap > wrist > backhand), not measurements, used only to order shots.
  **FAST = the fastest quintile:** tti below the 20th percentile of tti over derive-season (2017-18..2022-23) non-TIP,
  non-REB study shots (locations and types only). Quintiles Q1..Q5 by the same cut points. A distance-only version
  (all v_rel = 1) is reported beside it (descriptive only).
### 1A League facts (descriptive)
Per class (TIP, REB, LAT, non-lateral REB, CLOSE-FAST, REFLEX, REST, tti Q1..Q5, distance-only Q1..Q5): goalies,
attempts, SOG, save % and goals / xG, each with a goalie-cluster bootstrap 95% CI (2,000 resamples, seed 7); differences
REFLEX - REST, LAT - non-lateral REB, Q1 - Q5 with CIs. 5v5-only repeat of REFLEX - REST and LAT - non-lateral REB.
### 1B Is a goalie's reflex play a lasting skill? (the handedness Part B method, unchanged)
Per goalie-season, g_s = (scaled xGA_s - GA_s) / SOG_s. Splits (label 1 vs label 0):
- **S1 (primary) REFLEX - REST.** S2 FAST - other non-TIP non-REB shots. S3 LAT - all other shots.
- And the level **g_REFLEX itself**: does reflex GSAx repeat beyond what the goalie's overall level gives? Null = the
  same label shuffle (keeps his overall level, removes any reflex-specific skill); statistic = year-to-year and split-half r
  of g_REFLEX, vs the null.
- Eligibility: goalie-seasons with 1,000+ SOG (primary) and 500+ (reported).
- Chance null: 1,000 permutations (seed 7) shuffling the label among each goalie-season's own shots. Reported per split:
  spread (observed sd vs null, p), true sd, goalie-bootstrap CI on the analytic true variance, year-to-year r of
  consecutive seasons vs null (one-sided p), split-half r (odd/even games) vs null, **shots for signal = noise**
  (N_sn = mean(noise var x N) / var_true; "no detectable signal" + lower bound if var_true <= 0). Overall GSAx per SOG as a
  reference. "Repeats beyond chance" = year-to-year p < .05 or split-half p < .05; 16 checks (4 statistics x 2 thresholds
  x 2 kinds), no correction; all reported.
### 1C Projection candidates (built regardless of 1B; graded as 12/5)
Priors from the goalie's prior three play-by-play seasons (Y-3..Y-1), weights 5/4/3 x SOG of the class. Marcel part =
12/5 Marcel with K0 = 22,400 fixed.
- **R1 reflex split:** D_raw = wg_REFLEX / wn_REFLEX - wg_REST / wn_REST (wg = w x (xGA - GA), wn = w x SOG), N_eff =
  4 / (1 / wn_REFLEX + 1 / wn_REST), D_hat = D_raw x N_eff / (N_eff + K). proj = Marcel + b x D_hat.
- **R2 reflex GSAx:** g_hat = wg_REFLEX / (wn_REFLEX + K). proj = Marcel + b x g_hat.
- Grids (joint): b in -1.0..+1.0 step 0.1; K in {0, 1k, 2k, 5k, 10k, 20k, 50k, 100k} (weighted SOG). b = 0 = Marcel.
  Goalies with no prior play-by-play in a class get no adjustment.

## Part 2. Fatigue and workload (per start)
States, computed for each start from his own starts in the same regular season (team games ordered by date):
- **S-b2b (goalie back-to-back):** his previous start was the previous calendar day. Also reported (descriptive): team
  played the previous day but he did not start it ("team b2b, fresh goalie").
- **S-run (consecutive starts):** number of consecutive games of this team he started, ending with this one: 1, 2-3, 4-6,
  7-10, 11+.
- **S-load (previous start's shots):** SOG he faced in his previous start this season: <25, 25-29, 30-34, 35-39, 40+;
  first start of the season = "none".
- **S-rest (days since his previous start):** 1, 2, 3, 4-6, 7-13, 14+, "none" (first start of the season).
### 2A League facts (descriptive)
Per bucket: starts, goalies, SOG, goals, save %, **goals / scaled xG** (shot mix controlled), and **goals / his own
season level** (expected = scaled xG x that goalie-season's overall goals / xG over his starts: removes "backups start
the back-to-backs"), each with goalie-cluster bootstrap 95% CIs (2,000, seed 7), and the difference vs the reference
bucket (not b2b; run 1; load 25-29; rest 2 days) with CIs. Also goals / baseline B expected (below), seasons 2018+.
### 2B Game-level check (pass/fail)
- **Baseline B** (the handedness study's baseline, unchanged): p = xG x s_{Y-1} x R_g, s_{Y-1} = prior season's league
  goals / xG, R_g = (A + K_R) / (E + K_R), A, E = 5/4/3-weighted goals and scaled xG against over his prior three
  play-by-play seasons (R_g = 1 with none). K_R grid {0, 10, 20, 40, 80, 160, 320, 640, 1280, inf} tuned on 2018-22
  targets by per-shot log loss. p clipped [1e-4, 0.99].
- **Candidates F1 (S-b2b), F2 (S-run), F3 (S-load), F4 (S-rest):** p = B x F_bucket for every shot of a start in that
  bucket (relief appearances: F = 1). F_bucket = (G_b + 50) / (E_b + 50), G_b and E_b = goals and summed baseline p over
  derive shots (targets 2018-19..2022-23) of starts in that bucket. Fixed after the derive run (no other tuning).
- **Metric (primary):** mean per-shot log loss over all test shots. Also: per start, goals-against MAE and Poisson
  deviance of summed p vs goals, by season.
- **Pass rule (as the handedness shot-level rule):** goalie-bootstrap 95% CI (2,000, seed 7, resampling defending
  goalies) of the pooled per-shot log-loss difference (candidate - B) entirely below zero AND no test season where the
  candidate's log loss is higher than B's.

## Part 3. Team change: does save % follow the goalie or the team?
Definitions (play-by-play): **old team** T_old = the team with which he faced the most SOG in Y-1; **new team** T_new =
his team in his first game of Y (known at the start of Y; prospective). **Mover** = T_new != T_old. Team measures in
Y-1: **other-goalie dev** = save % of the team's other goalies (all its goalies except him) minus the league save % of
Y-1 (play-by-play SOG), with their SOG n; **other-goalie g** = their GSAx per SOG; **q_team** = league scaled xGA/SOG
minus the team's scaled xGA/SOG over all its goalies (shot quality allowed; positive = easier shots).
### 3A Facts (descriptive)
- **Tandems:** team-seasons with two goalies of 500+ SOG each for that team (top two by SOG): correlation of the two
  goalies' dev and of their g; team-season bootstrap 95% CI (2,000, seed 7) and a permutation null (partner shuffled
  among same-season goalies, 1,000, seed 7).
- **Movers:** goalie-seasons Y (2018-19..2025-26) with 500+ SOG in Y-1 and 500+ SOG in Y, mover. Outcome: dev_Y and g_Y.
  Predictors: his Marcel projection minus league (12/5, prospective), his own dev and g in Y-1, new team's other-goalie
  dev and g in Y-1, old team's other-goalie dev and g in Y-1, new and old q_team in Y-1. Shot-weighted (SOG in Y)
  correlations, each with goalie-bootstrap 95% CI; a joint shot-weighted least squares of dev_Y on (Marcel, new-team
  other dev, old-team other dev) with bootstrap CIs. The same correlations for stayers (500+/500+, not movers).
### 3B Projection candidates (graded as 12/5; full set and movers)
Marcel part as 12/5 (K0 = 22,400). shr(x, n) = x n / (n + K_t).
- **T1 new-team shot quality (all goalies):** proj = Marcel + c x q_team(T_new, Y-1). c grid -1.0..+2.0 step 0.05.
- **T2 team switch, shot quality (movers only):** proj = Marcel + c x (q_team(T_new) - q_team(T_old)), Y-1; 0 for
  stayers. c grid -1.0..+2.0 step 0.05.
- **T3 new team's other goalies (all goalies):** proj = Marcel + c x shr(other-goalie dev of T_new, n). c grid
  0..1.50 step 0.05, K_t in {0, 500, 1000, 2000, 4000, 8000, 16000}, joint.
- **T4 team switch, other goalies (movers only):** proj = Marcel + c x (shr(other dev T_new) - shr(other dev T_old)).
  Same grids. 0 for stayers.
Tuned on derive targets 2018-19..2022-23 (all derive rows of the 12/5 frame). Rows without play-by-play team data get no
adjustment.

## Grading (Parts 1C and 3B, exactly 12/5)
Same 246 test goalie-seasons, RMSE weighted by target-season shots against (CSV). **PASS** = pooled 2023-26 RMSE change
vs Marcel with a goalie-bootstrap 95% CI entirely below zero (2,000 resamples of goalies, all a goalie's test rows move
together, seed 7) AND no test season worse than Marcel by more than 1.0%. Else FAIL ("worse or tied" if the point
estimate >= 0, "no clear gain" if the CI crosses zero). Bias and bias-removed RMSE reported; a pass that disappears with
bias removed is labelled "level only". **Movers subgroup** (Part 3, the test rows with T_new != T_old): PASS = subgroup
pooled CI entirely below zero (same bootstrap on subgroup rows) AND lower RMSE than Marcel in at least 2 of 3 test
seasons. Also reported: 1,000+ shot rows.
Pass/fail tests: R1, R2, F1-F4, T1-T4 full set, T1-T4 movers = 14; no multiple-comparison correction; nulls reported as
plainly as passes. Anything tried after the single test read is labelled exploratory. Any change to this plan goes in a
dated, hashed PREREG_ADDENDUM.md, disclosed in RESULTS.md.

## Honest limits stated up front
- **No shot speed, no screens, no pre-shot passes** in public play-by-play. "Fast" is distance over an assumed relative
  speed by shot type; tips and quick rebounds are the cleanest reaction-time proxies. Shot origin is not placement.
- Event times are whole seconds; the 3 s rebound window and the "previous shot" link are approximations; scorers differ
  by rink.
- xG already uses distance, angle, type and its own rebound flag, so goals / xG by class tests what xG misses, and a
  goalie's class split is measured against shots of the same kind.
- Starts are inferred (first shot faced). Fatigue states are confounded with who starts (backups) and schedule; the
  "own season level" and baseline-B comparisons control for goalie quality, not for opponent strength beyond xG.
- Movers are few; team change mixes coach/system, defence and goalie; "other goalies" on a team are often backups with
  few shots (hence shrinkage). A mid-season trade in Y is not anticipated (T_new = first team of Y).
