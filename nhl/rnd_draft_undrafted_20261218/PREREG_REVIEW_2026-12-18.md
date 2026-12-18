# Blind pre-freeze review: undrafted study (queue #2), 2026-12-18

Reviewer: fresh agent, files only. Branch `review-undrafted-20261218`, made from `origin/rnd-nhl-draft-undrafted-20261218` at
65afa8a9, in its own worktree. I read PREREG.md, undrafted.py, recon.py, recon/RECON_raw.md, DATA_MANIFEST.txt and checks/, the
first study's draft_lib.py, predictors.py, study.py and frozen_dev.json, study A's review, and research/RULES.md + SOPS.md.

**What I ran:** `guard`, `repro` and `dryrun` (drafted players only), the guard proof, one extra guard scenario, and four
reviewer scripts (`review_20261218/`, output in `review_outputs.txt`).

**What I did not run or compute:** `labels` and `run` modes. I computed no rating, feature, rank, percentile or projected
round for any undrafted player, in any form. The scripts touched undrafted players only as follows:
- bios field presence (height, weight, position, shoots);
- Central Scouting list *membership* and list *year* (final vs midterm, which list year the size rule picks). `size_for` was
  called, but only its source label was kept; no height or weight value was printed;
- population counts.

Every rating-based number below is for drafted players. I saw drafted-baseline medians and the dry-run report on drafted
stand-ins (rounds 5-7). Those are public page data, and no undrafted value was ever next to them.

## Verdict: FREEZE AFTER FIXES

The frozen pipeline reproduces exactly, and the undrafted code path is the first study's own path. The label map cannot
reach drafted classmates. The guard and read-once hold in every scenario of the committed proof (re-run: identical).

One HIGH item, about like-for-like comparison: the drafted baseline mixes in players drafted as overagers. Three MED
items: two places where the code does not match binding owner text (decisions 11.3 and 11.8), and one reading in
section 7 that the frozen model's overage step makes misleading. All can be fixed before the hash. None needs a change
to a section 11 decision.

## Findings

### HIGH

**H1. The drafted baseline mixes scoring positions. Undrafted players are scored as first-time eligible; 31% of the
rounds 3-7 baseline were scored as overagers.** PREREG.md:144-146 (who), 153-155; undrafted.py:514-535 (`baseline`),
621-635 (`report`, 5a).
- **What is wrong:**
  - The undrafted primary row is class Y0, so `overage_years` is 0 for every undrafted player.
  - Each drafted baseline player carries his published percentile *in the class he was drafted in*. For the 18% drafted
    1-2 years after first eligibility, that number includes the frozen overage step: +0.658 log pick per year for F and
    +0.559 for D (frozen_dev.json `h1`). That is roughly a 1.8-1.9x later pick number per year.
- **Size (drafted only, `review_20261218/chk_base.py`):**

  | Drafted rounds 3-7, 200+ NHL GP | n | median published percentile |
  |---|---|---|
  | all | 260 | 0.579 |
  | drafted in first-eligible class | 180 | 0.509 |
  | drafted as overagers | 80 | 0.776 |

  - Overagers are 31% of this baseline. Including them moves the reference about 0.07 later before any strata weighting.
  - The section 7 headline is exactly this comparison (undrafted 200+ GP vs drafted rounds 3-7 regulars), and 0.07 is the
    same size as any difference it could plausibly show.
  - The bias leans toward reading 2 ("looked like drafted players"). The all-drafted baseline has 13% overagers and is
    hit less.
