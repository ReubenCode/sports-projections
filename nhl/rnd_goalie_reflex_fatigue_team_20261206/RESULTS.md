# Goalie reflexes, fatigue and team change: what in save % is lasting? (R&D 2026-12-06)

Owner: "I really want to crack the code on goalies." His theory: reaction time = distance / shot speed, so some goalies
might stop fast-arriving shots better. Plus two angles he approved: fatigue/workload, and whether save % follows the
goalie or the team when he moves. Public play-by-play has no shot speed, so reflex shots are proxies fixed in advance.

**Blind-audited 12/6: PASS WITH FIXES (`AUDIT.md`).** Every headline number was recomputed with the auditor's own
parser and xG; no graded number or verdict changed; the wording and labelling fixes are applied below. Research only.
Nothing ships from this.

**Short answer: no new goalie skill found. Four preregistered tests "passed" the rules (two reflex, two fatigue). All
four are level-only effects, and none holds up as a goalie trait.**
- **Reflex shots (tips, quick rebounds, close slap/snap shots).** At first sight goalies' reflex-shot results looked like
  a lasting skill (year-to-year r +0.48). It is not the goalie. The xG model drifts on these shots season by season:
  rebounds went in **1.40x** what xG predicted in 2017-18 and only **0.58x** in 2025-26. Every goalie in a season
  carries the same drift, so the split "repeats". The blind audit traced the drift mostly to a play-by-play timestamp
  change: from 2023-24, rebound goals are logged 3-4 s after the save instead of 0-1 s, so the "0-3 s rebound" is not
  the same event in every season. With xG re-levelled per season and shot class (exploratory), the
  reflex split no longer repeats beyond chance (r +0.09, p .10), and two goalies on the same team no longer share it.
  Reaction-time proxies (fastest-arriving fifth of shots, cross-crease rebounds) do no better: one weak signal in about
  a dozen checks.
- **The two reflex projection candidates passed the 12/5 rule** (-1.2% and -1.7% RMSE vs goalie Marcel, every test
  season better). The gain is the overall level, not a better ranking. With each method's bias removed, or with the shift
  centred within each season, the intervals cross zero. A plain "lower everyone by .0022" control does better (-3.0%).
  Rebuilt on the drift-corrected xG, both fail (exploratory). Verdict: PASS by rule; LEVEL ONLY (the preregistered
  label, since the bias-removed interval crosses zero). Read: a level effect riding the xG drift, not a reflex skill.
- **Fatigue: no effect.** Goalies starting the second night of a back-to-back stop pucks as well as they normally do
  (goals vs his own prior level 1.00 vs 0.99; 452 such starts in 2017-26; they are rare and chosen). Long runs of
  starts, heavy previous games and long rests show nothing beyond noise. Two per-shot candidates (back-to-back, days of
  rest) passed the rule by about 4 millionths of log loss. That is calibration (level only): on this study's baseline,
  the back-to-back version gives exactly the gain of "multiply every shot by 0.998". With the auditor's xG, the plain
  constant does slightly better than the back-to-back factor. No fatigue information is involved.
- **Team change: save % partly belongs to the team, but we can't project it.** Two goalies on the same team in the
  same season have correlated save % (r **+0.17** with the higher-shot goalie listed first, **+0.13** in either order;
  250 tandems; chance p .001). That is real team signal.
  But none of the four team candidates improved next season's projection, for movers or for all goalies; one (T4) was
  worse with its whole interval above zero. For the 91 movers, his own Marcel projection barely predicted his next
  season (r +0.09). His old team's other goalies predicted it better (+0.35), not his new team's (+0.22). That is
  backwards for a team effect and comes from 18 correlations on 54 goalies. Treat it as noise until shown otherwise.

## How it was tested

