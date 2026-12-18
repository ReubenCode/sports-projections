# Blind pre-freeze review: study A (D+1/D+2 scoring vs NHL careers), 2026-12-18

Reviewer: fresh agent, files only (branch `rnd-nhl-draft-dplus-20261218` at eb4a7859, own worktree). Read PREREG.md, dplus.py,
dev_dplus.py, dev/, frozen/, the reused first-study code (draft_lib.py, predictors.py, study.py, refresh_pages.py) and
research/RULES.md + SOPS.md. No test or forward mode was run; no 2014+ outcome was read in any form. Everything run here
used dev classes 2005-2013 only (plus the 2014-2019 pick-list count, which is input side). Reviewer scripts and outputs:
`review_20261218/`.

## Verdict: FREEZE AFTER FIXES

No leakage of 2014+ outcomes into anything frozen. The test path does what PREREG says, and it runs cleanly on dev data.
The dev numbers reproduce exactly. Two medium items need a decision or a fix before the hash. Neither changes a dev number.
(1) The primary interval is narrower than stated: a simulation shows the binding rule passes about 5% of the time when the
true gain is zero, not the "never" that section 6 says. (2) "Read once" can be undone by deleting an uncommitted output file.
The low items are wording and hardening.

## Findings

### HIGH

None.

### MED

**M1. The primary 6-class interval under-covers, and section 6 overstates the protection against a false PASS.**
PREREG.md:170-177 (rule), 222-237 (power text, "never passes"), 361-369 (P4); dplus.py:331-339 (`rule_call`).
- What is wrong: the "no effect" scenario in section 6 (outcomes drawn from M0) is not a boundary case. With M0 as the
  truth, the frozen M1's large D+1 weight only adds noise, so the expected AUC gain is clearly negative and the rule can
  hardly pass. The quantity being tested is "frozen M1 ranks better than frozen M0", and its boundary is an expected gain of
  0. I simulated that boundary on dev with the same draw scheme as `dev_dplus.main()`: 6 classes drawn from 9, inner
  cluster bootstrap 200, 300 tests. Truth logit = (1-lam) x M0 + lam x M1 (LOCO predictions). `review_20261218/boundary_sim.py`,
  output in `boundary_sim_output.txt`.

  | truth | true AUC gain | PASS, binding rule (A + guard) | PASS, A + guard + t-interval lower end > 0 | 95% class-cluster CI covers truth | t-interval covers truth |
  |---|---|---|---|---|---|
  | lam 0.3 | -0.008 | 0.013 | - | 0.83 | 0.95 |
  | lam 0.4 | -0.002 | 0.053 | - | 0.86 | 0.96 |
  | lam 0.45 | +0.002 | 0.050 | 0.017 | 0.85 | 0.97 |
  | lam 0.5 | +0.005 | 0.083 | - | 0.86 | 0.96 |
  | lam 1.0 (y ~ M1) | +0.033 | 0.797 | 0.583 | 0.89 | 0.97 |
  | real dev outcomes | +0.041 | 0.993 | 0.993 | 0.86 | 0.93 |

  So the "95%" class-cluster interval covers about 85-89% of the time. With a true gain of zero, the binding rule passes
  about 5% of the time, twice the 2.5% that a one-sided 95% bound implies, and the 5-of-6 guard removes only a small part of
  that. The t-interval over class gains covers about 95-97%. P4 already says the interval "is likely too narrow", but
  section 6 still tells the reader a PASS cannot happen without an effect.
- Fix (owner decision, before the hash; pick one):
  (a) **Recommended:** add a fourth PASS condition, "the t-interval over the 6 per-class AUC gains has its lower end above 0"
  (already computed by `t_interval`, dplus.py:323-328). In dplus.py:335, add `and t_lo > 0` and pass `tci[0]` from
  `report()` into `rule_call` (compute `t_interval` before the call at dplus.py:382; it is now at :384; the secondary table call at :441 gets the same). Cost and benefit: with a true gain of zero the false-pass rate drops from
  0.050 to 0.017. Power with resampled real dev outcomes is unchanged (0.99), but with outcomes drawn from M1 it falls from
  0.80 to 0.58. Add these rows to section 6. Keep FAIL as written.
  (b) Keep the rule and replace "never passes" (PREREG.md:231-232) and the "guard ... already 0" text (PREREG.md:226-230) with
  the boundary numbers above: about 5% false PASS at zero gain, cluster-CI coverage about 85-89%. RESULTS then repeats this
  next to any PASS.
  Either way, add the boundary scenario and the coverage line to section 6 so the error rate a reader gets is the true one.

