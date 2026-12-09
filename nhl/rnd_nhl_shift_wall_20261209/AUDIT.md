# Blind audit: NHL shift wall (R&D 2026-12-09) — verdict SOUND WITH FIXES

Auditor: fresh agent, own code (`audit/a_build.py` = shifts + pbp + shots.pkl -> aggregates; `a_sum.py`, `a_early.py`, `a_fe_ind.py`, `a_checks.py`).
The headline curve was recomputed before reading analyze.py, build.py, RESULTS.md or out/. Outputs: `audit/*.txt`.

## Process checks
- PREREG commit 08165960 is an ancestor of 509f236a. `git diff 08165960 509f236a -- PREREG.md PREREG.sha256` is empty: PREREG did not change.
- Own pipeline: shifts typeCode 517 merged within period when next.start <= prev.end (0.24% of rows merge, so merging is immaterial);
  5v5 exposure = shift chart shows exactly 5 skaters + 1 goalie each side; events = pkl rows with strength 5v5 (situationCode 1551) AND the
  shift-chart 5v5 mask, credited to second T-1; xG = shots.pkl xG scaled per season (goals/xG on unblocked non-empty-net attempts);
  last 5 s of every shift dropped; fly start = shift start not at a pbp faceoff time of that period (period start counts as faceoff).
  Pbp attempts aligned one-for-one with pkl rows (count, period, home flag) in every game used: 11,320 games, 0 mismatches, 0 dropped
  other than games without a shift chart (57 in 2024-25, 169 in 2026-27) -- same as theirs.

## Headline curve, side by side (fly starts, 5v5, last 5 s dropped, 2017-18..2026-27)
| Bin (s) | F theirs (controlled FE) | F mine raw | F mine FE only | D theirs | D mine raw | D mine FE only |
|---|---|---|---|---|---|---|
| 0-15 | 0.528 | 0.508 | 0.508 | 0.710 | 0.703 | 0.704 |
| 15-30 | 0.566 | 0.544 | 0.545 | 0.574 | 0.556 | 0.557 |
| 30-45 | 0.501 | 0.515 | 0.515 | 0.496 | 0.500 | 0.500 |
| 45-60 | 0.412 | 0.470 | 0.468 | 0.361 | 0.392 | 0.390 |
| 60-75 | 0.343 | 0.408 | 0.405 | 0.263 | 0.297 | 0.294 |
| 75-90 | 0.275 | 0.333 | 0.330 | 0.194 | 0.221 | 0.219 |
| 90+ | 0.203 | 0.255 | 0.254 | 0.135 | 0.159 | 0.157 |

"FE only" = my Poisson fit with a player-season fixed effect and a bin effect (IPF, standardised to the average player), no other control.
It equals their own S3 ("player-season only") row exactly (F .545 .515 .468 .405 .330 .254; D .557 .500 .390 .294 .219 .157).

Exposure (person-hours, F then D) is identical to theirs in every bin: F 10,144 / 8,956 / 6,336 / 2,971 / 1,011 / 304 / 133,
D 6,860 / 6,139 / 4,382 / 2,263 / 958 / 371 / 232. So the per-60 denominators are 5v5-only and the data pipeline is the same.

xGA/60, raw, F: 1.57 1.96 2.09 2.60 3.24 3.87 4.41 (theirs FE: 1.58 1.93 2.08 2.71 3.41 4.04 4.61).
xGA/60, raw, D: 1.19 1.93 2.18 2.71 3.26 3.72 4.11 (theirs 1.20 1.91 2.16 2.78 3.38 3.84 4.22).
xGF/60 F raw: 1.62 2.34 2.23 2.31 2.24 1.93 1.51. D raw: 2.83 2.41 2.18 1.75 1.38 1.06 0.77.

Verdict on the numbers: shape, direction and every exposure figure reproduce. Early bins agree within 0.02. The controlled fit is
steeper than the raw/FE-only curve in the late bins by up to 0.056 (F 45-60 0.412 vs 0.468; F 90+ 0.203 vs 0.254; D 45-60 0.361 vs 0.390).
I did not recompute the controlled fit (start zone, score, opponent age, period), so those controlled values are unverified.

