# Blind audit: soccer team model v2 (study `research/rnd_soccer_team_model_v2_20261209`, 2026-12-09)

Auditor: fresh agent. Inputs: the study's cached API-Football fixtures (read-only, no API calls), PREREG.md, RESULTS.md, code, `out/`,
and v1 plus its audit for context. I rebuilt the EPL and MLS match tables from the raw fixture JSON, re-implemented models (a), (b), (c)
(own analytic gradient, checked against finite differences: max error 3e-8), ran the walk-forward, and recomputed every metric asked for.
My code is in this folder (`a_*.py`), outputs in `out/`. Their files were not edited.
Independence caveat: I read their `models.py` before writing mine, so the model specification and tie rules are shared. What is
independent: the data rebuild, the implementation and gradient, all metrics and bootstraps, the leak test, the tuning replication and every
diagnostic. Not re-done: La Liga, Bundesliga, Serie A, Ligue 1 and the xG model (d); their numbers are untested here.

## VERDICT: SOUND WITH FIXES

The numbers reproduce to the fourth decimal, nothing leaks, the preregistration is honest, and the preregistered verdicts follow the pass
rules (EPL (c) FAIL on one band, MLS FAIL). Fixes are to interpretation and to what a page may say (sections 3 and 5). No headline number
has to change. One point the write-up under-states: the EPL FAIL is a knife edge that depends on a tie-break rule (issue 1).

## 1. Their numbers next to mine (test seasons: EPL 2016-17..2025-26, n 3,800; MLS 2019..2026, n 3,605)

My predictions differ from `cache/preds_test.csv.gz` match by match by at most 6e-7 (EPL, all of a/b/c) and 3e-5 (MLS (b); (a) and (c) 1e-10).

| Item | Theirs | Mine |
|---|---|---|
| EPL (c) 3+ goals pred / obs | 52.6 / 54.4 | 52.65 / 54.39 (mean rule: miss 1.74 pts, passes) |
| EPL (c) failed band 40-50% | 45.9 stated, 49.3 observed, n 1,242 | 45.87 / 49.28, n 1,242; miss 3.40 pts |
| tolerance for that band | 3.0 pts | max(0.03, 2*sqrt(.4587*.5413/1242) = 0.0283) = **0.0300**; PREREG text agrees. 3.40 > 3.00: FAIL confirmed |
| EPL other 3+ bands (c) | pass | 30-40 n158 -5.5 (tol 7.7); 50-60 n1,802 +1.9; 60-70 n538 +0.7: all pass |
| EPL totals slope (a) / (b) / (c) | 0.62 / 0.62 / 0.83 [0.67, 1.00] | 0.623 / 0.622 / 0.832 [0.674, 0.993] |
| EPL away goals pred vs obs (a) / (c) | 1.24 v 1.28 / 1.26 v 1.28 | 1.235 v 1.280 / 1.256 v 1.280 (bias -0.045 / -0.024, limit 0.05) |
| EPL home goals (c) | 1.54 v 1.56 | 1.543 v 1.555 |
| EPL per-team slope (a) / (b) / (c) | 0.92 / 0.93 / 0.98 | 0.917 / 0.927 / 0.976 |
| EPL per-team goal bands (c) | all within tolerance | all 8 within tolerance (largest miss 0.09 goals at 1.9-2.3) |
| EPL 1X2 log loss (c) minus v1 | +0.0001 [-0.0007, +0.0009] | +0.0001 [-0.0007, +0.0009] (LL a 0.9697, c 0.9698) |
| EPL (b) minus v1 | +0.0000 [-0.0005, +0.0005] | +0.0000 [-0.0005, +0.0005]; (b) fails 3 bands, mean (miss 2.01 pts) and slope |
| EPL total-goals LL gain over v1, (c) / (b) | +0.0052 [+0.0024, +0.0080] / +0.0003 | +0.0052 [+0.0024, +0.0080] / +0.0003 [-0.0001, +0.0008] |
| EPL gain over "home side, league average" (c) | +0.0956 [+0.0828, +0.1082] | +0.0956 [+0.0828, +0.1082] (own baseline) |
| MLS 3+ pred / obs (a) / (b) / (c) | 53.9 / 56.2 / 56.3 vs 58.7 | 53.93 / 56.22 / 56.35 vs 58.70 |
| MLS (c) 40-50% band | 47.7 v 54.9 | 47.72 v 54.93, n 426, tol 4.8 pts: FAIL (miss 7.2) |
| MLS totals slope (a) / (b) / (c) | 0.63 / 0.62 / 0.76 [0.53, 1.01] | 0.630 / 0.623 / 0.764 [0.535, 1.001] |
| MLS away goals (a) / (b) / (c) | 1.13 / 1.23 / 1.23 v 1.27 | 1.128 / 1.228 / 1.229 v 1.265 |
| MLS per-team slope (a) / (b) / (c) | 0.80 / 0.88 / 0.92 | 0.800 / 0.884 / 0.919 |
| MLS 1X2 LL minus v1 (b) / (c) | -0.0024 / -0.0026 [-0.0045, -0.0006] | -0.0024 [-0.0042, -0.0005] / -0.0026 [-0.0045, -0.0005] |
| MLS total-goals LL gain (c) / (b) | +0.0050 [+0.0025, +0.0079] / +0.0034 | +0.0050 [+0.0025, +0.0079] / +0.0034 [+0.0012, +0.0056] |
| MLS gain over baseline (c) | +0.0164 [+0.0103, +0.0223] | +0.0164 [+0.0103, +0.0223] |
| Fresh EPL 2026-27 (n 140): 3+ obs / (c) / (a) | 48.6 / 54.4 / 52.1 | 48.6 / 54.4 / 52.1; away goals (c) 1.31 v 1.19 |
| Page sample (Man City +36.1 / -22.8, Arsenal +31.4 / -36.3, level 1.51 / 1.27) | same | recomputed from my last refit: max difference 0.001 percentage points |

