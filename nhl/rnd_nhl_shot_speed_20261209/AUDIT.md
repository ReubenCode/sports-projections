# Blind audit: NHL shot speed vs finishing above xG (R&D 2026-12-09)

Auditor: fresh agent, own code in `audit/` (a1 rebuild from primary tables + raw EDGE JSON; a2 headline tests; a3 spot checks,
attrition, within-player, thresholds; a4 player-held-out CV; a5 synthetic seeds). Outputs in `audit/out/`. Bootstrap CIs here
use B = 500 (study: 2,000), so CI ends differ in the 2nd decimal; point estimates are the audit target. Study analysis files untouched.

## VERDICT: SOUND WITH FIXES

Every headline number reproduces from the primary data (shot tables, play-by-play-derived xG, raw EDGE JSON) with independent code,
to the 2nd decimal. The pre-registration is intact and the verdicts follow the reading rules. The fixes are about wording and
three claims that the numbers do not carry as written (speed-stability labels, the "xG over-rates ..." claim for power play, and
the pooled precision of the average-speed link). No result flips.

## 1. Their numbers next to mine

Slopes: goals above xG per 100 unblocked attempts per +1 SD speed (within season x position). 97.5% CIs.

| Quantity | Study | Audit | Match |
|---|---|---|---|
| Player-seasons / players / F / D | 3,186 / 982 / 2,132 / 1,054 | 3,186 / 982 / 2,132 / 1,054 | yes (goals, xG, attempts identical to the study's table for all 3,187 rows; EDGE top/avg identical for all 3,187) |
| Shot set / goals | 562,142 / 38,026 | 562,142 / 38,026 | yes |
| (a) hardest shot A / B / C | +0.47 / +0.05 / +0.07 | +0.465 / +0.053 / +0.068 | yes |
| (a) hardest shot C CI | [-0.05, +0.19] | [-0.049, +0.187] | yes |
| (a) average speed A / B / C | +0.75 / +0.29 / +0.27 | +0.750 / +0.288 / +0.272 | yes |
| (a) average speed C CI | [+0.14, +0.42] | [+0.148, +0.416] | yes |
| (a) hard-shot rate A / B / C | +0.58 / +0.18 / +0.18 | +0.577 / +0.179 / +0.184 | yes |
| F only, model C: avg / hardest | +0.42 / +0.09 | +0.419 / +0.086 | yes |
| D only, model C: avg / hardest | +0.20 / +0.09 | +0.197 / +0.090 | yes |
| M2 (on target) C: avg / hardest | +0.39 / +0.15 | +0.390 / +0.154 | yes |
| M3 (accuracy) C: hardest | -0.34 [-0.57, -0.10] | -0.341 | yes |
| Model C mix coefficients (rebound / PP / tip / off-wing / backhand / distance) | -0.44 / +0.33 / -0.26 / +0.17 / -0.14 / -0.11 | -0.439 / +0.330 / -0.255 / +0.168 / -0.142 / -0.109 | yes |
| Finishing year-to-year r (all / F / D) | 0.29 / 0.33 / 0.08 | 0.293 / 0.326 / 0.075 | yes |
| Finishing split-half (Spearman-Brown) | 0.34 | 0.35 | yes (0.006 gap, weighting detail) |
| (b) R2_oos: past finishing / hardest / avg / hard rate (alone) | 9.9 / 3.9 / 10.9 / 6.7 % | 9.83 / 3.85 / 10.86 / 6.69 % | yes |
| (b) d1 hardest / avg / hard rate | -6.0 / +1.0 / -3.2 pts | -5.98 / +1.03 / -3.15 | yes |
| (b) d2 hardest / avg / hard rate | +1.8 / +5.3 / +3.0 pts | +1.85 / +5.31 / +2.97 | yes |
| (b) d2 avg 97.5% CI | [+3.2, +7.7] | [+3.22, +7.91] | yes |
| (b) exploratory: mix alone | 14.7% | 14.68% | yes |
| (b) exploratory: speed over mix + P (hardest / avg / hard) | +0.3 / +0.75 / +0.5 pts | +0.28 / +0.75 / +0.47 | yes |
| (c) speed y2y F: hardest / avg / hard rate | 0.63 / 0.69 / 0.85 | 0.628 / 0.694 / 0.854 | yes (but see issue 1) |
| (c) speed y2y D: hardest / avg / hard rate | 0.70 / 0.74 / 0.81 | 0.700 / 0.738 / 0.809 | yes |

Spot checks of 5 EDGE player-seasons (raw cached JSON vs the study CSV vs audit table; top, avg, four band counts): all identical
(`audit/out/a3_results.txt`). Player ids only, no names.

Extra confirmations: a player-held-out 5-fold CV (a4) gives the same (b) picture (d2 avg +5.4, hardest +1.8, mix-adjusted avg +0.8
pts), so the leave-one-season-pair-out folds sharing players (585 of 726 players sit in more than one fold) do not inflate (b).
Within-player (player fixed effects) slopes: average speed A +0.40, C +0.25; hardest A +0.06, C -0.05. The average-speed link
survives within players; the hardest-shot link does not. Rank-normal standardisation instead of z gives the same slopes
(avg C +0.263, hardest C +0.066).

## 2. Preregistration check

- sha256 of PREREG.md = `89c641f2...` equals PREREG.sha256 and the value quoted in RESULTS. PREREG.md is unchanged between its commit
  (3e5f7cac, 17:03:41) and HEAD.
- Order: PREREG commit 17:03:41; first EDGE cache file written 17:04:53; last 17:59:19 (3,187 files, about 1 per second, as stated);
  analyze/build/fetch code and synthetic outputs committed 17:08; real run and RESULTS committed 18:03. The code was committed
  after the fetch began, so commit order alone cannot prove fetch_edge.py did not change; file times are consistent with it not
  changing, and the fetch population (n_unb >= 50) uses no outcome. Nothing in the record contradicts "no outcome link before PREREG".
  A single real run is on file (`out/analyze.txt`, `out/results.json`).
- Verdicts vs the reading rules (97.5% CIs, my recompute agrees): hardest A [+0.33,+0.59] excludes 0, C [-0.05,+0.19] includes 0 and
  A is outside +/-0.3 -> EXPLAINED BY SHOT MIX (correct). Average speed A and C both exclude 0 -> RELATES (correct, but see issue 3).
  (b) hardest d1 [-10.5,-1.8] -> PRIOR FINISHING BETTER, d2 [+0.6,+3.3] -> SPEED ADDS; average d1 includes 0, d2 [+3.2,+7.7] -> SPEED ADDS.
  Finishing label "weak" (lower bound 0.24 < 0.3) is right. (c) labels were applied as written to pooled raw r (but see issue 1).
- Synthetic check: the first draw (700 players, 1,376 player-seasons) failed must-checks 1a (0.35) and 1b (d2 -0.72); the failed
  output is kept in the repo and disclosed in RESULTS and in the generator docstring. The generator (not the code under test) was
  then resized and the same seed re-run; all must-checks passed. This is disclosed honestly. Two caveats: the resized generator
  is larger than the real sample (3,927 vs 3,186 player-seasons, 1,265 vs 982 players), and the "12 other seeds, mean 0.52" claim
  is not on file. I re-ran the study's generator over 12 new seeds (a5): at 1,300 players slope A mean +0.486 (sd 0.047, range
  +0.40 to +0.59), C mean +0.460; at 1,000 players (closer to real) A mean +0.478, C +0.454, 92% of seeds within 0.15 of 0.5.
  So the pass is not seed luck, the first failure was a roughly 2 SE small-sample draw, and nothing was tuned to pass. The nulls
  (20/20 CI cover, 0 SPEED BEATS) are fine. Note the planted effect is only recoverable on the hardest-shot column; the check
  does not exercise average speed or the mix controls (synthetic mix shares are constants plus slap-share), a limit not a flaw.