**M2. "Read once" only holds if the test output was committed or still exists.** dplus.py:774-796, 814-816.
- What is wrong: `test()` refuses only if `test/test_results_raw.md` exists now or was ever committed (dplus.py:776). I tested
  this in a scratch repo with every data loader replaced by a stub that raises (`review_20261218/guard_harness.py`).
  After the record was committed, deleting an uncommitted `test/test_results_raw.md` let `test` pass the guard again
  (scenario D2). Leaving only `test/test_numbers.json` also let it pass (D3). `test_numbers.json` is written before the raw
  report (dplus.py:794 vs 795), so a crash between the two leaves numbers on disk with nothing that blocks a second run.
  `forward` has the same gap (dplus.py:814-816).
- Fix: in `test()`, right after `require_frozen` and before `load_classes`, refuse if `test/` holds any file or if any path
  under `test/` was ever committed (`git log --all -- test/`). Then write `test/STARTED` (UTC time + `git rev-parse HEAD`)
  and commit it (`git add` + `git commit` from the script). After the outputs are written, commit them from the script too.
  Then every attempt is in history, including ones that crashed. Do the same in `forward` with `forward/STARTED_<cls>`.
  Update P2 (PREREG.md:331-338) to say so. A crash fix then means a visible second attempt that RESULTS has to explain, which
  is what section 10 intends.

### LOW

**L1. Corner case of the call order is not written.** PREREG.md:172-177, 377-381; dplus.py:335-339. Suppose the whole CI
lies in (0, +0.010), the log-loss gain is above 0, and fewer than 5 classes are positive. The code returns FAIL. The section 4
parenthetical ("INCONCLUSIVE ... including a CI above 0 with fewer than 5 of 6 classes positive") can be read as
INCONCLUSIVE. Fix: add one sentence to P6: "When PASS does not hold, FAIL is checked before INCONCLUSIVE, so a CI wholly
between 0 and +0.010 is FAIL if the guard or the log-loss condition fails, and 'PASS (gain below the FAIL floor)' if both hold."

**L2. D+2 imputation not described.** PREREG.md:118-121 describes imputing the D+1 line only. The code imputes a missing D+2
line from the same inputs plus `dp1_f` (dplus.py:72, dev_dplus.py:106). Fix: add "D+2: same, plus the (imputed if missing)
D+1 line" to section 2.

**L3. The step-4 label scan lists tournament labels as "unmapped".** On dev, `label_scan(2005, 2013)` lists `WC-B`, `Oly-Q`
and `Slovak-Q` next to real leagues (`AUAA`, `AH`, `NCHA`), because draft_lib's tournament classifier (draft_lib.py:155-159)
misses them. Mapping one of these to a league group would count a tournament, which section 2 forbids. Fix: one line in
section 10 step 4 / P2: "labels that are international events (World Championship divisions, Olympic qualifiers, any `-Q`
label) stay unmapped". Better still, have `label_scan` mark them.

**L4. The data snapshot is called read-only but is neither read-only nor hashed.** PREREG.md:371-375; dplus.py:47-51.
`~/rnd_data_backup/nhl_draft_20261217/cache` and `cache/landing` are `drwxr-xr-x <owner>` (writable), and no hash of the cache
is in `PREREG.sha256`. Fix: `chmod -R a-w` the snapshot before the freeze. Write a manifest hash into the freeze record or
the test lead, for example `(cd cache && find . -type f | sort | xargs sha256sum) | sha256sum`. That reads bytes only and
parses nothing.

**L5. The box copy has a different folder name.** P5 (PREREG.md:373-374) says the box snapshot is `.../cache_20261217`, but
dplus.py accepts only `.../cache`. Fix: say "labels/test run on the PC only", or accept both paths.

**L6. The forward check trusts any "complete" pull.** dplus.py:807-813; refresh_pages.py:20, 162-170. A pull counts as
complete with up to 2% of pages failed (stale pages kept), and weekly mode re-pulls only recently active players.
`forward()` checks neither the pull mode nor each page's date. It also accepts the snapshot's parent folder
`~/rnd_data_backup/nhl_draft_20261217`, which has its own `landing/`. Fix: require `mode == "full"` in `pull_state.json`, or
check that every 2022/2023 page used has a modification time on or after the close date (list any that fail). Refuse any
path inside `nhl_draft_20261217`.

