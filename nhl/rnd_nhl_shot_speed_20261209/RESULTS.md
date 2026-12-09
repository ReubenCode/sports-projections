# Does shooting harder beat expected goals? NHL shot speed vs finishing (R&D 2026-12-09): RESULTS

Research only. Nothing ships. Rules: `PREREG.md` (sha256 `89c641f2...`, commit 3e5f7cac, before any EDGE fetch or outcome
link). Code + synthetic check: commits 2cd23828 / 5b9789de. One real run: `out/analyze.txt` (`out/results.json`). One
exploratory follow-up, decided after reading the run: `out/posthoc.txt` (`posthoc.py`), labelled as exploratory wherever it
appears. **Not yet blind-audited.**

## Short answer for the owner
- **Partly, and less than it first looks.** Skaters whose shots are harder on average do score more than xG says in the same
  season. Raw, the link is large: **+0.75 goals per 100 unblocked attempts per 1 SD of average shot speed** [97.5% CI +0.63,
  +0.86]. Most of that is the *kind* of shot they take: slow-shot players are net-front tip, rebound and backhand players,
  and the xG model over-rates those players. After shot-mix controls the link is about a third as big:
  **+0.27 [+0.14, +0.42]**. For a forward with a typical 165 unblocked attempts, that is about **0.45 goals a season per SD**
  (0.7 with the forwards-only fit).
- **Hardest shot (the "max exit velocity" number) does not hold up.** Raw +0.47 [+0.33, +0.59], but after shot-mix
  controls +0.07 [-0.05, +0.19]. Pre-registered verdict: **explained by shot mix.** Hard-shot rate (80+ mph attempts per
  attempt, secondary) is in between: +0.18 [+0.06, +0.32] controlled.