- **Rules first.** `PREREG.md` hashed and committed `7ef911ad` (2026-12-06 08:49:50 ET) before any outcome was computed
  and pushed. 12/5 goalie Marcel reproduced first (`--reproduce`: derive .01169, **test .01308** on 246 goalie-seasons /
  215,538 shots, asserted). `PREREG_ADDENDUM.md` (hashed) was written after two derive-only debug runs (seasons
  2017-18..2022-23 only, uncommitted code, no test row built). It fixed one defect before the test read: reflex shots are
  about 3x as dangerous as the rest. The handedness method (split in goals saved per shot on goal; null = shuffle labels)
  therefore (1) mixes in overall skill and (2) has a null that is too narrow. Part 1B was switched to goals/xG ratios
  with a simulated null (each shot drawn at its xG x the goalie-season's overall ratio). The as-written version is still
  reported. A1b: that null is valid for the reflex level's year-to-year r only. A2 added a tandem team/rink check. Code +
  addendum + derive-only output were committed `607c8142` (09:04:16 ET). The single test read (`out/run_study.txt`)
  started at 09:04:21 ET. A "dry run" mode (`DRYRUN_DERIVE=1`) exercised the test-path code beforehand on data cut at
  2022-23. `diagnostics.py` is exploratory, chosen after the test. The addendum's timing rests on the commit order: it
  was committed with the code, 5 s before the test run, not in a separate earlier hash commit. Everything it cites comes
  from 2017-22 data only (audit section 1).
- **Data.** Cached api-web play-by-play 2017-18..2025-26: 946,769 unblocked non-empty-net, non-penalty-shot attempts with
  coordinates and a goalie (668,884 shots on goal). The handedness parser was re-run with clock time and the previous
  same-team shot added. Rows and xG are identical to the handedness `shots.pkl` (asserted row for row; xG coefficients
  equal `xg_fit.json`). Season lines: `~/sql_practice/nhl/nhl_goalies.csv`. Starts: 22,104 (204 goalies); the starter is
  the goalie facing the team's first unblocked attempt, and starters faced 97.1% of shots.
- **Shot classes (fixed in advance).** TIP = tip-in/deflection. REB = within 3 s of a saved shot by the same team, no
  stoppage between. LAT = a REB whose angle to the net changed by more than 30 degrees (cross-crease). CLOSE-FAST =
  slap/snap from 25 ft or closer. REFLEX = any of those (18% of shots on goal). Time-to-net index = distance / assumed
  relative speed (slap 1.00, snap 0.90, wrist 0.80, backhand 0.65, other 0.60). These are ranks, not measurements.
  FAST = the fastest-arriving fifth.
- **Grading** (Parts 1C, 3B) exactly as 12/5: same 246 test rows, shots-weighted RMSE, goalie bootstrap 2,000 / seed 7,
  pass = CI fully below zero and no test season more than 1% worse. Part 2B: per-shot log loss vs the handedness baseline
  (xG x last season's scale x the goalie's regressed goals/xG over his prior three seasons, K_R 1,280 re-tuned = same).
  Pass = CI fully below zero and no test season worse. Tuning targets 2018-19..2022-23. Test 2023-24, 2024-25, 2025-26,
  read once. 14 pass/fail tests, no multiple-comparison correction.

## Part 1. Reflexes and movement

### 1A League facts, 2017-18..2025-26 (goalie-cluster bootstrap 95% CIs)

| Shot class | Shots on goal (share) | Save % [95% CI] | Goals / xG [95% CI] |
|---|---|---|---|
| Tip / deflection | 52,748 (7.9%) | .842 [.838, .845] | 0.95 [0.93, 0.97] |
| Quick rebound (0-3 s after a save) | 36,359 (5.4%) | .788 [.780, .795] | 0.84 [0.81, 0.87] |
| . cross-crease (angle change > 30 deg) | 18,187 (2.7%) | **.743** [.733, .752] | 1.08 [1.04, 1.13] |
| . same side | 18,172 (2.7%) | .833 [.825, .842] | 0.62 [0.59, 0.66] |
| Close slap/snap (<= 25 ft) | 32,974 (4.9%) | .795 [.790, .801] | 1.06 [1.03, 1.09] |
| **REFLEX (any of the above)** | 119,518 (17.9%) | **.814** [.811, .816] | 0.94 [0.92, 0.95] |
| REST | 549,366 (82.1%) | .926 [.924, .927] | 1.04 [1.02, 1.06] |
| Time to net, fastest fifth | 125,609 | .834 [.831, .837] | 1.01 [0.99, 1.03] |
| Time to net, 2nd / 3rd / 4th fifth | 115,154 / 117,834 / 105,785 | .881 / .935 / .967 | 1.19 / 1.06 / 0.85 |
| Time to net, slowest fifth | 117,958 | .985 [.984, .986] | 0.88 [0.84, 0.93] |

- Cross-crease rebounds go in **46% more often per expected goal** than same-side rebounds: goals/xG +0.46
  [+0.42, +0.50]. The raw rates are 25.7% vs 16.7% pooled. Because the rebound timestamps changed (below), read them
  by era: 36% vs 26% (2017-18), 26% vs 17% (2019-23), 21% vs 12% (2023-26). The gap is about 9 points in every era and
  every season. The xG model has a rebound flag but no angle change, so it
  under-rates cross-crease rebounds and over-rates same-side ones. Same at 5v5 (+0.44).
- Time to net adds nothing to distance. The goals/xG pattern by time-to-net fifth is the distance-only pattern
  (0.99 / 1.19 / 1.09 / 0.83 / 0.94): the xG model's distance curve is slightly off, and shot type adds nothing to the
  reaction-time view.
- **Drift (`diagnostics.py`):** league goals/xG by season for quick rebounds: 1.40, 1.24, 0.98, 1.00, 0.93, 0.79,
  0.64, 0.61, **0.58** (2017-18 → 2025-26). Cross-crease rebounds: 1.69 → 0.78. Tips: 1.04 → 0.82. Rest: 0.97 → 1.18.
  The per-season xG scaling is the same for every class, so reflex classes swing in opposite directions.
- **The cause is mostly a play-by-play timestamp change (blind audit, `AUDIT.md` 2c).**

  | Season | Goals / xG on a shot 0 / 1 / 2 / 3 s after a saved shot | Same-second goal rate |
  |---|---|---|
  | 2017-18 | 2.29 / 1.35 / 1.50 / 0.90 | 51% |
  | 2023-24 | 0.10 / 0.19 / 0.95 / 1.87 | 2.8% |

  Rebound goals moved from 0-1 s to 3-4 s after the save. That is a change in how event times are logged, not hockey.
  The decline was gradual through 2017-22, with a step in 2023-24. A wider 0-8 s window shrinks the drift but does not
  remove it (1.14 → 0.68). So a 0-3 s window does not mean the same shots in every era, and any rebound number should be
  read per era. This supports the conclusion below: the drift is a season-wide shift, not a goalie trait. It matters for
  any rebound-based stat and for the next xG refit.

### 1B Is a goalie's reflex play a lasting skill? (goalie-seasons with 1,000+ shots on goal; 500+ in `out/run_study.txt`)

Split = goals/xG on the class minus goals/xG on the rest. Chance = 1,000 simulated seasons with each shot at its xG x the
goalie's overall ratio. That keeps his level and his shot mix and removes any class-specific skill.

| Split, 2017-26 (302 goalie-seasons, 95 goalies) | True sd vs luck | Year-to-year r (chance 95%), p | Split-half r, p | Shots for signal = noise |
|---|---|---|---|---|
| S1 REFLEX - REST (prereg, per-season xG) | .168 vs .170, p < .001 | +0.48 (±0.14), p < .001 | +0.33, p < .001 | 242 reflex SOG |
| **S1, xG re-levelled per season x class (exploratory)** | .050 vs .171, p .16 | **+0.09** (-.15, +.14), p .10 | +0.05, p .20 | **~2,800 reflex SOG** (lower bound 1,100) |
| S2 FAST - other (prereg) | .106, p .002 | +0.21, p < .001 | +0.11, p .025 | 869 fast SOG |
| S2, re-levelled (exploratory) | .060, p .12 | +0.16 (-.16, +.14), p .008 | +0.06, p .17 | ~2,600 fast SOG |
| S3 cross-crease - other (prereg) | .390, p < .001 | +0.40, p < .001 | +0.34, p < .001 | 23 cross-crease SOG |
| S3, re-levelled (exploratory) | .140, p .007 | -0.07, p .80 | +0.07, p .14 | 161 cross-crease SOG |
| Reference: overall goals/xG | .066 vs .083 | +0.11 | | 2,150 SOG |

- **The prereg S1 "repeat" is the drift.** Derive seasons alone (2017-22, before the steepest drift) gave r +0.19
  (p .035); adding 2023-26 lifted it to +0.48. The tandem check gives the drift away. Two goalies on the same
  team-season share the split (r +0.43), but the chance range keeping the season is already +0.32 to +0.47 (p .16).
  After re-levelling, the tandem r is +0.06 and the year-to-year r +0.09 (p .10), for both 1,000+ and 500+ seasons.
  Reflex goals/xG beyond his overall level: r -0.02 (chance mean +0.04).
- **Fastest-arriving shots (owner's theory):** after re-levelling, one check of eight clears chance: year to year on
  1,000+ shot seasons, r +0.16, p .008. The 500+ version, split half and spread do not. Even taken at face value, a
  starter faces about 260 such shots a season against ~2,600 needed for signal = noise: one season is ~10% signal.
  It would not survive a Bonferroni correction for the eight checks (alpha .006). The fastest fifth is also mostly a
  close-range distance cut (time to net adds nothing to distance, 1A). So even a real repeat would be skill on
  high-danger shots, not reaction time.
- **Cross-crease:** the spread is a little wider than chance (sd .14), but it does not carry from one season to the next
  (r -0.07).
- The as-written method (per-shot split, label shuffle) shows the same inflated repeats (S1 r +0.41) plus its known
  biases (addendum A1); it is in `out/run_study.txt` and `out/part1b.csv`.

### 1C Projection (graded as 12/5)

| Method | Test RMSE | Change vs Marcel [95% CI] | 23-24 / 24-25 / 25-26 | Bias | RMSE, bias removed | Verdict |
|---|---|---|---|---|---|---|
| **Marcel (12/5, reproduced)** | **.01308** | | .01114 / .01383 / .01425 | +.0034 | .01264 | baseline |
| R1 reflex split (b -0.3, K 100k) | .01292 | **-1.25%** [-1.89, -0.61] | -0.55 / -0.99 / -1.97 | +.0029 | .01259 | PASS by rule; LEVEL ONLY (bias-removed CI crosses zero) |
| R2 reflex GSAx (b -0.8, K 50k) | .01286 | **-1.71%** [-2.70, -0.72] | -0.72 / -1.19 / -2.89 | +.0026 | .01258 | PASS by rule; LEVEL ONLY (bias-removed CI crosses zero) |

1,000+ shot rows (104): Marcel .00991, R1 .00971, R2 .00963.

**Why the passes are not a reflex skill (exploratory, `diagnostics.py`):**
- Both lower projections on average (R2 mean shift -.0007, spread only .0009). League save % kept falling in 2023-26,
  so lowering everyone helps (Marcel bias +.0034).
- Bias removed: R1 -0.40% [-0.87, +0.07], R2 -0.43% [-1.16, +0.29]; intervals cross zero. Shift centred within each
  test season (ranking only): -0.17% [-0.63, +0.30] and -0.13% [-0.86, +0.63].
- Same-shift control (every goalie -.0022, tuned on the same 2018-22 targets, no reflex information): **-2.97%**
  [-4.60, -1.31]. Plain level beats both.
- The tuned slopes are negative: more reflex goals saved means a lower projection, the opposite of a reflex skill. In
  recent seasons the drift makes everyone's reflex "goals saved" positive, so the candidates mostly turn drift into a
  downward level shift.
- Rebuilt on re-levelled xG (b, K re-tuned on 2018-22): R1 -0.36% [-1.51, +0.74], R2 -0.48% [-1.54, +0.58]. Both FAIL.

## Part 2. Fatigue and workload

### 2A Facts, 2017-18..2025-26 (starts only; goalie-cluster 95% CIs)

| State | Starts | Save % | Goals / xG | Goals / his prior level (2018-26) |
|---|---|---|---|---|
| Goalie back-to-back (started yesterday) | 452 | .911 [.906, .915] | 0.98 [0.93, 1.03] | 1.00 [0.94, 1.05] |
| Not back-to-back | 21,652 | .906 | 1.00 | 0.99 |
| Team back-to-back, fresh goalie | 3,065 | .904 | 1.01 | |
| Consecutive starts 1 / 2-3 / 4-6 / 7-10 / 11+ | 12,027 / 6,971 / 2,421 / 560 / 125 | .905 / .906 / .907 / .906 / .908 | 1.00 / 1.00 / 1.00 / 1.02 / 0.99 | 0.99 / 1.00 / 1.00 / 1.04 / 0.95 |
| Previous start <25 / 25-29 / 30-34 / 35-39 / 40+ SOG | 5,203 / 5,579 / 5,318 / 3,235 / 1,908 | .905 / .905 / .907 / .907 / .906 | 0.99 / 1.00 / 0.99 / 1.00 / 1.02 | 0.98 / 1.00 / 0.99 / 0.99 / 1.01 |
| Days since last start 2 / 3 / 4-6 / 7-13 / 14+ | 6,446 / 4,285 / 6,214 / 2,760 / 1,086 | .907 / .906 / .905 / .906 / .906 | 1.00 / 1.00 / 0.99 / 1.00 / 0.99 | 1.00 / 1.00 / 0.99 / 0.99 / 0.98 |

- Every difference vs its reference is inside noise on goals/xG and on his prior level. Example: back-to-back -0.02
  [-0.07, +0.03]; 40+ previous shots +0.02 [-0.01, +0.05]. Back-to-back goalies even have a higher raw save %
  (+.0047, [+.0003, +.0088]). Coaches choose which goalie and which games, and the difference disappears against xG.
- The "his own season level" view (in `out/run_study.txt`) shows small gaps for 2+ consecutive starts (+0.03) and long
  rests (-0.04 to -0.07). Those come from comparing against a season ratio that includes the same games, a selection
  effect: hot goalies keep starting. They do not survive the prospective "prior level" comparison.

### 2B Per-shot check (test 2023-26: 336,353 shots, 22,565 goals, 132 goalies)

| Method | Log loss | Change vs B [95% CI] | 23-24 / 24-25 / 25-26 | Verdict |
|---|---|---|---|---|
| B baseline | .224788 | | .222332 / .221968 / .230134 | baseline |
| F1 goalie back-to-back | .224784 | -3.9e-6 [-5.6e-6, -2.2e-6] | -1.4e-6 / -1.9e-6 / -8.6e-6 | PASS by rule; level only (equals a constant factor) |
| F2 consecutive starts | .224788 | +0.3e-6 [-10e-6, +9.5e-6] | | FAIL (worse or tied) |
| F3 previous start's shots | .224785 | -2.9e-6 [-13e-6, +6.4e-6] | | FAIL (no clear gain) |
| F4 days since last start | .224783 | -4.9e-6 [-9.5e-6, -0.01e-6] | -0.3e-6 / -3.8e-6 / -10.6e-6 | PASS by rule; level only (equals a constant factor) |

Per-start goals-against MAE: 1.3568 baseline vs 1.3562 (F1) / 1.3561 (F4). Exploratory: the baseline over-predicted
test goals by 1.05%. F1's fitted factors were 0.998 (not back-to-back) and 1.001 (back-to-back), so it lowered nearly
every shot. **On this study's baseline, "multiply every shot by 0.998" gives exactly F1's gain** (-3.93e-6). With the
auditor's own xG and baseline, the constant does slightly better than F1 (-5.0e-6 vs -3.3e-6). A constant that removes the
whole 1.05% over-prediction is about 5x either candidate. On test, back-to-back starts went
in at the same rate vs baseline as other starts: ratio 1.00 [0.86, 1.14] (79 back-to-back starts). A constant fitted on
the derive shots (x1.002) made things worse. These passes are calibration drift, not fatigue.

## Part 3. Team change

### 3A Facts (play-by-play 2017-26)

- **Team signal exists in the same season.** Tandems (two goalies 500+ SOG on one team-season, 250 pairs): save % vs
  league r **+0.17** [+0.05, +0.29] (chance ±0.12, p .001); goals saved above expected per shot r +0.16 [+0.04, +0.28].
  Pairs are ordered with the higher-SOG goalie first, so one column is less noisy. In either order (both orders
  stacked, or random order) the save % correlation is **+0.125** (random-order mean .128). The chance test and the
  conclusion stand.
  So part of a goalie's season belongs to the team: defence that xG does not see, or the rink's scorer.
- **Movers** (91 goalie-seasons, 54 goalies, 500+ SOG both seasons, team at the start of Y != his main team in Y-1).
  Shot-weighted r with next season's save % vs league:

| Predictor (all from Y-1 or earlier) | Movers (91) | Stayers (304) |
|---|---|---|
| His Marcel projection | +0.09 [-0.17, +0.29] | **+0.31** [+0.21, +0.38] |
| His own last season | -0.06 [-0.25, +0.15] | +0.23 [+0.14, +0.32] |
| New team's other goalies, last season | +0.22 [-0.01, +0.43] | (same team) +0.08 [-0.03, +0.23] |
| Old team's other goalies, last season | **+0.35** [+0.15, +0.52] | |
| New team's shot quality allowed | +0.16 [-0.04, +0.38] | +0.19 [+0.05, +0.30] |

  Joint fit for movers (85 with both teams' data): new-team others +0.23 [-0.01, +0.47], old-team others +0.27
  [+0.06, +0.47], Marcel +0.53 [-0.46, +1.23]. A mover's own record predicts his next season much less well than a
  stayer's (+0.09 vs +0.31). That fits "part of his old number was the old team", but the old team's other goalies
  predicting him best does not fit a team story. With 18 correlations on 54 goalies, treat that as noise. Derive
  seasons alone (55 movers) had the new team ahead (+0.29 vs +0.25).

### 3B Projection (graded as 12/5; movers = 59 of the 246 test rows, 44,311 shots)

| Method (tuned) | Test RMSE | Change [95% CI] | 23-24 / 24-25 / 25-26 | Bias removed | Movers: change [CI] | Verdict (all / movers) |
|---|---|---|---|---|---|---|
| Marcel | .01308 | | .01114 / .01383 / .01425 | .01264 | movers .01161 | baseline |
| T1 new-team shot quality, all (c 0.35) | .01307 | -0.04% [-1.11, +1.05] | +0.77 / -1.13 / +0.45 | .01262 | -0.66% [-2.45, +1.22] | FAIL / FAIL |
| T2 switch, shot quality, movers (c 0.6) | .01313 | +0.40% [-0.34, +1.12] | +0.38 / -0.26 / +1.03 | .01268 | +2.42% [-1.93, +7.27] | FAIL / FAIL |
| T3 new team's other goalies, all (c 1.3, K 8,000) | .01312 | +0.34% [-1.42, +2.19] | +0.93 / +0.15 / +0.12 | .01280 | +1.24% [-3.82, +6.77] | FAIL / FAIL |
| T4 switch, other goalies, movers (c 0.9, K 16,000) | .01313 | **+0.40% [+0.04, +0.87]** | +0.43 / +0.17 / +0.61 | .01271 | +2.47% [+0.08, +5.29] | FAIL (worse) / FAIL (worse) |

Every team version that looked good on the tuning seasons (T3 was best: .01250 vs .01265) was flat or worse on test.

## What helped, what didn't, why

- **Nothing in this study ranks goalies better than goalie Marcel.** Three prior studies (shot quality, handedness,
  size) and this one point the same way. Beyond overall save % vs league, public play-by-play holds no lasting goalie
  trait big enough to project from.
- **The owner's reaction-time idea can't be tested properly with public data.** The closest proxies (tips, quick
  rebounds, close hard shots, distance / assumed speed) show at most one weak repeat in about a dozen checks. Real shot
  speed (NHL EDGE tracking, not in play-by-play) is the missing piece.
- **The rule "passes" were artifacts, and the diagnostics show why:** a falling league level (two reflex candidates) and
  a 1% calibration drift (two fatigue candidates). The pass rule here has no level-only guard for per-shot tests. The
  script's automatic level-only label checked only the bias-removed point estimate, which improved a little. By the
  prereg's letter the reflex passes are level only, because the bias-removed interval crosses zero (audit). Future
  preregs should always grade against a same-shift / constant-factor control.
- **The most useful finding is about xG, not goalies.** Rebound and tip goals/xG drift by season by a factor of 2+
  (mostly a play-by-play timestamp change, per the audit), and
  cross-crease rebounds beat xG by 46%. An xG refit with an angle-change feature and per-season class calibration would
  change every goalie's goals saved above expected.

## Honest limits

- **No shot speed, no screens, no pre-shot passes, no puck placement** in public play-by-play. "Fast" is distance over
  an assumed relative speed; tips and quick rebounds are the cleanest reaction proxies. Event times are whole seconds.
- The drift fix (xG re-levelled per season x class) is exploratory and uses each season's own class totals. It is
  descriptive, fine for "is it a goalie trait?", and is not something a live projection could do mid-season.
- Starts are inferred (first shot faced); back-to-back starts are few (452) and chosen by coaches.
- Movers are few (91 / 59 test rows); team change mixes system, defence, goalie coach and role.
- 14 preregistered tests plus many descriptive checks, no multiple-comparison correction. The goalie bootstrap does not
  cover season-to-season swings.

## Public facts (plain English, with n)

1. "When a goalie has to move across the crease for a rebound, the shot goes in about 9 percentage points more often
   than a same-side rebound: 21% vs 12% in 2023-24 to 2025-26, and 36% vs 26% back in 2017-18." (18,187 vs 18,172 shots
   on goal over 2017-18 to 2025-26; rebound = within 3 seconds of a save. The rates are per era because the league's
   event timing changed; the gap holds every season.)
2. "Goalies starting the second night of a back-to-back stopped .911 of shots, no worse than usual (.906). That held
   after adjusting for shot quality." (452 starts, 2017-18 to 2025-26, chosen by coaches; goals vs expected 0.98, 95% CI
   0.93-1.03.)
3. "Two goalies on the same team in the same season tend to have similar save percentages (correlation about 0.13). Part of
   a goalie's number belongs to the team in front of him." (250 team-seasons with two 500+ shot goalies, 2017-18 to
   2025-26; 0.125 in either order of the pair, 0.17 with the busier goalie listed first; well beyond chance, p .001.)