**L7. Duplicate names in PREREG.sha256 are accepted.** dplus.py:105-108 keeps the last line for a name. A record with a
wrong hash line followed by the right one passed (scenario J). Fix: refuse a record that lists a name twice.

**L8. A re-hash after the freeze is not detected or recorded.** Scenario E: edit dplus.py, re-hash, commit both, and the
guard passes. That is by design (amendments and crash fixes re-hash), but the test output does not record the history.
Fix: put `git log --format='%h %ad %s' -- PREREG.sha256` and `git rev-parse HEAD` in the test lead (dplus.py:786-791), so
the blind audit sees every re-hash next to the numbers.

**L9. Base-rate shift is not in the power check.** PREREG.md:200-237, 293-294. The test windows include the 2019-20 and
2020-21 short seasons, and the frozen models are not recalibrated. A real ranking gain can come with a negative log-loss
gain (dev class 2005 did), which turns a PASS into INCONCLUSIVE. This costs power only; it is not a false-pass risk.
Optional: add as a labelled secondary the log-loss gain after an intercept-only recalibration of both models on the test
classes.

**L10. Do not re-run `dplus.py dev` before hashing.** frozen_dplus.json is not reproducible byte for byte. My dev run
rewrote 627 numbers (largest difference 5.0e-13, in `rebuilt_h1`; the fitted C values were the same). It also rewrote the
"largest factor difference" line of dplus_dev_check.md (5.1e-15 became 0.0e+00) and dropped the `--rerun-dev` section. The
committed files are fine. If dev mode is re-run before the freeze, commit its output as the new frozen file; do not mix the
two. (I restored the committed versions; this review changes neither file.)

## Leakage (item 3)

- Frozen JSON: factors, age steps, feature stats, imputation coefficients, the slot/M0/M1/M2 models, the thirds line and
  cuts, and the rebuilt ridge are all fit on `Fd`, the dev frame (2005-2013). I checked this in `dev()`, dplus.py:619-673.
  The test does not refit anything: `frozen_preds` only applies the models, and `report` only scores them.
- Test-time inputs: the factors come from the dev-only refit. The H1 rating comes from the first study's back-test CSV, whose
  columns are year, pid, name, pos, overall, round, team, rated, ds_carry, d1_missing, pred_log_pick and backtest_rank (no
  career column). The pid values are unique (2,860 rows).
- **P1 judgement: disclosure plus the preregistered rebuilt-rating secondary is adequate, and the primary need not change.**
  The rating's 2014-2019 content is pre-draft scoring, draft picks, and league factors. Those factors include mover pairs from
  the 2014-2019 draftees' later seasons, some of them NHL seasons, so they are outcome-adjacent through selection. But they
  only set a few league scalars, which feed a pick-predicting rating. The rating enters M0 and M1 identically, so it cannot
  create a D+1 gain. If it moves the result at all, it makes M0 stronger, which is conservative. The D+1 feature itself uses
  only dev-refit factors. The rebuilt version is nearly identical in dev (Spearman 0.979; gain +0.0406 vs +0.0410). Switching
  the primary to it would also be acceptable before the freeze, but it is not required.
- The dev-mode loaders open only dev draftees' pages (`load_classes`, dplus.py:144-166). `label_scan` (dplus.py:730-758) and
  `forward_core` run in dev mode on dev classes only.

## Freeze guard (item 4), scratch repo with all loaders stubbed

Refuses as expected: no record; record not committed (A); label map or labels output missing (B); a frozen file in the other
folder edited without a re-hash (F) or with an uncommitted re-hash (G); a staged but uncommitted label map (H); `draft_lib`
shadowed by a module imported earlier (I); a test output committed and then deleted (K). Passes as expected: a correct
committed record plus a committed label map (C). Gaps: D2/D3 (M2), E (L8), J (L7). As expected, a harness that imports
`dplus` and patches its functions in the same process gets past any in-process guard. The protection against that is
procedural (commit order plus blind audit).

## Test path exercised on dev (item 2)

