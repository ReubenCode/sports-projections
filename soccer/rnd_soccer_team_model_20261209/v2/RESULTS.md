# Soccer team model v2: league scoring level + totals spread, Premier League + MLS (R&D 2026-12-09): RESULTS

Research only. Nothing ships. Rules: `PREREG.md` (sha256 `0e3be275...`, commit a1c96cf2, before any fit). Code, synthetic
check and tuning: commit 7b1c57e2. One real run: `out/test.txt` (every test number below comes from it),
`out/results.json`. Exploratory page sample (no new fit): `page_sample.py` -> `out/page_sample.txt`,
`out/ratings_vs_league_mean.csv`. Data: API-Football only, 618 calls of the 1,500 budget, no odds endpoint.
**Blind audit 2026-12-09: SOUND WITH FIXES** (`research/audit_soccer_team_model_v2_20261209/AUDIT.md`): every headline
number reproduces, no leak. Fixes to read with this file: the EPL FAIL is a knife edge set by the kappa tie rule (kappa 16,
tied in tuning, would have passed the band; the rule stands); the band miss is 2.4 standard errors and points to the level
lag, not only chance; attack and concede are near mirror images (corr -0.79 for the 20 current clubs), so pages lead with
net strength. Page rules: AUDIT.md section 5.

## Short answer for the owner
- **The two fixes work, but the Premier League still misses the preregistered rule, by a hair.** The winning model (c)
  is Dixon-Coles plus a free league scoring level plus extra shrinkage on each team's "goals at both ends" direction.
  - EPL: its projected-total slope went from 0.62 (v1) to 0.83 (target 0.80-1.20).
  - The share of games with 3+ goals is now 52.6% predicted vs 54.4% observed (rule: within 2 points).
  - Per-team projected goals pass every check: bands, bias and slope 0.98.
  - Win/draw/loss log loss is unchanged vs v1: +0.0001 [-0.0007, +0.0009].
  - **One 3+ goals band fails:** in games the model gave a 40-50% chance of 3+ goals, it happened 49.3% of the time against
    45.9% stated (n 1,242). The allowed miss was 3.0 points; the actual miss was 3.4. **Preregistered verdict for EPL:
    FAIL.** So, by the rule, no projected goals on an EPL page yet.
- **MLS: FAIL (not "can't tell").** The level fix closed most of v1's away-goals gap: projected 1.23 vs 1.27 actual (v1: 1.13).
  But MLS scoring kept rising faster than a 1-year half-life follows: 2024 3.15 and 2026 3.25 goals a game. As a result:
  - 3+ goals: 56.3% predicted vs 58.7% observed.
  - The 40-50% band: 47.7% stated vs 54.9% observed.
  - The totals slope (0.76) is just under the line.
  - Per-team projected goals passed (bands, bias, slope 0.92), and win/draw/loss log loss is slightly better than v1.
- **Extra leagues: La Liga and Bundesliga PASS with (c); Serie A and Ligue 1 fail** (Serie A slope 0.76; Ligue 1 one
  3+ band). Every league's totals slope improved, by 0.13 (MLS) to 0.26 (Ligue 1), with the tuned settings.
- **xG ratings vs goal ratings: mostly can't tell.** EPL 2024-25/2025-26 (760 matches) is the one exception: xG ratings
  separated teams slightly better on win/draw/loss, +0.0095 [+0.0003, +0.0191]. That is a guard metric, not a page
  number, and the interval just clears 0. Total goals: can't tell. MLS and the other leagues: can't tell on both. xG
  exists in the API only from about January 2023 (MLS from 2023), so there are only 2-3 xG test seasons.
- **What an EPL page can show now:** team attack and defence ratings against the current clubs' league mean
  (descriptive, from past results). These are the same ratings that cut win/draw/loss log loss by 0.096 vs
  "home side, league average" in every EPL test season. **Not** projected goals per match or 3+ goals %; those
  need the owner to waive the one-band miss (an after-the-fact reading) or a v3 study. No win/draw/loss % (owner rule).