- Exploratory shot-mix next-season step (`posthoc.py`, `out/posthoc.txt`): labelled exploratory in the script docstring, the
  output header, RESULTS (twice) and the Limits section. Correctly labelled.

## 3. Issues found

1. **Speed stability labels are distorted by the 2024 tracking jump (fix wording).** The study pools raw speed across all four
   season pairs. Forwards' average speed was 51.7 -> 56.0 -> 52.1 mph in 2023/24/25, so the 2023->24 and 2024->25 pairs carry a
   level shift that deflates a pooled raw r. Pair by pair, forwards' average-speed r is 0.85 / 0.84 / 0.81 / 0.80 (2021->22 ..
   2024->25), versus the pooled 0.69 that earned "moderately stable". Hardest shot is 0.58-0.65 per pair (pooled 0.63, consistent);
   hard-shot rate is 0.83-0.88 per pair (pooled 0.85, consistent). So average speed is as repeatable as hard-shot rate once the
   level shift is removed. "Hard-shot rate is the most stable" and "average speed moderately stable" are artefacts of pooling.
   The pre-registered labels stand as pre-registered but should not be the public message. Safe message: average speed and
   hard-shot rate repeat at roughly 0.8; hardest shot about 0.6.
2. **"xG over-rates tips/rebounds/backhands" is supported, and NOT circular, but the PP / off-wing half is not as written.** I checked at
   the shot level on all 562,142 skater attempts (`audit/out/shotlevel_calib.txt`), goals / scaled xG: rebound 0.71, rush 0.70, tip-in
   0.90, deflected 0.96, backhand 0.94, "other" 0.67, slap 1.08, snap 1.05, wrist 1.02; non-rebound 1.10; off-wing shots 1.07 vs
   center/same-side forwards 0.95. So the shot-level miscalibration the player-level coefficients point to is real for rebounds,
   rush, tips and backhands. But power-play shots are *below* xG at shot level (0.96) while a player's PP share has a *positive*
   coefficient (+0.33): that is a shooter / role effect (PP shooters are better finishers or get better looks), not xG mispricing.
   So "that is a finding about our xG model" holds for rebounds/rush/tips/backhands/off-wing and not for power play.
   Separately, rebound and rush shots finishing 30% below xG at shot level is a large calibration problem in the walk-forward xG
   table itself (also affects the sibling studies that use it); worth a look by the owner, outside this study's scope.