- **Fix:** an amendment before the hash. It does not touch decisions 11.4 or 11.7, but the owner should OK it because
  it changes the reference group he read.
  - **Primary baseline:** drafted rated skaters picked in their first-eligible class (draft year = first-eligible year,
    2005-2022). These players were scored in the same position as the undrafted Y0 row.
  - **Sensitivity:** the current all-drafted baseline, labelled "incl. overage draftees".
  - **Code changes:**
    - undrafted.py:530, after the `fe` filter: `pg["first_time"] = pg.fe == pg.year`.
    - In `report()` at :622-625: `B0 = B[B.first_time]`; loop over `(("all drafted", B0), ("drafted rounds 3-7",
      B0[B0["round"] >= 3]))`.
    - Add a sensitivity column computed with `B` / `B[B["round"] >= 3]`, beside "baseline in-sample" and "undrafted size
      off" (:635, :644-646).
  - **PREREG 5a "Who":** add one sentence: "drafted overagers are left out of the primary baseline because their
    published percentile includes the rating's overage step, which the undrafted Y0 row never carries; they appear in a
    sensitivity".
  - **Optional, secondary:** set undrafted Y0+1 / Y0+2 beside drafted skaters picked 1 / 2 years after first
    eligibility.

### MED

**M1. The size rule uses midterm-only Central Scouting entries, but decision 11.3 and section 4 say "final list".**
undrafted.py:275-285 (`load_cs`); recon.py:240-246 (same); PREREG.md:108-110, 287, 341.
- **What is wrong:** 702 of 7,284 skater entries in the CS files have no `finalRank`, so they are midterm-only. `load_cs`
  keeps them.
- **Effect on the population** (`chk_csfinal.py`, membership only):
  - 144 are "on a list"; 134 are on a final list (first eligible 2008+: 140 -> 130; 2005-2007: 4 -> 4).
  - The size source or list year changes for 41 of 1,377 player-class pairs.
  - The recon's "on a CS final list" counts were made the same way, so they count any list.
- **Fix:** undrafted.py:282, add `and r.get("finalRank")` to the condition. PREREG s4 (:108-110) and s10.3 (:287) then
  read "134 of 459 (29%) appear, 130 of 373 (35%) first eligible 2008+". Add a note that RECON_raw s4 counted midterm
  entries too.
- **Alternative:** the owner amends 11.3 to "a midterm or final list" and the code stays. One or the other, not both.

**M2. Unrated players are missing from three tables, but decision 11.8 binds "a count with the reasons grouped in every
table".** undrafted.py:620-646 (table 4), 650-662 (table 6), 663-669 (table 7).
- **What is wrong:**
  - Table 4 (5a comparison) counts dropped-for-empty-stratum players but not Y0 unrated players in each NHL-games group.
  - Table 6 says "rated in all three" without saying how many were left out or why.
  - Table 7 drops unrated players entirely: their `famgrp` is never stored (:504-505), so they fall into "(not rated)",
    which is skipped (:666-668).
  - Table 5 has the count but no reasons line.
- **Fix:**
  - Table 4: add a column "undrafted not rated (Y0)" =
    `len(R[(R.k == 0) & ~R.rated & R.career.isin(careers)])`.
  - Table 6: add a line "left out (not rated in at least one of Y0..Y0+2): N; by first unrated class and reason: ...".
  - Table 7: add a final row "(not rated in Y0)" with the count, and the reasons line.
  - Table 5: add "Not rated: same players and reasons as table 1 (size does not change who is rated)".

**M3. The "Overage years" reading in section 7 is confounded by the rating's own overage step.** PREREG.md:231-232;
undrafted.py:650-662.
- **What is wrong:**
  - Scoring the same player as an overager in Y0+1 / Y0+2 adds +0.66 (F) / +0.56 (D) log pick per year before any change
    in production. Later placements in Y0+1 / Y0+2 are therefore expected for everyone.
  - The dry run on drafted stand-ins shows the effect: the median class percentile goes from 0.63 to 0.75 (Y0+1) and
    0.82 (Y0+2).
  - "A late-developing scoring line shows up here" invites reading a mechanical shift as development.
