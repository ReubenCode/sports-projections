# Why did the sprint speed / (wOBA - xwOBA) link fade? Pre-registration (2026-12-08, written before any test run)

Research only; nothing ships. Follow-up to `mlb_projections/rnd_speed_xwoba_gap_20261205/` (audited), whose step 1 found
r(speed, xwOBA - wOBA) of -.23 to -.33 in 2015-19, -.13 to -.18 in 2021-24, -.065 (2025), -.058 (2026) among 300+ PA hitters.
Here the gap is written the owner's way, **G = wOBA - xwOBA (positive = beat the expected stat; fast runners positive)**, so those
r's are +.23..+.33 -> +.06.

**What I have seen before writing this:** the prior study's files and its per-season r's (above). Public documentation (below).
Structural checks on the 2025 per-PA extract only, none involving speed, gaps or players: 181k PA with woba_denom 1, 124k batted
balls (bb_type set), 0% missing launch speed, 0.003% missing per-event estimated_woba, launch_speed_angle codes 1-6, most common
(EV, LA) pair 0.014% of batted balls, `if_fielding_alignment` present, 664 bunt batted balls. 2015-2020 pitch data is still
downloading; I have not opened any of it. I have NOT computed any gap, slope, correlation, kNN fit or quintile table.

**Documentation found (H1 background).** MLB.com glossary, xwOBA: "formulated using exit velocity, launch angle and, on certain
types of batted balls, Sprint Speed ... As of 2019, 'topped' or 'weakly hit' balls also incorporate a batter's seasonal Sprint
Speed." FanGraphs (fantasy.fangraphs.com, "A(n Unnecessary) Sprint Speed Adjustment for xBA") quotes the Statcast note "As of January
2019, xBA now factors in a batter's seasonal Sprint Speed on 'topped' or 'weakly' hit balls" and reports that the raw per-pitch
search data did not carry the adjustment (player pages / leaderboards did). I found no public statement on whether earlier seasons
were recomputed, so that is tested from the data (step H1-a), not assumed. "Topped" / "weakly hit" are taken to be Savant's
`launch_speed_angle` classes 2 and 1 (an assumption, stated).

## Data
- `~/sql_practice/mlb/savant_expected.csv` (leaderboard wOBA / xwOBA / PA by player-season), `sprint_speed.csv` (seasonal speed,
  same files and join as the prior study).
- Pitch-level Statcast 2015-2026 (`fetch_statcast.py`), reduced by `extract.py` to one row per PA (rows with `events`), stored
  outside the repo in `~/sql_practice/statcast_events/<year>.csv.gz`. Raw files are never committed.
- **Population:** player-seasons with leaderboard PA >= 300 and a sprint speed (as the prior study). 2020 (60 games) is reported with
  a pro-rated 111+ PA, flagged, and is **excluded from every era pool**. Eras: **early 2015-2019** (TrackMan), **mid 2021-2024**,
  **late 2025-2026** (Hawk-Eye from 2020 on; note the tracking-system change coincides with the first drop).

