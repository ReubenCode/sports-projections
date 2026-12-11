# Blind audit: NHL new coach bounce R&D (2026-12-11)

Auditor: fresh agent, own code (fetch + compute, not the study's), primary APIs only (right-rail headCoach by bisection per
team-season, stats API team/summary + team/summaryshooting per game, 2005-06 .. 2026-27). The study cache was not present.
Scripts were scratch (not committed); the method below is enough to redo them.

## VERDICT: SOUND WITH FIXES
Numbers reproduce within bootstrap noise. Fixes are wording only (applied to REPORT.md).

## 1. Process
- PREREG.sha256 matches `sha256sum PREREG.md` (80164834...964f6). Commit 22cabbb0 holds only PREREG.md + PREREG.sha256.
- Code commit d538f798 precedes it; `git diff d538f798 c801e508` shows analyze/build/fetch/synth unchanged after the prereg, so
  the pass rule, windows, K, tolerance and control were fixed in code before the real run. The out/ files in d538f798 hold only
  coach names, game numbers and synthetic output (no real points/goals/shots).
- Limit: git cannot prove no real outcome was looked at before the prereg. The three commits are timestamped 23:34:28, 23:34:37
  and 23:38:50 (commits made within minutes of each other), so ordering rests on the study's statement. The prereg's Step-0
  expected-n (63 / 49) used game numbers only, consistent with that.

## 2. Change list
- My independent bisection gives 98 changes; 96 match exactly (season, team, game number). Two differ only for data reasons:
  TBL 2012-13 (coach missing on games 32-33, my bisection puts the break at 33, study 31 = correct, Boucher fired after game 31)
  and NJD 2014-15 (my bisection missed the 6-game Lamoriello -> Stevens/Oates span; study's k = 77 is right and is untestable
  anyway). 63 changes meet the N = 20 rules, same as claimed (in both lists).
- Spot checks vs public information: 2012-13 (BUF Ruff -> Rolston, TBL Boucher -> Cooper), 2016-17 (5), 2019-20 (8), 2022-23 (1,
  VAN), 2024-25 (STL, DET and others), 2025-26 (CBJ Evason -> Bowness 1/12/26, NYI DeBoer, LAK): consistent. Wikipedia's coach
  table lists only current coaches, so the dates for STL Montgomery 11/24/24, DET McLellan 12/26/24, CBJ Bowness 1/12/26 and NYI
  DeBoer 4/5/26 matched it and the rest rest on the feed plus the study's own season-page checks (not independently re-read).
- Edge cases: Bowness leave (official coach stays listed) is not a change, interim coaches count as changes, the co-coach label
  is one name, Arbour's one-game return is dropped; a same-person relabel cannot occur by construction. Fine.

## 3. Recompute (my code vs claimed)
| | Mine | Claimed |
|---|---|---|
| N = 20 n | 63 | 63 |
| changers before -> after pts % | 42.58 -> 56.35 | 42.6 -> 56.4 |
| controls | 42.72 -> 51.97 | 42.7 -> 51.8 |
| beyond control, pts % | +4.52 [+1.37, +7.68] | +4.65 [+1.46, +7.81] |
| goal diff / game | +0.28 [+0.12, +0.45] | +0.29 [+0.12, +0.46] |
| 5v5 shot share | -0.10 [-0.98, +0.78], n = 52 | -0.12 [-1.00, +0.76], n = 49 |
| N = 10 pts % (n 83) | +2.06 [-1.87, +6.01] | +2.22 [-1.58, +6.16] |
| N = 30 pts % (n 25) | +2.51 [-2.41, +7.08] | +2.39 [-2.63, +6.79] |
| MDE pts % | 4.51 | 4.5 |
Differences = tie-breaking and bootstrap RNG. Shot share n: the API now returns 2009-10 attempts (3 more changes); the study
excluded 2009-10 by its prereg rule, which is fine. The placebo and sensitivities K = 10, M2, strict, OLS were not rerun; they
were read from the study's output (strict and placebo logic checked in analyze.py by reading).

## 4. Matching and leakage
- Matching uses only the before-window points % and season-to-date points % through game k (and k' for controls); no post
  data. Same point of the season (+-5 games), same records (means 42.6/46.5 vs 42.7/46.6). Own team-season excluded. One
  structural asymmetry, by design: a control must keep its coach through game k'+1, a treated team by definition does not.
- Controls that change coach inside their after window (6.3%) are kept (intention-to-treat), which biases the estimate
  slightly toward 0; the strict sensitivity (+4.52) agrees. No leakage found.
- Selection issue that stays: teams choose when to fire (often after a slide in results the roster may already be fixing), and
  matching on record cannot see that. Wording already says so.

## 5. Wording (fixed in REPORT.md)
- "How sure: moderately" overstated given the 10- and 30-game point estimates are about half the 20-game one with CIs through 0
  (my numbers agree). Now "moderate at best ... likely-positive gap of uncertain size".
- "true number could be anywhere from +1.5 to +8" replaced by "the data fit ...", and the 10/30-game sizes added.
- "Gain is in goals per shot attempt" softened: the shot share is 5v5 only, goals include special teams; not separated.
- Header now says audited. Not causal, small n, no betting framing, no "AI": present and correct. Plain-English numbers
  (two-thirds regression to the mean = 9.1/13.8; 1.9 points per 20 games = 4.65% x 40; ~6 goals = 0.29 x 20) check out.
