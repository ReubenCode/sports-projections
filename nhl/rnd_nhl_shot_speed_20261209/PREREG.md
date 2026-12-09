# Does shooting harder beat expected goals? NHL shot speed vs finishing (R&D 2026-12-09) — pre-registration

Research only, descriptive. No model, rule, page, cron or box change. Written and committed (with `PREREG.sha256`) before
`fetch_edge.py` / `build.py` / `analyze.py` exist, before any EDGE shot-speed value is downloaded for this study, and before any
speed measure is set next to any outcome.

**Prior knowledge, disclosed.** Read: `nhl/rnd_skater_speed_20261202/DATA_CHECK.md` (what NHL EDGE offers; two sample
shot-speed files, one player each); `nhl/rnd_goalie_handedness_20261205/RESULTS.md` (off-wing shots beat xG by ~8%, center
shots ~3% below; goalie hand adds nothing); memory note that prior-season EDGE *skating* speed added nothing to SOG o1.5 and was
weak/unstable for goals. No shot-speed vs finishing number for these data has been seen.

## Question (owner)
Hockey's version of exit velocity: do skaters who shoot harder score more goals than their expected goals (xG) say, and is
that "finishing" a stable trait year to year? Three parts: (a) same-season link, (b) next-season prediction vs the player's own
prior finishing, (c) stability of the speed measures themselves.

**Stated up front:** EDGE shot speed exists only from 2021-22, as one season summary per player (not per shot). That gives 5
complete seasons (2021-22 .. 2025-26) and only 4 season pairs for (b) and (c). Player-bootstrap CIs do not cover
season-to-season swings in the league or in the tracking system. "Can't tell" is a likely and acceptable outcome.

## Data (read only, except the EDGE cache this study builds)
- **Shots + xG.** `research/rnd_nhl_b2b_how_20261209/cache/shots.pkl` in the main checkout (= the 12/8 upset-signals `build.py`
  output, the table the shift-wall study read): every attempt, api-web play-by-play, shootout excluded, **walk-forward xG**
  (season s scored by a fit on 2017..s-1 only; design = distance, log distance, angle, shot type, rebound, rush, strength). It
  has no shooter id, so the shooter, team and normalised coordinates come from
  `nhl/rnd_goalie_handedness_20261205/out/shots.pkl` (same parser plus shooter id and normalised x/y). The two tables are joined
  **row for row within each game** (same parser, same play order) and the join is checked on type, period, shot type, distance
  and goal in every game; a game with any disagreement is dropped and counted. Shooter hand + position:
  `nhl/rnd_goalie_handedness_20261205/cache/handedness.csv` (NHL player landing pages; position as listed now).
- **xG scale.** Per season, xG is scaled so league goals = league xG on the study's shot set (below), as the sibling studies.
- **Shot set (finishing):** unblocked attempts (shot on goal, missed shot, goal), not empty net, not a penalty shot, with
  coordinates and an xG value; all situations (5v5-only is a sensitivity). Regular season. Seasons 2021-22 .. 2025-26.
  2026-27 (partial) is not used.
- **Speed (EDGE).** `https://api-web.nhle.com/v1/edge/skater-shot-speed-detail/{playerId}/{season}/2`, one request per
  qualifying player-season, about 1 request per second, cached under `cache/edge/` (git-ignored), resumable, 404 recorded as
  missing. Fields: `topShotSpeed` (hardest shot, mph), `avgShotSpeed` (mph), shot-attempt counts by band 70-80 / 80-90 /
  90-100 / 100+ mph. Which attempts EDGE averages over (incl. blocked or not) is not documented; noted as a limit.
- **Side of the ice.** Attacker-left = normalised y > 3 ft (the goalie study's orientation, AL = +1, re-checked here on
  defencemen point shots: left-shot D must be on y > 0 at >= 0.6 and right-shot D at <= 0.4 every season, else the off-wing
  control is dropped and the study says so). Off-wing = left shot from attacker-right or right shot from attacker-left; |y| <= 3
  = center.

## Population
Skater (not goalie) player-seasons, 2021-22 .. 2025-26, with **>= 50 unblocked attempts** in the shot set (all situations)
AND an EDGE row with both `topShotSpeed` and `avgShotSpeed` present. Sensitivity: >= 150 attempts. Position group F (C/L/R)
vs D from handedness.csv.

## Outcomes (per player-season)
- **M1 (primary) = finishing = (goals - xG) / unblocked attempts x 100** = goals above expected per 100 unblocked attempts
  (equivalently: unblocked shooting % minus xG per unblocked attempt, in points).
- **M2 (secondary) = shooting % on target minus xG per shot on target** = goals / shots on goal minus xG of shots on goal / shots
  on goal, x 100 (finishing once the puck is on net).
- **M3 (secondary, descriptive) = accuracy** = shots on goal / unblocked attempts x 100.

## Speed measures (season summaries from EDGE)
- **Co-primary 1: hardest shot** (`topShotSpeed`, mph): the max-exit-velocity analogue (capacity).
- **Co-primary 2: average shot speed** (`avgShotSpeed`, mph): the average-exit-velocity analogue.
- **Secondary: hard-shot rate** = EDGE attempts at 80+ mph (80-90 + 90-100 + 100+) / the player's all-situation shot attempts
  (incl. blocked) from the play-by-play x 100.
