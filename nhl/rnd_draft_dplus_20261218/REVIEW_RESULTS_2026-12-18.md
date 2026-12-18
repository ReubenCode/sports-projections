# Blind review of RESULTS.md (study A, D+1 scoring), 2026-12-18

Reviewer: fresh agent, own worktree `review-results-dplus` from `origin/rnd-nhl-draft-dplus-20261218` at e1445dd3. `dplus.py` was not run
in any mode. Read: RESULTS.md, test/test_results_raw.md, test/test_numbers.json, test/STARTED, test/RESULTS_COMPUTED, PREREG.md
(s0, s4, s6, s10, s13), labels/label_decisions.md, AUDIT_TEST_2026-12-18.md, checks/boundary_sim_1000_output.md, dev/dev_results.md,
dev/dplus_dev_check.md, research/RULES.md.

## Verdict: MERGE AFTER FIXES

No number is wrong. No "Do not say" phrasing appears. Inconclusive is never presented as pass, fail or "no effect". The fixes below
are disclosure placement, one understated disclosure, two wording tweaks and plain-language gaps. No HIGH.

## 1. Number check (all match unless marked)

| RESULTS line | numbers | source | match |
|---|---|---|---|
| 6, 58 | AUC 0.855 -> 0.875, slot 0.842; 701 / 123 | raw H1 block | yes |
| 7, 59 | +0.0204 (-0.0178 to +0.0468); text -0.018 / +0.047 | raw H1 | yes |
| 8, 85, 150 | +0.041 dev gain; 98.5% / +0.0410 | dev_results F row; boundary sim | yes |
| 10, 111, 130, 131 | D +0.003 (-0.031 to +0.025), 4 of 6, t-int -0.0006 (-0.0479 to +0.0466), per-player +0.0030 (-0.0247 to +0.0289), n 422 / 50, set aside 5 / 4, AUC 0.875 / 0.880 / 0.883 | raw D block, populations | yes |
| 16-21 | 42b31543, 15 files, fabeafa4, e4e1b7a4, b27f8a4a, 0 HIGH 0 MED 6 LOW | PREREG.sha256 (15 lines), test/STARTED, RESULTS_COMPUTED, audit | yes |
| 27, 129 | rebuilt rating +0.0218 (-0.0168 to +0.0484) | raw secondary table | yes |
| 28 | 4,773 files | DATA_MANIFEST.txt, PREREG s13 P2 | yes |
| 37-45 | six labels, rows/GP, Czech 3rd tier 1 row 2 GP, FCHL +0.0030 -> +0.0022 | label_decisions.md, audit s4 | yes |
| 54 | set aside 18, all regulars | raw populations | yes |
| 59-62 | log-loss +0.0186 (-0.0093 to +0.0438); 5 of 6; t-int +0.0101 (-0.0485 to +0.0688) | raw H1 | yes |
| 69-70 | per-player +0.0204 (-0.0016 to +0.0431); log-loss +0.0186 (+0.0021 to +0.0340); +0.0200 recalibrated | raw | yes |
| 73-80 | six class rows (n, regulars, AUC, log-loss) | raw | yes (all 24 cells) |
| 94-101, 103-105 | thirds table, 65/247 26%, 17%, 17/204 8%, 15%; round-group rows; "left out: 4" | raw plain-unit view | yes (all cells) |
| 105, 127 | M1 vs slot +0.0328 (-0.0174 to +0.0741), 4 of 6, LL +0.0271 (-0.0042 to +0.0598) | raw | yes |
| 114-118 | D 100+ in 5: +0.0145 shown as +0.015, +0.0064 as +0.006, +0.0250 as +0.025, 6 of 6; dev +0.0446; rebuilt +0.0144 (+0.0065 to +0.0240); "about a third" (0.0145/0.0446 = 0.33) | raw, dev_results, audit s6 | yes |
| 119 | ratings correlate at 0.979 | dev/dplus_dev_check.md line 34, PREREG P1: dev classes, within-class Spearman | yes, but see F5 |
| 126, 128-131 | other secondary rows | raw secondary table | yes (all cells) |
| 133-135 | D+2 F: +0.0347 (+0.0133 to +0.0515), 654 / 80; w/o 2019 +0.0352 (+0.0040 to +0.0562); 78-87%; every D D+2 AUC interval includes 0 | raw D+2 table (checked all 8 D rows), PREREG s6 | yes |
| 140-143 | 2018 M1 0.714 vs M0 0.809; without 2018 +0.034 | audit prose only | NOT VERIFIED, see F7 |
| 149-150 | 2.7%, 55%, 98.5%, true gains ~0 / +0.032 / +0.041 | boundary_sim option a column (0.027, 0.554, 0.985; -0.0007, +0.0318, +0.0410) | yes |
| 152 | +0.0200 vs +0.0186 | raw | yes |
| 155 | 1,146 of 1,146 | raw header, audit s5 | yes |
| 175 | 2027-05-01 / 2028-05-01 | PREREG P3, D3 | yes |