## Reproduce

```
cd nhl/rnd_goalie_reflex_fatigue_team_20261206
~/MLB2026_venv311/bin/python build_reflex_shots.py > out/build_reflex_shots.txt   # per-shot table; asserts = handedness shots.pkl
~/MLB2026_venv311/bin/python run_study.py --reproduce > out/reproduce.txt         # 12/5 Marcel .01308 (asserted)
~/MLB2026_venv311/bin/python run_study.py --derive-only > out/derive_only.txt     # no test-season outcome read
~/MLB2026_venv311/bin/python run_study.py > out/run_study.txt                     # single test read, then descriptive 2017-26
~/MLB2026_venv311/bin/python diagnostics.py > out/diagnostics.txt                 # exploratory, chosen after the test
```
Reads the play-by-play caches in the main checkout (`nhl/rnd_season_improvements_20261205/cache_pbp/` 2017-20,
`nhl/rnd_shots_goalies_st_20261119/cache_pbp/` 2020-26), the handedness `out/shots.pkl` (row check only) and
`~/sql_practice/nhl/nhl_goalies.csv`. Reuses the 12/5 Marcel/grading code and the handedness helpers unchanged.
Outputs `out/*.csv` and `out/shots_rf.pkl` are git-ignored and regenerated; logs `out/*.txt` and `out/params.json` are
committed.
