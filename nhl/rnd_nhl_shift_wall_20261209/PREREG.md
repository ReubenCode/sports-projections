# When do NHL skaters fall off inside a shift? (R&D 2026-12-09, part 1 of "peak and fall off") — pre-registration

Research only, descriptive. No model, rule, Elo parameter, grading, page or box change. Written and committed before
`build.py` / `analyze.py` exist and before any outcome is read. Part #2 (across a season / career) is a separate study;
section E here only previews it, descriptively.

## Question
At 5-on-5, how do a skater's on-ice results change with seconds into his shift (bins 0-15, 15-30, 30-45, 45-60, 60-75,
75-90, 90+), for forwards (C/L/R) and defencemen (D)? Where is the "wall": the first bin whose xG share, or xGA per 60,
is reliably worse than the 15-30 s baseline?

## Data (read only, all on disk)
- Shift charts `nhl/cache_shiftcharts/<season>/<gameId>.json.gz` (typeCode 517; HTML fallback as in `build_onice.py`),
  regular season only (gameId digits 5-6 = `02`), 2017-18 .. 2026-27 through the games cached on 2026-12-09.
- Play-by-play caches (same dirs as `nhl/rnd_linemates_points_20261205/build_onice.py`) for attempts, faceoffs,
  zone codes, goals/score. Games with no shift chart or pbp, or whose attempt rows do not line up one-for-one with
  `research/rnd_nhl_b2b_how_20261209/cache/shots.pkl`, are dropped and counted.
- xG: walk-forward xG already in that shots.pkl (season s scored by a fit on earlier seasons only; 2017-18 in-sample, used
  but flagged), scaled per season so league goals = league xG on unblocked non-empty-net attempts (the b2b study's rule).
  On-ice seconds and attempts come from `build_onice.py` code (imported, not copied): an attempt at game second T is
  credited to the skaters on ice in second T-1.

## Unit and outcomes
- Exposure = person-seconds at 5v5 (both sides exactly 5 skaters + 1 goalie by shift chart) AND, for events, official
  strength 1551. Skaters only. Each second is assigned to the skater's current shift, age = seconds since the (merged)
  shift start (age 0 = first second). Consecutive shift rows of one player with next.start <= prev.end (same period) are
  merged into one shift (chart splits).
- Outcomes per person-second: CF, CA (all attempts, incl. blocked, for/against the skater's team) and xGF, xGA (unblocked
  non-empty-net attempts, scaled xG). Reported: CF/60, CA/60, xGF/60, xGA/60, CF share = CF/(CF+CA), xG share = xGF/(xGF+xGA).

## Model (one model per position group x outcome)
Poisson log-linear, exposure in seconds, fitted by iterative proportional fitting (exact MLE, no regularisation) on cells:
log E[y] = log(exposure) + a(player-season) + b(age bin) + c(start-zone) + d(score state) + e(opponent age) + f(period).
The player-season fixed effect a() is trap 5 (within-player). Standardised bin rate = 3600 * b_k * (exposure-weighted mean of
exp(a + c + d + e + f)) so bins are comparable at the sample's average player/context. Share_k = F_k / (F_k + A_k).
Baseline bin = 15-30 s. The cell key also carries flags used only for strata/sensitivities (long-shift flag, tail flag,
cumulative TOI).

## Traps and how each is handled (fixed now)
1. Reverse causation (pinned players stay out). MAIN TEST = fly-start shifts only (shift start is not at a faceoff time
   of that period; period start counts as a faceoff). Control for the zone where the shift began: start-zone = zone code
   (O/N/D relative to the player's team) of the latest pbp event with a zone at or before the start second within 10 s,
   else U (unknown). Faceoff-start shifts are fitted separately (zone = faceoff zone relative to the player's team).
   Sensitivity S1: only shifts that last >= 90 s in total (the same shifts contribute to every bin, so the bin contrast is
   within-shift and cannot be driven by who survives to a late bin), with the usual controls.
2. Score effects: score state at the second (player's team lead: <=-2, -1, 0, +1, >=+2) enters as a factor.
3. Opponent fatigue: mean shift age of the 5 opposing skaters on the ice at the second, 3 levels (<20, 20-40, >=40 s)
   enters as a factor.
4. Period (1/2/3) enters as a factor (the 2nd-period long change is absorbed in period; also the period-stratified curve in E).
   Overtime is 3v3, so it contributes no 5v5 exposure.
5. Team and season mix: player-season fixed effects; CIs by team-season cluster bootstrap (cluster = the player's
   team-season; a game's two sides sit in two clusters, so CIs are approximate), B = 200 resamples, seed 1, warm-started
   from the full-sample fit (5 IPF sweeps), percentile 95% CIs.
6. Shift-end endogeneity: PRIMARY drops exposure and events in the last 5 seconds of every shift (age >= duration - 5),
   because shifts end on whistles, icing, dump-and-change. Sensitivity S2: keep them.
Other sensitivity S3: no controls other than player-season (shows how much the controls matter).

## Reading rules (fixed now)
- A bin is "reliably worse" than baseline when the bootstrap 95% CI of (metric_k - metric_baseline) excludes 0 in the bad
  direction (lower xG share, or higher xGA/60).
- WALL (per position group, per metric) = the first bin after 15-30 (30-45 onward) that is reliably worse AND whose next
  bin's point estimate is also worse than baseline (or it is the last bin). No wall = no bin meets this.
- A wall is ROBUST only if S1 (long shifts) gives the same bin or a neighbour AND S2 gives the same bin or a neighbour.
  Otherwise labelled "not robust". The faceoff-start curve is reported alongside; disagreement with the fly curve is
  flagged, not resolved.
- 0-15 s vs 15-30 s is reported (the "early" bin) but is not a wall.
- No multiplicity correction; 2 positions x 2 metrics x 5 bins are read, so a lone reliable bin is weak evidence and said so.
- No edge, profit or betting claims; no "AI". Models: Poisson regression + xG model.

## E. Previews of part 2 (descriptive, no pass/fail)
- Period strata (1, 2, 3) and cumulative-TOI strata (player's all-strength TOI before this shift: <15, 15-30, >=30 min;
  fly starts only): refit the xG-share curve per stratum (B = 100 for these). Report whether the wall bin moves. Not a test.
- 2026-27 so far: the same model on 2026-27 games alone (B = 200); compare its curve to 2017-26 by bin. Games are few, so
  "same curve" means "no bin's 2026-27 CI excludes the 2017-26 point estimate"; stated as weak evidence.
- Individual walls: only players with >= 600 min of fly-start 5v5 exposure at age >= 45 s AND >= 600 min at ages 15-45 s
  (pooled across seasons). Statistic: CF share late (>=45 s) minus CF share early (15-45 s), raw counts. Report n players,
  the observed SD, the SD expected from sampling noise alone (Poisson), the implied talent SD, and the odd-season vs
  even-season correlation. No individual walls are published unless that correlation is > 0.3. If fewer than 100
  players qualify, say "not enough data".

## Synthetic sanity check (before the real run)
analyze.py `--synth` plants a known fall-off (rates x0.8 after 60 s) in simulated cells with random player effects and a
confounded start zone; the fit must recover the planted ratio within 5% and report no wall in a no-effect synth.

## Blind audit
Main session runs a fresh agent that recomputes the headline from the shift charts and pbp with its own code.