## 2. Claims vs the audit
Every sentence in "What this means", section 2 and section 3 is the audit's "Say" wording or a plain restatement. None of the
"Do not say" items appears: no "predicts ... beyond draft position" as a finding (but see F4), no "confirmed", no "passed in 5 of 6" ("5 of 6
(needed 5)" is a guard count), no "no effect", no "defensemen passed", no "1.5x" (the observed/expected column was dropped), no chance
next to a name. The two D PASS rows in the raw file are labelled descriptive and one finding.

## 3. Required disclosures
| item | present |
|---|---|
| L1 stale PREREG header | yes, line 17-18 |
| L2 label list before metrics | partly, see F2 |
| L2 s0 career exposure in first paragraph | yes, lines 10-11 |
| L2 / P1 rebuilt-rating result in the first paragraph | NO, only in the Status bullet (line 27), see F1 |
| L2 per-player + t-intervals | yes, lines 62, 69 |
| L5 FCHL | yes, line 46-47 |
| L6 "compared with slot alone" + call with the table | yes, lines 90, 103-106 |
| secondary defensemen as one of ~30, uncorrected | yes, lines 108, 114-119 |
| 2018 note exploratory | yes, section 5 title and text |
| L3, L4 notes | yes, lines 157-162 |

## 4. Players, "AI", betting
No player is named anywhere. No "AI" (grep clean). No betting, odds, profit, "bet", "value" wording (grep clean). RULES.md s1 satisfied.

## 5. Findings and exact fixes

**F1 (MED, required disclosure placement).** PREREG s13 P1 and audit L2 require the rebuilt-rating result in the FIRST paragraph next to
the call. "What this means" (lines 5-12) lacks it; it is only in the Status section, line 27. Fix: add to the end of the "What this
means" paragraph, before the last sentence: "With the stats rating rebuilt from 2005-2013 draftees only, the gain is +0.022 (-0.017 to
+0.048), the same call."

**F2 (LOW-MED, PREREG s2/s10 step 4: label list before any metric).** "What this means" and Status already show metrics before the
label section. Fix: add one sentence in the Status section or at the end of "What this means": "League labels the map did not
cover were listed and decided before any metric was computed (section 1); none was mapped." This keeps the summary on top and makes the
order claim true.

**F3 (MED, understated disclosure, lines 24-27).** The sentence says the rating was "built partly with these classes' pre-draft data". PREREG
s13 P1 says more: the first study's NHLe factors behind the rating's pre-draft production were fit on every season of 2005-2019 draftees,
including the 2014-2019 draftees' D+1/D+2 seasons (as mover pairs). That is post-draft scoring of the test classes entering an input,
which bears on this very question (no career outcome entered). Keep the mandated one-line sentence for the "carry with every showing"
line, but in the Status bullet (line 24-27) add: "The first study's league factors behind that rating were fit on every season of 2005-2019
draftees, including the 2014-2019 classes' post-draft seasons as league-mover pairs (PREREG s0 a, s13 P1); no games played or career
outcome entered them."

**F4 (LOW, wording, line 153).** `"Predicts", not "causes"` reads as if "predicts" were established; the audit forbids "predicts ... beyond
draft position" as a finding. Fix: replace with `This is an association, not a cause: a strong D+1 season can also earn a contract and call-ups; where a player plays D+1 is partly the team's decision.`

**F5 (LOW, line 119).** "ratings correlate at 0.979" is a dev-class figure (within-class Spearman, 2005-2013). Fix: "ratings correlate at 0.979 (dev
classes, within-class rank correlation)".

**F6 (LOW-MED, readability, "What this means", lines 5-12).** For a non-statistician: AUC, "95% interval", "development classes" and
the +0.041 are undefined, and the bare numbers (0.855, -0.018 to +0.047) have no scale. Fixes (insert, keep the audit sentences intact):
(a) after "(AUC)": "(the chance that a player who did reach 200 games is ranked above one who did not; 0.5 is a coin flip, 1.0 is perfect)"; (b) after
"95% interval": "(the range of gains that fit the data)"; (c) replace "the 2005-2013 development classes (+0.041)" with "the 2005-2013 classes
the models were built on (+0.041)"; (d) add a closing plain sentence: "So the data neither show that post-draft scoring adds to the draft-day picture
nor show that it does not; six draft classes are too few to tell." (consistent with the audit: neither pass nor fail). Also line 5: "not yet NHL
players" is loose, since up to 9 NHL games were allowed; say "had played 9 or fewer NHL games".

**F7 (LOW, line 140-143 not traceable).** The 2018 AUCs (0.714 / 0.809) and "+0.034 without 2018" appear only in the audit's prose;
`audit_test_20261218/explo.py` has no saved output. Fix: ask the auditor to commit the explo.py output (or write the printed numbers
into audit_recompute_out.txt) and cite it, or cite "audit prose" in the line. The values are plausible and unverified by me (I did not
run code that loads the data).

**F8 (LOW, line 69-70).** The per-player intervals (-0.0016 to +0.0431; log-loss +0.0021 to +0.0340) are narrower than the call's
interval and the log-loss one excludes 0, which a reader may take as a signal. Fix: add "these treat players as independent and
ignore class-to-class differences; the call uses the class-cluster interval (PREREG s4, P4)."

**F9 (LOW, line 23).** "including the partial overlaps (s0 b, c)": s0 also has adjacent exposure (a). Fix: "(s0 a, b, c)".

## 6. "What this means" accuracy
Accurate: all numbers match, inconclusive is stated correctly, the 2018 mention is the allowed sentence. Readable gaps are F1 and F6.

## 7. Not checked
Section 5 numbers (F7). Rule logic and recompute: relied on the audit, not redone. No code was run.