- **The v1 data blocker is gone for EPL if API-Sports' terms allow derived numbers** (note at the end). API-Football
  results reproduce v1's numbers to four decimals.

## Data (API-Football; `out/fetch.txt`, `out/validate.txt`)
- `/fixtures?league&season` (one call per league-season): EPL 2010-11..2026-27, MLS 2012-2026, the other four leagues
  2010-11..2025-26; regular-season rounds, finished (FT/AET/PEN). `/fixtures?ids=` (20 a call, 2022+ seasons): team
  `expected_goals`. 35,049 matches in total.
- **Checked against v1's sources** (two seasons each, scores only):
  - EPL 2018-19 and 2024-25 vs football-data.co.uk: 380/380 and 380/380, 0 score mismatches.
  - MLS 2025 vs ASA: 510/510, 0 mismatches.
  - MLS 2019 vs ASA: 1 wrong home team in the API (fixture 128190: "LA Galaxy v Portland 4-1" is LAFC v Portland 4-1;
    the score agreed). Corrected in `fetch.py` before the PREREG commit; then 408/408.
- **Other differences from v1's data:**
  - MLS 2017 has 373 regular-season games in the API vs 374 in ASA.
  - Two Ligue 1 matches are AWD (awarded, no result played) and are left out (Ligue 1 test: 3,476 vs v1 3,477).
  - Europe starts in 2010-11 (v1: 2005-06). This does not touch test-season fits (3-year window).