## Quantities (per player-season, from the per-PA file, batter id = MLBAM id)
- wOBA_e = sum woba_value / sum woba_denom (Savant's own per-PA values). Batted ball (BIP) = woba_denom 1 and bb_type set.
- **xwOBA_sav** = leaderboard xwOBA (savant_expected.csv). **xwOBA_evt** = same formula with Savant's per-event
  `estimated_woba_using_speedangle` for each BIP and woba_value for every other PA (BB, HBP, K...); a BIP with a blank estimate takes
  my own value (below).
- **xwOBA_own (speed-free)** = same formula, each BIP valued by my kNN: mean woba_value of the k nearest BIP **of the same season** in
  (launch speed, w x launch angle), fitted 5-fold out-of-fold (a ball never sees itself; folds random by ball, seed 7). Inputs are
  launch speed and angle only: no batter, no speed, no spray, no bunt flag. **Untracked BIP** (launch speed or angle blank, or an
  (EV, LA) pair that holds > 0.1% of that season's BIP, i.e. an imputed default; 7x the 2025 maximum) are valued at the season mean
  woba_value of untracked BIP with the same bb_type. **Tuning of (k, w):** grid k in {50, 100, 200, 400}, w in {0.5, 1, 2}; choose the
  lowest 5-fold mean squared error of woba_value on **2022 BIP only**; the tuning sees only EV, LA and woba_value (no batter, no speed).
  Sensitivity: the headline repeated with k = 50 and k = 400, and with one model pooled over all seasons (same k, w).
- Gaps: G_sav = wOBA_sav - xwOBA_sav (the card's measure), G_own = wOBA_e - xwOBA_own.
- **Exact partition:** G_sav = G_own + A + B + C with A = xwOBA_own - xwOBA_evt (per-event Savant value vs my speed-free value),
  B = xwOBA_evt - xwOBA_sav (leaderboard vs per-event: the leaderboard-only speed credit, if FanGraphs is right), C = wOBA_sav - wOBA_e
  (data alignment, expected ~0). OLS slopes on speed add up the same way: b_sav = b_own + b_A + b_B + b_C.
  **Measurement part = b_A + b_B. Real part = b_own.**
- **Ball-type partition of the real part:** G_own = sum over classes of (sum of (woba_value - x_own) over that class's BIP) / PA_denom,
  classes: bunts (`des` contains "bunt"), untracked BIP, ground balls, line drives, fly balls + pop-ups. b_own = sum of class slopes.

## Statistics (all within season, unweighted OLS / Pearson, like the card)
Per season: n, r(speed, G_sav), r(speed, G_own), slopes b_sav, b_own, b_A, b_B, b_C (wOBA per ft/s), the class slopes, sd(speed),
sd(G). **Era value** = mean of the season values in the era (each season equal weight). **Fade** = late minus early (and mid minus
early). Intervals: 2,000 player bootstrap resamples (all of a player's seasons move together), seed 7, 95% percentile.
**Shares of the fade:** share_measure = Delta(b_A + b_B) / Delta b_sav, share_real = Delta b_own / Delta b_sav (plus C), with
bootstrap intervals. The r fade is also split exactly as Delta ln r = Delta ln b + Delta ln sd(speed) - Delta ln sd(G) (slope vs
spread of speed vs spread of the gap).

### H1 Measurement
- H1-a (does Savant credit speed, and in which years): per season, slope of B on speed and of A on speed; per season, among BIP of
  classes 1-2, OLS of (estimated_woba - x_own) on batter speed (ball level, player-clustered bootstrap). If the per-event values carry
  no speed (A slope ~0 in every season) and the leaderboard does (B slope < 0), the leaderboard alone credits speed. Whether early
  seasons carry the credit answers "recomputed with the current model" (credit present in 2015-18 = recomputed).
- H1-b: r(speed, G_own) by season. **Verdict wording, fixed now:** "the link stays at the old strength with a speed-free x-stat" if
  the late-minus-early CI for b_own includes 0 AND |Delta b_own| < half of |Delta b_sav|. "Measurement explains most of the fade" if
  share_measure >= 50% with its CI above 0. "Explains part" if the CI is above 0 but the point < 50%. "Explains none" if the CI
  includes 0.

### H2 Real game changes (descriptive; no causal claim)
Speed fifths cut within season over the population. Per season x fifth: ground-ball BABIP (non-bunt GB; hits / GB), infield-hit rate
(non-bunt GB singles with hit_location 1-6 / GB), mean (woba_value - x_own) per non-bunt GB, GB per PA. Player-bootstrap CIs.
Pre-registered contrasts, both inside the Hawk-Eye era so tracking does not change: **2021-22 vs 2023-24** (shift ban, bigger bases,
pitch clock in 2023) for (i) fastest fifth GB residual per GB, (ii) slowest fifth, (iii) fast-minus-slow; and **slow pull hitters**
= slowest fifth AND top third (within season, population) of pulled share of non-bunt GB, pull = spray angle beyond 15 degrees to
the batter's pull side (spray = atan((hc_x - 125.42) / (198.27 - hc_y)), RHB pull = negative): their pulled-GB BABIP and GB residual,
2021-22 vs 2023-24, against all other hitters. The early era is shown for reference (different tracking). Also: the shift
(if_fielding_alignment "Infield shift"/"Strategic") rate by fifth and season.
"Fast end fell / slow end rose / both" is read from (i) and (ii).

### H3 Composition
Per season: speed mean / sd / share >= 28.5 ft/s in the population, GB per PA and GB share of BIP of the fastest fifth.
**Kitagawa split** of the change (early -> late) in D = c_GB(fastest fifth) - c_GB(slowest fifth), c_GB = GB per PA x mean GB residual
per GB (aggregates within fifth, season, then era mean): rate part = sum over the two fifths of Delta(rate) x mean(resid) (signed),
per-ball part = mean(rate) x Delta(resid). Rate part = composition (fewer ground balls from the fast end); per-ball = outcomes.
How much of b_own's fade is ground balls at all comes from the class partition.

## Reproduction checks (before reading results)
- r(speed, xwOBA - wOBA) per season from savant_expected must equal the prior study's (sign flipped).
- wOBA_e vs leaderboard wOBA and PA counts: report mean |diff| and match rate; C slope reported, not hidden.

## Partition honesty
The slope partition is exact (accounting identity). It says which piece of the measured gap moved; it does not say why the real piece
moved. If the shares' intervals are wide or the denominator CI touches 0, I say the fade cannot be partitioned. Multiple contrasts, no
correction; secondary cells are leads, not findings.

## Audit
One fresh Sonnet agent: recompute the headline (per-season r's, era slopes, shares) from the raw per-PA files and CSVs, check the kNN
never sees speed or the ball itself, check this file's hash against its commit, check wording (no causal claims for H2).
