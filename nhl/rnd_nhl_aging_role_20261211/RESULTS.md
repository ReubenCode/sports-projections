# NHL aging, part 3: is the forwards' per-60 scoring decline role (usage) or skill? (R&D 2026-12-11): RESULTS

Research only. Descriptive. Nothing ships. Rules: `PREREG.md` (sha256 `6ba82e30...`, commit a050a7fb, committed alone).
Code, synthetic check, build check and pair counts: commit 66f1b10d (before the prereg). One real run: `out/analyze.txt`
(every number below comes from it unless marked exploratory), `out/results.json`, `out/curves.csv`. **Blind audit: CONFIRMED WITH FIXES** (`AUDIT.md`: core numbers reproduced with independent code;
fixes were wording only and are applied here).

## Short answer for the owner
**Among forwards who stay in the league, at 5v5: role explains little of the decline.** Both pre-registered tests agree, so the pre-registered answer for forwards is
**"role explains little of the decline"** (role-stable: leaning; usage-adjusted: sure). Per-game 5v5 scoring **falls** from
24 to 30, about as much as the per-60 rate. Descriptive, not causal; zone starts and score state are not controlled.

- **All pairs (the part-2 number, reproduced):** a forward's 5v5 points/60 change from age 24 to 30 by **-11.5%**
  (95% interval -15.6 to -6.8; 645 forwards with a back-to-back pair at any age, 467 of them with a pair starting at 24-29; 1,510 pairs starting at
  ages 24-29).
- **Role-stable (top-6 both seasons, or bottom-6 both seasons; 1,267 of those pairs):** **-11.0%** (-16.3 to -5.4).
  Share of the decline explained by role: **+0.04** (-0.24 to +0.36). Label: "role explains little" (leaning, because the
  interval reaches into "some"). Caution: roles follow scoring (a forward whose scoring falls tends to lose his tier), so
  this set drops some of the players whose scoring fell; it can understate the decline, and a share near 0 here cannot rule
  out a role effect of about 0.2-0.3.
- **Usage-adjusted (each season-to-season change put back on the previous season's ice time):** **-11.7%** (-15.7 to -7.3).
  Share explained: **-0.02** (-0.15 to +0.08). Label: "role explains little" (sure). Adding a TOI-based quality of
  competition: -12.2%, share -0.06 (-0.24 to +0.05), "little" (leaning).
- **Why the usage test can hardly move anything:** among forwards who stay in the league, ice time barely changes from 24
  to 30. All-strength TOI/game: **-0.7%** (-2.6 to +1.2); 5v5 TOI/game -2.0% (-3.5 to -0.4); the average ice time of the
  opponents they face: +0.1% (-0.3 to +0.5). Their role does not get bigger or harder between 24 and 30 on these measures,
  so a "harder minutes" effect has almost nothing to work with in that window. (This was visible before the run and was
  stated in the PREREG.)
- **The ice-time coefficient is the net of harder minutes and coach reaction, and it comes out positive.** It is a
  season-to-season, within-player slope, not an age effect. Season to season, a forward's points/60 and his
  ice time go up and down **together**: beta **+0.63** (+0.50 to +0.77): 10% more ice time goes with about 6% higher
  points/60, not lower. Pre-registered reading: "per-60 and ice time move together season to season (coaches give more ice to
  players who score more, or both share a cause); no support for harder minutes dominating". The synthetic check showed
  that this coefficient is the NET of any harder-minutes effect and coaches reacting to results, so it does not prove a
  harder-minutes effect is zero; it shows that one is not the dominant pattern.
- **Per game (Q3):** 5v5 points per game change by **-11.9%** (-16.4 to -6.8) from 24 to 30. Label **"falls"** (and "falls"
  under the dropout correction, -18.0%, and the mixed model, -6.3%, -11.0 to -1.3). Per-game production does not hold or
  rise; it falls about as much as the per-60 rate, because 5v5 ice time per game is nearly flat (slightly down). After 30,
  per-game falls faster than per-60 (30 to 34: -20.8% vs -15.3%) because ice time then drops too.
- **Same answer in the 16-season all-situations data (secondary, 2010-26):** points/60 -13.8% all pairs, -11.7% role-stable
  (share +0.15, -0.04 to +0.34), -12.8% usage-adjusted (share +0.07, -0.01 to +0.15): "little" on both tests. Points per game
  -13.3% (-16.5 to -10.0): "falls".