Verdict logic, checked item by item. EPL (c): bands FAIL (one), 3+ mean pass, slope pass (point estimate), per-team bands, bias and
slope pass, non-inferiority pass: **FAIL**, as stated. MLS (c): band 40-50 FAIL, 3+ mean FAIL (miss 2.35 pts), slope 0.764 < 0.80:
band and mean items count as plain fails, so not "CAN'T TELL": **FAIL**, as stated. (b) fails in both leagues, as stated.
Match tables: EPL and MLS rebuilt from the raw fixture JSON equal `matches.csv.gz` row for row (12,238 rows; dates, team ids, scores).
One fulltime-score field disagrees with `goals` (2011-05-14, a 2010-11 burn-in match outside every test fit window); immaterial.

## 2. Preregistration check

| Item | Finding |
|---|---|
| sha256 | `sha256sum PREREG.md` = `0e3be275eb94b193811668eb35591af28734f61434087a418b79ead2e061d397`, equals `PREREG.sha256` and RESULTS.md. PREREG.md has exactly one commit (a1c96cf2, 21:14:12). |
| Before any fit | By commit order and file times: PREREG file written 21:14:02, committed 21:14:12; synthetic check output 21:14:21; tuning output 21:14:34 (commit 7b1c57e2 21:14:40); the one real run 21:14:55 (`test.txt`, `preds_test`). `models.py` (21:09) and `run.py` (21:11) were written before PREREG was finalised, which is fine, but no output of any fit predates the PREREG commit. I cannot prove from files that no earlier scratch fit was run and overwritten; nothing contradicts the statement. |
| Shrinkage tuned on tuning seasons only | Yes. My own tuning replication (rows from seasons 2012-13..2015-16 and MLS 2015..2018 only, asserted before 2016-07-01 / 2019-01-01) reproduces their table to 5 decimals: Europe total-goals LL 1.88511 / 1.88268 / 1.88038 / 1.87878 / 1.87847 / 1.87939 / 1.88076 for kappa 1..64; best 16, tie [8, 16], rule picks 8. MLS best 4, tie [2, 4], picks 2. (`out/tune_replication.txt`) |
| MLS fixture 128190 | Correct and made before PREREG (CORRECTIONS is in fetch.py in commit a1c96cf2, and PREREG documents it). The API lists "Los Angeles Galaxy v Portland 4-1" on 2019-03-10 at Banc of California Stadium (LAFC's ground); the Galaxy played at Dallas the day before (128182, 2019-03-09), LAFC's other home games that month are at the same stadium, and the v1 source (ASA game 9vQ21EZoqK, home id `eVq3ya6MWO`) names the home team Los Angeles FC, away Portland Timbers. Score 4-1 unchanged. Fix is right. |
| Verdicts follow pass rules | Yes (section 1). `CAN'T TELL` is defined for MLS only; `run.py` prints it for other leagues as a reading aid, disclosed. |
| Disclosure of second look | Yes: PREREG states the fixes were designed after v1 failed on the same test seasons and that the audit's exploratory centred prior had already been run on them. The disclosure is honest and must be carried into any page copy. |
| Call budget / odds | 618 cached responses = their 618 calls; no odds path in the cache. |

## 3. Leakage (permutation test, as in the v1 audit)

I permuted every result dated on/after 2022-01-15 (EPL) and 2022-07-09 (MLS) among those rows (`a_leak.py`, `out/leak.txt`) and reran
(a), (b), (c) in my code and, unchanged and imported read-only, the study's `models.py` (base, a, b, c):

- EPL: 2,101 predictions in weeks starting on or before the cut are bit-identical in every model in both codebases; the 1,839 later
  predictions move (up to 0.50 in a home-win probability).
- MLS: 1,386 early predictions bit-identical in both; 2,219 later ones move (up to 0.33).

No leak. Training rows are dated before the Monday of the predicted week; newcomer priors use only that same training data.

## 4. Problems hunted

### Issues (ranked)

1. **The EPL FAIL is a knife edge set by a tie-break, and RESULTS.md does not say so.** Tuning put kappa 8 and 16 within 0.0005
   (16 is nominally best); the preregistered tie rule picks 8. My sensitivity run (post hoc, exploratory, not usable to change the verdict):
   EPL (c) 40-50% band miss by kappa: 1: +4.2, 4: +3.9, **8: +3.4 (FAIL)**, **16: +0.9**, 64: +0.7, 10,000: +1.7 pts (tolerance about 3.0).
   Slope 0.62 / 0.74 / 0.83 / **0.92** / 0.95 / 0.82. Total-goals LL is the same to 0.0003 at 8 and 16, and 1X2 LL does not move (0.9698 vs 0.9699).
   A fixed rule is a fixed rule and the FAIL stands, but nobody should read it as "this model is miscalibrated in a way a nearby setting cannot cure".
   The same applies in reverse: do not tune kappa 16 on these test seasons and call it a pass.
2. **The EPL miss is a level lag, mostly, and it is not only 2023-24.** Per-season gap (observed minus (c) projected total goals per match),
   EPL: +0.13, 0.00, +0.07, -0.03, -0.05, +0.07, +0.08, **+0.38 (2023-24)**, -0.09, -0.18, and 2026-27 to date -0.11 (`out/lag.txt`).
   The spread of those gaps (0.15 goals) is well above the pure sampling sd of one season's mean (0.085), and the gap correlates +0.91 with
   the season's observed change from the year before (9 seasons; partly mechanical, but it is the lag signature: the level trails jumps
   and then overshoots on the way down). MLS: gap sd 0.12, correlation +0.97 (2024 +0.23, 2026 +0.14). Dropping 2023-24 still leaves the EPL
   40-50% band at +3.0 pts against tolerance 3.0, so the one big season is not the whole story. Post-hoc, a 365-day half-life (v1 tuned 730) gives band +2.7
   (inside tolerance), slope 0.87 and a better 1X2 LL (0.9682 vs 0.9698); MLS at 180 days: slope 0.83, band +4.6 (inside 5.0), 1X2 LL 1.0394 vs 1.0413. Both are exploratory, picked after seeing the test seasons, and
   argue for a separately tuned league-level half-life in a v3, not for any change now.
