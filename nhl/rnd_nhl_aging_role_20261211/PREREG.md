# NHL aging, part 3: is the forwards' per-60 scoring decline ROLE (usage) or skill? (R&D 2026-12-11) — pre-registration

Research only, descriptive. No model, rule, page, cron or box change. Origin: two LinkedIn comments on the aging post (a
sports-economics analyst citing Harstad's "volume is efficiency": a forward who earns more ice time gets harder minutes, so
his per-60 rate can fall while he is no worse a scorer, and his per-game production can even rise) and the cross-audit item
"TOI-role split (top-6 vs bottom-6) to settle 'holds vs a bit worse'".

**Commit order (this study).** The code (`build.py`, `analyze.py`) was committed BEFORE this file, together with its
synthetic check (`out/synth.txt`), the build's count-only checks (`out/build.txt`) and pair counts (`out/counts.txt`). Before
this file was committed, the code was run only on synthetic data (`--synth`), for counts (`build.py` prints games,
minutes, tier counts; `--counts` prints pair counts by role status and reads no scoring outcome) and once as a code-path test
with the scoring replaced by Poisson noise (`--dry`; see "Expected n and power" for the role numbers it necessarily showed). The real analysis
(`analyze.py` with no flag) runs once, after this file and `PREREG.sha256` are committed alone.

## Prior knowledge, disclosed
- 12/9 aging study (`research/rnd_nhl_aging_20261209/`, RESULTS + AUDIT read in full). All situations 2010-26, forwards,
  % of peak, survivors (S): points/60 at 27 = 96, 30 = 86, 33 = 75; TOI/game at 27 = 100, 30 = 95, 33 = 86. 5v5 tier
  (2017-26) forwards: TOI/game S peak 26, first 5% below peak at 31; IMP 25 / 30.
- 12/11 part 2 (`research/rnd_nhl_aging_for_against_20261211/`, RESULTS + AUDIT read): forwards' 5v5 points/60 change from
  24 to 30 (W1) = **-11.5% [-15.6, -6.6]** (S), -17.9% (IMP); linemate-adjusted -11.7%; plus results-based opponent quality
  -11.8%. Survivors' average linemate quality barely moves with age. Chances against ~flat among survivors.
- This study's build checks (counts only), pair counts by role status, the synthetic check (below) and the real ice-time /
  QoC changes printed by the noise code-path test (below) were seen before this file was written. No scoring number of the
  real data (role-split, usage-adjusted or per-game) has been computed or seen.
- What I expect: TOI/game changes little from 24 to 30 among survivors (now seen: -0.7%), so I expect usage to explain
  little of the per-60 decline; I do not know the sign of the season-to-season TOI coefficient, how the role-stable curve
  comes out, or whether per-game scoring falls less than per-60.

## Questions
1. **Role-stable curve (primary).** Among forwards whose role tier did not change between two seasons, how much does 5v5
   points/60 fall from age 24 to 30, compared with all pairs?
2. **Usage adjustment (co-primary).** Regress each pair's change in points/60 on its change in ice time (and, model 2, in a
   TOI-based quality of competition) plus age; how much of the 24-30 decline remains once the next season is put back on the
   previous season's usage?
3. **Per game.** Does per-game 5v5 scoring (rate x 5v5 ice time) fall, hold or rise from 24 to 30?
Forwards (F) are primary; defencemen (D) are a secondary row run the same way (top-4 instead of top-6).

## Data (read only)
- **Tier A (primary), 5v5, regular season 2017-18 .. 2025-26 (9 seasons, 8 pairs).** Every game goes through the 12/11
  part-2 builder's `game()` (imported, not rewritten), which is the 12/9 construction: shift charts
  `nhl/cache_shiftcharts/` (typeCode 517; HTML fallback) + pbp caches via `nhl/rnd_linemates_points_20261205/build_onice.py`;
  5v5 = 5 skaters + 1 goalie per side by shift chart, periods 1-3; 5v5 events need situationCode 1551 and the 5v5 mask at
  second T-1, credited to the skaters on ice at T-1; games without a shift chart or whose attempts do not line up 1:1 with
  `research/rnd_nhl_b2b_how_20261209/cache/shots.pkl` are dropped and counted (the build check reproduces the earlier counts:
  10,995 games, 57 of 2024-25 dropped, the same 5v5 minutes per season, and all 8,321 player-seasons equal to the part-2
  cache to 0.000 in TOI, 5v5 TOI, GP and 5v5 points; `out/build.txt`). Age on Feb 1 and position from `~/sql_practice/nhl/nhl_skaters.csv`. 2026-27 not used.
