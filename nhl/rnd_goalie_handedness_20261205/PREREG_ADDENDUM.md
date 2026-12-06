# Addendum to PREREG.md (2026-12-05, written AFTER the single test read; disclosed in RESULTS.md)

No rule, window, candidate or pass rule changed. These are implementation details the plan did not spell out. All of
them were in the code committed before the test read (`b0d63ecd`, 23:37 ET; prereg `5c02b18d`, 23:13 ET), and none
changes a test result.

1. **G2/G3 multiplier when a goalie has prior xG but zero prior goals.** PREREG says phi = 1 if E = 0. With A = 0 and
   E > 0 the overall ratio r = 0 and phi = [(A_s + K r)/(E_s + K)]/r is undefined (0/0); the first debug run of the
   derive-only mode set those shots' probability to the 1e-4 floor. Fixed before the test read: phi = 1 whenever A = 0
   or E = 0. Both G2 and G3 tuned to K_S = infinity (phi = 1 for everyone) after the fix, so the fix has no effect on any
   graded number.
2. **R_g with no prior play-by-play** (baseline B): PREREG says R_g = 1 with none; with K_R = 0 the formula gave 0/0 -> 0.
   The code sets R_g = 1 whenever E = 0 (as written in PREREG). K_R tuned to 1,280, so the case K_R = 0 is not used.
3. **Debug override.** `N_PERM_DEBUG` (environment variable) lowers the number of permutations for debugging only. The
   committed outputs (`out/derive_only.txt`, `out/run_study.txt`) use the preregistered 1,000.
4. **Handedness coverage.** 2,187 ids fetched; one (8486169) has no `shootsCatches` on api-web. He appears in two
   blocked shots in 2025-26 only, so no study shot (unblocked) is affected; every study shot has both hands.
5. **Reproduction step.** `run_study.py --reproduce` was run after the prereg commit and before any candidate code ran:
   derive 2013-22 RMSE .01169 and test RMSE .01308 on 246 goalie-seasons / 215,538 shots, matching the 12/5 study.