- **Next season:** average shot speed alone predicts next-season finishing **about as well as the player's own past
  finishing** (10.9% vs 9.9% of the variance, out of sample; difference +1.0 pts [-3.1, +5.4], can't tell), and both together
  beat either one (**+5.3 pts [+3.2, +7.7]**, verdict SPEED ADDS). Hardest shot predicts worse than past finishing (-6.0 pts)
  but still adds a little (+1.8 [+0.6, +3.3]).
- **But (exploratory):** the shot mix alone (no speed, no past finishing) predicts next-season finishing better than either:
  **14.7%**. Once mix and past finishing are in, speed adds only **+0.3 to +0.75 pts** (average speed +0.75 [+0.11, +1.47];
  hardest shot and hard-shot rate CIs include 0). So most of what looks like speed is lasting xG error by shooter type, and
  the speed-only part is small.
- **Is finishing a stable trait?** Weak. Year-to-year r of goals-above-xG = **0.29 [0.24, 0.34]** (forwards 0.33, defencemen
  0.08 [-0.02, 0.16], not shown). Within a season (odd vs even games) it is 0.34. Under the pre-registered labels: **weak**, not
  a stable trait.
- **Is shot speed stable?** Yes, much more than finishing. Hard-shot rate is the most stable (r **0.85** F / **0.81** D);
  average speed 0.69 F / 0.74 D; hardest shot 0.63 F / 0.70 D. Speed is a real, repeatable player trait. Its link to
  finishing beyond what xG and shot mix already explain is small.

## Data
- Shots: 769,955 attempts in 6,560 regular-season games, 2021-22 .. 2025-26. The walk-forward xG table and the shooter table
  joined row for row with **0 count mismatches and 0 field disagreements** (`out/build.txt`). Shot set (unblocked, non-empty-net,
  no penalty shots, with coordinates): 562,142 attempts, 38,026 goals; xG scaled per season (factors 0.92-0.99).
  Side-of-ice orientation check passed in all 5 seasons (left-shot D on attacker-left 0.72-0.74, right-shot D 0.19-0.22).
- EDGE: 3,187 player-seasons with >= 50 unblocked attempts; all 3,187 returned HTTP 200, 3,186 with both speeds (1 missing).
  Population 3,186 player-seasons, 982 players (2,132 F / 1,054 D seasons). Median unblocked attempts: F 165, D 128.
- Pairs for (b)/(c): 2,139 (s, s+1) pairs, 726 players (1,440 F, 699 D pairs).
- 2026-27 is not used.

## Key numbers
Slopes are goals above xG per 100 unblocked attempts per +1 SD of speed (within season x position). Decisions use 97.5% CIs
(two co-primary measures); 95% in `out/analyze.txt`.

| Test | Hardest shot (co-primary) | Average speed (co-primary) | Hard-shot rate (secondary) |
|---|---|---|---|
| (a) model A: position + season only | +0.47 [+0.33, +0.59] | +0.75 [+0.63, +0.86] | +0.58 [+0.48, +0.67] |
| (a) model B: + mix xG already covers | +0.05 [-0.07, +0.18] | +0.29 [+0.16, +0.43] | +0.18 [+0.05, +0.31] |
| (a) model C: + off-wing/center (not in xG) | +0.07 [-0.05, +0.19] | +0.27 [+0.14, +0.42] | +0.18 [+0.06, +0.32] |
| (a) verdict | **explained by shot mix** | **relates** | (no verdict) |
| (b) R2_oos, speed alone (past finishing alone 9.9%) | 3.9% | 10.9% | 6.7% |
| (b) d1 = speed minus past finishing | -6.0 [-10.5, -1.8] | +1.0 [-3.1, +5.4] | -3.2 [-7.7, +1.2] |
| (b) d2 = adding speed to past finishing | +1.8 [+0.6, +3.3] | +5.3 [+3.2, +7.7] | +3.0 [+1.3, +4.8] |
| (b) verdict | **prior finishing better; speed adds** | **speed adds** | (no verdict) |
| (b, exploratory) speed adds over mix + past finishing (95%) | +0.3 [-0.3, +0.9] | +0.75 [+0.11, +1.47] | +0.5 [-0.1, +1.2] |
| (c) year-to-year r, F | 0.63 [0.59, 0.67] moderately stable | 0.69 [0.65, 0.73] moderately stable | 0.85 [0.82, 0.88] stable |
| (c) year-to-year r, D | 0.70 [0.65, 0.75] stable | 0.74 [0.69, 0.78] stable | 0.81 [0.77, 0.84] stable |

R2_oos = share of the next season's finishing variance explained, out of sample (leave one season pair out), compared with a
position-only baseline. Finishing is noisy, so the ceiling is low: at typical volumes only about a third of a season's
finishing is signal (split-half reliability 0.34).

### Secondary results (95% CIs, no verdicts)
- **Forwards carry it.** F model C: average speed +0.42 [+0.21, +0.62], hardest +0.09 [-0.05, +0.22]. D model C: average
  +0.20 [+0.07, +0.31], hardest +0.09 [-0.03, +0.21]. D finishing is barely repeatable, so D results are thin.
- **On target vs accuracy.** Harder shooters miss the net more: accuracy -0.34 pts per SD of hardest shot [-0.57, -0.10]
  (model C). Once on net they beat xG-on-target more: M2 hardest +0.63 (A), +0.15 [+0.01, +0.31] (C); average +0.39
  [+0.22, +0.57] (C). That is the trade-off you would expect: hard shots beat goalies more but find the net less.
- **Sensitivities hold.** >= 150 attempts: average speed C +0.39 [+0.19, +0.57], hardest C +0.13 [-0.03, +0.27]. 5v5 only:
  average C +0.23 [+0.12, +0.35], hardest C +0.08 [-0.03, +0.20].
- **What the shot-mix controls pick up** (model C point estimates, per SD of each share): rebound share -0.44, power-play
  share +0.33, tip/deflection share -0.26, off-wing share +0.17, backhand -0.14, distance -0.11. Shooters with lots of
  rebounds, tips and backhands score below what our xG gives them; power-play and off-wing shooters score above it. That is a
  finding about our xG model (it has no pre-shot pass or goalie-position information), not about speed. It matches the goalie
  study's off-wing result.
- **Descriptive quintiles (forwards, average speed, slowest to fastest fifth):** finishing -1.30, -0.60, -0.48, +0.48, +1.22
  goals per 100 attempts above xG; xG per attempt 9.7 -> 7.0; slap share 4% -> 13%; mean distance 24 -> 32 ft. Slow-shot
  forwards take close, high-xG shots and fall short of xG. Fast-shot forwards shoot from farther out and beat it.

## The MLB exit-velocity comparison, honestly
- **Where the analogy holds:** shot speed is a real, repeatable skill, as exit velocity is. Hard-shot rate (r 0.81-0.85) is
  about as steady year to year as the steadiest player measures here, and much steadier than finishing (0.29).
- **Where it breaks:**
  1. **MLB's expected stats already use exit velocity.** xwOBA is built from exit velocity and launch angle, so a hitter does
     not "beat" xwOBA by hitting hard; hitting hard is how he earns a high xwOBA. The NHL xG used here has no speed input
     at all, so the right question is "should speed be an xG input?", not "do hard shooters beat xG?". The answer is: a little
     (average speed), mostly through shot mix.
  2. **Speed here is a season summary, not per shot.** We cannot tell whether a given goal came on a hard shot. So "harder
     shooters finish better" is a statement about shooter types, and the shooter type carries a lot more than speed.
  3. **Shot type and location already explain most of it.** A wrist shot from 30 ft and a slap shot from the point already get
     different xG. The raw speed link mostly comes from which shots a player takes (slow = tips, rebounds, backhands).
  4. **Things xG cannot see that travel with hard shooting.** One-timers off cross-ice passes are hard *and* hard to stop
     because the goalie has to move. Without pass data we cannot separate "hard shot" from "one-timer after a pass". The
     power-play coefficient (+0.33) points in that direction. Screens and traffic are not in the data either.
  5. **Max speed is the weakest measure,** which is the opposite of the usual baseball reading of max exit velocity. A hardest
     shot is one slap shot, and it depends on whether the player takes slap shots at all.
  6. **Measurement drift:** forwards' EDGE average speed jumps in 2024-25 (51.7 -> 56.0 -> 52.1 mph) and the hard-shot rate
     drops (6.9 -> 5.2). Hardest shot drifts down about 3 mph over 5 seasons. Z-scores within season remove level changes,
     but the 2023->24 and 2024->25 pairs mix tracking versions.

## Limits
- 5 seasons, 4 season pairs. Player-bootstrap CIs do not cover season-to-season or tracking-system swings.
- EDGE does not document which attempts its average and band counts include (blocked or not). Hard-shot rate uses play-by-play
  attempts (incl. blocked) as the denominator, so it is a rate, not a clean share.
- Shot-mix controls are season-level shares. They remove mix-level xG error, and they may also remove some of speed's real
  effect (hard shooters take more slap shots). Model A and model C bracket the answer.
- Position is the player's current listed position (landing page), not the position he played each season.
- The exploratory follow-up (mix controls in the next-season test) was chosen after seeing the pre-registered run. Its
  numbers are hypothesis-level.
- The synthetic check's first draw failed must-check 1 (0.35 vs 0.5 planted) because the generator was under half the real
  sample size. Across 12 other seeds that generator was unbiased (mean 0.52). The generator was resized to the real
  structure with the same seed, and all must-checks then passed (`out/synth_first_attempt_FAILED.txt`, `out/synth.txt`).
- Not blind-audited yet. No named players (none are needed for these conclusions).

## Content angle (after the audit; no named players)
- Hook: "Is shot speed hockey's exit velocity?" One number: the fastest-shooting fifth of forwards scored about 1.2 goals per
  100 shots above expected, and the slowest fifth 1.3 below. Then the twist: most of that gap is *where and how* they shoot.
  Net-front tip and rebound players come in under expected goals. Once you account for shot type, speed is worth about
  half a goal a season.
- Second card: "Speed is a skill, finishing barely is." Hard-shot rate repeats year to year at r 0.85; goals above expected
  at 0.29.
- Methods note for the research page: our xG under-rates power-play and off-wing shooters and over-rates rebound and tip
  shooters. That is a known gap (no pass data), and it is stated as such.
- No betting or projection claims. Charts: a quintile line (finishing by speed fifth, raw vs controlled) and a stability
  dot plot. No bar or pie charts.