- **Tier B (secondary), all situations, 2010-11 .. 2025-26** from `~/sql_practice/nhl/nhl_skaters.csv` (NHL stats API season
  totals; traded players' seasons are combined there).

## Definitions (fixed now)
- **Role tier (Tier A, primary).** For each (season, team), skaters of a position group with >= 20 GP for that team are ranked
  by all-strength TOI per game with that team (shift charts, periods 1-4). Forwards ranked 1-6 = **top** (top-6), others =
  **bottom**; defencemen 1-4 = top (top-4), others bottom. A player's season tier = his tier on his **primary team** (most GP that
  season; ties: more minutes, then lower team id). No tier ("none") if he has < 20 GP with his primary team.
  Sensitivity `tier5`: the same ranking by 5v5 TOI per game.
- **Role tier (Tier B).** Same rule by the season file's TOI per game, ranked among single-team seasons with >= 20 GP; a
  multi-team season has no tier (traded players are not in their teams' rankings: a stated limit).
- **Role-stable pair** = a survivor pair with a defined tier in both seasons and the SAME tier (top -> top or bottom ->
  bottom). Pairs with "none" in either season are excluded from the stable set (counted) but stay in "all pairs".
- **Usage measures (Tier A).** TOI/game = all-strength TOI per game relative to the season's league average of the position
  group. **QoC_TOI** = mean over every opponent faced at 5v5, weighted by shared 5v5 seconds, of the opponent's season
  all-strength TOI per game relative to his own position group's league average (a TOI-based quality-of-competition, the
  common "opponents' TOI" measure; no results enter it).
