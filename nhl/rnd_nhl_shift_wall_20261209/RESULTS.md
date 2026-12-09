# When do NHL skaters fall off inside a shift? (R&D 2026-12-09, part 1) — RESULTS

Pre-registration: `PREREG.md` (sha256 in `PREREG.sha256`, committed before `build.py`/`analyze.py` existed). Code: `build.py`, `analyze.py`,
`merge.py`. Output: `out/analyze.txt` (full printout; F and D were run as two processes, original logs `out/analyze_*_part1.txt` +
resumed `out/analyze_*.txt`), `out/results.json`. NOT yet blind-audited (main session runs the audit). Research only; no live change.

## Short answer for the owner
There is no sudden "wall". A skater's on-ice results are best at 15-30 seconds into a shift and then get worse steadily, and the
slide gets steep after 45 seconds. The first bin that is reliably worse than the 15-30 s baseline is 30-45 s, for forwards and
for defencemen, on both measures (expected-goals share and expected goals against per 60). That 30-45 s finding survives every
check we pre-registered (long shifts only, keeping the last 5 s of each shift, faceoff-start shifts, each period, 2026-27 alone).
Forwards' share of expected goals goes 0.57 (15-30 s) -> 0.50 (30-45) -> 0.41 (45-60) -> 0.34 (60-75) -> 0.28 (75-90) -> 0.20 (90+).
Defencemen: 0.57 -> 0.50 -> 0.36 -> 0.26 -> 0.19 -> 0.14. Almost all of it is the other team getting more chances (xGA per 60 roughly
doubles from 15-30 s to 75-90 s), plus our own chances dropping by about a third to a half.
Big caveat, said plainly: this is "what happens while a player is on the ice at that shift age", not proof that tiredness is the
cause. Teams change lines when they have the puck and can't change when hemmed in, so the late bins are partly "stuck in their own
end". Our controls (fly starts only, start-zone, score, opponent shift age, last 5 s dropped, player fixed effects, a same-shift
comparison) shrink that but cannot fully separate it, because a team that is pinned stays pinned across seconds of the same shift.
Also: the first 0-15 s are worse than 15-30 s for forwards (entering the play) but for defencemen they are the best bin
(0.71 share; fresh defencemen come on when their team has the puck).

## Data and counts
- 11,546 regular-season games with shot rows; 11,320 used. Dropped 226: no shift chart (57 in 2024-25, 169 in 2026-27 -- the 2026-27
  cache is only partly charted, so 2026-27 is thin). 5v5 skater exposure used (fly starts, last 5 s dropped): forwards ~29,900 h,
  defencemen ~21,200 h of person-time (see exposure rows below). Mean shift length (all strengths): F 47.6 s fly / 45.4 s faceoff,
  D 49.5 s / 47.2 s. Fly starts are 57% of shifts.
- xG: walk-forward model in the b2b study's shots.pkl, scaled per season; 2017-18 in-sample as pre-registered.

## Main curve (fly-start shifts, player-season fixed effects, controls for start zone, score, opponent age, period; last 5 s dropped)
95% CIs by team-season cluster bootstrap (B = 200). Exposure = 5v5 person-hours per bin.

| Bin (s) | F xG share | F xGA/60 | F hours | D xG share | D xGA/60 | D hours |
|---|---|---|---|---|---|---|
| 0-15 | 0.528 [.523,.533] | 1.58 | 10,144 | 0.710 [.705,.715] | 1.20 | 6,860 |
| 15-30 (baseline) | 0.566 [.561,.571] | 1.93 | 8,956 | 0.574 [.570,.579] | 1.91 | 6,139 |
| 30-45 | 0.501 [.495,.506] | 2.08 | 6,336 | 0.496 [.490,.501] | 2.16 | 4,382 |
| 45-60 | 0.412 [.405,.419] | 2.71 | 2,971 | 0.361 [.355,.368] | 2.78 | 2,263 |
| 60-75 | 0.343 [.334,.351] | 3.41 | 1,011 | 0.263 [.256,.272] | 3.38 | 958 |
| 75-90 | 0.275 [.264,.287] | 4.04 | 304 | 0.194 [.184,.206] | 3.84 | 371 |
| 90+ | 0.203 [.188,.218] | 4.61 | 133 | 0.135 [.127,.146] | 4.22 | 232 |