- **Defencemen (secondary):** their 5v5 points/60 change from 24 to 30 is -6.6% with an interval that includes 0 (-14.0 to
  +1.5), so under the rule there is no decline to explain at 5v5. In the 16-season all-situations data, D points/60 fall 12.2%
  and role again explains little on both tests (shares +0.02 and -0.05). D 5v5 points per game: "unclear" (-5.5%).

**How sure:** sure that the usage adjustment changes almost nothing (ice time barely moves from 24 to 30, the share's interval
is -0.15 to +0.08). The role-stable comparison is noisier (interval -0.24 to +0.36) and, by design, partly selected on the
outcome. Its point estimate is near zero, and its sensitivity variants scatter on both sides of zero (-0.28 to +0.24, below).
Nothing points to "role explains most".

## Data
- **Tier A (primary): 5v5, NHL shift charts + play-by-play, regular season 2017-18 .. 2025-26.** 10,995 games (57 of 2024-25
  with no shift chart dropped). Every game is parsed by the 12/11 part-2 builder (imported). Build check (`out/build.txt`):
  the same games and 5v5 minutes per season, and all 8,321 player-seasons equal the part-2 cache to 0.000 in TOI, 5v5 TOI,
  GP and 5v5 points. Qualified (>= 250 5v5 minutes): 3,925 F and 2,153 D seasons.
- **Role tier:** on each team-season, forwards with >= 20 GP for that team are ranked by all-strength TOI per game with that
  team: ranks 1-6 = top-6, others bottom-6 (defencemen: top-4). Traded players get the tier of their primary team (most GP).
  Every team-season has exactly 6 top-6 forwards and 4 top-4 D (284 team-seasons). Only 10 qualified F seasons have no tier.
  Qualified F seasons: 1,674 top-6, 2,241 bottom-6.
- **Opponent ice time (QoC_TOI):** for each player-season, the average, weighted by shared 5v5 seconds, of his opponents'
  season ice time per game relative to their position group's league average. No scoring enters it.
- **Tier B (secondary): all situations, NHL stats API season totals, 2010-11 .. 2025-26.** Tier by TOI/game rank among
  single-team seasons; traded players' combined seasons have no tier (2,175 of 2,688 F pairs at 24-29 have a tier both seasons).
- 2026-27 is not used anywhere. Rates are relative to the season's league rate for the position group.

## Method in one paragraph
The 12/9 delta method with its code imported: the same player in back-to-back seasons, weighted by minutes, smoothed over 3
ages and added up into a curve. **S** = survivors only (the central line); **IMP** = S plus a "phantom" next season at
replacement level for each player who leaves (the band; it leans toward too much decline). The headline is the change from
**24 to 30** (W1). **Role-stable** = the same curve on pairs whose tier is the same in both seasons. **Usage-adjusted** = a
regression of each pair's change in points/60 on its change in TOI/game (plus one term per age) gives beta; the next season
is put back on the previous season's ice time and the curve is rebuilt. **Explained share** E = 1 - W1(variant) / W1(all
pairs). Pre-registered categories: E >= 0.50 "most", 0.20-0.50 "some", -0.20 to 0.20 "little", <= -0.20 "holding role fixed
makes the decline larger"; "sure" if the interval sits in one category. Intervals: player bootstrap, 2,000 draws, seed 1
(sensitivities 500; mixed model 200). Every quantity of a group comes from the same draws.