- **Metrics (ratio to the season's league rate for the position group, as 12/9):** 5v5 points/60 (G + A1 + A2; primary),
  5v5 points/game, 5v5 TOI/game, TOI/game (all strengths), QoC_TOI. Tier B: points/60, points/game, TOI/game (all situations).
- Qualifying season: >= 250 5v5 minutes (Tier A); >= 20 GP and >= 250 minutes (Tier B). Every metric of this study uses the
  SAME pairs and the SAME weights (harmonic mean of the two seasons' 5v5 minutes; Tier B all-situation minutes), so per-game,
  per-60 and TOI changes are read on one population.

## Method (12/9 + 12/11 code, imported)
- Delta method: pair = same player qualifying in y (age a) and y+1. Ratio delta(a -> a+1) = log(sum h*rel_{y+1} /
  sum h*rel_y); 3-age smoothing weighted by each transition's total h; cumulative curve. Age range = the 12/9 rule on the
  all-pairs points/60 survivors (transitions with >= 30 pairs, longest contiguous run containing 24 -> 25); every variant
  uses that same range. A transition with no pairs in a subset counts as 0 change (12/9 code); pair counts per transition are
  printed for every subset.
- **S (survivors) is the central line. IMP** = S + a phantom next season for every qualified player-season in y <= 2024-25
  with no qualified y+1: value min(own, R10), R10 = 10th percentile of qualified values; weight = harmonic mean(own minutes,
  250). IMP-stable = role-stable survivors + all phantoms (leaving the league has no next-season tier).
- **W1** = C(30) - C(24) as % change, 100*(exp - 1). W2 = 30 -> 34 reported, not labelled.
- **Usage-adjusted (U1):** beta from weighted least squares of log(rel_{y+1}/rel_y) on log(TOI_{y+1}/TOI_y) plus one dummy per
  age transition, weights h, over all survivor pairs in the range (pairs with a zero rate left out of the fit only, counted).
  Adjusted next season = rel_{y+1} * exp(-beta * dlogTOI); the curve is rebuilt on the adjusted pairs. **U2:** + dlog QoC_TOI.
  Beta re-estimated in every bootstrap draw. IMP-adjusted = adjusted survivors + unadjusted phantoms.
- **Explained share E** = 1 - W1_variant / W1_all (same method, S with S, IMP with IMP). Positive = the variant shows less
  decline (role explains that part); negative = more decline once role is held fixed.
- **Intervals:** player-cluster bootstrap (resample players with replacement; all a player's pairs and phantoms together),
  **B = 2,000, seed 1**, percentile 95%, every quantity of a (tier, group) from the same draws (paired). Sensitivities B = 500.
  RE (12/9 random-intercept model, via the part-2 `re_window`) for per-game W1, B = 200.

## Primary quantities and answer rules (fixed now)
Primary population: Tier A forwards. Computed only if the all-pairs S W1 interval excludes 0 (else "no decline to explain").
**Category of E:** E >= 0.50 **"role explains most of the decline"**; 0.20 <= E < 0.50 **"role explains some of the
decline"**; -0.20 < E < 0.20 **"role explains little of the decline"**; E <= -0.20 **"holding role fixed makes the decline
larger"**. **"sure"** if the 95% CI of E lies inside one category, else **"leaning"** toward the point estimate's category.
- **Q1 (primary):** E_stable (S), Tier A F.
- **Q2 (co-primary):** E_U1 (S), Tier A F. Secondary: E_U2 (TOI + QoC).
- **Stated answer:** if E_stable and E_U1 fall in the same category, that label is the answer. If they differ, the answer
  is **"depends on how role is measured"** and both labels are stated. The IMP versions are stated alongside; if an IMP label
  differs from its S label, that is said ("with leavers counted: ...").
- **Beta reading (pre-set):** the harder-minutes mechanism predicts beta_TOI < 0 (more ice -> lower per-60). CI entirely
  below 0: "consistent with harder minutes"; CI entirely above 0: "per-60 and ice time move together season to season
  (coaches give more ice to players who score more, or both share a cause); no support for harder minutes dominating";
  otherwise "no clear sign".
- **Q3 per game:** W1 of 5v5 points/game, S: CI entirely below 0 = **"falls"**, entirely above 0 = **"rises"**, CI includes 0
  and inside +/-5% = **"holds"**, otherwise **"unclear"**. IMP and RE labels alongside. Also reported on the same pairs: W1 of
  5v5 TOI/game, all-strength TOI/game and QoC_TOI ("how much did role actually change from 24 to 30").
- D (secondary) and Tier B (secondary, 16 seasons, all situations; no QoC, no tier5) get the same labels, never replacing the
  Tier A forward answer.

## Sensitivities (all reported, none replaces the headline)
Role-stable by 5v5-TOI tier (`tier5`); "stable" = all-strength TOI/game within +/-10% between the seasons (no tiers);
same team AND same tier; top -> top and bottom -> bottom separately; pairs with a defined tier in both seasons (to separate
the effect of dropping "none" pairs); unsmoothed deltas; 500-minute minimum (Tier A, its own age range).

## Synthetic check (run before this file; `out/synth.txt`)
Simulated forwards in a 9-season window (teams of 12, ranks 1-6 = top, TOI by rank), known skill curve (W1 = -11.31%),
season scoring luck, Poisson scoring, gamma = the true effect of log TOI on log per-60.
MUST checks (all passed): (a) random roles drifting up with age, gamma = -1: beta within 0.15 of gamma, usage-adjusted W1
within 2 points of truth, role-stable closer to truth than all pairs, and the planted effect moves all pairs >= 2 points;
(b) same with gamma = 0: |E_stable| < 0.15, |E_U1| < 0.10, all-pairs W1 within 2 points of truth.
Reported (artefacts, see `out/synth.txt`):
- C (roles follow true ability, no role effect): role-stable E = +0.15 [-0.05, +0.32], usage E = -0.00.
- F (minutes follow the same season's results, luck included; no role effect): beta = +0.43, usage E = +0.21
  [+0.16, +0.29] (a pure feedback artefact), role-stable E = -0.00.
- G (feedback AND a real harder-minutes effect gamma = -0.5): beta = -0.04: the two cancel, so the usage model misses the
  planted effect; all three curves are about 2 points less steep than truth.
- D / E (roles follow ability, gamma = -1.0 / -0.3): usage recovers truth within 0.4-0.6 points; role-stable is off by
  2-3 points (E -0.50 and +0.09).
- Across the no-role-effect cases (B, C, F) the role-stable E moved between -0.05 and +0.15 with no role effect, and its 95% CI spans
  about +/-0.2 with 3,300 pairs at ages 24-29 (more than twice the real n).
So: the role-stable comparison can show E of about 0.15 from selection alone; the usage model is unbiased when minutes
follow ability but shows E of about +0.2 when minutes follow the season's luck; and beta is the NET of any harder-minutes
effect (negative) and coaches' feedback (positive), so beta near 0 does not prove there is no harder-minutes effect.
**Consequence for reading (fixed now):** the role-stable comparison is a selection on the outcome (roles follow ability), and
the usage regression is biased when minutes follow the same season's results. Their artefacts in the synthetic data are
stated next to the real labels in RESULTS; the labels themselves are applied mechanically as above.

## Expected n and power
Counts (`out/counts.txt`, no outcome read). Tier A forwards: 3,925 qualified seasons, 2,895 survivor pairs (646 players),
551 phantoms. Pairs starting at ages 24-29: **1,510**; tier defined in both seasons 1,505; **same tier 1,267** (top-top 630,
bottom-bottom 637; 448 players); changed 238 (top -> bottom 126, bottom -> top 112). Same-tier pairs per age 24..29:
223 / 220 / 230 / 220 / 211 / 163 (all >= 30). Defencemen: 823 pairs at 24-29, 649 same tier (top-top 411, bottom-bottom
238). Tier B forwards: 2,688 pairs at 24-29, 2,175 with a tier both seasons (multi-team seasons have none), 1,832 same tier.

Power (stated now, rough): the part-2 all-pairs W1 interval was -15.6 to -6.6 (half-width ~4.5 points). The role-stable
set keeps ~84% of the pairs and the comparison is paired, so I expect a 95% interval for E_stable of roughly +/-0.3 to
+/-0.45 around its point: wide enough that a "sure" role-stable label is unlikely, but a "most" (>= 0.5) result would be
told apart from "little" (< 0.2) if the point lands near either end. The synthetic check had about 2.2x the pairs and gave
+/-0.2.

**Seen before writing this file (disclosed): the role measures themselves.** A code-path test (`analyze.py --dry`, scoring
replaced by Poisson noise, B = 20, output in the session scratchpad, not committed) necessarily printed the REAL ice-time and
QoC changes on the real pairs, because they do not depend on scoring. Tier A forwards, S, 24 -> 30: all-strength TOI/game
**-0.7%** [-1.9, +1.0], 5v5 TOI/game -2.0%, QoC_TOI +0.1%; defencemen TOI/game +1.4%; Tier B forwards TOI/game -2.5%, D +0.4%.
Consequence, stated before the run: with TOI moving < 1% from 24 to 30, the usage-adjusted curve can differ from the raw one by
only about |beta| x 0.7 points, so E_U1 will be "little" unless |beta| is far above 1. The usage test therefore mostly answers
through "ice time barely changes among survivors from 24 to 30"; the role-stable test is the one that can still surprise.
No scoring number of the real data was computed or seen.

## Limits (stated in RESULTS whatever the result)
Survivors only (S) vs the IMP band; role measured by ice time only (zone starts, score state, PP vs PK split and line matching
not controlled except through QoC_TOI); traded players get the tier of their primary team; descriptive, not causal; the
role-stable set is selected partly on the outcome; minutes respond to results within the season; no multiplicity correction
(2 groups x 2 tiers x ~10 variants x 2 methods).

## Reporting
RESULTS.md: plain-English short answer; key table (all-pairs vs role-stable vs usage-adjusted W1, E with CI and labels; per
game; TOI and QoC change); D and Tier B rows; sensitivities; synthetic artefacts next to the labels; limits. No "AI", no
betting language, no LinkedIn copy. Blind audit commissioned by the parent session.