Attempt rates (F): CF/60 60.6 at 15-30 s -> 52.9 -> 48.1 -> 44.5 -> 38.1 -> 28.4; CA/60 48.4 -> 52.8 -> 68.3 -> 85.6 -> 101.3 -> 116.5.
(D): CF/60 61.4 -> 52.5 -> 39.7 -> 30.3 -> 23.6 -> 17.0; CA/60 47.7 -> 54.5 -> 70.3 -> 85.2 -> 96.9 -> 107.1.
Every bin from 30-45 on is reliably worse than 15-30 s (CI of the difference excludes 0) on every metric, F and D.

## Wall (pre-registered rule)
| Group | xG share wall | xGA/60 wall | S1 long shifts | S2 keep last 5 s | Robust? |
|---|---|---|---|---|---|
| Forwards | 30-45 | 30-45 | 30-45 | 30-45 | yes |
| Defencemen | 30-45 | 30-45 | 30-45 | 30-45 | yes |

Reading: the rule picks the first bin after the baseline, and the 15-30 s bin is itself the peak, so "30-45" means "the decline
starts here", not "a cliff here". The size of the decline is small at 30-45 s (share -0.065 F, -0.078 D) and large from 45 s
(-0.15 F, -0.21 D). The cliff-like part is 45-60 s onward. 0-15 s vs 15-30 s: forwards -0.038 (worse), defencemen +0.136 (better).

## Traps
1. Reverse causation: fly starts only, start-zone control. Faceoff-start shifts (separate fit) show the same decline and the same
   30-45 wall (F share 0.58 -> 0.53 -> 0.46 -> 0.38 -> 0.30 -> 0.23; D 0.55 -> 0.54 -> 0.43 -> 0.29 -> 0.20 -> 0.16). S1, long shifts only (>= 90 s,
   the same shifts feed every bin): F 0.57 -> 0.54 -> 0.45 -> 0.34 -> 0.28 -> 0.23, D 0.62 -> 0.60 -> 0.46 -> 0.32 -> 0.22 -> 0.15; still declines,
   a little less steep early (30-45 s drop is -0.03 F, -0.02 D). Residual pinning inside a shift is not removable (limit).
2/3. Score and opponent shift age enter as factors. S3 (player-season fixed effect only, no other control) gives nearly the same
   curve (F 0.545 -> 0.515 -> 0.468 -> 0.405 -> 0.330 -> 0.254; D 0.557 -> 0.500 -> 0.390 -> 0.294 -> 0.219 -> 0.157; point only, no wall rule applied), so the
   controls are not driving it, and not creating it.
4. Period: by period the curves match (F share 15-30 s / 60-75 s: P1 0.557/0.328, P2 0.582/0.353, P3 0.560/0.345). 2nd period (long change):
   0-15 s xGA/60 is higher for forwards (1.93 vs 1.45 and 1.42 in P1, P3), consistent with the long change; the wall is 30-45 in all three periods.
5. Fixed effects: player-season; clusters = team-season (316 for D, ~316 for F); a game's two sides sit in two clusters, so CIs are approximate.
6. Shift-end endogeneity: last 5 s dropped (primary). S2 (keep them) gives F share 0.559 -> 0.500 -> 0.426 -> 0.371 -> 0.309 -> 0.247 (flatter
   at the end, same wall).

## Does the wall move later in the game? (descriptive preview of part 2)
- Period: no. Wall 30-45 in all three periods; 75-90 s share F 0.262/0.269/0.296 (P1/P2/P3), D 0.200/0.184/0.208.
- Cumulative TOI before the shift (all strengths): <15 min vs 15-30 min. Forwards with 15-30 min already played fall off less
  (share at 75-90 s 0.363 vs 0.264; 90+ 0.300 vs 0.191); defencemen similarly (0.235 vs 0.182; 0.210 vs 0.117). The wall bin is still
  30-45 in both. Warning: players with 15-30 min in the game are the top-line / top-pair players who are better and who are kept on
  in good stretches, so this is selection, not "fatigue gets better". The >=30 min stratum has almost no shifts (F 0 cells, D 171
  cells) and was not fitted; the pre-registered 15/30 cut was too high to split the late game, which is a gap for part 2 (use finer cuts).