3. **The average-speed link is weaker and less uniform than the pooled interval implies.** Model C slope for average speed by season:
   +0.08, +0.34, +0.14, +0.37, +0.41 (2021-2025). Using 2021-23 only it is +0.20 [+0.01, +0.37]; excluding 2024 only +0.24
   [+0.08, +0.40]. Verdict RELATES survives, barely, in the early window. Within-season z-scores remove the level and scale
   change (rank-normal z agrees), but a tracking-version change could still alter which attempts EDGE averages over, so the
   drift is "mitigated, not proven away". Thresholds: slope rises with the attempts floor (C avg +0.27 at >=50, +0.39 at >=150,
   +0.49 at >=250), consistent with measurement noise attenuating the all-player figure; unweighted OLS is lower (A +0.62, C +0.22).
   Report as "about +0.2 to +0.4 per SD", not a single +0.27, and not "worth about half a goal a season" without the range
   (+0.2 to +0.4 per SD x 1.65 = 0.3 to 0.65 goals for a typical forward).
4. **Attrition in (b).** 84% of qualifying seasons have a next-season pair. Players who drop out had lower finishing (-0.78 vs +0.15
   per 100) and slower shots (z -0.18 avg, -0.35 hardest) and fewer attempts (100 vs 183). The next-season tests describe players
   who keep qualifying. Does not touch (a). Add a sentence to Limits.