3. **Shrinkage turns attack and defence into near mirror images; the split carries little extra information.** (c) puts a variance-8 times-tighter prior on the
   att+def direction. Measured over all weekly refits for the clubs of the predicted season (my ratings, `out/diag.txt`):

   | | corr(att, def) | share of rating variance in the att+def ("style") direction |
   |---|---|---|
   | EPL (a) v1 | -0.71 | 16.4% |
   | EPL (b) | -0.70 | 16.5% |
   | **EPL (c)** | **-0.88** (range -0.94 to -0.78) | **7.2%** |
   | MLS (a) / (b) | -0.34 / -0.33 | 33% |
   | **MLS (c)** | **-0.55** | 23% |

   In the page-shaped file for the 20 current EPL clubs (as of the 2026-11-30 refit) corr(attack %, concede %) is **-0.79** (a: -0.54), Spearman between the attack
   rank and the (negative concede) rank +0.63, mean rank gap 3.9 places, max 11; in MLS -0.47. Whether the split is still informative:
   - 1X2: a pure mirror image (kappa 10,000, attack = -defence) is no worse than (c): +0.0004 [-0.0006, +0.0013] (EPL), -0.0002 [-0.0010, +0.0006] (MLS). Everything the ratings do for outcome log loss is carried by one number per club.
   - Goals: the style direction does carry a small real signal in the EPL. Team-score Poisson log-likelihood, (c) minus pure mirror image: +0.0063 per match [+0.0024, +0.0101]; MLS +0.0033 [-0.0006, +0.0069] (cannot tell).
   - What survives is a few clubs whose profile differs from their net strength: in the 2026-11-30 sample, Arsenal (attack +31 %, concede -36 %), Everton (-15 %, -5 %) and Sunderland are
     defence-heavy by about 15 to 22 points of concede % relative to the line; Chelsea, Ipswich, Newcastle, Man United attack-heavy by 10 to 14 points. Residual sd about 10 points.
   - Judgement: attack and defence vs the league mean is still worth showing, but as one headline (net strength, goals scored per goal conceded against an average club) and the two components as a pair, not as two independent facts and not as a "style profile". The page must say the two numbers are strongly linked by construction (shrinkage), so differences between the attack and defence figures of one club are mostly small and uncertain.