## Findings on the nine questions
(a) D 0-15 s = 0.710 is a fly-start context artifact, not an attribution bug and not "freshness".
 Second-by-second, fly-start defencemen: xG share 0.93, 0.93, 0.91, 0.86, 0.82, 0.77, 0.73, 0.68, 0.64, 0.59, 0.56, 0.54 at ages 0..11
 (xGA/60 0.23 at age 0 rising to ~2.0 by age 12; xGF/60 ~3.1-3.9 in the first 3 s). Shifting the credit lag (event at T credited to
 second T, T-1 or T-2) changes nothing visible, so it is not a line-change timing/credit error. Faceoff-start defencemen show 0.45-0.50
 in the same seconds, and 0-15 s overall 0.515. Mechanism: defencemen change on the fly when their team already has the puck in the
 attacking end; the first seconds are the tail of an attack that began before the change. The start-zone control (zone of the latest
 pbp event within 10 s) does not remove it (0.710 survives). Forwards on the fly show the opposite (0.45 at ages 2-4, chasing back).
 Consequence: the D "0-15 best" point and the apparent D decline starting from the first bin are not a fatigue measure.
(b) Late bins are mostly rare, selected shifts, but not only pinned ones. Share of 5v5 person-time at age >=45 s: F 14.8%, D 18.0%;
 >=60 s: F 4.9%, D 7.4%; >=90 s: F 0.45%, D 1.1%. 90+ includes shifts of 120+ s (F 16.7 h, D 38 h), where F xG share is non-monotone
 (0.327 at 120+ vs 0.201 at 105-120): noisy tail. Within the S1 cut (shifts >=90 s, same shifts feed every bin) my raw curve is
 F .481 .544 .526 .460 .358 .306 .255, D .707 .599 .583 .461 .333 .230 .159: it still declines, and those shifts start no worse than
 average at 15-45 s (F .544/.526 vs .544/.515; D better). So the late decline is not simply "these shifts were pinned from the start".
 But a shift that is still on at 60 s is one the team could not change, and pinning persists inside a shift, so the data cannot separate
 tiredness from being stuck. Their own caveat says this; it must travel with any card.
(c) Seconds into shift: correct. Age counts game-clock seconds from the (merged) shift start (age 0 = first second), events credited
 to second T-1; clock-stopped time is not counted. A player who stays on through a whistle stays in the same shift (not a new start),
 which is right for the chart. Merges: 385 of 163,753 rows (0.24%) in a 1/6 sample; no effect. 'Long' shift flag uses merged duration.
(d) Stoppages/penalty/empty net: handled. Exposure needs shift-chart 5v5 with both goalies on ice (kills empty-net and 5v4/4v4/3v3);
 events need situationCode 1551 and the same mask; xG excludes blocked and empty-net attempts. Overtime has no 5v5.
(e) Exposure counted at 5v5 only: yes, identical to theirs to the hour.
(f) Fly vs faceoff: reasonable. 58% of merged shifts are fly starts in my 1/6 sample of 2023-24 (95,165 fly vs 68,203 faceoff; theirs 57%).
 1.5% of fly starts lie within 2 s of a faceoff time but not at it (mostly real changes shortly after a faceoff). A shift where the
 player stays on through a whistle is classed by when it began, which is right. Faceoff-start curves (mine, drop last 5 s): F .541 .524 .495
 .447 .353 .275 .322 (90+ bin n = 61 h, noisy), D .515 .530 .458 .331 .220 .176 .151. Same decline from 30-45 on, no D 0-15 spike:
 which confirms (a) is a fly-start effect.
(g) Wall rule: applied as pre-registered (first bin after 15-30 reliably worse AND next bin also worse; code matches PREREG). It
 returns 30-45 for F and D, and the controlled 30-45 CIs are far from 0 (F -0.070..-0.061; S1 -0.051..-0.012). But "wall" is not an honest label
 for the card: 15-30 s is the peak by construction of the rule, the 30-45 drop is small (F -0.03 to -0.065, D -0.056 to -0.078), and the curve is
 a steady, steepening slide (raw F steps -0.03, -0.045, -0.06, -0.075, -0.078), no discontinuity. RESULTS.md already says "the decline
 starts here, not a cliff"; the content-angle title ("Hockey's 45-second rule") reads as a cliff at 45 s and is not supported as a
 threshold (the largest single-step falls come after 45 s only because late bins are steeper, with the biggest D step 45-60). Use "slide", not "wall".
 Also note S1 is only 0.02-0.03 at 30-45: the "robust" 30-45 label rests on small effects there. No multiplicity correction (as PREREG says).
