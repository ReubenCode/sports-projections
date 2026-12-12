# Blind audit: NHL late coach-change out-of-sample test (R&D 2026-12-11)

**Verdict: CONFIRMED WITH FIXES.** The FAIL holds under independent recomputation. The fixes are wording only; no number changes.

Method: own code (scratch, not committed), written from PREREG.md and the cached raw data, not from `analyze_late.py`. Coaches were read
from the raw right-rail files and results from the raw stats summaries (points recomputed as 2W + T + OTL). Control matching, the
bootstrap and the placebo were re-implemented, not imported.

## 1. Prereg integrity: OK
- `sha256sum PREREG.md` = `1f8b28a4...b870`, equal to `PREREG.sha256` and to the hash quoted in REPORT.
- Commit order and times: 37b47a09 (Step 0 + code, 18:11:38) -> 4a1cb4a8 (PREREG.md + PREREG.sha256 only, 18:11:48) -> c3c6a448 (one run:
  `out/analyze.txt`, `events.csv`, `results.json`, 18:13:03) -> c2bdf244 (REPORT). `git diff 37b47a09 c2bdf244` shows `analyze_late.py`,
  `build_late.py` and `fetch_late.py` unchanged after the prereg.
- Nothing outcome-derived before the prereg: Step 0 outputs hold only coach names, game numbers and dates; the smoke run
  (`LATE_SMOKE=1`, discovery data standing in, output discarded) and the discovery reproduction are both disclosed in the prereg.
- The pass rule in `verdict()` equals the prereg text (PASS: diff lo > 0 and late lo > 0; PARTIAL: both point estimates > 0; else FAIL).
- Primary and sensitivities (S1 12/10 cross-season, S2 K = 10, S3 strict pool), the mechanism split, the era split, the overall bounce, the
  discovery-under-new-spec rerun, the combined 1985-2026 numbers and the placebo are all in the prereg. Same-season matching was a
  pre-registered sensitivity in the 12/10 study (item 3) and promoted to primary in this prereg, with the reason given. This is a
  choice made before the run and disclosed. The cross-season version gives the same verdict.