5. **(b) SPEED ADDS is a conditional-on-nothing-else result.** Pre-registered, correctly worded in RESULTS, but the mix-controlled
   follow-up (mix alone 14.7% beats speed alone 10.9% and past finishing alone 9.9%; speed adds 0.3 to 0.75 pts over mix + past
   finishing) says the public takeaway must be the follow-up, not the "SPEED ADDS" verdict. The follow-up has 11 mix terms vs 1
   speed term and is exploratory; numbers are hypothesis-level.
6. **Minor.** "Hardest shot drifts down about 3 mph" is forwards only (89.7 -> 86.9); defencemen 94.3 -> 92.7. PREREG calls EDGE
   "one season summary per player (not per shot)", but each JSON also lists the player's ten hardest shots with game date; not used,
   and not needed, but it would allow a per-shot link for those ten shots in future work. Position is current listed position
   (disclosed). Finishing split-half 0.344 (study) vs 0.350 (mine) is weighting noise.
7. **MLB exit-velocity analogy: not overclaimed.** RESULTS says the analogy breaks (xwOBA includes exit velocity; xG here has no
   speed input; season summaries not per shot). Accurate. Do not let a card imply hockey "hard-shot" finishing is the same finding
   as exit velocity beating expected stats.

No data errors, no leakage of next-season information into the same-season or next-season tests (z-scores use only season s cell
means; K uses training folds; speed for season s is a season-s summary), and no selection issue that reverses a verdict.

## 4. LinkedIn card: what can be said

SAFE to say publicly (no named players):
- "Skaters with harder average shots score more than expected goals say: raw +0.75 goals per 100 shots per SD of speed, but about
  a third of that (+0.27; range +0.2 to +0.4 depending on season) once you account for shot type and shot location mix."
- "Hardest single shot does not hold up: raw +0.47, about zero (+0.07) after shot-mix controls."
- "Most of the raw link is which shots a player takes: net-front tips, rebounds and backhands finish below our expected-goals
  model (rebound shots about 30% below it), while slap and snap shots finish a little above."
- "Shot speed is a repeatable skill (year-to-year correlation about 0.8 for average speed and hard-shot rate, about 0.6 for the
  single hardest shot); finishing above expected is much less repeatable (0.29; forwards 0.33; defencemen about 0.08)."
- "Next season, shot mix predicts finishing better than speed or last year's finishing alone; speed adds under a point of
  explained variance on top (exploratory)."
- Quintile line: fastest-shooting fifth of forwards +1.2 goals per 100 shots above expected, slowest fifth -1.3 (raw, descriptive),
  with the sentence that most of the gap is shot type and location.
- The MLB comparison, only as: "in baseball expected stats already use exit velocity; our hockey expected goals do not use shot speed."
- Data scope: 2021-22 to 2025-26, 3,186 player-seasons (>= 50 unblocked attempts), NHL EDGE shot-speed season summaries.

NOT SAFE:
- "Hard shooters beat the model" / "shot speed is hockey's exit velocity" as a finding; "speed drives finishing" (causal);
  anything that implies hardest shot matters.
- "Average speed is only moderately stable" or "hard-shot rate is the most stable measure" (issue 1).
- "xG under-rates power-play shooters" or "over-rates" any group as a model-error finding beyond rebounds / rush / tips / backhands
  / off-wing (issue 2); a single "+0.27" or "half a goal a season" without the range (issue 3).
- "Speed adds to past finishing next season" without the mix-controlled follow-up beside it (issue 5), or any projection /
  prediction-tool claim; any betting, edge, profit wording.
- Defencemen conclusions (finishing is not repeatable for D, r 0.08); any claim that a tracking-era change did not matter
  (say: "2024-25 tracking changed league speed levels; we standardise within each season").
- Named players; "AI".

## 5. Files
`audit/a1_build.py` .. `a5_synth_seeds.py`; `audit/out/ps_audit.csv`, `shotlevel_calib.txt`, `a2_results.txt`, `a3_results.txt`,
`a4_results.txt`, `a5_results.txt`. EDGE cache read from the study worktree (git-ignored, 3,187 files, no refetch needed).
