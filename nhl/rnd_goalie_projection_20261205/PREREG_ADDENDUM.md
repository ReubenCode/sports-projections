# Addendum to PREREG.md (2026-12-05, written after the derive-only run, BEFORE any test season was graded)

The derive-only run (`run_study.py --derive-only`, no test-season row built) showed two defects in the plan as written.
Both are fixed here before the test read; the test seasons have not been touched.

**A1. K units for candidate a.** The Marcel formula adds K to sum(w_i * n_i) with weights 5/4/3, so K is in "weighted
shots": one season of the most recent year counts 5x its shots. The signal-vs-noise K (K_sn, 2,125 shots on 500+ shot
seasons) is in raw single-season shots. Plugging K_sn straight into the weighted formula (as PREREG.md says) regresses
5x too little for a one-season goalie; that is a unit error, not a test of the idea. **Candidate a is graded with
K = 5 x K_sn** (weights rescaled so the last season counts 1: 1 / 0.8 / 0.6, K in last-season-equivalent shots). The
as-written version (K = K_sn in weighted units) is still run and reported, labelled "as written (unit error)".
Every K below is reported in both units (weighted, and /5 = last-season-equivalent shots).

**A2. K grid edge.** The baseline K (20,000) and candidate c's K_g (20,000) landed on the top of the 0..20,000 grid. All K
grids (baseline, a-d, combined) are extended to 0..100,000 step 100 (weighted units); K_q keeps its list. Nothing else
changes: same targets, same pass rule, same combined-model entry rule (c is compared with the baseline re-tuned on the
same 2020-22 targets, the stricter of the two readings of "the baseline on the same targets").
