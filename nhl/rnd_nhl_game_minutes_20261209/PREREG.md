# Do NHL skaters fade as their minutes pile up inside ONE game? (R&D 2026-12-09, part 2 of "peak and fall off") — pre-registration

Research only, descriptive. No model, rule, grading, page or box change. Written and committed before `build.py` / `analyze.py`
exist and before any outcome of this study is read. Part 1 (inside a shift, branch rnd-nhl-shift-wall-20261209) is NOT audited yet;
its code is reused (copied/imported), its numbers are not quoted as fact. Part 3 (workload across a season, audited) and the
b2b "how" study are context only.

## Question
At 5v5, does a skater's on-ice xG share (xGF/(xGF+xGA)) and xGA per 60 get worse as his cumulative ice time in that game rises,
separately from period, score state, how the shift started, and seconds into the shift?

## Data (read only)
Same as part 1: shift charts `nhl/cache_shiftcharts/<season>/<gid>.json.gz` (typeCode 517, HTML fallback as `build_onice.py`),
pbp caches, regular season 2017-18..2026-27 through the games cached 2026-12-09, walk-forward xG in
`research/rnd_nhl_b2b_how_20261209/cache/shots.pkl` scaled per season (goals = xG on unblocked non-empty-net attempts).
Games with no shifts / pbp, or whose attempts do not line up 1:1 with shots.pkl, are dropped and counted.
5v5 = both sides exactly 5 skaters + 1 goalie on ice by shift chart AND official strength 1551 for events; so empty-net time
(goalie off) is excluded by construction. Event at game second T credited to second T-1. Periods 1-3 only for outcomes (OT is 3v3).
Shifts of one player with next.start <= prev.end in the same period are merged. Skaters only; F = C/L/R, D = D.

## Unit
Person-seconds. For each, cum = the player's all-strength on-ice seconds in periods 1-3 BEFORE the start of his current merged
shift (so it is fixed within a shift), in minutes. Bins: **0-5, 5-10, 10-15, 15-20, 20-25, 25+**. Also: seconds into the shift
(age bins 0-15,15-30,30-45,45-60,60-75,75-90,90+ as part 1; the last 5 s of every shift dropped as part 1's primary, shifts end
on whistles/changes), start type x zone = 8 levels (faceoff or on-the-fly; zone O/N/D/unknown relative to the player's team, as
part 1: faceoff zone for faceoff starts, latest zoned pbp event within 10 s otherwise; period start = faceoff), score state
(team lead <=-2,-1,0,+1,>=+2), period (1,2,3). Opponent-age control of part 1 is dropped (cell size; part 1 reports its effect).
Per game and team: second night of a back-to-back = the team's previous game in the data was played the calendar day before
(game date from the pbp file). Games whose previous game was dropped are classed as not-b2b (small known misclassification, counted).