- **Fix (required):**
  - Replace PREREG.md:231-232 with: "Y0+1 / Y0+2 placements include the rating's overage step (about +0.66 F / +0.56 D log
    pick per year), so they are later than Y0 even with unchanged scoring. Table 6 is description only; no
    late-development reading is made from it."
  - Print the same sentence above table 6.
- **Optional:** add a reference row. Take the H1 primary baseline players (first-time draftees, rounds 3-7, same strata)
  and score them in Y0+1 and Y0+2 through `build_pseudo`, with their draft-day listing and their own pages. Report their
  median paired change next to the undrafted one.

### LOW

**L1. A bad label map entry burns the read-once marker.** undrafted.py:352-359 checks the map inside `build_pseudo`, which
first runs at :805, after `run/STARTED` is committed (:780).
- **Fix:** move the check into `run()` before `start_attempt`. It reads only the JSON and the frozen map.
- Also require each key to appear in the unmapped list of `labels/labels_raw.md`.
- Also test `L.classify(lab, "")[0] is None` instead of `lab in L.LEAGUE`. Labels caught by a prefix rule (`High-*`,
  `Minor-*`) are not in `L.LEAGUE`, so a map entry would silently reclassify them.

**L2. `repro` rewrites a hashed file.** undrafted.py:709-710 writes `checks/repro_check.md` with a new timestamp. My run
changed only that line, and I restored it.
- After the freeze, a `repro` run would make the guard refuse, which tempts a re-hash.
- **Fix:** when `PREREG.sha256` exists, write to stdout or to `checks/repro_check_<UTC date>.md`, never the hashed file.

**L3. Read-once holds only while the run's branch exists locally.** Reproduced (`guard_extra.sh` X1/X2): `run` in a second
worktree on branch b, then remove that worktree and delete b, and `run` in the main worktree passes again.
`prune_worktrees.sh` keeps branches, so this takes a deliberate delete.
- **Fix:**
  - In `start_attempt`, `git fetch origin` before the history check; `--all` then includes remote-tracking refs.
  - `git push origin HEAD` right after the STARTED commit, refusing if the push fails (before any data is read).
  - Add one line to PREREG s6.

**L4. The size-median check truncates.** undrafted.py:800: `int(np.median(...))` would pass a median of 1.5 or 10.5.
- **Fix:** `float(np.median(dh)) == 1.0 and float(np.median(dw)) == 10.0`. The recon n is odd, so the result does not
  change today.

**L5. Sections 5a and 9 overstate the in-sample effect. Add the like-for-like sensitivity.** PREREG.md:149-150, 256-260.
- Measured on drafted players (`chk_base.py`), comparing the published, frozen in-sample and "mixed" percentiles. "Mixed"
  is the undrafted construction applied to drafted players: each one's published out-of-sample prediction is inserted
  alone among the frozen in-sample classmates with `insert_rank`. Medians differ by at most 0.007 in every group. Mean
  paired differences are 0.000-0.002.
- The class prediction spread is 0.706 in-sample vs 0.708 published, so classmate in-sample values do not shift the
  scale.
- **Answer to brief item 2:** on the in-sample question the two sides are on equal footing in practice. On overage they
  are not (H1).
- **Fix:** soften "would pull each drafted player toward his real pick" to "may pull ... (expected to be small)". Add the
  "mixed" percentile as a third sensitivity. It reuses `insert_rank` on the page's `pred_log_pick`, about 5 lines in
  `baseline()`.

**L6. Size-rule limits not stated in section 9.** Drafted skaters on the CS list of their draft year (`chk_cs.py`, n
1,268):
- **CS listing vs records.nhl.com draft-day listing:**
  - weight median +4 lb (2008-2012), +3 lb (2013-2017), 0 (2018-2022);
  - height median 0 in, except +1 in for 2013-2017;
  - only 26-61% of weights match exactly.

  So a CS listing is close to draft day but not identical, and older lists run a little heavier.