## Key table: change from age 24 to 30 (W1), survivors (S) [95% interval]; IMP alongside
| Variant | F 5v5 (2017-26) | E (share explained) | Label | F all sit. (2010-26) | E | Label |
|---|---|---|---|---|---|---|
| All pairs, points/60 | **-11.5%** [-15.6, -6.8] | | | -13.8% [-16.6, -11.2] | | |
| **Role-stable** (same tier) | **-11.0%** [-16.3, -5.4] | **+0.04** [-0.24, +0.36] | little (leaning) | -11.7% [-15.5, -8.1] | +0.15 [-0.04, +0.34] | little (leaning) |
| **Usage-adjusted** (TOI/game) | **-11.7%** [-15.7, -7.3] | **-0.02** [-0.15, +0.08] | little (sure) | -12.8% [-15.5, -10.4] | +0.07 [-0.01, +0.15] | little (sure) |
| Usage-adjusted (TOI + QoC_TOI) | -12.2% [-16.2, -7.8] | -0.06 [-0.24, +0.05] | little (leaning) | n/a | | |
| IMP all pairs | -17.9% [-21.7, -13.7] | | | -19.2% | | |
| IMP role-stable | -18.5% [-23.3, -13.5] | -0.03 [-0.19, +0.12] | little (sure) | -19.1% | +0.01 | little (sure) |
| IMP usage-adjusted | -18.1% [-21.9, -14.1] | -0.01 [-0.08, +0.04] | little (sure) | -18.3% | +0.05 | little (sure) |
| **Points per game (S)** | **-11.9%** [-16.4, -6.8] | | **falls** | -13.3% [-16.5, -10.0] | | falls |
| Points per game (IMP / RE) | -18.0% / -6.3% [-11.0, -1.3] | | falls / falls | -18.7% / -9.8% | | falls / falls |
| TOI/game, all strengths | -0.7% [-2.6, +1.2] | | | -2.5% [-3.8, -1.1] | | |
| 5v5 TOI/game | -2.0% [-3.5, -0.4] | | | n/a | | |
| Opponents' ice time (QoC_TOI) | +0.1% [-0.3, +0.5] | | | n/a | | |
| beta (TOI) | **+0.63** [+0.50, +0.77] | | "move together" | +0.87 [+0.78, +0.96] | | "move together" |

Model 2 coefficients (forwards, 5v5): TOI +0.38 [+0.22, +0.55], QoC_TOI +2.30 [+1.29, +3.26]. QoC_TOI varies very little
(SD 0.027 across qualified seasons) and mostly marks top-line players who face top lines, so its coefficient is not a clean
"tougher opponents" effect; adding it moves W1 by 0.5 points.

Defencemen (secondary): 5v5 all pairs -6.6% [-14.0, +1.5] (no decline to explain under the rule; role-stable -11.2%,
usage-adjusted -7.3%; IMP role-stable share -0.35, "holding role fixed makes the decline larger", leaning). All
situations: all pairs -12.2% [-16.8, -7.3], role-stable -11.9% (E +0.02 [-0.41, +0.45], little, leaning), usage-adjusted
-12.8% (E -0.05 [-0.17, +0.02], little, sure). D points per game: 5v5 -5.5% [-13.3, +3.1] "unclear"; all situations -10.0%
[-15.4, -4.3] "falls". D beta (TOI): +0.28 (5v5), +0.55 (all situations).

## Sensitivities (forwards, 5v5, S; `out/analyze.txt`)
| Variant | W1 | E | Category |
|---|---|---|---|
| Pairs with a tier both seasons (drops 5 "none" pairs at 24-29) | -11.4% | +0.01 [-0.01, +0.04] | little |
| Role-stable by 5v5-TOI tier | -8.7% [-14.4, -2.9] | +0.24 [-0.06, +0.64] | some (leaning) |
| "Stable" = TOI/game within +/-10% (no tiers) | -14.7% [-20.6, -8.5] | -0.28 [-0.79, +0.11] | larger decline (leaning) |
| Same team AND same tier | -10.7% [-17.4, -3.5] | +0.07 [-0.54, +0.64] | little (leaning) |
| Top-6 both seasons only (630 pairs at 24-29) | -6.8% [-13.0, -0.1] | +0.41 [-0.01, +0.99] | |
| Bottom-6 both seasons only (637 pairs) | -20.0% [-28.6, -10.6] | -0.74 [-1.77, -0.01] | |
| Unsmoothed | stable -11.5% vs all -12.1% | +0.05 [-0.26, +0.38]; usage +0.03 | little |
| 500-minute minimum | stable -7.6% vs all -8.8% | +0.14 [-0.32, +0.79]; usage -0.07 | little |