## Model (one per position group x outcome)
Poisson log-linear with exposure, fitted by weighted iterative proportional fitting (exact MLE), as part 1:
log E[y] = log(exposure) + a(player-season) + b(cum bin) + c(age bin) + d(start x zone) + e(score) + f(period).
Player-season fixed effect = each player against his own minutes (trap: stars play more AND are better). Standardised bin rate =
3600 * b_k * exposure-weighted mean of exp(other effects). Reference bin = **5-10 min** (past the opening shifts, same for every
player); 0-5 is reported but is not the baseline. CIs: team-season cluster bootstrap (cluster = the player's team-season),
B = 200 for main fits, 100 for strata, warm-started 5 sweeps, percentile 95%. Seed 1.
Outcomes: xGF, xGA (primary); CF, CA (secondary, main fit only).

## Question 1 (primary): the cumulative-minutes curve
Main fit = all 5v5 person-seconds of periods 1-3, both start types, tail dropped, F and D separately, 2017-18..2026-27 pooled.
Reported per bin: xG share, xGA/60, xGF/60 with differences from the 5-10 bin and CIs, exposure minutes.
- **Reliably worse** = 95% CI of (bin - reference) excludes 0 in the bad direction (lower share, higher xGA/60).
- **Material** = xG share at least 1.0 point lower, or xGA/60 at least 5% higher, than the reference.
- **Fade (a within-game wall)** for a position group = the first bin from 15-20 onward that is reliably worse AND material on xG share
  or xGA/60 AND whose next bin's point estimate is also worse than reference (or it is the last bin). No bin meeting this = no fade.
  Bins with < 1,000 exposure minutes are shown but cannot define a fade.
- Robustness (a fade is "robust" only if the same bin or a neighbour passes in S1 and S2): S1 fly-start shifts only; S2 periods 1-2
  only (drops period-3 desperation and bench shortening); S3 score within +-1 only (drops blowout seconds); S4 only player-seasons
  with >= 100 person-minutes in the 20+ bins (same players at both ends); S5 player-season effect only (shows what controls do).
  Disagreement is reported, not resolved.
- Selection traps and handling: stars play more and are better -> player-season fixed effect. Trailing teams push late / leading teams
  shorten the bench -> score state factor, S2 (no period 3), S3. Period 3 mechanics -> period factor, S2, and the per-period curves
  (cum bins fitted inside each period). Empty-net excluded by the 5v5 rule. Reverse causation (a tired-looking player is pinned in
  his zone, shift stays long) -> start zone + age + S1 fly-only + tail drop.
- No multiplicity correction: 2 groups x 2 metrics x 5 bins are read, so a lone reliable bin is weak evidence and said so.

## Question 2: heavy-minute games, 3rd vs 1st period
Heavy game = the player's all-strength game TOI (incl. any OT) >= **25 min for D, >= 20 min for F**; light = every other game of the
same player-season. Poisson fit with factors player-season, shift age, start x zone, score, and one combined factor heavy x period (6
levels). Reported: standardised xG share and xGA/60 for (heavy, P1), (heavy, P3), (light, P1), (light, P3); the difference-in-differences
(P3 - P1 in heavy games) - (P3 - P1 in light games) with the cluster CI. Sensitivity: games that did not go to OT only (OT inflates TOI).
Caveat fixed now: heavy games are partly close games / teammates in the box / OT, so this is association, not cause. Only player-seasons
with both heavy and light exposure inform the contrast (the fixed effect), and the count of such players is reported.
"Material" as above (share 1.0 pt; xGA/60 5%).

## Question 3: second night of a back-to-back
Q1 main fit and the Q2 heavy fit repeated within team-games that are second night of a b2b (b2b = 1) and within all other team-games (0).
Reported: both curves and the b2b-minus-rest difference of the (bin - reference) contrasts, bootstrap CI from paired resamples
(same clusters drawn for both fits), B = 100. Part 3 found fewer shots on the second night; here the question is whether the
within-game curve is steeper then. "Differs" = CI of the difference-of-differences excludes 0.

## Question 4: overtime exposure (descriptive, no test)
Regular-season games that went to OT (period 4 shifts). For each skater-game with shifts in OT: regulation TOI (periods 1-3, all
strengths) in fixed bins (<15, 15-20, 20-25, 25+ minutes; same for F and D, written in analyze.py), OT TOI, OT shifts, share of the
team's OT skater-seconds. Table by position: n skater-games, mean OT TOI, mean OT shifts, share of OT ice time held by each bin, and
the share of all D with 25+ regulation minutes who played in OT at all. No outcomes tested.

## Question 5: 2026-27 so far
Q1 and Q2 on 2026-27 games only (B = 200). "Same pattern" = no bin's 2026-27 CI excludes the 2017-26 point estimate (weak evidence,
few games); also state whether the fade verdict agrees.

## Synthetic check (before the real run)
`analyze.py --synth` plants (a) a 10% xGA rise and 10% xGF drop beyond 20 cumulative minutes, with confounded period/score
(late-cum cells concentrated in period 3 and trailing states), and (b) no effect. The fit must recover the planted ratios within 5%
and report no fade in (b).

## Reporting
RESULTS.md starts with "Short answer for the owner", ends with "model use" (live or pregame, honestly) and "content angle"
(one LinkedIn data card with exact numbers). No edge or profit claims; no "AI". Blind audit is run by the main session.
