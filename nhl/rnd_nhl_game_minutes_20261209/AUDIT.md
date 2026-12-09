# Blind audit: NHL game minutes (R&D 2026-12-09)

Auditor: fresh session, own code under `audit/` (`a_build.py` rebuild from shift charts + pbp + shots.pkl xG, `a_analyze.py` own
IPF Poisson fixed-effects + team-season cluster bootstrap B=40, `a_diag.py` sanity checks). Study files not edited. Outputs: `audit/a_build.out`,
`audit/a_analyze.out`, `audit/a_diag.out`, `audit/a_results_{D,F}.json`. (`cells_audit.pkl`, 570 MB, not committed; rebuild with `a_build.py`, ~3 min.)

## VERDICT: SOUND WITH FIXES

The numbers reproduce exactly and the pre-registration was honoured. The problem is the headline wording: "no fade / flat line" holds only
under the pre-registered control set, and one extra control (clock within the period) moves both D and F to a roughly 1 point decline at 15-25
minutes. The "both teams' chances fall 10-20% late" finding is a period-clock effect, not a cumulative-minutes effect. The wording
must be narrowed before anything is published (lists at the end).

## 1. Their numbers next to mine (point estimates; mine from independent code, same 11,320 games, 293,393,996 person-seconds)

| Quantity | Study | Audit |
|---|---|---|
| Games used / dropped | 11,320 / 226 | 11,320 / 226 |
| 5v5 person-seconds | 293,393,996 | 293,393,996 |
| D xG share by bin 0-5..25+ (main fit) | 51.5 52.3 52.5 52.4 52.7 53.5 | 51.5 52.3 52.5 52.4 52.7 53.5 |
| D exposure min 20-25 / 25+ | 88,379 / 4,673 | 88,379 / 4,673 |
| D xGA/60 vs 5-10 at 20-25 | -11.8% | -11.8% (CI -13.5, -10.1) |
| D 20-25 share diff (CI) | +0.4 (-0.4, +1.1) | +0.39 (-0.2, +1.2) |
| F xG share 5-10 / 15-20 / 20-25 | 50.7 / 50.2 / 48.2 | 50.7 / 50.2 / 48.2 |
| F 20-25 diff (CI) | -2.5 (-4.5, -1.0) | -2.52 (-3.7, -1.3) |
| F exposure min 20-25 / 25+ | 11,532 / 57 | 11,532 / 57 |
| S5 (player-season only) D 20-25 / F 20-25 | 53.1 / 49.9 | 53.1 / 49.9 |
| D heavy P1 / P3 share | 51.5 / 52.6 | 51.5 / 52.6 |
| D P3-P1 heavy | +1.1 (+0.05, +1.95) | +1.07 (+0.10, +2.04) |
| D P3-P1 light | +0.05 | +0.05 |
| D DiD | +1.0 (+0.04, +1.95) | +1.03 (+0.27, +1.97) |
| D DiD, no-OT games | +1.2 (+0.2, +2.4) | +1.23 (-0.18, +2.09; B=20) |
| D xGA/60 DiD ratio | 0.972 (0.953, 0.994) | 0.972 (0.945, 0.992) |
| D heavy sample | 974 player-seasons, 246 players | 974, 246 |
| F heavy P1 / P3 share | 52.7 / 52.4 | 52.7 / 52.4 |
| F DiD | -0.4 (-1.3, +0.3) | -0.39 (-1.20, +0.33) |
| F heavy sample | 1,845 player-seasons, 423 players | 1,845, 423 |

Point estimates agree to the printed digit everywhere I checked (they should, since the build rules are the specification; my code was written
separately from the PREREG text, not from theirs). Intervals differ only by bootstrap noise (B=40 vs 200). Not recomputed by me: Q3 (b2b), Q4 (OT
table), Q5 (2026-27), S1/S2/S3/S4 strata, 2026-27 and the synthetic check. Q2 is the part that carries the card, and it reproduces.

## 2. Pre-registration checks