- **Listings from other years are used unadjusted** (`chk_csyear.py`, years only):
  - in Y0, 41 players get a CS listing from 1-2 years *later* (older and bigger);
  - in Y0+2, 111 get one from 1-2 years *earlier*.
- **The NHL-listing fallback applies the same -1 in / -10 lb in Y0, Y0+1 and Y0+2.**
- **Fix:** add these to s9 as limits. The rule itself is binding (11.3). The size-off sensitivity bounds the effect.
  Frozen F height step: -0.221 log pick per SD (2.09 in), about -0.1 per inch.

**L7. Median definitions differ between tables.**
- Summary tables use the pandas interpolated quantile (:576).
- The 5a comparison uses `wmedian`, the lower weighted median (:248-255).
- The same undrafted group can therefore show two slightly different medians.
- **Fix:** one PREREG line defining each: "5a medians = smallest value whose cumulative weight reaches half; summary
  medians/IQR = linear interpolation".
- Also state that projected-round shares are out of *rated* players (:577-579).

**L8. The per_player.csv columns differ from PREREG s6.** Code (:822) also writes `k`, `rated`, `size_src`, `pred`,
`ds_carry` and `d1_missing`. Update the PREREG list. `pred` is the frozen predicted log pick, which the audit needs.

**L9. The freeze list is complete for what runs; two optional additions.**
- `run` executes only undrafted.py plus draft_lib/predictors/study, and all four are hashed and their import paths are
  checked.
- recon.py and fetch_recon.py are hashed as records but never imported. undrafted.py carries its own copies of `norm`,
  `first_eligible_year`, `data_manifest` and `load_cs`.
- Agreement is enforced at run time by the 459/312/147 assert and the manifest check (guard proof step 8 passes on the
  real data).
- **Optional:**
  - Hash `checks/guard_proof.sh`, `checks/guard_harness.py` and `checks/guard_proof_2026-12-18.txt`, which PREREG s6
    cites as evidence.
  - Print `numpy` / `pandas` / `sklearn` versions in the run lead. The run-time repro check already protects the
    numbers.

**L10. Wording in section 8.**
- PREREG.md:245-246 bans a percentage only "next to a named player under 21". s5 (:130) and decision 11.5 are stricter:
  no class percentile next to any name, at any age.
  - **Fix:** "no class percentile, percentage or probability next to any named player (any age); under 21: facts only".
- The banned words appear only in negations and disclaimers: PREREG.md:19, 170, 230; undrafted.py:596 ("'find'").
  - **Fix:** rephrase those disclaimers without them, so a banned-word scan in the audit comes back clean. Example: "this
    study cannot measure how often the rating places undrafted players early, because players who never reached the NHL
    are not in any source". Alternatively, write that the fixed survivors-only sentence is the one allowed exception.

**L11. Dry-run file.**
- `dryrun` uses `delete=False` (:736) and never removes the temp file, but PREREG s6 (:207-208) says "was deleted". The
  file holds drafted names and ranks, which are public, but it lingers in /tmp. I deleted mine.
- **Fix:** `os.unlink(tmp.name)` after printing the header list, or change the text.

## Item-by-item (brief)

1. **PREREG completeness.** Fixed before the run:
   - population, eligibility rule, rated seasons, the size rule (CS lookup with its tie rule, -1 in / -10 lb re-derived
     and asserted), factor gaps and unratable reasons;
   - the insertion scale, strata and weights, bootstrap (2,000 resamples, seed, within-stratum), empty strata (undrafted
     dropped and counted), the named-list cut, and the readings.

   Steerable after the freeze: only the step-5 label map, which is chosen from labels and counts and holds no player
   values. L1 tightens it. Open definitional gaps: H1 (baseline membership), L7 (median definitions) and M1 (final vs
   midterm).
