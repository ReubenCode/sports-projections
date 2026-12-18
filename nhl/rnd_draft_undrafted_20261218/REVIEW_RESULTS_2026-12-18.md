# Blind review of RESULTS.md + PORTFOLIO_EXPORT_NOTES.md (undrafted study), 2026-12-18

Reviewer: fresh agent, own worktree from `origin/rnd-nhl-draft-undrafted-20261218` (98a5e66d). `undrafted.py` was not run.
Checked against `run/results_raw.md`, `run/numbers.json`, `run/per_player.csv` (read only, nothing copied out), `PREREG.md`,
`AUDIT_RUN_2026-12-18.md`, `recon/RECON_raw.md`, `labels/`.

## Verdict: MERGE AFTER FIXES

No number is wrong. No "not honest" wording is present. The fixes are one factual-scope slip (F1), one missing note (F2) and
four wording / clarity edits. None changes a number.

## 1. Numbers (all match)

| Item (RESULTS line) | Value | Source | Match |
|---|---|---|---|
| 459 skaters, 2005-2022 (13, 31) | 459 | raw table 1; audit s4 (raw header says "2005-2026"; 2023-26 hold 0 players, recon) | yes |
| 442 scored; 349 R5-7; 92 R1-4 (17 + 75); 1 after all; 17 not scored (13 + 4) (19-20, 33-37, 61, 66) | as printed | raw table 1; audit honest sentence 1 | yes |
| 89 scoreable at 200+ GP, median 0.81 vs 0.50, +0.32 (+0.25 to +0.39) (21-23, 36-38, 84) | as printed | raw table 4; audit sentence 2 | yes |
| "stays between +0.26 and +0.33" (23, 39) | in-sample +0.31, mixed +0.31, size off +0.30, overage +0.26, no label map +0.33 | raw table 4 sensitivities; audit | yes |
| Table 1 (61-64): 4 rows, every cell | n, not rated, rated, medians, IQR, round counts and shares | raw table 1 | 0 differences |
| Table 4 (77-86): 10 rows, every cell, and sensitivities (88-90) | n, not rated, drafted n, medians, differences, intervals | raw table 4 | 0 differences |
| +0.56 (+0.52 to +0.62), 89 / 663 (45, 83) | | raw table 4 | yes |
| Table 5 (94): 0.78 / 0.78 / 0.80 / 0.79 | | raw table 5 | yes |
| Table 6 (96-98): n 440, 0.82 / 0.93 / 0.97; drafted n 570, 0.50 / 0.58 / 0.69; +0.66 F / +0.56 D | | raw table 6, header note | yes |
| M1 (102-114): 40 / 5 / 2 vs 17 / 1 / 1; 13 + 4; 23 rated; reconciliation table 13 / 18 / 9 -> 5 + 4 | | audit M1 | yes |
| L1 (117): 7 of 171 | | raw table 7 row "Other NA" = 171; audit L1 | yes |
| L2 (121-122): 21 rated players carried in Y0 | 21 | per_player.csv (k=0, rated, ds_carry=1) = 21 | yes |
| L3 (123-125): 2 predictions, 0 rank changes | | audit L3 | yes |
| L4 (126-129): 41 of 134 later list year, 93 own year; Y0 medians 0.66 CS / 0.87 NHL-listing | 41 / 93 / 0.659 / 0.867 | per_player.csv | yes |
| L4: "283 of 442 move earlier, 149 later" (127-128) | | audit L4 only (needs size-off predictions, not in per_player.csv); 283 + 149 = 432, not 442 (ties) | audit-sourced, not re-derived |
| Label-map table (140-150): every row | | audit s2 table | yes |
| Limits: 308 / 134, 0.02, 0.01, 11 players, seed 20261218, 0.019 (157-171) | | raw, table 1, table 4, audit | yes |
| Commits: c6df6014, 7515ac4f, 8b59ac44, 235f0c18; "15 files"; "no crash retry" (6-8) | | git log, audit s1 | yes |
| Median debut age 23.6 (25, 41) | 23.6 | recon/RECON_raw.md line 74 (population = first eligible 2005-2026, which is the same 459) | yes, but see F4 |

## 2. Audit sentences and banned wording

Honest sentences 1-5 are reproduced word for word (lines 31-46). A search of RESULTS.md and the export notes found none of
finds / spots / missed / overlooked / steal / sleeper / gem / reach (as a draft word) / bust / should have been drafted / hit
rate / right / late bloomer / general-population claim / "looked like drafted players" / percentage beside a name /
"9% unratable" / "AI". "Reached the NHL" is the only "reach". The "general" hits only say the study does not speak to undrafted
players in general. The PREREG s7 reading quoted at lines 48-50 is the correct one (the "late picks or less" reading, not
the "looked like drafted players" reading).

## 3. Required statements