## 2. Change list: reproduced exactly
Own detection (a candidate is each coach's last game that is not the team's last game; a fill-in is a coach whose games lie inside another
coach's span): 477 team-seasons (80 / 84 / 48 / 82-game seasons), **97 changes + 1 fill-in**; eligible for N = 20 = **56 = 32 early (k <= 41) +
24 late (k >= 42)**. Exclusions: 19 before game 20, 17 with fewer than 20 games left, 5 where the outgoing coach had coached fewer than
20 games. The multiset of (season, last game) for my 56 equals `out/events.csv`.
Spot checks against what I know: BUF 1985-86 Schoenfeld -> Bowman (Jan 1986, game 43); DAL 1995-96 Gainey -> Hitchcock (Jan 1996, game 39);
NYR 1997-98 Campbell -> Muckler (Feb 1998, game 57, after the Olympic break); COL 2002-03 Hartley -> Granato (Dec 2002); NYR 2002-03
Trottier -> Sather (Jan 2003); MTL 2002-03 Therrien -> Julien (Jan 2003); NYI 1988-89 Simpson -> Arbour (Dec 1988). All match. I did not use the
API; the Hockey-Reference check in `validate_hr.txt` was not repeated.
Discovery side also reproduced: my detection on 2005-26 gives 63 eligible = 42 early + 21 late, as in the 12/10 study.

## 3. Primary gaps: reproduced (own matching, B = 10,000 so CIs differ slightly)
Points % beyond controls (20-game windows, points / (2 x games), 5 nearest controls, same season, |k' - k| <= 5, z-distance on
before-window and season-to-date points %, one position per team-season):

| | Early (n 32) | Late (n 24) | Late minus early |
|---|---|---|---|
| Same-season K = 5 (mine) | +1.55 [-2.63, +5.87] | -0.94 [-5.44, +3.54] | -2.48 [-8.72, +3.74] |
| Same-season K = 5 (REPORT) | +1.69 | -0.85 | -2.54 [-8.49, +3.77] |
| Cross-season K = 5 (mine) | +4.12 | -1.48 | -5.60 [-11.48, +0.24] |
| Cross-season K = 5 (REPORT) | +3.53 | -1.25 | -4.78 [-10.78, +0.93] |
| Same-season K = 10 (mine) | +1.43 | +0.36 | -1.07 [-6.71, +4.53] |
| Same-season K = 10 (REPORT) | +1.45 | +0.25 | -1.20 [-6.81, +4.60] |

The direction and size agree; the cross-season difference is a little larger in my version (looser tie-breaking), still negative. The
FAIL holds in every version. Goal differential difference: mine -0.09 [-0.49, +0.31], REPORT -0.11. Same-season match quality (before-window
points %, changing teams vs controls) 35.5 vs 38.5 early and 39.2 vs 42.1 late: exactly as in REPORT.
Points per era: every stats row satisfies points = 2W + T + OTL (0 mismatches over 89,634 rows). Ties are worth 1 and `otLosses` is null
before 1999-2000, so no OT-loss point is credited before then. Same-season controls cancel the scale difference. The era split also
shows no late advantage in either era.
Discovery under the same method: mine cross-season late +11.83 / early +1.38 (the 12/10 late figure reproduced exactly); same-season late
+12.14, diff +10.39 [+4.54, +16.25] (REPORT +12.38, +10.45): fine.

## 4. Secondary claims
- Overall bounce: changing teams .371 -> .465 (+9.4) confirmed (mine 37.1 -> 46.5); same-season controls 40.0 -> 48.9 (REPORT +8.8; mine +8.9).
  Overall gap mine +0.48 [-2.54, +3.57] vs REPORT +0.60 [-2.44, +3.80]; cross-season +1.72 vs +1.48. Agrees.
- Combined 1985-2026: arithmetic checks (late (21 x 12.38 + 24 x -0.85) / 45 = +5.32; early +1.82; difference +3.50). The REPORT labels
  it as including the discovery data and as not a test. Fine.
- Placebo (own draw, 200 sets, same-season matching, before and season points % within .05 of the real change, widened only when empty):
  late-minus-early mean +2.2 (95% of sets -5.6 to +9.5), 87% of sets at or above the real -2.5, late-group mean +0.05. REPORT: +1.77,
  90%, +0.04. Reproduced. The drift (+1.8 to +2.2) is under half of the CI's half-width (~3.05 vs 6.1 half-width) as stated.
- Not overclaimed: "FAIL = no support in new data, not proven zero" is stated; the minimum detectable difference (~9) and the CI upper
  end (+3.8) are given; "chance high" is called "the simplest reading". The statement "the data give no support to the lead" is accurate.

## 5. Issues and fixes (all wording)
1. **Placebo sentence is muddled.** "which makes the real negative estimate a little more clearly a non-finding" does not follow. Fix:
   "The placebo drifts about +2 points above 0 (under half the real CI's half-width, so below the prereg threshold). If the real difference
   were corrected for that drift it would be a little more negative; it does not change the verdict."
2. **"almost all of the new coach bounce looks like regression to the mean"** is a reading. Fix: "most of the rise is also seen in matched
   teams that kept their coach (+8.8 vs +9.4), so the coach-change gap is small in this era", and keep the not-causal line.
3. **"Not yet blind-audited"** (REPORT header, second paragraph) must change to "blind audit: CONFIRMED WITH FIXES (AUDIT.md)" once the fixes are applied.
4. **Interim stints (limit to add).** Very short interim stints are treated as changes for the incoming coach (LAK 1987-88: Murphy ->
   Vachon at game 27 is in the test; Vachon coached 1 game, then Ftorek). The test is intention-to-treat on "the coach at the bench
   changed", so the 20-game after window can include a second change. Add one line to Limits.
5. Minor: REPORT says 12/10 spec "late -1.25 ... difference -4.78" and "every version between -4.8 and -1.2"; my cross-season difference is -5.6.
   The documented numbers are what the code printed, so no edit is needed; this is a tie-breaking difference in my own matching only.
6. Optional strengthening: the new-data CI for late minus early (upper end +3.8) lies well below the discovery +10.8, so the two eras
   disagree beyond sampling noise on this split. Say that in one sentence next to the power caveat, with "era differences cannot be ruled out".
No betting or profit language, no "AI", and nothing causal is claimed (checked by search and by reading).