Reading: the alternative ways of defining "same role" scatter on both sides of zero (-0.28 to +0.24) with wide intervals,
which is what the synthetic check showed selection alone can do (about +/-0.15). The top-6 vs bottom-6 split is the
largest difference in the run: forwards who stay top-6 fall about 7% from 24 to 30, forwards who stay bottom-6 about 20%. This
is NOT a role effect in the Harstad sense (it goes the wrong way for "harder minutes lower the rate": the top-6 group, with
the harder minutes, declines less). Most likely it is selection: a top-6 forward whose scoring drops usually loses his
top-6 spot and leaves the "stable" group, while a bottom-6 forward whose scoring drops stays bottom-6. The two groups
average out to the all-pairs curve. The split was a pre-listed sensitivity, but this selection explanation is post-hoc
(exploratory). The audit's mover counts support it: top-6 forwards who dropped to bottom-6 (n 126) saw points/60 fall 8.4%
with ice time down 10.9%; bottom-6 forwards who moved up (n 112) saw points/60 rise 4.8% with ice time up 12.5%; stayers
-1.1% (top-6) and -3.9% (bottom-6). Tier changes follow scoring changes. Not pre-registered as a test; do not publish as
"top-6 forwards age better".

## Synthetic check (known truth; `out/synth.txt`; all must-checks passed before the prereg)
- Planted harder-minutes effect (gamma -1) with roles growing with age: beta recovered (-1.02), usage-adjusted W1 within
  0.03 points of truth; role-stable closer to truth than all pairs.
- No role effect: role-stable share -0.05, usage share -0.02.
- Artefacts reported in the PREREG and relevant here: roles following ability gave a role-stable share of +0.15 with no role
  effect; minutes following the season's luck gave beta +0.43 and a usage share of +0.21 with no role effect; feedback plus a
  real harder-minutes effect (gamma -0.5) netted out to beta -0.04. The real forward beta of +0.63 is the kind of value the
  feedback case produces. The real shares (+0.04 and -0.02) are inside the range the no-effect cases produce.

## Limits (plain words)
- **Survivors.** The S line describes forwards who keep NHL jobs from one season to the next; IMP (with leavers at
  replacement level) gives a steeper decline (-17.9%), but the role answer is the same under IMP ("little", sure).
- **Role is measured by ice time only.** Zone starts, score state, power-play vs penalty-kill split and line matching are not
  controlled (except through the opponents' average ice time). A forward could keep the same ice time and tier while being
  moved to a defensive role; this study cannot see that.
- **The role-stable set is selected partly on the outcome** (a forward who scores less tends to lose his tier), and **ice time
  responds to scoring within the season** (feedback). Both are shown in the synthetic check; both mean the tests describe
  association, not a role-held-fixed experiment.
- **Traded players** get the tier of their primary team (Tier A) or no tier (Tier B).
- **Window:** the answer is about 24 to 30. After 30, ice time falls (TOI/game -10% from 30 to 34) and per-game production
  falls faster than per-60; this study did not test role after 30 with labels.
- Descriptive, not causal; no multiplicity correction (2 groups x 2 tiers x ~10 variants x 2 methods); a lone surprising
  sensitivity row is weak evidence.

## Exploratory (after the run, labelled)
- Back-of-envelope bound: with forwards' all-strength TOI/game changing -0.7% (5v5 -2.0%) from 24 to 30, even a strong
  harder-minutes effect (gamma = -1, per-60 falls 1-for-1 with ice time) would account for about 1-2 points of the 11.5-point
  per-60 decline, and with the sign that makes the skill decline LARGER, not smaller (ice time fell slightly). Not a
  pre-registered quantity.

## Reproduce
```
nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/build.py > .../out/build.txt          # ~25 min, 4 workers
~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/analyze.py --synth  > .../out/synth.txt
~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/analyze.py --counts > .../out/counts.txt
OMP_NUM_THREADS=4 nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/analyze.py > .../out/analyze.txt   # ~3 min
```
Inputs: shift charts `nhl/cache_shiftcharts/`, pbp caches (via `nhl/rnd_linemates_points_20261205/build_onice.py`),
`nhl/rnd_nhl_b2b_how_20261209/cache/shots.pkl` (game alignment check, as both earlier studies),
`~/sql_practice/nhl/nhl_skaters.csv`. The cache (`cache/role.pkl`) is not committed. `analyze.py` loads the 12/9 and 12/11
analysis modules by file path (both are named `analyze.py`). `analyze.py --dry <dir>` is a code-path test with scoring
replaced by Poisson noise (B = 20); it was run once before the prereg and is not a result.