- Survivors only is the first paragraph, again in "What this means", finding 1, Limits and above the named list. PASS.
- +0.56 carries "drafted players' positions follow their real draft slots by construction" in finding 5 (45-46) and in
  Limits (160-161). It is missing beside Table 4 and the label-map column, where the number is printed (F2).
- Size-off is described correctly: undrafted side only, drafted side keeps its draft-day listing (90-91), 0.02 shift (163).
- CS-vs-NHL-listing gap (126-129): numbers right. The attribution is slightly stronger than the audit's (F3).

## 4. Named list

- 95 rows, all 200+ GP, all adult (recon: 0 of 459 under 21 today). Columns are rank, projected round and games only; no
  percentage anywhere after line 173.
- All 95 rows match `run/results_raw.md` cell for cell (first eligible, Y0 / Y0+1 / Y0+2, GP, not-rated reasons).
- Each row also matched to a per_player.csv playerId by its three-class cell pattern plus first-eligible class (93 unique, 2
  rows with a twin that has identical cells and the same ds_carry value). Exactly three have ds_carry = 1: Kempny, Nosek,
  Caggiula. These are the three marked "D-1 carried". No other named player is carried. PASS.
- Panarin: 12 of 190, round 1, 858 GP; per_player (class 2010, rank 12, n_class 189, round 1). PASS.

## 5. PORTFOLIO_EXPORT_NOTES.md

Says per_player.csv is never exported "in any form", names the audit's private file, limits the public copy to the group
tables plus the 200+ named list, and lists the scrub checks. PASS with one addition (F6).

## Findings and exact fixes

**F1 (MED), RESULTS.md line 152.** "One named player's Y0 rating rests on a mapped label (Brandon Bollig, CSHL -> US junior
(other))." Read alone this says only one named player used a mapped label. The audit's spot checks show others (Torey Krug and
Danny DeKeyser through the mapped T1EHL U18 label; Bollig through CSHL). The audit's claim is narrower: one named 200+ GP
player changes when CSHL is unmapped. Fix: replace with "Of the contested calls above, only one named player's Y0 rating
changes: Brandon Bollig (CSHL -> US junior (other); he becomes not rated if CSHL is left unmapped)."

**F2 (LOW-MED), RESULTS.md after line 90.** The +0.56 row (line 83) and the "200+ vs all rounds" column (line 140) have no
by-construction note. Fix: add under Table 4: "The all-rounds rows (+0.41 to +0.65) compare against all first-eligible
draftees, mostly early picks. Their positions follow their real draft slots by construction, because the rating was fit to
draft order; read the rounds 3-7 rows for the like-for-like comparison."

**F3 (LOW), RESULTS.md lines 128-129.** "that gap reflects who makes a CS final list (scouts had already ranked them), not a
size effect." The audit says "mostly reflects ... not the size rule". Fix: "that gap mostly reflects who makes a CS final
list (scouts had already ranked them); it is not presented as a size effect."

**F4 (LOW), RESULTS.md lines 25 and 41.** "their median NHL debut age is 23.6" sits in a sentence about the 200+ GP regulars,
but 23.6 is the median for all 459 (recon, age on Sept 15 of the debut season; 10th to 90th percentile 21.7 to 26.8). Fix:
"(the median NHL debut age of all 459 is 23.6; recon/RECON_raw.md)". Keep the audit's "consistent with" wording.

**F5 (LOW), RESULTS.md line 24.** "That fits development after the draft years" is looser than the audit's "That is
consistent with development after the draft years". Fix: use the audit wording. Also line 26: "A few exceptions" implies the
rating was expected to be right. Fix: "A few were rated earlier; they are on the named list below (for example ...)".

**F6 (LOW), readability and notes.**
- RESULTS.md lines 38 and 89: "overage draftees" is undefined in the document. Fix at first use: "overage draftees (players
  drafted after their first eligible year)".
- RESULTS.md lines 49-50: "regulars' picked in their first-eligible class" is a broken phrase. Fix: "the drafted rounds 3-7 regulars,
  who were picked in their first-eligible class,".
- RESULTS.md line 97: "log pick per year" is jargon in a plain section. Fix: "(the rating adds about a draft-slot factor of
  e^0.66 per year for forwards, e^0.56 for defensemen)" or, simpler, "(the rating adds a fixed penalty for each year
  past first eligibility)".
- PORTFOLIO_EXPORT_NOTES.md: add one bullet: "`run/per_player.csv` is tracked in the study branch. Copying the study folder, a
  git subtree or the branch to a public place is an export; publish only a hand-built copy of the group tables and the named
  list."

## Not checked
The exact 283 / 149 size-off movement (needs undrafted.py size-off predictions; audit-sourced). The Table 4 bootstrap
intervals were not re-sampled; they match raw output and the audit's independent recomputation.