2. **Code vs PREREG.**
   - `build_pseudo` feeds pseudo records (NaN pick fields) through `draft_lib.build`. `build` looks up `load_picks` and
     `load_landing` at call time, so the patch works. Pages are restricted to the build's own players.
     `build_features` applies frozen stats, so no feature depends on which players are in the batch. `repro` part 2
     proves this on 1,391 drafted skaters: max |pred difference| 8.9e-16, 0 rank differences.
   - The label map is added and removed around that single `build` call. Drafted classmates (`load_drafted`, :784) are
     built before any map entry exists and are never rebuilt, so they cannot see it.
   - Rank scale: (r-1)/n over n classmates for the undrafted and (rank-1)/(n_class-1) for the drafted are the same
     quantity, the share of the other rated drafted classmates ranked ahead. `repro` part 2 confirms the inserted rank
     equals the published one.
   - In-sample vs out-of-sample: equal footing in practice (L5). Overage: not equal (H1).
   - Size rule matches s4 except the midterm entries (M1). Bios have height, weight and position for all 459 (no crash
     path); 1 has no shoots value (`right_shot` 0, same as drafted).
3. **Reproduced.**
   - `repro`: 1,392 page rows = 1,392 pipeline rows, 1,391 rated, max |diff| 8.882e-16, class ranks identical. The
     pseudo-record path matched 1,392 of 1,392, rated flag 0 differences, max 8.882e-16, inserted rank 0 of 1,391
     different. PASS; identical to `checks/repro_check.md` apart from the timestamp.
   - `dryrun`: 399 stand-ins, 1,197 rows, 1,176 rated, all eight sections built.
   - `guard`: refuses (no record), as expected.
   - The page CSV ranks are 1..n in every class.
4. **Guard and read-once.**
   - Re-ran `checks/guard_proof.sh`: output identical to `guard_proof_2026-12-18.txt` apart from temp paths and commit
     hashes. It refuses unfrozen, duplicate or missing entries, edited files (committed or not) and a changed snapshot.
     It is read-once against a second run, a deleted marker (on disk or committed) and a retry after an output.
   - Gaps: L3 (deleted branch) and L1 (map check after the marker). A harness that imports the module and patches it
     in-process gets past any in-process guard (as noted in study A's review); commit order plus the blind audit cover
     that.
5. **Privacy (decision 8).**
   - `run/per_player.csv` holds playerIds. These are public NHL ids that resolve to names in one request, so the file is
     in effect a named list of all 459 with rank and unrated reason.
   - Keeping it in the private repo as an audit file is consistent with decision 8, because 8 governs which players a
     shown table names.
   - **Exact handling (add to PREREG s6):** "run/per_player.csv is a private audit file. Its playerIds resolve to names,
     so it is handled as a named list: it stays in this private repo for the blind audit. It is never copied, in any
     form, to the public portfolio repo, a page, LinkedIn or X. That includes anonymized copies: a known population of
     459 with class, rank and unrated reason can be re-identified from public data. Public copies carry only the group
     tables and the 200+ GP named list."
   - Add `nhl/rnd_draft_undrafted_20261218/run/per_player.csv` to the portfolio scrub list. `numbers.json` (group rows
     only) and `results_raw.md` (named list 200+ only) are fine.
6. **Wording.**
   - Survivors-only is stated at the top of PREREG, in s5b/s7/s8/s9 and in the first lines of the run report.
   - Banned words appear only in negations (L10). "AI" appears only in "never AI".
   - Adults only: everyone is 22+, and the age is re-checked at run time.
   - No percentage next to names in the code. Tighten s8 (L10).

## Not checked

- `labels` and `run` (by rule). So I cannot check the actual unmapped labels, real undrafted unrated counts or reasons,
  or the run time.
- Whether the 40 Y0-unratable players split into the reason groups as the recon implies.
- The recon's own counts beyond the CS membership and the population numbers above. fetch_recon.py was not re-run; the
  snapshot is pinned by the manifest, and guard proof step 8 matches all three roots.
- Exact equality of the first study's back-test (LOCO) models. I used the page's published values as given.