- For (a) and (b) every speed measure is **z-scored within season x position group** (F vs D), so a slope is "per 1 SD of
  speed among same-position players that season". Hardest shot rises with volume (more shots, higher max), so log(attempts) is a
  control in models B and C.

## Controls ("covered by xG" vs "not")
Per player-season shares over his unblocked attempts, each z-scored within season x position group:
- **Covered by xG (shot-level inputs, included only to catch mix-level miscalibration):** slap-shot share, tip-in+deflected
  share, backhand share, mean shot distance, power-play share, rebound share, rush share; plus log(all attempts).
- **Not covered by xG:** off-wing share (known xG miss, goalie study), center share.
- Model **A** = speed + season x position fixed effects. Model **B** = A + covered controls. Model **C** = B + not-covered
  controls (C is the full model).
Note: speed partly works THROUGH shot type (hard shooters take more slap shots); B/C remove only the part of a mix effect that
xG prices wrongly, so A vs C shows whether any link is speed or shot mix that xG misprices.

## Tests
**(a) Same season.** Weighted least squares on player-seasons, weight = unblocked attempts, outcome M1, per speed measure
separately. Slope = goals above xG per 100 unblocked attempts per +1 SD speed. CI: cluster bootstrap over players (a player's
seasons move together), B = 2,000, seed 1, percentile. Reported for A, B, C; F and D separately (secondary); M2 and M3
(secondary); >= 150 attempts and 5v5-only (sensitivities). Descriptive table: M1, xG per attempt, slap share by within-group
hardest-shot quintile.

**(b) Next season.** Pairs (s, s+1) with the player qualifying in both, s = 2021..2024 (4 pairs). Target = M1 in s+1.
Predictors from season s: **P** = prior finishing = M1_s shrunk to 0 as M1_s x n_s/(n_s + K) (K from the training folds'
within-season odd/even-game split-half reliability: Spearman-Brown r at the mean n, K = mean n x (1 - r)/r; K = 1e9 if r <= 0);
**S** = speed (z); **P+S**. All models also have a position-group dummy; the baseline is intercept + position. Fit by WLS
(weight = attempts in s+1) with **leave-one-pair-out** cross-validation (fit on 3 pairs, predict the 4th).
Out-of-sample skill R2_oos = 1 - sum w (y - yhat)^2 / sum w (y - ybaseline)^2 over all held-out predictions.
Differences d1 = R2_oos(S) - R2_oos(P) and d2 = R2_oos(P+S) - R2_oos(P). CI: bootstrap over players (resample players, redo
the CV including K), B = 2,000, seed 1. Raw (unshrunk) P is reported as a sensitivity.
Context reported with (b): year-to-year weighted correlation of M1 (weight = harmonic mean of the two seasons' attempts) and the
within-season split-half (odd vs even games) Spearman-Brown reliability of M1, by position group.

**(c) Stability of speed.** For each speed measure, pairs (s, s+1) qualifying in both seasons, raw values within position
group: Pearson r (and Spearman), bootstrap over players, B = 2,000, seed 1. Also each season's mean by position (to show any
tracking drift) and the correlation between hardest and average speed.

## Reading rules (fixed now)
Co-primary measures: decisions use **97.5% CIs** (Bonferroni over the 2 co-primary speed measures); 95% CIs are shown too.
Secondary analyses have 95% CIs and no verdict.
- **(a) RELATES** if the 97.5% CI of the slope excludes 0 in model A AND model C with the same sign. **NO MEANINGFUL LINK** if the
  97.5% CIs of A and C both lie inside [-0.3, +0.3] goals per 100 attempts per SD (0.3 = about 5% of the league's ~6.5 goals
  per 100 unblocked attempts, about half a goal over a 150-attempt season). If A relates but C does not: "explained by shot
  mix". Otherwise **CAN'T TELL**.
- **(b) SPEED BEATS PRIOR FINISHING** if the 97.5% CI of d1 lies above 0. **PRIOR FINISHING BETTER** if it lies below 0.
  **SPEED ADDS** if the 97.5% CI of d2 lies above 0. **NO MEANINGFUL GAIN** if the 97.5% CI of d2 lies below +0.005 (half a
  point of explained variance). Otherwise **CAN'T TELL**.
- **(c)** r >= 0.7 with lower 95% bound >= 0.6 = **stable**; point r in [0.4, 0.7) = **moderately stable**; < 0.4 = **unstable**.
- Finishing itself is called **a stable trait** only if its year-to-year r has a lower 95% bound >= 0.3; **weak** if the CI
  excludes 0 but the lower bound is < 0.3; otherwise **not shown**.
- No named players in RESULTS unless the blind audit approves. No "AI"; no betting, edge or profit wording.

## Synthetic check (before the one real run)
`analyze.py --synth` builds fake player-seasons (5 seasons, F/D, attempts and talent drawn from fixed made-up distributions,
goals binomial on xG x talent) with (1) a planted speed effect of +0.5 goals per 100 attempts per SD and stable speed (r 0.8),
and (2) no effect. Must-checks: (1) model A and C slopes within 0.15 of 0.5 and verdict RELATES; (b) d2 > 0. (2) over 20 null
datasets (B = 200 each), the 95% CI of model A covers 0 in >= 17, and no null dataset gives SPEED BEATS PRIOR FINISHING.
If a must-check fails, the code is fixed and the synthetic run repeated before any real outcome is read.

## Blind audit
A fresh agent recomputes the headline (a)-(c) numbers from the primary tables with its own code before any content uses them.
