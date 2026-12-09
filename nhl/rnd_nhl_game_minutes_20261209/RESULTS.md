# Do NHL skaters fade as their minutes pile up inside one game? (R&D 2026-12-09, part 2 of "peak and fall off") — results

Research only, descriptive. Nothing in a model, rule, page, grading or box file changed. Pre-registration `PREREG.md`
(sha256 in `PREREG.sha256`), committed before `analyze.py` existed (commit "PREREG (before any outcome read)"). Code: `build.py`
(cells, adapted from part 1), `analyze.py` (Poisson fixed-effects fits + team-season cluster bootstrap), `merge.py`.
Outputs `out/analyze.txt`, `out/results.json`. NOT yet blind-audited (the main session runs that). Part 1 (inside a shift) is also
not audited, so nothing here leans on its numbers; only its build/on-ice code is reused.

## Short answer for the owner

**No. A skater's on-ice 5v5 play does not get worse as his minutes in that game pile up, once you compare each player with
himself and hold period, score, how the shift started and seconds into the shift fixed.**

- **Defencemen:** share of expected goals (xG share) is flat from minute 5 to past minute 25: 52.3% in minutes 5-10, 52.4% at 15-20,
  52.7% at 20-25 (+0.4 points, CI -0.4 to +1.1). The 25+ bin is thin (4,673 person-minutes) and also shows no drop (53.5%, +1.1 points, CI -1.9 to +3.9).
  Chances *against* per 60 actually fall: 1.98 (5-10) to 1.89 (15-20) to 1.75 (20-25), but chances *for* fall by about the same
  amount (2.17 to 2.08 to 1.95), so the share does not move. The ice is quieter both ways late in a long night, not tilted against
  the tired player.