- `PREREG.sha256` matches `PREREG.md` (f202ec27...06ea1). `git diff 791c5b49 HEAD` shows PREREG.md/PREREG.sha256 unchanged since the first commit.
- Order: PREREG 14:07:27 (791c5b49), then build/analyze/merge code + synth 14:15:39 (416aca04), then results 16:13:39 (9f930703). PREREG precedes everything.
- Fade rule as written: first bin from 15-20 that is reliably worse AND material on share or xGA/60 AND next bin point-worse (or last bin) AND >= 1,000 min.
  Code implements exactly that. F 20-25 is reliably worse and material on share, but 25+ (57 min) has a point estimate of +8.6, so the "next bin also worse" clause
  fails and the code returns no fade. This is a literal application. Note it is a technicality: the next bin is 57 minutes of noise, so the rule is
  uninformative for F rather than exonerating. RESULTS.md says this ("cannot be read"), which is fair. I would not describe F as "no fade" in public.
- Re-run disclosure: honest. `git diff 416aca04 9f930703 -- analyze.py` changes only `std_rates` (0/0 fix), `percentile` -> `nanpercentile`. `diff out/first_run out/` shows D identical
  (only timings differ) and F's numbers identical where first run defined; first run had NaN CIs in S1, per-period fits and one more stratum. Nothing else changed.
  Small side effect they did not flag: with the fix, empty bins in the per-period fits (e.g. P1 fit, cum 10-15 and above) print share 0.000 and are flagged "YES reliably worse"
  (see `analyze_F.txt`, "inside period 1"). Those bins have no exposure and are not used in any claim; cosmetic. Also nanpercentile silently drops NaN bootstrap draws in the
  sparsest bins (F 25+), which can narrow those CIs; the 25+ F bin is not used.
- Multiplicity: PREREG states no correction and RESULTS.md repeats it. Fine.

## 3. Problems found

1. **Period clock is not a control (main issue).** Cumulative minutes above 20 occur only in period 3 and 57-77% of them in its last 5 minutes (D 20+ bins: 57% in
   minute 15-20 of the period; F: 77%). The model has period, score, shift age and start type but not clock within the period, so the late-cum bins absorb the late-period slowdown.
   I added a 5-minute period-clock factor (own fit, `a_analyze.out`):
   - D, xG share vs 5-10 (CI, B=40): 10-15 -0.43 (-0.8, -0.0), 15-20 -0.91 (-1.4, -0.3), 20-25 -1.03 (-1.5, -0.3), 25+ -0.49 (-2.7, +1.9). Under the PREREG rule applied to this spec, D would register a fade at 20-25 (reliably worse, material at >= 1.0, next bin worse).
   - D xGA/60 at 20-25 goes from -11.8% to -0.2%; xGF from -10.4% to -4.2%. The "ice is quieter both ways late in a long night" statement is a clock effect.
   - F: 15-20 -1.22 (-1.8, -0.6), 20-25 -3.42 (-4.7, -2.3).
   - Inside P3 only with the clock: D 15-20 -0.89 (-1.7, +0.1), F 20-25 -4.27 (-5.7, -2.9).
   Neither spec is "the truth": clock control leans on game-to-game variation in the same player's usage (special teams, close games), which is selected. But a flat line is
   not robust, and the data cannot exclude a decline of about 1 point for D. This was not pre-registered, so it is a post-hoc sensitivity, not a replacement result.
2. **Q2 "heavy" is defined by the realised game total** (25/20+ minutes incl. OT), i.e. on information from after the periods being compared. A defenceman who plays well in P3 gets more
   P3 shifts and becomes "heavy"; P3 shifts of heavy games are selected on being in the game. 39% of heavy-D person-time is in OT games (34% for F). Heavy games are also trailing games
   in P3 (mean score state P3 1.90 vs 2.01 for D; 1.74 vs 2.04 for F; score is controlled, but nothing else about game flow). The study labels this "association", correctly, but the
   card's "get better in period 3" reading is not supported. The DiD lower bound is +0.04 (study) / +0.27 (mine) on 974 player-seasons, and it falls to -0.18 in the no-OT sensitivity in my
   B=20 run (study: +0.2). Treat as not distinguishable from zero, one test of several (D/F x all/no-OT x b2b x 2026).
3. **Opening-bin sign differences.** 0-5 bin D share is -0.8 below 5-10 (CI excludes 0) in the main fit, +0.3 higher for F, and flips sign for D when the clock is added (-0.1). The 0-5 reference problem is
   disclosed; they correctly used 5-10 as reference.