4. **Ratings are as of the last refit, not today.** The sample is data through 2026-11-29 (refit of the week of 2026-11-30); the cache holds 20 further EPL matches (2026-12-01..12-06). A page needs a fresh refit and its own "data through" date (RULES section 4). No rating uncertainty is estimated anywhere in the study, so whole-percent figures imply precision that was never shown: round (nearest 5 points) or show ranks and bands.
5. **The totals slope "pass" rests on the point estimate.** EPL (c) 0.83 with 95% CI [0.67, 0.99]; the interval reaches well below the 0.80 line, and the slope is 0.96 on tuning seasons. The PREREG item is a point rule, so the pass is legitimate; it is weak evidence.
6. **"Within what chance could do" (RESULTS, limits) is half right.** The miss is 2.4 standard errors on one band (se 1.4 pts); with about 36 judged bands across six leagues a few such misses are expected by chance, but the sign is the same in the neighbouring band (50-60%: +1.9) and in the overall mean (+1.7), consistent with the level lag in issue 2 rather than noise.
7. **Fresh 2026-27 EPL read is not evidence of anything yet.** n 140: 3+ share 48.6% against (c) 54.4%: -5.8 pts, 1.4 se (se 4.2). Total goals 2.75 vs 2.86 projected: -0.11 against a se of 0.14. In the 16 earlier seasons the first 140 matches differ from the rest of the season by +0.02 goals (sd 0.18) and 3+ share +0.4 pts (sd 4.4): no early-season pattern, so the shortfall is within noise. The cause of the over-projection is the model's level: the 730-day half-life still carries 2023-24's 3.28 and 2024-25's 2.93. Away goals 1.31 projected vs 1.19 observed is the same story (se about 0.10).
8. **Minor.** The `CAN'T TELL` label is printed for non-MLS leagues (disclosed). "Mean 3+ below observed in all six leagues" was verified here only for EPL (-1.7 pts) and MLS (-2.4 pts) in (c). xG results, the four other leagues and the claim "La Liga and Bundesliga PASS" are untested by me; the cached predictions agree with a pass/fail reading but I did not recompute them. The terms question (API-Sports on derived numbers, cache after the Pro plan ends 2027-01-10) is the owner's and outside this audit.

## 5. What an EPL research page may show (research/RULES.md applied)

Win/draw/loss percentages: **never** (owner rule, RULES section 1). No draw %, no "home win", no 3+ goals %, no total-goals projection, no per-match projected score, no
"favourite", no odds or betting wording, no "AI", no links to picks/pricing/learn, no CTA. Model (c) is not a passing model in the EPL by PREREG's own rule, so the page may show only what is a description of past results.