(h) Individual differences: reproduced. Players with >=600 min fly-start 5v5 at 15-45 s and at >=45 s: 139 F, 146 D (identical to theirs).
 Late-minus-early CF share: mean -0.066 F, -0.182 D; SD 0.036 / 0.038; noise SD 0.015 / 0.014; odd/even-season r 0.61 F, 0.62 D
 (theirs 0.61 / 0.62). With looser filters r is 0.57-0.62. Caveat: the stable part may be role, linemates, team shift habits and
 system (a persistent late-minus-early gap), not an individual fatigue trait; these are also players selected for long shifts.
 Not safe for named players or "who fades".
(i) 2026-27 replication: my 325-game 2026-27 fly curve F .514 .546 .516 .448 .413 .351 .255 (FE-only F .514 .546 .516 .446 .410 .348 .253),
 D .720 .556 .499 .382 .319 .238 .184 matches the 2017-26 shape; exposure 287 F h in 0-15 (theirs 17,239 min = 287 h). Theirs (controlled)
 F .537 .569 .502 .386 .343 .286 .195. The agreement is real but weak evidence: 325 games, late bins have 4-30 hours.

## Discrepancies and issues
1. RESULTS.md says S3 (player-season only) is "nearly the same" and "the controls are not driving it". Differences are up to 0.056 in
   late bins (F 45-60 .468 vs .412). Fix: say the controls steepen the late bins and show both. The verified curve is the FE-only one.
2. "Wall" wording and the card title (see g). Fix: "decline from 15-30 s, steeper after 45 s".
3. D 0-15 s: RESULTS.md says "fresh defencemen come on when their team has the puck". The data agree the team has the puck, but "fresh"
   is not shown; the number is context carry-over (a). Fix: drop or footnote the D 0-15 point; do not use it as a fatigue reference.
4. The CIs are cluster bootstraps on a model I could not rerun; I checked point estimates only (not CIs, not the synthetic check).
5. No bug found in exposure, 5v5 masking, event credit, merging or fly classification. xG scaling and the 2017-18 in-sample flag are as in PREREG.

## Verdict: SOUND WITH FIXES
Data pipeline, exposure and the raw/FE-only curve reproduce independently. The headline numbers from the controlled model are
within 0.02 of mine at 0-30 s and up to 0.056 steeper late, unverified. Fix the wording issues above before anything ships.

## SAFE / NOT SAFE
SAFE for a LinkedIn line-chart card (with these edits):
- Chart the 5v5 xG share by seconds into shift, forwards and defencemen, 2017-18 to 2026-27 (about 11,300 games, ~51,000 skater-hours).
  Prefer the FE-only (player-season) values, which I reproduced: F .508 .545 .515 .468 .405 .330 .254, D .704 .557 .500 .390 .294 .219 .157;
  or quote their controlled values and label them as model-adjusted (and say they run lower than raw in the late bins).
- "Skater results are best around 15-30 s into a shift and get steadily worse after about 30 s; the slide is steepest past 45 s."
- "Opponents' expected goals against per 60 about doubles from 15-30 s to 75-90 s" (F 1.96 -> 3.87 raw; D 1.93 -> 3.72).
- Fly-start shifts only, 5-on-5, last 5 s of each shift removed; late bins hold few shifts (>=60 s is 5-7% of person-time).
- A line like "this describes who is on the ice at that point of a shift; teams can't change when they are pinned, so it is not proof of tiredness".
NOT SAFE:
- "Fatigue causes", "tired players give up goals", "the wall is at 45 s / 30 s", any "cliff/wall" framing.
- The D 0-15 s point (0.71) as "fresh defencemen are best"; plot it only with a note, or start the D line at 15-30 s.
- Any named-player or "who fades" claim from the individual-differences result; any prediction/model/live use without its own forward test.
- Calling the 2026-27 sample a replication beyond "same shape, small n".
- Anything on price, profit, "edge", or "AI". Method wording: Poisson regression and an xG model.
- Posts on X with model numbers (project rule); the curve is a LinkedIn data card, not a pick.
