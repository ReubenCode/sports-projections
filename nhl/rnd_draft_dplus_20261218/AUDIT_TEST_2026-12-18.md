# Blind audit: study A test run (D+1 scoring vs NHL careers), 2026-12-18

Auditor: fresh agent, own worktree `audit-dplus-test-20261218` from `origin/rnd-nhl-draft-dplus-20261218` at b27f8a4a.
I did not run `dplus.py test`, `labels` or `forward`. I read the raw 12/17 snapshot myself and recomputed the result with my own code
(`audit_test_20261218/`; output `audit_test_20261218/audit_recompute_out.txt`).

## Verdict: RESULT STANDS (call INCONCLUSIVE)

The printed primary call follows from the frozen rule. Every number in it matches my own recomputation from the raw pages to the
printed digits. The freeze and read-once record is clean. I found no HIGH or MED problems. The LOW items below are
disclosures or wording that RESULTS.md has to carry; none changes a number in the call.

## 1. Freeze integrity

| check | result |
|---|---|
| `sha256sum -c PREREG.sha256` (15 files: PREREG.md, dplus.py, dev_dplus.py, frozen JSON, dev outputs, manifest, first-study code + rating CSV + frozen_dev.json) | all OK |
| Order in git (branch reflog is linear, no resets) | D4 407fcf37 13:17:15 -> FREEZE 42b31543 13:17:28 (adds only PREREG.sha256) -> labels a572299e 13:18:00 -> test/STARTED fabeafa4 13:18:14 -> RESULTS_COMPUTED e4e1b7a4 13:18:27 -> outputs b27f8a4a 13:18:27 |
| Earlier test/ or labels/ files | none: `git log --all --reflog -- .../test/ .../labels/` shows only these commits; no stray copies in any other worktree |
| Re-run / crash retry | none: one STARTED, no STARTED_2; PREREG.sha256 has one commit (no re-hash) |
| STARTED's HEAD | a572299e (the labels commit), as the script records |
| Frozen models fit before any test read | frozen_dplus.json last changed at eb4a7859 (12:47, before the freeze); dev check "frozen models equal dev candidates: True"; m0/m1 `mu` give whole-player counts on the 1,038 dev forwards (d1_missing 29, dp1_missing 12) |
| Data manifest | `cd cache && find . -type f \| LC_ALL=C sort \| xargs sha256sum \| sha256sum` = 40fbdb55c13d...978ae, 4,773 files, equals DATA_MANIFEST.txt |
| Helper scripts that could have read test classes (power_order_check.py, checks/*, review_20261218/*) | all load dev 2005-2013 only, or stub the loaders |

`labels/labels_dplus_raw.md` was written at 13:17:35, 7 s after the freeze, and the decisions file at 13:18:00. That is consistent
with `labels` running after the freeze, as its guard requires.

## 2. Independent recomputation

My code picks the test set from the raw pick lists 2014-2026 (last selection wins). It parses every skater's landing page,
builds gp7 (NHL regular-season GP, start years Y..Y+6), gp5, NHL GP in D+1/D+2, pre-draft and D+1/D+2 league-adjusted
lines, age adjustment, frozen imputation, frozen-model predictions, AUC, log loss, class gains, class-cluster bootstrap,
t-interval and the call. Reused from draft_lib: only `classify()` (league map) and `season_by_group()` (alias/dedupe rules).
I cross-checked the second against a naive sum (section 5, L3).

| quantity | printed | recomputed |
|---|---|---|
| test-class picks / skaters with a page / rated with H1 | 1146 / 1146 (F 719, D 427) | 1,283 pick rows -> 1,281 players (2 drafted twice inside 2014-19, kept in the later class); 1,146 skaters, 1,146 rated (F 719, D 427); 0 re-drafted 2020-26 |
| F set aside (10+ NHL GP in D+1) / their regulars | 18 / 18 | 18 / 18 |
| **F primary n / regulars** | **701 / 123** | **701 / 123** |
| F AUC slot / M0 / M1 | 0.842 / 0.855 / 0.875 | 0.8422 / 0.8546 / 0.8749 |
| **F AUC gain (class-cluster 95%)** | **+0.0204 (-0.0178 to +0.0468)** | **+0.0204 (-0.0178 to +0.0468)**; with another seed (12345): -0.0166 to +0.0458 |
| F log-loss gain | +0.0186 (-0.0093 to +0.0438) | +0.0186 (-0.0093 to +0.0438) |
| F per class 2014-19 | +0.057 +0.056 +0.024 +0.004 -0.095 +0.015 | +0.0570 +0.0559 +0.0238 +0.0037 -0.0950 +0.0154 -> 5 of 6 positive |
| F t-interval | mean +0.0101 (-0.0485 to +0.0688) | +0.0101 (-0.0485 to +0.0688) |
| **F call** | **INCONCLUSIVE** | **INCONCLUSIVE** |
| F thirds (all rounds) | top 247/65 0.263 vs 0.174; mid 246/41 0.167 vs 0.209; bottom 204/17 0.083 vs 0.147 | identical |
| F no-age-step gain; M1 vs slot | +0.0207; +0.0328 | +0.0207; +0.0328 |
| F 100+ in 5 | +0.0285 (+0.0010 to +0.0513), 5/6, INCONCLUSIVE | identical (t-interval -0.0204 to +0.0586) |
| D set aside / regulars | 5 / 4 | 5 / 4 |
| **D primary n / regulars** | **422 / 50** | **422 / 50** |
| **D AUC gain** | **+0.0030 (-0.0306 to +0.0247), 4/6** | **+0.0030 (-0.0306 to +0.0247), 4/6**; t-interval -0.0479 to +0.0466; INCONCLUSIVE |
| D 100+ in 5 | +0.0145 (+0.0064 to +0.0250), 6/6, rule column PASS | identical; t-interval +0.0052 to +0.0259; PASS under the rule |
| rebuilt-rating rows (F reg, F y5, D reg, D y5) | +0.0218, +0.0280, +0.0031, +0.0144 | identical (via the frozen `rebuilt_h1` ridge, applied with study.py) |

**Frame-level check.** After my own numbers were done, I imported `dplus.load_classes/frame/frozen_preds` (no mode run,
nothing written) and compared the two frames column by column, player by player (1,146 players). gp7, gp5, NHL GP in
D+1/D+2, d1_missing, age in class, years overage, H1 rating, log pick, reg and y5 match exactly. prod, prod_d1_f, dp1/dp2
raw and imputed match to 4e-16. There are no NaN mismatches (`framediff.py`).

**Spot-checks against the raw pages** (public copy: names of players who did not become NHL regulars are withheld) (`spot.py`; seasons Y..Y+6 printed from the raw JSON and summed by hand):
- Travis Konecny 2015: 70+81+82+66+50+79 = 428. D+1 OHL Sarnia + Ottawa, 60 GP, 101 pts, so (101 x 0.169 / 60) x 82, log1p = 3.19 (frame 3.194).
- Mitch Marner 2015: 427. D+1 OHL 57 GP, 116 pts, log1p = 3.38 (frame 3.377).
- Brayden Point 2014: 351. D+1 is WHL 60 GP + AHL 9 GP, games-weighted.
- Clayton Keller 2016: 3+82+82+70+56+67+82 = 442. 3 NHL GP in D+1, so he stays in the primary population. D+1 NCAA 31 GP, 45 pts, giving 3.40.
- A 2016 forward: 4+3+12+65+9 = 93, not a regular. 4 NHL GP in D+1. D+1 AHL 65 GP, 28 pts, giving 2.864 (frame 2.8635).
- A 2017 forward: 41+22+13+1 = 77.
- A 2019 forward: 7+9+1 = 17 (window ends 2025-26, complete). D+1 QMJHL 2 teams, 55 GP, 82 pts, giving 2.890.
- A 2014 forward: 0. D+1 NCAA 25 GP, 4 pts, giving 1.434.
- Another 2014 forward: 0. D+1 AHL 17 + ECHL 40 = 57 GP. Two age steps, giving 1.305.
- A 2017 forward and a 2016 forward: 0. Both CHL D+1.
- D: a 2018 defenseman (MHL + VHL, 54 GP), two 2017 defensemen, another 2018 defenseman (Allsvenskan + SHL + J20 = 50 GP; the Champions HL row is excluded as an event): all 0.
- Jack Hughes 2019: 61 NHL GP in D+1, so he is set aside; 429.

All agree with the frame.

## 3. Call logic

`dplus.py:413-421` `rule_call`:
1. FAIL if the cluster-CI upper end < +0.010 ("real but too small" if the lower end > 0).
2. Else PASS if CI lower > 0 and log-loss gain > 0 and at least 5 classes positive and t-interval lower > 0 (`T_LOWER_CONDITION = True`).
3. Else INCONCLUSIVE.

This is PREREG s4 + D1 + D4 exactly. A class with no regular gives NaN, which counts as not positive (s4). Here the upper end
is +0.0468 >= 0.010, so the result is not FAIL. The lower end is -0.0178, so it is not PASS. The call is INCONCLUSIVE. The call
does not depend on the rule variant: rule A without the guard, A + guard, A + guard + t-interval, and the log-loss-led rule L
(CI -0.0093 to +0.0438) all give INCONCLUSIVE. Conditions (3) 5 of 6 and (2) log-loss > 0 are met; (1) and (4) are not.

## 4. Label map {} (PREREG s10 step 4)

My own scan of D+1/D+2 rows (`labels_check.py`) gives the same six unmapped labels with the same rows/GP: FCHL 3/40, WCup 5/15,
OGQ 2/6, International-Jr 1/3, U15-Top 1/2, DHL Cup 1/1. It also gives the same no-factor group (Czech 3rd tier 1/2).

- WCup, OGQ, International-Jr, DHL Cup: international/cup events. Unmapped is required (review L3).
- U15-Top: no U15 group exists. Correct.
- FCHL: the label does not identify a league by name. The only candidate is "NA minor pro/senior" (CHL, SPHL, LNAH, FHL...), and mapping on a guess is what the rule forbids. Unmapped is correct.
- **OGQ classed by hand:** for features, unmapped and TOURNAMENT rows are treated the same (`season_by_group` drops both), and the map is empty. So it changes **no number**. The only gap is in the script: `intl_event` (`dplus.py:828-832`) would have accepted a map entry for OGQ or WCup. It is moot here.
- **Effect of leaving FCHL unmapped:** one primary-population defenseman (2015 class, not a regular) loses his D+1 line (13 GP) and is imputed + flagged. If FCHL had been mapped to the minor pro/senior factor (0.181), the D gain would move from +0.0030 to +0.0022 (`explo.py`). No forward is affected.
- Primary-population players with no D+1 line: F 4, D 3, none a regular. Six have under 10 GP or no domestic rows (injury, missing season); one is the FCHL case above.

## 5. "Every skater rated (1146 of 1146)" is real, not a bug

All 1,146 test skaters have birth date, height and weight on the pick list. All have a pre-draft line (draft season or D-1 with
10+ GP in factored leagues). 6 have no draft-season line and carry D-1, per the first study's rule. The first study's back-test
CSV has exactly 188/187/192/196/188/195 = 1,146 rated 2014-2019 skaters. In dev the gap was small and explained by the raw data:
- 1 unrated skater in each of 2005, 2006 and 2007 (no pre-draft line);
- 1 skater in each of 2009 and 2011 with no page/birth/height/weight.

Dev rated = 1,711 = the back-test CSV's dev rated count.

## 6. The two defensemen PASS rows (secondary table)

They are "D, 100+ in 5, M1 vs M0" (+0.0145, +0.0064 to +0.0250, 6/6, t-interval +0.0052 to +0.0259) and the same with the
rebuilt rating (+0.0144). Under PREREG s5/s7 these are **secondary**. The rule column is **descriptive, not a call** (s13 D4:
"shown as the descriptive rule column"). There is no multiplicity correction because nothing secondary is tested.

What may be said: "Secondary, not corrected for the many comparisons: for defensemen, adding D+1 scoring improved the ranking for
reaching 100 NHL games within 5 seasons in all six classes (AUC +0.015, interval +0.006 to +0.025)."

Points that must go with it:
1. It is one of about 12 rule-column rows, 16 D+2 rows and the per-family table.
2. The two PASS rows are **one finding, not two**: same players, same outcome, and ratings that correlate at 0.979.
3. The same comparison on the primary outcome (200+ in 7) is +0.003 (-0.031 to +0.025), 4 of 6 classes.
4. The test gain is about a third of the dev gain for this outcome (+0.0446).

What may not be said: that D+1 scoring "passed" or was "confirmed" for defensemen; that it predicts defensemen's careers; or
anything that sets it beside the primary call as a result.

The same caution applies to the forward D+2 rows whose intervals exclude 0 (M2 vs M1 +0.0347, +0.0133 to +0.0515). Those come
from a conditional population and a 6-cluster interval that under-covers (s6: 78-87%).

## 7. Players under 21 / wording

The test output and labels files name **no player**: only group tables. No percentages appear next to names. No "AI", "bust" or
betting wording. Nothing in the raw output overstates. This audit names only 2014-2019 draftees (all 25+), in neutral wording,
without a model probability.

## Findings

**HIGH:** none. **MED:** none.

**LOW**
- **L1 Stale status lines in the frozen PREREG.** `PREREG.md:1-7` still read "DRAFT, NOT FROZEN ... not hashed" and "Next: blind review". The file is frozen at 42b31543, so it cannot be edited. Fix: the first paragraph of RESULTS.md says "PREREG.md was frozen at 42b31543 (PREREG.sha256); its header lines 1-7 are stale draft text".
- **L2 Required disclosures not yet written (RESULTS.md does not exist yet).** RESULTS.md must carry the following. Fix: write them in, then send RESULTS.md to a blind review.
  - Before any metric: the D+1/D+2 label list from `labels/labels_dplus_raw.md` + `label_decisions.md` (s2). The test output lists only the empty map.
  - In the first paragraph: the s0 disclosure ("the careers of the 2014-2019 classes were seen in other studies, but never against post-draft scoring").
  - In the first paragraph: the P1 disclosure (the H1 rating in M0 was built with 2014-2019 pre-draft data and picks; the rebuilt-rating version gives +0.0218, -0.0168 to +0.0484, same call).
  - The per-player and t-intervals.
- **L3 Shared dedupe rule drops a likely real row.** `draft_lib.py:213-223` (`_dedupe_same_label`) treats two same-label rows with equal GP (10+) and points within 2 on different teams as a renamed-team duplicate. Example: a 2014 forward's D+1 2014-15 Swe-Jr. rows (two clubs, 16 GP each, 14 and 15 pts) keep one row. The rule is frozen and was identical in dev. 10 D+1/D+2 lines differ from a naive sum, mostly real old/new label duplicates that the rule correctly removes. Effect on the call: nil. Fix: none now (hashed); note it for the next study's league code.
- **L4 `intl_event` misses OGQ/WCup.** `dplus.py:828-832`. No number affected, because the map is empty and the label was decided by hand. Fix: none now; for future studies, add the first study's event list to the check.
- **L5 FCHL left unmapped costs one D+1 line** (one defenseman, not a regular; D gain +0.0030 vs +0.0022 if mapped). Fix: one line in RESULTS next to the label list.
- **L6 Plain-unit table reads stronger than the call.** The thirds compare with **slot alone** (top third 26.3% vs 17.4% expected, bottom 8.3% vs 14.7%), not with M0. Even M1 vs slot is inconclusive under the class-cluster interval (+0.0328, -0.0174 to +0.0741). Fix: RESULTS keeps the label "compared with slot alone" and the call beside the table every time it is shown.

**Exploratory context** (chosen after reading the result; not part of the call; do not headline): one class drives the
interval. In 2018 (14 regulars) M1's AUC was 0.714 vs M0 0.809. Without 2018 the pooled forward gain is +0.034, against +0.020
with it. The per-class mean (+0.010) is lower than the pooled gain (+0.020) because the pooled AUC also ranks players across
classes.

## Not checked

- The first study's back-test H1 ratings and its frozen_dev.json: hash-verified and used as given, not recomputed.
- The dev-refit NHLe factors, age steps, imputation and model fits were not refit. I checked them only as frozen before the test (git order, dev check, mu counts).
- The identity of the FCHL league.
- Whether anyone looked at test-class D+1 data outside git (e.g. an uncommitted session). Only git history, reflog and the other worktrees were searched.
- The owner's timing of decision D4 (text "~1:20 PM ET" vs commit 13:17). Only the commit order is verifiable; it precedes the freeze.

## Honest sentences

Say:
- "For forwards drafted 2014-2019 who were not yet NHL players the season after their draft (701 players, 123 reached 200 NHL games within seven seasons), adding their first post-draft season's league-adjusted scoring to everything known on draft day raised the ranking accuracy (AUC) from 0.855 to 0.875. The preregistered test was inconclusive: the 95% interval for the gain runs from -0.018 to +0.047. It neither confirms a gain nor rules out one as large as in the 2005-2013 development classes (+0.041)."
- "The gain was positive in five of the six draft classes; the 2018 class went the other way."
- "Described against draft slot alone (not against the full draft-day picture): forwards whose post-draft scoring was in the top third for their slot became 200-game NHL players 26% of the time (65 of 247), where slot alone suggested 17%; the bottom third 8% (17 of 204), where slot suggested 15%."
- With every showing: "The careers of these classes were seen in other studies, but never against post-draft scoring; the stats rating used as a baseline was built partly with these classes' pre-draft data."
- Defensemen (secondary): "inconclusive (+0.003, -0.031 to +0.025)".

Do not say:
- "Post-draft scoring predicts NHL careers beyond draft position" (as a finding).
- "The test confirmed the development result."
- "Passed in 5 of 6 classes."
- "Post-draft scoring doesn't matter" / "no effect" (it is not a FAIL; a dev-sized gain is not ruled out).
- "Defensemen passed" / "for defensemen it works (100 games in 5)."
- "Top-third forwards are 1.5x more likely to make it" without "compared with slot alone" and the call.
- Any chance or label next to a named player under 21.