- **Heavy-minute defencemen** (games with 25+ minutes vs the same man's lighter games): third period xG share 52.6% vs 51.5% in
  the first period, +1.1 points [+0.05, +1.95], versus +0.05 in his lighter games. The heavy-game players get *better* in period 3,
  not worse (246 D, 974 player-seasons; games without OT: +1.2 [+0.2, +2.4]).
- **Forwards:** flat through minute 20 (50.7% at 5-10, 50.2% at 15-20). One reading is different: forwards at 20-25 minutes
  (only 11,532 person-minutes) are 48.2%, -2.5 points [-4.5, -1.0] versus minute 5-10. By the rule I wrote down this is **not a fade**
  (the next bin, 25+, has 57 minutes and cannot be read), and the direct test in heavy games (forwards with 20+ minutes, third period
  vs first period, 423 forwards) shows -0.4 points [-1.3, +0.3] with its CI centred near zero. One bin out of 20 read; treat as a lead, not a finding.
- **Second night of a back-to-back:** no late fade either. The b2b penalty is at the start (defencemen -1.7 points in minutes 0-5
  vs -0.6 on rested nights), then they recover to rested levels by minutes 15-20. Heavy-minute D on the second night show no gain
  in period 3 (-0.1 points P3 vs P1, CI -2.1 to +1.7), unlike rested nights (+1.2), but the difference (-2.6, CI -5.2 to +0.1) is not reliable.
- **Overtime:** the players who already played the most skate the most in OT. Defencemen with 25+ regulation minutes played in OT 87.6%
  of the time for 1.38 minutes on average; defencemen under 15 minutes played in OT 8.0% for 0.07 minutes.
- **2026-27 so far:** same picture as 2017-26 (no 2026-27 interval excludes the 2017-26 estimate by bin, with the exceptions listed under Q5);
  samples are small.

## Setup (what was done; full rules in PREREG.md)

- Data: shift charts + play-by-play + walk-forward xG (shots.pkl), regular seasons 2017-18 to 2026-27 through the games cached 2026-12-09.
  11,546 games with shots rows; 11,320 usable (226 dropped for no shift chart: 57 from 2024-25 and 169 from 2026-27, per `out/build.txt`).
  293.4M 5v5 person-seconds (periods 1-3; last 5 s of every shift dropped; empty-net time excluded by the 5v5 rule). Skaters only.
- Cumulative TOI = his all-strength on-ice time in periods 1-3 before the current shift started. Bins 0-5, 5-10, 10-15, 15-20, 20-25, 25+.
- Model: Poisson with exposure, player-season fixed effect, plus period, score state (5), start type x zone (8), seconds into shift (7 bins), fitted
  by IPF; standardised rates by cumulative bin. Reference bin 5-10 min. CIs: team-season cluster bootstrap (200 draws main, 100 strata,
  same draws for paired fits), seed 1.
- Second night of a b2b = the team's previous game in the data was the day before (3,592 of 22,640 team-games, 15.9%).
- Synthetic check before the run (`out/synth.txt`): planted 10% xGA rise / xGF drop beyond 20 minutes with period/score confounding is recovered
  (xGF 0.902 vs 0.900, xGA 1.117 vs 1.111); the raw unadjusted ratio was 1.29, so the controls matter; no-effect case reports no fade. PASS.
- **Run history, disclosed:** the first full F run printed NaN intervals for the sparsest bins (a 0/0 in `std_rates` when a bin has a handful of
  minutes). I fixed `std_rates` (product of non-focus effects instead of dividing by the focus effect; identical wherever it was defined) and added
  nan-aware percentiles, then re-ran D and F from scratch with the final code. D was identical to the first run; F's defined numbers were identical.
  The first-run outputs are kept in `out/first_run/`.

## Q1: the cumulative-minutes curve (main fit, F and D, 2017-26)

Share = on-ice xGF/(xGF+xGA). Difference from the 5-10 bin, 95% CI.

| Group | Metric | 0-5 | 5-10 (ref) | 10-15 | 15-20 | 20-25 | 25+ |
|---|---|---|---|---|---|---|---|
| D | exposure (person-min) | 585,538 | 515,399 | 459,289 | 313,282 | 88,379 | 4,673 |
| D | xG share | 51.5% | 52.3% | 52.5% | 52.4% | 52.7% | 53.5% |
| D | share diff (pts) | -0.8 (-1.3, -0.3)* | 0 | +0.2 (-0.2, +0.6) | +0.1 (-0.4, +0.6) | +0.4 (-0.4, +1.1) | +1.1 (-1.9, +3.9) |
| D | xGA/60 | 2.028 | 1.981 | 1.932 | 1.887 | 1.748 | 1.571 |
| D | xGA/60 vs ref | +2.3% | 0 | -2.5% | -4.8% | -11.8% | -20.7% |
| D | xGF/60 vs ref | -0.7% | 0 | -1.8% | -4.5% | -10.4% | -17.0% |
| F | exposure (person-min) | 1,114,791 | 932,299 | 659,152 | 205,510 | 11,532 | 57 |
| F | xG share | 51.0% | 50.7% | 50.4% | 50.2% | 48.2% | 59.3% (57 min) |
| F | share diff (pts) | +0.3 (-0.1, +0.6) | 0 | -0.3 (-0.7, -0.0)* | -0.5 (-1.1, +0.1) | **-2.5 (-4.5, -1.0)*** | +8.6 (-19.2, +24.8) |
| F | xGA/60 vs ref | +0.3% | 0 | -1.1% | -6.0% | -9.9% | -40.6% |
| F | xGF/60 vs ref | +1.3% | 0 | -2.5% | -8.0% | -18.6% | -15.8% |

(* = reliably different from the reference; the 0-5 bin is lower in several fits because the opening shifts of a game are partly faceoff-driven.)
Share diffs in `out/analyze.txt` are shown as fractions (0.01 = 1 point).

- Fade verdict by the pre-registered rule: **D: none. F: none** (the only bin that is reliably worse and material is F 20-25, and its next bin, 25+,
  has 57 person-minutes and a point estimate that is not worse, so the rule's "next bin also worse" condition fails and cannot be tested).
- Chances for and against both fall by 10-20% in the late bins for both groups. This is the same player, same period, score and shift age, so
  it is not the usual "late periods are quieter" effect. Whether it is pace, who the opponent has on, or shift deployment is not identified here.
- Sensitivities (all in `out/analyze.txt`):
  - S1 fly-start shifts only: D no fade (20-25: -0.4 pts, CI -1.0 to +0.6); F 20-25 -3.8 [-6.3, -2.0].
  - S2 periods 1-2 only: nothing reaches 15+ minutes for F (951 min at 15-20, none at 20+) and D has 16,553 min at 15-20 and 41 at 20-25: cannot test.
    Cumulative minutes past 20 only happen in period 3. This is why the per-period curves matter: inside period 3 alone (same period, same
    score and zone controls) D 20-25 is +0.2 (-1.4, +1.4), 25+ +0.8 (-2.8, +3.8); F 20-25 is -3.3 [-5.5, -1.3].
  - S3 score within +-1: D flat (20-25 +0.4 [-0.5, +1.3]); F 20-25 -1.6 [-3.9, +0.4], smaller and the CI includes zero.
  - S4 same players at both ends: D (319 player-seasons with 100+ person-min at 20+ min) xG share 52.5 (5-10) -> 53.8 (15-20) -> 54.4 (20-25), no fade; F cannot be run
    (3 player-seasons qualify).
  - S5 player-season effect only (no other controls): D 52.0 -> 53.1 (20-25); F 50.5 -> 49.9 (20-25). The controls move little.
  - Per-period (inside period 3, the only period with the late bins): same pattern as the main fit.
  - Reading the F 20-25 signal: it appears in S1, S3 (weaker), period 3 alone and the main fit, is driven by xGF falling (-18.6%) more than xGA (-9.9%),
    sits on 11.5k person-minutes (about 192 person-hours of 5v5), and is not backed by the heavy-game test (Q2). One bin of 20 read, no multiplicity
    correction: weak evidence.

## Q2: heavy-minute games (D with 25+, F with 20+ all-strength minutes) vs the same player's lighter games

Player-seasons with both kinds of game: D 974 (246 players), F 1,845 (423 players). xG share, standardised; the difference-in-differences
(DiD) is (P3 minus P1 in heavy games) minus (P3 minus P1 in light games).

| Group | heavy P1 | heavy P3 | P3-P1 heavy (pts) | P3-P1 light (pts) | DiD (pts) | xGA/60 DiD ratio |
|---|---|---|---|---|---|---|
| D, all games | 51.5% | 52.6% | +1.1 [+0.05, +1.95] | +0.05 [-0.5, +0.5] | **+1.0 [+0.04, +1.95]** | 0.972 [0.953, 0.994] |
| D, games without OT | 51.7% | 52.8% | +1.0 [+0.2, +2.2] | -0.2 [-0.8, +0.4] | +1.2 [+0.2, +2.4] | 0.971 [0.945, 0.996] |
| F, all games | 52.7% | 52.4% | -0.3 [-1.2, +0.5] | +0.1 [-0.4, +0.6] | -0.4 [-1.3, +0.3] | 1.014 [0.994, 1.037] |
| F, games without OT | 52.4% | 52.4% | -0.0 [-1.0, +1.1] | +0.3 [-0.4, +1.0] | -0.3 [-1.4, +0.7] | 1.014 [0.985, 1.046] |

Heavy-minute defencemen do not fade in period 3; they are slightly better than their own first period (the interval barely clears zero; read as "no fade",
not "heavy minutes help"). Heavy games are partly close games, teammates in the box and OT (associations, not causes). Forwards with 20+ minutes: no change.

## Q3: second night of a back-to-back

b2b share of team-games 15.9%. Difference-of-differences = (b2b minus rested) of (bin minus the 5-10 reference); paired draws (B=100). Starred = CI excludes 0.

| Group | 0-5 | 10-15 | 15-20 | 20-25 | 25+ |
|---|---|---|---|---|---|
| D xG share (pts) | -1.1* [-2, -0.0] | +1.1* [+0.0, +2] | +2.0* [+1, +3] | +0.9 [-1, +3] | +0.9 [-6, +8] |
| D xGA/60 (rel.) | +4.8%* | -2.7%* | -4.0%* | -3.2% | -0.7% |
| F xG share (pts) | -0.5 [-2, +0.0] | +1.2* [+0.0, +2] | +1.5* [+0.0, +3] | +0.8 [-3, +5] | +18 [-62, +49] |

- b2b second-night curves have no late decline for D (xG share 48.7 / 50.4 / 51.5 / 52.2 / 51.6 / 52.2 from 0-5 up to 25+) or F (48.7 / 48.9 / 49.5 / 49.6 / 47.0).
  The cost of the second night shows at the start of the game (D 0-5 min, xGA/60 +6.3% vs the 5-10 level), which matches the b2b "how" study's
  "lower in every period, no late fade".
- Heavy-minute fit, P3 minus P1 xG share, difference-in-differences: D b2b -1.2 [-3.6, +1.5] (446 player-seasons) vs rested +1.4 [+0.5, +2.5];
  b2b minus rested = -2.6 [-5.2, +0.1]. F b2b +0.7 [-1.7, +2.9] vs rested -0.7 [-1.8, +0.1]; b2b minus rested = +1.4 [-0.9, +3.8].
  Neither is reliably different from zero. "Differs" (pre-registered: CI excludes 0) = **no** for heavy-game DiD; the bin-level D 15-20 difference
  goes the opposite way from a fatigue story (second-night D catch up).

## Q4: overtime exposure (descriptive; 2,520 OT games, 90,700 skater-games)

| Position | regulation TOI bin | skater-games | mean regulation min | mean OT min | share who played OT | share of the position's OT ice time |
|---|---|---|---|---|---|---|
| D | <15 | 5,798 | 12.2 | 0.07 | 8.0% | 2.4% |
| D | 15-20 | 10,074 | 17.7 | 0.32 | 30.2% | 18.6% |
| D | 20-25 | 12,035 | 22.3 | 0.85 | 64.4% | 58.4% |
| D | 25+ | 2,616 | 26.5 | 1.38 | 87.6% | 20.6% |
| F | <15 | 28,563 | 11.4 | 0.16 | 17.6% | 13.8% |
| F | 15-20 | 25,553 | 17.3 | 0.79 | 66.7% | 62.2% |
| F | 20-25 | 5,946 | 21.4 | 1.27 | 89.0% | 23.4% |
| F | 25+ | 115 | 25.8 | 1.59 | 97.4% | 0.6% |

Coaches lean on the heavy-minute players in OT (OT seconds per regulation minute rise with regulation TOI). Within one player-season, a night with
more regulation minutes than his own average predicts almost nothing about his OT minutes (correlation +0.05 for both F and D). No OT outcomes tested (3v3).

## Q5: 2026-27 so far

- D: curve inside the 2017-26 estimate in every bin for xG share; xGA/60 at 0-5 min is outside (2026-27: -3.5% vs the 5-10 bin, 2017-26: +2.3%).
  20-25 xG share +1.0 [-3, +7] (2,354 min). Heavy-game DiD +1.7 [-4.0, +8.6] (52 players). No fade.
- F: curve inside the 2017-26 estimate in bins 0-5 to 20-25 (20-25 xG share -3.4 [-18, +8], 306 min, consistent with both "no effect" and the 2017-26 -2.5);
  the 25+ bin has 2 minutes. Heavy-game DiD **-5.4 [-10.6, +0.1]** with xGA/60 ratio 1.150 [1.018, 1.325] (121 forwards, early-season, one
  season alone). This is the only reliably adverse 2026-27 reading; it is not backed by 2017-26 (-0.4 [-1.3, +0.3] on 423 forwards) and is one of many
  small-sample readings: watch, do not act.

## Caveats

- Cumulative minutes past 20 occur only in period 3 and mostly in heavy-minute players' games; the fixed effect compares a player with himself, but the
  *games* in which he reaches those minutes (close games, special teams, OT) are not random. Score state is controlled; game closeness otherwise is not.
- 5v5 only. Special-teams minutes count toward cumulative TOI (all strengths) but outcomes are 5v5.
- Chances for AND against fall together with cumulative minutes (-10% to -20%). I did not decompose why (pace, deployment, opponent lines).
- xG is a walk-forward model (2017-18 in-sample); b2b flag misclassifies games whose previous game was dropped (226 games, 1.9%).
- 25+ minute bins have few minutes for D (4,673) and almost none for F (57); the F 20-25 bin has 11,532. No multiplicity correction (2 groups x 2 metrics x
  5 bins read for the fade, plus several heavy-game tests); a lone interval is weak evidence.
- Opponent-age control from part 1 was dropped; individual-player fades were not studied (this study is group level).
- Not yet blind-audited.

## Model use

- **Pregame:** none. Nothing here changes a projection: heavy minutes do not lower on-ice results inside a game, so there is no "expected minutes
  hurt performance" adjustment to make. Pregame prop models already use minutes (TOI) and the workload study found no shot decline from heavy minutes.
- **Live:** none validated. The only observed structure is that both teams' chances per 60 fall 10-20% when the on-ice player is already past 20 cumulative
  minutes; that is a descriptive pace effect, not tested as a predictor and not an edge. The one adverse reading (forwards 20-25 min, -2.5 share points) is
  not strong enough to use. No change to any live or pregame model.

## Content angle (one LinkedIn data card)

**"Do NHL defencemen run out of gas in a 25-minute night?"** Across 10 seasons (11,320 games), the same defencemen in games where they played 25+ minutes
were 51.5% on expected-goal share in the first period and 52.6% in the third: +1.1 points [+0.05, +1.95], against +0.05 in their lighter games (246 D, 974
player-seasons). Backing number: defencemen's xG share is 52.3% in minutes 5-10 of a game and 52.7% in minutes 20-25 (88,379 person-minutes at 20-25).
The honest twist: forwards at 20-25 minutes dip 2.5 points (11,532 person-minutes), and it does not hold up in the heavy-game test. First-person framing for the
caption: "I expected a wall; the data gave me a flat line, and I'm showing the one place it dips."
