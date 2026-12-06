# Blind audit: goalie height / weight / AHL study (2026-12-06)

Auditor: fresh agent, own code in `audit/` (`a0_spotcheck.py`, `a1_audit.py`, `a2_extra.py`, `a3_rookies.py`), none of the
study's scripts imported. Inputs: the CSV, the study's cached api-web landing JSON (raw), `inputs/bios_by_season.csv`.

## Verdict: PASS WITH FIXES

Every headline number reproduces (most to the last digit, tuned parameters identical). The no-effect result for height
and weight is correct and honestly stated. Fixes are wording and one missing control; none changes a graded number.
The one thing to tighten is the AHL "PASS": it is borderline and a simple control beats it, so it should not be read as
AHL information helping.

## 1. Prereg integrity: PASS

| Check | Result |
|---|---|
| `sha256sum PREREG.md` | 8bd8c4ee... = `PREREG.sha256` |
| `sha256sum PREREG_ADDENDUM.md` | 0969a071... = `PREREG_ADDENDUM.sha256` |
| Commit order | f5f8bef6 prereg 00:04:18 ET, then 44fa0bfd code + derive-only + addendum 00:11:05, then 4cb255da test read + RESULTS 00:14:14 |
| Fetch after prereg | cache file mtimes: first landing file 00:04:45 (after the 00:04:18 prereg commit) |
| Code unchanged across the test read | `git diff 44fa0bfd 4cb255da -- run_study.py` is empty |
| Derive-only output has no test outcome | grep of `out/derive_only.txt`: only the AHL coverage and bios listing check |
| Pre-hash peeks | harmless: format of three landing files (two goalies' published NHL lines, which include 2023-26 save %, but no height was ever related to a save %) and the bios format. Nothing could steer a candidate. |
| Addendum | implementation only: no grid, window, rule or candidate change. Item 2 (low-history split counts pre-2010 NHL shots from api-web) affects only 2010-12 rows of Part A; Part B's graded rows (targets 2013+) look back to 2010, so it changes nothing graded. I reproduced both 858/671 (api-web prior) and the Part B split 105/141 test rows. Item 1 (AHL before 2010-11 gets no level) cannot affect any target. No graded number depends on the addendum. |

## 2. Recompute (own code)

(a) Height trend, games-weighted, stats-REST bios (`inputs/bios_by_season.csv`, verified live for 1990-91, 2010-11,
2025-26: 77/87/98 goalies, 0 mismatches):

| | Study | Mine |
|---|---|---|
| 1990-91 mean height | 71.1 | 71.10 |
| 2025-26 mean height | 74.9 | 74.94 |
| difference | "almost four inches" | 3.84 in (OK) |
| share of games <= 6'0" (72 in), 1990-91 / 2025-26 | 76% / 9% | 76.4% / 8.9% |
| share of games 6'4"+ (>= 76 in), 1990-91 / 2025-26 | 4% / 40% | 3.9% / 39.6% |
| 3,068 goalie-seasons, 561 goalies | same | same |
| 2010-11 -> 2025-26 shot-weighted mean (CSV) | 73.84 -> 74.91 | 73.84 -> 74.91 |
| 6'4"+ share of shots 2010-11 / 2025-26 | 13% / 39% | 12.9% / 38.7% |
| 6'2" or shorter share of shots | 73% -> 39% | 72.8% -> 39.2% |

Population/weighting that reproduces it: the 1990-2025 figures are games played weighted (stats-REST bios, every goalie
listed that season, regular season); 2010-11 vs 2025-26 are shots-against weighted (CSV goalie-seasons with shots).
"Listed height = one current/final listing" is stated in RESULTS (Part A caption, "Stale listings", Honest limits and
Public fact 1). Verified: bios height equals landing height for 313/313 goalies in both sources. So the "grew" claim is
"the goalies who played were taller", exactly as worded.

(b) Height slope vs save %, 1,529 goalie-seasons, 312 goalies: study +.00025 [-.00027, +.00078]; mine +.00025
[-.00025, +.00076]. 1,000+ shot seasons: +.00037 vs +.00037. Low-history (api-web prior, 858 rows) -.00026 vs mine
-.00026 [-.00092, +.00036]; established (671) +.00059 vs +.00059. 88% of shots by 6'1"-6'6": mine 88.1%; sd 1.88 in.

(c) Marcel: derive .01169 (753 rows), test .01308 (246 rows, 215,538 shots). Identical.

(d) Own implementation of the preregistered formulas (K0 22,400 fixed, grids as written, tuned on 2013-23 only):

| Item | Study | Mine |
|---|---|---|
| tuned B1 b / B2 b,c / B3 a,t,K_A / B4 | +.0003 / +.0003,+.0002 / -.0020,.70,20,000 / b .0002 c .0002 a -.0020 t .65 K_A 20,000 | identical (B4 by my own 2-pass coordinate descent, also identical) |
| full set B1 | -0.00% [-0.31, +0.30] | -0.00% [-0.31, +0.31] |
| full set B2 | -0.13% [-0.49, +0.23] | -0.13% [-0.49, +0.23] |
| full set B3 AHL | -0.89% [-1.78, -0.07], seasons -0.49/-1.82/-0.29 | -0.89% [-1.86, -0.07], same seasons |
| full set B4 | -1.13% [-1.97, -0.31] | -1.13% [-2.06, -0.31] |
| low-history (105 rows, 63 goalies) B1 / B2 | +0.28% / +0.09% | +0.28% / +0.09% |
| low-history B3 / B4 | -0.88% [-2.45, +0.49] / -1.04% | -0.88% [-2.37, +0.61] / -1.04% |
| low-history per season B1 | -0.25/+0.61/+0.36 | same |
| rookie R-level / R1 / R3 | aR -.0035; +0.64%; +1.92% | identical (158 derive, 35 test, 5,066 shots, 6 with 300+, 27 with AHL) |

CI ends differ by up to 0.09 points from RNG differences (my bootstrap is not the study's stream); no verdict changes.

(e) Bias and "mostly level". Bias-removed RMSE: Marcel .01264; B3 .01262 (-0.14%); AHL time only .01265 (+0.09%);
B4 .01259 (-0.35%). Study: .01262 / .01265 / .01259. Identical. Marcel over-projects by .0034 (error actual minus
projection is -.0034; RESULTS prints it as "+.0034"). League save %: .9035 (2023-24), .9001, .8958 (2025-26). On the full
test set, B3's squared-error gain is 3.0e-6 of which 2.6e-6 (86%) is bias squared; B4 71%; AHL-time-only 109%. So "mostly
level" is accurate and conservative.

## 3. Leakage: none found

- Tuning uses only 2013-14..2022-23 targets (my grids tuned on 753 derive rows reproduce every parameter exactly).
- AHL seasons used: Y-3..Y-1 only (my filter `Y-3 <= s < Y` reproduces the test grades to 5 digits).
- Hbar_{Y-1}, WfH bar_{Y-1} use only season Y-1. The weight-for-height regression uses height and weight only
  (315 CSV goalies 2010-2025 reproduce a1 = 4.416); its population includes goalies who debuted after a given target
  season, but no save % enters, so it is not outcome leakage.
- K0 is fixed, not re-tuned. No test outcome in any tuned value. `run_study.py` is byte-identical before and after the
  test read. `diagnostics.py` is labelled exploratory and does not feed a verdict.
- Rookie baseline fairness: R1/R2/R3 are compared against R-level (tuned a_R), not R0, so "rookies start below average"
  is not credited to height or AHL. Fair. Caveat: R3 has four tuned parameters on 158 rows; test is 35 rookies.

## 4. Do the conclusions follow?

Height/weight "no help": yes. The AHL pass needs the following fixes.

**AHL PASS is borderline and not evidence that AHL information helps.**
1. Bootstrap fragility: across 10 bootstrap seeds (1,000 resamples each) the B3 full-set upper CI bound ranges from
   -0.01% to -0.11%. It is essentially on the zero line; B4's upper bound (-0.26 to -0.36) is firmer.
2. Exploratory control (mine, after the test): give every goalie the same prior shift, tuned on the derive seasons only
   (a = -.0020, no AHL information at all). Test RMSE .01280, **-2.1% vs Marcel**, better than the AHL prior (-0.89%).
   A uniform lowering beats the AHL prior, which only lowers the 60% of rows with recent AHL time. This is the cleanest
   statement that the pass is a level effect and AHL adds nothing the level does not. (Same kind of result as era trend on 12/5.)
3. Prereg label rule: bias-removed RMSE is lower than Marcel's (.01262 vs .01264), so by the letter B3/B4 are not "level
   only". RESULTS says "PASS (mostly level)" and gives the bias-removed numbers and says the intervals cross zero: honest
   and correct, but the headline should lead with "passes the rule on a borderline interval; the gain is the level".

**Wording fixes (exact):**
1. Short answer, owner hypothesis bullet: "made low-history goalies' projections slightly **worse** (+0.28% and +0.09%
   RMSE, both intervals cross zero)" -> "made low-history projections no better (+0.28% and +0.09% RMSE; both intervals
   cross zero, so tied)".
2. "a luck spread for those goalies' seasons more than 25 times larger (.012)": sd of shift .00045-.00051 vs .012 is
   24x-27x -> "about 25 times larger". (The luck floor .01238 over B2's .00051 is 24x, so "more than 25" is false.)
3. "The pass comes from lowering 60% of the projections in a falling league": 60% (59.8%) is the share of test rows with
   recent AHL time; B3 actually lowers 51% of rows (42% of shots) and raises 9%; B4 lowers 73% (69% of shots). -> "...from
   lowering about half of the projections (51% of rows; B4 73%) in a falling league".
4. Add one sentence (exploratory): "A plain shift of every projection by -.0020 (tuned on the earlier seasons) does better
   than the AHL prior (-2.1% vs -0.89%), so the AHL result is the level, not AHL save %."
5. Add "(upper end of the interval is within 0.1 point of zero and moves with the bootstrap seed)" to the B3 -0.89% claim.
6. Honest limits: "The league getting four inches taller since 1990" -> "Goalies getting almost four inches taller since 1990".
7. Clarify "Bias +.0034" as "Marcel's projections are about .0034 too high on average (the league kept falling)".
8. Replace "**Not yet blind-audited.**" with the audit result; add this audit to the folder list.
9. Part A "(5'11" ... 6'3")" fine. Table "74.9 in (6'3")" fine (74.94 in = 6'2.9").

**Checked and fine:** public fact 1 (76% / 9%, 5'11" -> 6'3", "almost four inches" = 3.84 in), fact 2 (13% -> 39%
shot-weighted, correctly attributed to CSV shots, not games; games-weighted 6'4"+ would read 40%), fact 3 (+.0003 per
inch, 88%, n 1,529 / 312). Live spot-check: 30 goalies (20 random + 12 with AHL rows), height and weight match the
live API for 30/30, and 153 AHL rows (gp, shots, GA) match; no "AI" wording; no betting-model numbers; the shifted
weight claim ("about 206 lb 2016-19, ~202 since") verified (206.1 / 205.7 / 206.1 / 2025: 202.4). 6'1"-6'6" bins and
"71-78 in 5th-95th" not independently re-percentiled but consistent with 73-78 in = 88%.

## Unresolved / notes

- WfH regression: study's 4.416 lb/in uses the 315 CSV goalies 2010-2025 (incl. zero-shot ones); my first attempt used
  317/312 and got 4.47/4.45; with 315 I match. Immaterial (all Part B numbers match to 5 digits).
- 312 vs 315: Part A counts goalies with shots (312), the WfH fit all 315. Consistent with the text but easy to misread.