4. **Selection into late minutes** (stated by them, confirmed): D 20+ minutes are 100% period 3, F 100% period 3; player-season fixed effect handles stars, not game type. S4 (same players at both ends) is infeasible for F (3 player-seasons), so
   the F 20-25 dip is estimated on 11.5k minutes spread over a different mix of players and games than the 5-10 reference.
5. **TOI / counting checks, all clean.** Shifts are unioned per player-second so overlapping shifts cannot double count; 5v5 mask requires 5 skaters + goalie on each side from the shift chart
   (empty-net seconds drop out; mean 2,909 5v5 s/game; 8.91 person-seconds per 5v5 second after the 5-second tail drop). Games where the shift chart shows 7-10 simultaneous skaters for one team
   (135 of 11,320, 1.2%) are excluded automatically for those seconds. Shootout period ignored, OT in regulation-TOI-free cum bins and only in the heavy definition (OT seconds not used as outcomes). Event at T credited to T-1.
   No leakage found in the walk-forward xG itself (not re-audited; inherits shots.pkl) and the cum variable uses only strictly earlier time. Score uses goals with T <= second.
6. **xG share is a ratio of rates in a log-linear model**; both rates are standardised by the same weights, so fine. Season rescaling of xG to goals is applied to all bins equally.
7. Not verified: per-minute dependence of b2b results (Q3), OT table (Q4), 2026-27 (Q5); small-sample claims there are the study's own and say "watch, do not act".

## 4. Fixes required in RESULTS.md before publication (not applied by me)

- Replace "No. A skater's on-ice 5v5 play does not get worse..." with "Under the controls I set in advance (player, period, score, how the shift started, seconds into shift) there is no decline. With one extra control (clock within the period, added after the fact) both D and F decline about 1 point by minute 15-25."
- Remove "the ice is quieter both ways late in a long night, not tilted against the tired player" or attach it to period clock.
- Remove "get *better* in period 3"; say "no worse in period 3 (+1.1 with an interval that barely clears zero, not robust to excluding OT games)".
- Say that the F "not a fade" call rests on a 57-minute bin; do not describe forwards as clear of a fade.
- Add to Caveats: heavy status is defined by total game minutes (partly OT, partly outcome-linked).

## SAFE to say publicly (LinkedIn data card and one-paragraph comment)

- "10 NHL seasons, 11,320 regular-season games, 293 million player-seconds of 5v5 ice time; I tracked each player's cumulative minutes within a game."
- "Defencemen's expected-goal share by cumulative minutes: 52.3% at minutes 5-10, 52.4% at 15-20, 52.7% at 20-25 (88,379 player-minutes at 20-25), same players compared with themselves, holding period, score, shift start type and shift length fixed." Add "I set those controls before looking."
- "Forwards: 50.7% at 5-10, 50.2% at 15-20, 48.2% at 20-25 (11,532 minutes)." Present as "a dip, small sample."
- "Defencemen in 25+ minute games were at 51.5% in the first period and 52.6% in the third; the same defencemen in lighter games: 51.8% and 51.8%." Presented as a descriptive fact with the sample (246 defencemen, 974 player-seasons) and that games with 25+ minutes are not a random draw.
- "I expected a wall; I did not find a big one in the controls I pre-registered; a small decline of about a point is not ruled out."
- Methods wording: "player compared with himself", "pre-registered before reading results", "audited by recomputing from the raw shift charts".

## NOT SAFE

- "Players do not fade / there is no fatigue effect / minutes don't matter" (not robust to the clock control; about -1 point for D and F is within what the data allow).
- "Defencemen get better in the third period of heavy games" or any "heavy minutes help" reading (selection on total minutes; interval barely clears 0; -0.18 to +2.09 without OT games).
- "The ice gets quieter / chances fall 10-20% late in a long night" as a cumulative-minutes finding (it is the end-of-period clock).
- "Forwards are clear of a fade" or "forwards dip 2.5 points at 20-25 because of fatigue" (57-minute next bin, 11.5k minutes, post-hoc clock-controlled dip is larger, -3.4).
- Anything on b2b, OT, or 2026-27 numbers (not re-verified), anything calling players "tired", any use as a predictor.
- Any betting, edge or profit framing, and any claim beyond "xG share (a model estimate) among player-seconds at 5v5".