- So: nothing in the in-shift curve says the wall comes earlier late in the game; the part-2 question needs its own design.

## 2026-27 so far (same model, 2026-27 alone, B = 200; F 17,239 5v5 minutes in the 0-15 bin, fewer in later bins)
F share 0.537 / 0.569 / 0.502 / 0.386 / 0.343 / 0.286 / 0.195; D 0.727 / 0.577 / 0.496 / 0.350 / 0.279 / 0.203 / 0.151; wall 30-45 for both.
The 2017-26 diff lies inside the 2026-27 CI in every bin except one: 45-60 s, forwards (both share and xGA/60, 2026-27 a bit steeper)
and 0-15 s xGA/60 for defencemen. Weak evidence of "the same curve" (n small, 169 games lack shift charts).

## Individual walls
Players with >= 600 min of fly-start 5v5 at 15-45 s and at >= 45 s: 139 forwards, 146 defencemen. Raw CF-share late (>= 45 s) minus early
(15-45 s): mean -0.066 F, -0.182 D (raw, includes the selection above). SD across players 0.036 F / 0.038 D vs 0.015 / 0.013 expected
from noise alone; implied real spread SD about 0.032 F / 0.036 D; odd-season vs even-season correlation 0.61 F / 0.62 D (pre-registered
bar 0.3). So individuals do differ in how much they fade, and it persists. No names or individual walls published here; per-player
walls (bin of first reliable drop) are not estimable at this n, only the size of the late-minus-early gap.

## Caveats
- Not causal (pinned-in-zone and puck-possession change timing; see short answer). Late-shift exposure is small (F 90+ is 133 h, but still
  thousands of events; CIs reflect that).
- Not yet blind-audited. xG model is the project's, 2017-18 in-sample. 226 games without a shift chart (mostly 2026-27).
- Event-to-second mapping and 5v5 mask follow `build_onice.py`; shift merging gap 0; start type from faceoff times (a faceoff with a
  later line change counts as fly). Opposing-age control uses 3 coarse levels.
- Bootstrap B = 200 (strata 100), percentile CIs; warm-started 5 sweeps.
- Synthetic check passed after enlarging the synthetic exposure (the first version was under-powered: 5.5% error, noise); planted 0.8 recovered
  0.797, no-effect case gave no wall.
- Deviations: cumulative-TOI >=30 min stratum not fitted (no data); analysis run in two parts (resume after a crash on that empty stratum;
  cached variants reused with the same seed).

## Content angle (LinkedIn data card)
"Hockey's 45-second rule: what happens to a skater's expected-goals share as the shift goes on." Line chart, x = seconds into shift
(0-15, 15-30, 30-45, 45-60, 60-75, 75-90, 90+), y = share of expected goals while on the ice, 5-on-5, fly-start shifts, 2017-26, ~11,300 games:
- Forwards: 0.528, 0.566, 0.501, 0.412, 0.343, 0.275, 0.203
- Defencemen: 0.710, 0.574, 0.496, 0.361, 0.263, 0.194, 0.135
Caption line: "Best at 15-30 s, even by 30-45 s, then the other side takes over. n = about 50,000 player-hours." Mention it describes who is on the
ice at that shift age, not a fatigue measurement.

## Model use
Honestly: a pregame or box-score model gets nothing from this directly; it is a within-game, on-ice pattern. Possible use is only a
live feature ("this line has been out N seconds") for live projections or live shot/xG context, where the curve gives an expected shift-age
multiplier on opposing attempt rates (about x1.4 at 45-60 s vs 15-30 s for CA per 60). It would need its own forward test, and the causal
caveat means it should be read as a context flag, not as a fatigue effect. No live change proposed or made.
