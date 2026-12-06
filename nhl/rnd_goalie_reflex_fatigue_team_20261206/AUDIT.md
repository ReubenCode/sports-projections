# Blind audit: goalie reflex / fatigue / team study (2026-12-06)

Auditor: fresh agent, own code in `audit/` (`a_parse.py` parser from raw play-by-play, `a_shots.py`, `a_xg.py`,
`a_starts.py`, `a_marcel.py`, `a_r12.py`, `a_fatigue.py`, `a_1b.py`, `a_movers.py`). None of the study's scripts was imported
or run. Own xG = logistic on 2017-22 with distance, log distance, angle, shot type, any-attempt-within-3 s flag and strength
(no "rush" feature), scaled per season; so xG-dependent numbers match the study closely but not to the last digit.

## Verdict: PASS WITH FIXES

Every headline number recomputed. No leakage found. The conclusions follow from the numbers. Fixes are wording/labelling plus
one finding the study left untested (the rebound drift is largely a play-by-play timestamp change; section 2c).

## 1. Prereg integrity

| Check | Result |
|---|---|
| `PREREG.md` sha256 vs `PREREG.sha256` | match (47a08298...); file unchanged since 7ef911ad (no diff 7ef911ad..76c7a8e9) |
| `PREREG_ADDENDUM.md` sha256 | match (87b5550d...) |
| Commit order | PREREG `7ef911ad` 08:49:50, code + addendum + derive-only output `607c8142` 09:04:16, test output/RESULTS `76c7a8e9` 09:14:32. Order is correct |
| Derive-only output has no test outcome | Checked `out/derive_only.txt`: only seasons through 2022-23; tuned parameters and counts. The "start-level state counts" are outcome-free |
| Addendum made without test data | Plausible, not provable: the debug runs were uncommitted, and the addendum is committed in the same commit as the code and 5 s before the test run starts, so its timing rests on the author's statement. What the addendum cites (reflex 19% vs REST 7% goal rate, chance sd .020 vs .028) comes from derive seasons 2017-22 only, which is a legitimate basis for a method change. Nothing in it needs 2023-26 data |
| Original method still reported | Yes ("as written" version in `out/run_study.txt`, `part1b.csv`; RESULTS says so). Good |
| Dry-run mode | `DRYRUN_DERIVE=1` cuts `sh`, `raw`, `d`, `lgsv_csv` to <=2022 and sets TEST=[2020,2021,2022] and OUT to a scratch dir. One loose point: `load_shots()` still loads the full pickle and computes the per-season xG scales for all seasons before the cut (a season's own goals/xG scale; nothing printed for 2023+ in dry mode, and the printed scales are filtered to <=2022). So no test outcome was displayed or used. Low risk |
| Note | The PREREG lists "looked at: the event list ... of one 2023-24 play-by-play file". Structure only; harmless |

Minor integrity point: Part 1B as scored (the addendum's ratio statistic and simulated null) is effectively a different test
from the one hashed on 7ef911ad. It is disclosed and the original is still reported, so this is fine.

## 2. Recomputation from raw play-by-play (own parser)

My attempt table: 1,282,793 rows (identical to the study's row count), 946,770 study shots / 668,885 SOG (study 946,769 /
668,884: one shot, immaterial).

| Item | Study | Mine |
|---|---|---|
| (a) REFLEX SOG / share / save % | 119,518 / 17.9% / .814 | 119,518 / 17.87% / .8135 |
| REST SOG / save % | 549,366 / .926 | 549,367 / .9257 |
| TIP / REB / CLOSE-FAST SOG | 52,748 / 36,359 / 32,974 | 52,748 / 36,359 / 32,974 |
| (b) cross-crease SOG / save % | 18,187 / .743 | 18,187 / .7425 |
| same-side SOG / save % | 18,172 / .833 | 18,172 / .8331 |
| goal rate cross-crease vs same side | 25.7% vs 16.7% | 25.75% vs 16.69% |
| (c) quick-rebound goals/xG by season, 2017-18 .. 2025-26 | 1.40 ... 0.58 | 1.40, 1.24, 0.98, 1.00, 0.93, 0.79, 0.64, 0.61, 0.58 |
| goals/xG pooled: REB, LAT, same-side, tip, close, REFLEX, REST | 0.84, 1.08, 0.62, 0.95, 1.06, 0.94, 1.04 | 0.84, 1.085, 0.62, 0.95, 1.05, 0.94, 1.04 |
| (d) starts / starter goalies / starter share of shots | 22,104 / 204 / 97.1% | 22,104 / 204 / 97.1% |
| goalie back-to-back starts, save % vs the rest | 452, .911 vs .906 | 452, .9106 vs .9058 |
| goals/xG back-to-back (own xG) | 0.98 | 0.975 (non-b2b 0.997) |
| (e) tandem pairs, r save % vs league | 250, +0.17 [+0.05, +0.29], chance p .001 | 250, +0.170 [+0.054, +0.285], p .001 |
| (f) Marcel K 22,400 test RMSE | .01308 on 246 rows / 215,538 shots | .013079, 246 / 215,538; by season .01114 / .01383 / .01425 |
| Movers / goalies / stayers; own-last-season r | 91 / 54 / 304; -0.06 / +0.23 | 91 / 54 / 304; -0.061 / +0.231 |

Rebound definition and angle check: REB = previous same-team attempt in the same period was a shot on goal, 0-3 whole seconds
earlier, no faceoff/stoppage/goal/period boundary between. The angle uses atan2(y, 89-x) in the normalised frame (a 180-degree
rotation, so signs are consistent); wrap-around is not an issue. My independent version reproduces the counts exactly, so the
definition is implemented as written. Cross-crease goals go in more often than same-side in every one of the nine seasons
(37 vs 28% in 2017-18, 22 vs 12% in 2025-26) and in every gap bucket, so the direction is robust.

### 2c. The season drift: real in the data, but largely a timestamp / recording change (NOT tested by the study)

The drift is not a parser bug: my own xG and parser reproduce 1.40 -> 0.58 to two decimals. But it is mostly a
recording artifact, which RESULTS lists as "scorer timing, event recording, or the game itself, not tested". My evidence:

- Goal rate on a shot taken 0 / 1 / 2 / 3 s after a saved same-team shot (goals/xG): 2017-18: 2.29 / 1.35 / 1.50 / 0.90;
  2022-23: 1.33 / 0.56 / 0.99 / 0.84; **2023-24: 0.10 / 0.19 / 0.95 / 1.87; 2025-26: 0.07 / 0.18 / 0.91 / 1.80**. The same-second
  and 1 s rebounds essentially vanish as goals in 2023-24 and goals appear at 3-4 s instead (gap 4-8 s goals/xG 0.64 -> 1.28-1.51).
  Same-second goal rate: 51% (2017-18) -> 2.8% (2023-24). That is a step change in how event times relate, not hockey.
- Among follow-up shots 0-8 s after a saved same-team shot, the share at exactly 1 s rises from 16% (2017-18) to 34% (2025-26)
  and the share at the same second falls from 4.7% to 2.7%. Rebound attempts per 100 SOG: 5.0 -> 9.3.
- The decline is gradual 2017-22 (1.40 -> 0.79: probably also gradual change in how rebounds are logged) plus a step in 2023-24.
  Widening the window (0-5 s, 0-8 s) shrinks but does not remove it (0-8 s: 1.14 -> 0.68).
- Consequence: the 0-3 s window means different shots in different seasons. Every rebound / cross-crease number pooled over
  nine seasons mixes eras.

The study's conclusion (the reflex "repeat" is a season-wide level shift, not a goalie trait) is unaffected and in fact
better supported. The wording "or the game itself" should be dropped in favour of "the timestamps changed" (see fixes).

### Part 1B recomputation (own code)
Year-to-year r of S1 (reflex goals/xG minus rest goals/xG, 1,000+ SOG, 302 goalie-seasons, 178 pairs): per-season xG scale
**+0.478** (study +0.48); derive seasons only **+0.180** (study +0.19); xG re-levelled per season x class **+0.097**
(study +0.09). S2 fastest-fifth: raw +0.21, re-levelled **+0.160** (study +0.16). All reproduced. The explanation (the repeat is
the shared season drift) holds.

## 3. Do the conclusions follow?

**R1 / R2.** Reimplemented with my own xG: R1 (b -0.3, K 100k) -1.25%, R2 (b -0.8, K 50k) -1.71% (study -1.25 / -1.71);
bias-removed -0.40% / -0.42% (study -0.40 / -0.43); shift centred within each test season -0.17% / -0.12% (study -0.17 / -0.13);
mean shift of the projection -.0004 / -.0006 (sd .0005 / .0008). Constant -.0022 on every goalie (tuned on 2018-22, no reflex
information): **-2.97%** (study -2.97%). All confirmed. "PASS (by rule) ... level only" is the right reading. Note: the PREREG
says "a pass that disappears with bias removed is labelled level only"; the bias-removed CI crosses zero, so by the letter this
is a level-only label. The table should say "PASS by rule; LEVEL ONLY" rather than just "PASS (by rule)". (Own-tuning check: my
derive grid picks b -0.9, K 50k for R2, essentially the study's b -0.8, K 50k.)

**F1 / F4.** Own baseline B (K_R 1,280; my xG, so B log loss .22442 vs study .22479 and test over-prediction 1.17% vs 1.05%)
gives F1 -3.3e-6 (study -3.9e-6) and F4 -4.4e-6 (study -4.9e-6), same sign and size. F1's factors: non-b2b 0.9987, b2b 1.0005
(study 0.998 / 1.001). "Multiply every shot by 0.998": -5.0e-6 for me, i.e. as good as or better than F1 (study: exactly equal,
-3.93e-6; the "to the last digit" is true for their B only, mine is close but not identical). A constant 0.9895 (fully removing the
1.05% bias) gives -2.3e-5, about 5x either candidate. So F1/F4 are calibration, confirmed. Test back-to-back starts goals vs baseline:
0.985 (b2b, 79 starts) vs 0.987 (other starts), no fatigue difference.

**Part 3 FAILs.** Mover counts and the own-record correlations are reproduced (above). T1-T4 grading was not recomputed
(depends on the team inputs and 12/5 grader); the study's FAIL verdicts are consistent with its own derive-only vs test numbers
(derive tuning gains .00015 for T3, none on test). Nothing in the write-up claims more than "no gain".

**Over/under-claims.**
- Fastest-fifth year-to-year r +0.16, p .008: stated honestly as one of eight checks. After a Bonferroni for the eight checks
  (alpha .006) it would not survive; the text ("one weak signal in about a dozen checks", "~10% signal per season") is fair.
  Add that the fastest fifth is mostly a close-range distance cut (time to net adds nothing to distance, per RESULTS), so
  even a real repeat would be "high-danger-shot skill", not reaction time.
- Tandem r +0.17: this depends on the ordering of the pair (higher-SOG goalie first, so one column has less noise). Order-agnostic
  (both orders stacked, or random order) the correlation is **+0.125** (random-order mean .128). The chance-null and the claim
  "real team signal" stand (p .001), but the public sentence should not cite 0.17 without saying how pairs are ordered.
- Public fact 1 (26% vs 17%): numbers match (25.75% vs 16.69%, same n). But pooled over nine seasons with a changing rebound
  timestamp meaning; by era the rates are 36% vs 26% (2017-18), 26% vs 17% (2019-23), 21% vs 12% (2023-26). Direction and the
  gap (about +9 points in every era) are robust. Suggest quoting the recent era, or stating the range.
- Public fact 2 (back-to-back .911 vs .906, goals/xG 0.98): reproduced (.9106 vs .9058; 0.975). Fine; note 452 starts, selected.
- Public fact 3: see tandem point.
- "No AI" wording: none. Nothing from betting models; "edge" only appears in "NHL EDGE tracking" and "the edge disappears
  against xG" (a figure of speech, harmless; consider "the difference disappears").

## 4. Exact fixes to RESULTS.md

1. Replace "(scorer timing, event recording, or the game itself) was not tested" with the finding in 2c: goal rates on shots
   0-1 s after a saved shot collapse in 2023-24 (same-second goal rate 51% in 2017-18 vs 2.8% in 2023-24; 0-3 s window is not
   the same event across seasons); say the drift is mostly a play-by-play timing change and any rebound number must be per era.
2. R1/R2 verdict cells: "PASS by rule; LEVEL ONLY (bias-removed CI crosses zero)"; same for F1/F4 ("level only: equals a constant factor").
3. Public fact 1: quote an era ("2023-26: 21% vs 12%") or the range; keep n. Fact 3: say "correlation about 0.13 to 0.17
   depending on pair ordering" or use 0.125; keep "250 team-seasons".
4. Tandem table/text: state the pair ordering behind +0.17.
5. State that "exactly 0.998 constant" refers to the study's own baseline; with any other xG the equivalence is approximate.
6. Optional: add the one-line note that the addendum's timing rests on the commit order (same commit as the code), not on a
   prior hash commit.

No graded number changes; no verdict changes.