`review_20261218/frozen_path_dev.py` (dev classes only, committed frozen JSON) runs the code that dev mode never runs: `frame()`
with `rb=None` (the frozen rebuilt ridge), `frozen_preds`, `report()` on 6 classes with `MIN_POS=5`, a JSON dump of `res`, and
`remap_post_rows` with a non-empty map. Results:
- The rebuilt rating equals the in-sample frozen ridge, with no missing values (1,711 rows).
- The `frozen_preds` M1 values equal `logit_apply`.
- `report` runs without a crash and `res` serialises.
- Mapping `AUAA -> OHL` changes 1 player's line (D+1 missing 56 -> 55), changes no row outside D+1/D+2, and does not modify
  the original rows.
- An unknown target group is refused.

Code vs PREREG: `load_classes` (patching `L.load_picks`/`L.load_landing` works because `build` looks up these names at call
time), `add_outcomes`, `pops` (9 or fewer NHL GP in D+1; D+2 pop also 9 or fewer in D+2), `post_draft` (non-NHL factored
leagues, 10+ GP, age step to 18, log1p(82 x rate)), the PASS-first order (P6), the class guard with NaN counted as not
positive, the 2,000-draw cluster bootstrap with seed 20261218, the per-player bootstrap, the t-interval, thirds with the frozen
line and cuts and frozen-S expectations, family pooling under 40, calibration by fifths, D+2 with and without 2019, the
set-aside group, and the rebuilt-rating secondary for both positions and outcomes. All match PREREG sections 2-5 and P1-P7.

## Reproduced (item 5)

`dplus.py dev` (85 s; no `--rerun-dev`):
- The frozen test path reproduces the dev frame exactly (1,711 rated skaters). The frozen models, the thirds line and the cuts
  equal `dev_frozen_candidates.json`. All dev table rows were found verbatim in `dev/dev_results.md`: populations 2/2, D+1
  4/4, D+2 4/4, per class 18/18, thirds 6/6, no age step 2/2, coefficients 10/10.
- F gp7 AUC gain **+0.0410 (+0.0323 to +0.0513)**, log-loss +0.0245 (+0.0078 to +0.0378), AUC slot/M0/M1 0.800/0.811/0.852,
  9 of 9 classes positive.
- D +0.0307 (-0.0035 to +0.0579), log-loss +0.0179 (-0.0002 to +0.0290).
- F y5 +0.0337 (+0.0258 to +0.0439).
- Rebuilt rating: F gp7 +0.0406 (+0.0314 to +0.0510), Spearman 0.979.
- Intervals: t-interval over the 9 class gains +0.0287 to +0.0530; per-player bootstrap +0.0226 to +0.0605.
- Thirds: 22.5% vs 14.3% / 19.0% vs 20.3% / 9.6% vs 16.2%. Set-aside group: 31 F (0.935), 11 D (0.909).
- Factors as in PREREG section 2 (AHL 0.468 ... USHL 0.141). Age steps x1.220 / 1.148 / 1.118 / 1.066.
- Every one of these matches PREREG and `dev/dplus_dev_check.md`. The section 6 power table matches `dev/dev_results.md`; my
  own y ~ M1 run gave 0.797 against the table's 0.76, within simulation noise.
- 2014-2019 picks: 1,283 (210, 211, 211, 217, 217, 217), as used for the expected n.

## Statistics (item 6)

- Six clusters give a coarse interval. The simulation in M1 puts the real coverage of the "95%" class-cluster interval at
  about 85-89%. The t-interval holds about 95%, and the per-player bootstrap is wider still on dev. Reporting the t-interval
  and the per-player interval next to the call is not enough on its own while section 6 says a false PASS cannot happen. Hence
  M1: add the t-interval condition, or state the real rate.
- Power: plausible. With the effect as in dev, the binding rule passes 0.76-0.80; resampling the real dev outcomes it passes
  0.98-0.99. Expected n (F about 697, about 118 regulars) follows from the dev shares and the 1,283 picks. Not covered: era
  drift and base-rate shift beyond what 2005-2013 showed (L9).

## Not checked

- Anything about classes 2014+ beyond the pick-list count (by rule). That includes whether new league labels will appear, the
  real test population sizes, and the test runtime.
- `dplus.py dev --rerun-dev` (the dev_dplus.py byte re-run). I did not run it; the committed dplus_dev_check.md records that
  run (dev_results.md IDENTICAL).
- `forward` beyond the dev code check (it needs a pull from 2027 or later).
- Whether `draft_lib.py` at commit 01a5cd83 matches the copy on main (not needed: the hash pins the branch copy).
- Published-work claims in PREREG section 0 (pGPS, Chatel). Not verified, and the file says so.