**May show now (descriptive; with the conditions below):**
- Attack and concede ratings vs the mean of the 20 current clubs, from model (c): "goals scored / conceded against an average club, same opponent, estimated from the last three years of league results, recent seasons weighted more, shrunk toward average", plus a single net-strength figure or rank derived from the pair. Departed clubs excluded; promoted clubs flagged as based on little EPL data.
- The honest evidence line: ratings built this way beat a "home side, league average" baseline on win/draw/loss log loss by 0.096 [0.083, 0.108] over 3,800 EPL matches in the 2016-17..2025-26 seasons (stated as a method fact; no probabilities on the page).
- Limits next to the claim: three-year shrunk window; attack and defence are strongly linked by construction (corr -0.79); no injuries, lineups, transfers, cup or European fixtures, rest; promoted clubs under-rated at first; no uncertainty intervals computed; league scoring level follows with a lag.
- "Data through <date>" from a fresh refit; cite this study's RESULTS.md and this audit; state that the shrinkage setting was designed after a failed first test of the same seasons and that the method narrowly failed one preregistered scoring check.

**May not show now:**
- Projected goals per team per match. Per-team projected goals did pass all their own items (bands, bias -0.01 / -0.02, slope 0.98), but the model failed the preregistered pass rule and the only route is an owner waiver labelled exploratory (RULES section 2); I advise against it until the level lag is addressed, because the same level feeds those numbers (EPL projected 2.80 v 2.84 actual overall, but 2024-25 and 2025-26 over-projected by 0.09-0.18 per match and 2023-24 under-projected by 0.38).
- Anything for MLS projected; MLS ratings only with the plain statement that they move outcomes little (gain 0.016, one sixth of the EPL's) and a corr of -0.47 between the two columns.
- xG ratings (d): not page-eligible.

## 6. Is a forward check on 2026-27 a sound v3 path?

Yes, as a design, with three changes.
1. **What is genuinely untouched.** Matches through 2026-12-06 (140) were read by v2 (reported only) and by this audit. The forward set must start after the
   cache cut (about 240 EPL matches left, all through May 2027). At n about 240 the preregistered 3+ band rule (bands need n >= 100; the 40-50% band would hold about 80) is
   untestable and the slope CI is about +/-0.3; a one-season EPL forward check cannot pass or fail the totals rule. Use CI-based rules on the pooled leagues' 2026-27 (EPL, La Liga, Bundesliga, Serie A, Ligue 1, MLS 2026 is complete and already in test, so Europe only), with the EPL as the decision league only on per-team items.
2. **Archive predictions, do not just rerun.** Freeze (c) now (commit hash, kappa 8), write each week's projections to a hashed archive before the matches, then grade in May 2027
   by the unchanged v2 rules (plus the level gap, which is the thing that failed). Any v3 change (a separately tuned league-level half-life, kappa tie rule) must be preregistered and tuned
   on seasons through 2022-23 only, with 2023-24..2025-26 as an added test window, and the 2026-27 remainder as the one-read forward set. Issue 2 shows exactly which setting to tune.
3. **Data access.** The API-Football Pro plan ends 2027-01-10; results needed through May 2027 need a renewed plan or another primary source, and the terms question for derived numbers is open.

## Files

`a_models.py` (own DC / (b) / (c) fitter and score grid), `a_walk.py` (walk-forward), `a_check.py` (gradient check), `a_metrics.py` (their PREREG items, my code),
`a_data.py` (raw JSON rebuild), `a_leak.py`, `a_tune.py`, `a_diag.py`, `a_final.py`, `a_base.py`, `a_lag.py`, `a_page.py` (needs the ratings pickle that `a_walk.py` writes);
outputs in `out/` (`metrics.txt`, `leak.txt`, `tune_replication.txt`, `diag.txt`, `final.txt`, `base.txt`, `lag.txt`, `page_check.txt`, `data_check.txt`, `mine_EPL.csv`, `mine_MLS.csv`).
Paths read the study's cache in `.../agent-ad95cf20a01c706a4/research/rnd_soccer_team_model_v2_20261209/cache/`.