- **v1 reproduced on API data:** model (a) = v1 code (synthetic check: max difference 6e-11 vs v1's own `models.py`).
  - On API data it gives EPL 1X2 log loss 0.9697 and 3+ goals 52.0 / 54.4, with gain vs baseline +0.0957
    [+0.0830, +0.1086].
  - MLS: 1.0439, 53.9 / 58.7, +0.0138 [+0.0075, +0.0201].
  - Both are identical to v1 and its audit. Bundesliga 0.9979 vs 0.9981 and Ligue 1 1.0047 vs 1.0046 differ in the
    fourth decimal.
- **xG coverage:** Europe from about January 2023 (EPL 2022-23: 193/380), every match from 2023-24; MLS from 2023 (99.5%);
  none earlier.

## Methods in one paragraph
- **Walk-forward, half-life, prior sd, newcomer rule:** exactly as v1. Refit weekly on the previous 3 years before the
  week's Monday (asserted; redraw leak test passed). Europe 730 days / 0.4, MLS 365 / 0.2.
- **(a)** v1 Dixon-Coles.
- **(b)** (a) plus an unpenalized home and away scoring level, re-estimated every week. Team ratings are deviations from
  the league mean (sum-to-zero on attack and defence).
- **(c)** (b) plus a stronger prior on each team's "goals at both ends" direction (attack + defence), weight kappa. kappa
  is tuned on tuning seasons only, by total-goals log loss: Europe 8 (tie with 16, smaller picked), MLS 2 (tie with 4)
  (`out/tune.txt`). The "outscores opponents" direction keeps v1's prior.
- **(d)** (c) fitted to xG, with the goals-based league level and rho from the same week's (c) fit.
- **Pass items, judged on the test seasons:**
  1. 3+ goals bands.
  2. 3+ goals mean within 2 points.
  3. Totals slope 0.80-1.20.
  4. Per-team goal bands.
  5. Home and away bias within 0.05 goals.
  6. Per-team slope 0.85-1.15.
  7. Win/draw/loss log loss non-inferior to v1: the CI's upper end <= +0.003.

## Key numbers (test seasons; EPL and Europe 2016-17..2025-26, MLS 2019-2026)
| League (n) | Model | 3+ goals % pred / obs | Totals slope [95% CI] | Team goals home / away, pred vs obs | Team slope | 1X2 LL minus v1 [CI] | Verdict |
|---|---|---|---|---|---|---|---|
| **EPL** (3,800) | (a) v1 | 52.0 / 54.4 | 0.62 [0.50, 0.75] | 1.54 v 1.56 / 1.24 v 1.28 | 0.92 | reference | (v1: fail) |
| | (b) level | 52.4 / 54.4 | 0.62 [0.50, 0.75] | 1.54 v 1.56 / 1.25 v 1.28 | 0.93 | +0.0000 [-0.0005, +0.0005] | FAIL (3 bands, mean, slope) |
| | **(c) level + shrink** | 52.6 / 54.4 | **0.83** [0.67, 1.00] | 1.54 v 1.56 / 1.26 v 1.28 | **0.98** | +0.0001 [-0.0007, +0.0009] | **FAIL (one band: 45.9 v 49.3)** |
| **MLS** (3,605) | (a) v1 | 53.9 / 58.7 | 0.63 [0.43, 0.84] | 1.72 v 1.72 / **1.13** v 1.27 | 0.80 | reference | (v1: fail) |
| | (b) | 56.2 / 58.7 | 0.62 [0.43, 0.83] | 1.72 v 1.72 / 1.23 v 1.27 | 0.88 | -0.0024 [-0.0043, -0.0005] | FAIL |
| | **(c)** | 56.3 / 58.7 | 0.76 [0.53, 1.01] | 1.72 v 1.72 / 1.23 v 1.27 | 0.92 | -0.0026 [-0.0045, -0.0006] | **FAIL** (band 47.7 v 54.9, mean -2.4, slope) |
| La Liga (3,800) | (c) | 47.9 / 48.0 | 1.02 [0.86, 1.18] | all ok | ok | -0.0005 [-0.0014, +0.0003] | **PASS** |
| Bundesliga (3,060) | (c) | 58.2 / 59.8 | 0.98 [0.80, 1.15] | all ok | ok | -0.0019 [-0.0031, -0.0006] | **PASS** |
| Serie A (3,800) | (c) | 51.7 / 52.6 | 0.76 [0.59, 0.94] | 2.3+ band 2.58 v 2.41 | ok | -0.0003 [-0.0011, +0.0005] | FAIL |
| Ligue 1 (3,476) | (c) | 49.8 / 51.8 | 0.96 [0.81, 1.12] | all ok | ok | -0.0005 [-0.0014, +0.0005] | FAIL (band 37.3 v 45.1) |

- **Total-goals log loss gain of (c) over v1** is positive in every league:
  - EPL +0.0052 [+0.0024, +0.0080]; MLS +0.0050 [+0.0025, +0.0079].
  - La Liga +0.0036, Bundesliga +0.0046, Serie A +0.0059, Ligue 1 +0.0050 (all CIs above 0).
  - (b) alone: EPL +0.0003 [-0.0001, +0.0008]; MLS +0.0034 [+0.0012, +0.0056]. The level fix matters in MLS; the
    shrinkage matters everywhere.
- **Ratings still carry information:** (c) win/draw/loss gain vs "home side, league average" is EPL +0.0956
  [+0.0828, +0.1082] and MLS +0.0164 [+0.0103, +0.0223] (v1: +0.0138).
- **EPL (c) per-team goal bands** (projected / actual; `out/test.txt`):

  | Projected band | 0-0.8 | 0.8-1.0 | 1.0-1.2 | 1.2-1.4 | 1.4-1.6 | 1.6-1.9 | 1.9-2.3 | 2.3+ |
  |---|---|---|---|---|---|---|---|---|
  | Projected | 0.69 | 0.91 | 1.10 | 1.30 | 1.50 | 1.74 | 2.07 | 2.62 |
  | Actual | 0.72 | 0.94 | 1.12 | 1.34 | 1.50 | 1.71 | 2.16 | 2.57 |

  Every band is within its tolerance; the largest miss is 0.09 goals.
- **EPL (c) 3+ goals bands:**

  | Stated | 30-40% | 40-50% | 50-60% | 60-70% |
  |---|---|---|---|---|
  | Stated / happened | 37.7 / 32.3 (n 158) | **45.9 / 49.3 (n 1,242, FAIL)** | 54.7 / 56.6 (n 1,802) | 63.4 / 64.1 (n 538) |
- **What is left in EPL is mostly the level, not the spread.**
  - Projected 2.80 goals a game vs 2.84 actual.
  - 2023-24 is the big miss: 3.28 actual vs 2.90 projected, 3+ goals 64.7% vs 55.0%.
  - Without 2023-24, the per-season 3+ gaps are -4.5 to +1.4 points.
  - A 730-day half-life is slow to follow a league-wide scoring jump, then slow to come back down: 2024-25 3.03
    projected vs 2.93 actual, 2025-26 2.93 vs 2.75.

## Premier League page decision (as preregistered)
- **Projected goals per team per match: not yet.** Model (c) fails one judged item (the 40-50% band of 3+ goals). The
  per-team items themselves pass. Two honest routes:
  - **(i) Owner waiver, labelled after the fact.** Show per-team projected goals only, never totals or 3+ %, with the
    band table above next to them. Say on the page that the fix was designed after a failed first test and narrowly
    failed one totals check.
  - **(ii) A v3 study.** It would preregister a faster league scoring level (its own half-life, tuned on tuning seasons).
    The test seasons would have to be new: the rest of 2026-27, read once in May 2027.
- **Team attack / defence ratings vs the league mean: yes, as descriptive ratings** (audit section 5 conditions: current
  clubs' mean, shrunk 3-year ratings, "data through", departed clubs excluded, cite this RESULTS.md and its audit).
- **Sample** from the last refit, (c), data through 2026-11-29 (`out/page_sample.txt`; exploratory, no new fit):
  - Man City: scores 36% more than an average EPL club against the same opponent, concedes 23% less.
  - Arsenal: +31% / -36%. Ipswich: -25% / +46%.
  - League level for an average v average match: home 1.51, away 1.27.
- **Caveat for the copy:** (c) puts an 8-times-tighter prior (in variance) on the "goals at both ends" direction than v1. Attack and defence
  numbers are therefore pulled toward mirror images (strong attack, strong defence). A team's attack-vs-defence *style*
  is muted. The page should present the pair as "how much more it scores and how much less it concedes", not as a style
  profile.
- **Fresh check, 2026-27 to date** (140 matches, never used by v1 or the audit; reported only).
  - The season has started low-scoring: 2.75 goals a game, 3+ goals 48.6%. (c) says 54.4%, v1 52.1%.
  - Per-team: home 1.55 projected vs 1.56 actual; away 1.31 vs 1.19.
  - It fails the 3+ mean rule and three other items. n is small (the observed share's interval is about ±8 points);
    the 3+ miss is the same lagging-level pattern.

## MLS separately
- **Do ratings add anything?** Yes. The gain vs "home side, league average" is +0.016 [+0.010, +0.022], above v1's
  +0.014. It is still about a sixth of the EPL gain: MLS rating differences move outcomes only a little.
- **Goals calibration: FAIL**, not "can't tell". The failed items are a 3+ goals band and the 3+ mean, which carry their
  own sampling margin, plus the totals slope 0.76 [0.53, 1.01].
- **Cause: a scoring level that rises faster than the model follows.**
  - Projected vs actual goals a game: 2022 2.85 v 2.96; 2024 2.91 v 3.15; 2026 3.11 v 3.25.
  - 3+ goals: 2024 55.6% v 62.3%; 2026 59.8% v 64.1%.
- **Per-team projected goals passed every check.** Bands; bias home +0.00, away -0.04 (v1 -0.14); slope 0.92.
- **No MLS projected goals on a page.** Ratings only, with "small differences" wording.

## xG ratings vs goal ratings (xG test seasons; positive = xG better)
| League (n) | 1X2 LL(c) - LL(d) | Total-goals LL(c) - LL(d) | Reading | (d) verdict |
|---|---|---|---|---|
| EPL 2024-26 (760) | +0.0095 [+0.0003, +0.0191] | +0.0038 [-0.0025, +0.0108] | xG a little better on win/draw/loss (just); totals can't tell | can't tell (slope 0.79; home level +0.09, from the goals level) |
| MLS 2024-26 (1,513) | +0.0016 [-0.0034, +0.0071] | +0.0003 [-0.0045, +0.0051] | can't tell | FAIL (level) |
| La Liga (760) | -0.0028 [-0.0116, +0.0060] | -0.0025 [-0.0086, +0.0034] | can't tell | FAIL |
| Bundesliga (612) | +0.0064 [-0.0043, +0.0171] | -0.0078 [-0.0168, +0.0004] | can't tell | FAIL |
| Serie A (760) | -0.0055 [-0.0152, +0.0046] | +0.0022 [-0.0050, +0.0093] | can't tell | FAIL |
| Ligue 1 (611) | -0.0032 [-0.0121, +0.0061] | -0.0016 [-0.0098, +0.0068] | can't tell | can't tell |

Two to three seasons of xG are not enough to choose. (d) used (c)'s kappa untuned for xG: its totals slopes swing from
0.72 to 1.74. No page uses (d).

## Synthetic check (`out/synth.txt`): all MUST checks passed
- **Level recovery:** alpha_h 0.347 vs 0.333 true, alpha_a 0.037 vs 0.026; rating correlations 0.97 / 0.98.
- **Walk-forward level:**
  - (b) projected 1.80 / 1.34 vs true means 1.80 / 1.32.
  - (a) 1.81 / **1.22**, the v1 away-level bias reproduced on purpose.
- **Leak test:** 950 earlier predictions bit-identical after a redraw, later ones changed.
- **v1 code reproduction:** 6e-11. **Tuning loader:** no test rows.
- Reported, not a gate: in the synthetic league, where the true "goals at both ends" spread is large, kappa 4
  over-shrinks (slope 1.68). The real-data tuning chose kappa from data and landed at 0.83-1.02 slopes in Europe.

## Deviations and choices to know
- **Test seasons are a second look:** v1 and its audit had already read them, and the fixes were designed after v1 failed.
  The fresh 2026-27 EPL read is the only untouched test, and it is small.
- **"CAN'T TELL" scope:** the label is defined for MLS in PREREG. `run.py` prints it for every league as a reading aid.
  For EPL and the extra leagues the preregistered verdict is pass/fail: anything not PASS is a fail.
- **xG seasons:** (d) and the xG-season rows for (b)/(c) use 2024-25/2025-26 (MLS 2024-2026), as preregistered.
- **Ratings file:** `out/ratings_last_refit_raw.csv` holds raw ratings over all clubs in the 3-year window. Only
  `ratings_vs_league_mean.csv` (current clubs) is page-shaped.

## Limits in plain words
- **Sample size:** about 3,000-3,800 matches per league. The EPL band miss (0.4 points beyond tolerance) is within what
  chance could do across about 6 judged bands x 6 leagues. The direction is not chance: (c)'s mean 3+ goals share is below the
  observed share in all 6 leagues (by 0.1-2.4 points).
- **What is not in the model:** lineups, injuries, transfers, cup or European midweeks, travel, altitude, rest, MLS
  conference schedules.
- **xG:** API-Football's own model (definition not audited, e.g. penalties). Only from 2023.
- **The level** follows scoring with the same slow half-life as the ratings. That is the main remaining weakness.

## Note for the owner's terms check (API-Football / API-Sports)
- **What page numbers would derive from:**
  - **Team ratings, league level and projected goals** come from `/fixtures` (league, season): match dates, home and
    away team ids/names and final scores of regular-season matches. A ratings page uses nothing else.
  - **xG ratings (d)** would come from `/fixtures?ids=` statistics, field `expected_goals`. Not used for any page,
    since (d) did not pass.
  - Not used at all: odds endpoints (never called), lineups, events, player statistics, logos or images
    (`media.api-sports.io`).
- **Derived numbers only:** ratings (% vs league mean), projected goals, calibration tables. No raw match lists, scores or
  xG values republished as a feed or table.
- **Points to confirm in API-Sports' terms:**
  - display of derived statistics on a public commercial site;
  - attribution wording;
  - whether data cached under the Pro plan (ends 2027-01-10) may keep feeding a page after the plan ends. A live page
    needs a renewed plan or a page frozen at a date.
- **football-data.co.uk is no longer needed.** It was used here only for the two-season check, not for any number.
