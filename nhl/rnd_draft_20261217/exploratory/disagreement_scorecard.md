# EXPLORATORY: when the stats projection disagreed with the team's pick, whose view did the career support? (NHL draft 2005-2019)

**EXPLORATORY.** Owner question 12/17, method committed then computed 12/18, after the preregistered test read (PREREG s9: anything chosen after step 4 is exploratory). Not evidence for any preregistered call (P1, P2, P3). Not for the page or posts without a blind audit. Script: `exploratory/disagreement_scorecard.py`; all cells: `exploratory/disagreement_scorecard.csv`.

## Plain-English answer (written after reading the results below; the method below was committed first, commit 3d8fa156; after the first run only this answer, the section-4 title wording, the note under the lists and the blind-audit wording fixes (AUDIT_disagreement_scorecard.md) were added; re-runs gave byte-identical numbers)

**Short answer: by the rule fixed in advance, not distinguishable from chance (like-for-like edge +1.2 points, 95% CI -0.3
to +2.7). The descriptive cells lean the stats' way, mostly when a team picked a player earlier than the stats said, but many
cells were examined. Central Scouting's disagreements with the teams: also not distinguishable from chance (+0.6).**

- **What was scored.** 2,857 skaters drafted 2005-2019. The stats projection put 2,002 of them (70%) in a different round from
  the one they were picked in. Owner's rule: a "hit" is when the career went the stats' way (projected later and fell short of
  what that pick usually gives, or projected earlier and beat it).
- **Raw score: 46.9% hits.** A random ordering of the same players scores 42.1% (range 41-44% over 1,000 shuffles). So the raw
  score is above chance. But most of that gap is not skill: the stats disagree in different places from a random order, and
  some kinds of call are much easier to score than others (a "team took him earlier than the stats" call in rounds 3-7 is a hit
  75-81% of the time even for a random order, because most late picks play 0 NHL games). Comparing like with like (same
  position, same direction, same round), the edge shrinks to **+1.2 points (95% CI -0.3 to +2.7)**. By the rule fixed in
  advance that is **not distinguishable from chance**.
- **Where the lean is (descriptive cells, one of many looked at; no call).** When the team took a player EARLIER than the stats said, the career fell short more often than
  chance would give: +2.2 points (CI +0.3 to +4.1); 71% of those calls were hits vs 64% for a random order. When the stats said a
  player should have gone EARLIER, there was no edge on games (+0.2 points) and a small one on "became a regular" (+1.2, CI +0.1
  to +2.2): 83 of those 979 players (8.5%) became regulars vs 6.3% for a random order. Players such as Stone, Gallagher, Benn, Point and Palat (list 4a) are
  among those 83. By round, the edge is largest in round 2 (+6.0, CI +0.5 to +11.8) and absent in rounds 5-7 (-0.9).
- **Other versions of the question point the same way, slightly stronger:** counting "became a regular (200+ games)" instead of
  games: +2.1 (CI +0.9 to +3.3); only disagreements of 32+ picks: +2.4 (CI +0.7 to +4.0); classes 2008-2019 with a CS rank: +2.3
  (CI +0.6 to +4.0). Treating 0-game players at slots where 0 is normal as "no result": +1.1 (CI -1.3 to +3.8). So the call
  is fragile to the player set: on the CS-ranked subset (2008-2019) the same measure passes the rule (+2.3, CI +0.6 to +4.0),
  on the full 2005-2019 set it does not (+1.2, CI -0.3 to +2.7). Any signal is small, roughly 1-2 points.
- **Central Scouting (same 1,873 players, 2008-2019):** 45.5% hits vs 40.1% random; like-for-like +0.6 (CI -0.9 to +1.9):
  **not distinguishable from chance**. CS minus stats -1.7 (CI -4.4 to +0.9): no clear difference by the fixed rule. Untested interpretation (secondary cell, no call): on disagreements of 32+ picks
  CS is lower (-4.0, CI -7.3 to -0.8); one possible reason, also untested, is that teams already have the
  scouts' kind of information, and more, so when CS disagrees with a team the team is about as often right; box-score stats are
  a different kind of information.
- **Bottom line:** when the stats rating disagreed with a team, the career sided with the stats about as often as chance would
  give, with a small lean (1-2 points) toward the stats when a team picked a player well ahead of his numbers. This matches the
  study's earlier finding (a small career signal beyond draft slot in development; the preregistered 2020-21 test was
  INCONCLUSIVE for forwards). It is not evidence that the stats out-draft NHL teams.

## Caveats

- **EXPLORATORY.** Chosen and run after the preregistered test read (PREREG s9). Not evidence for P1/P2/P3. Many cells; the
  per-cell numbers are descriptive.
- **These are the development classes.** The rating was built on 2005-2019. Its fit target was draft order, not careers, and the
  back-test ratings are leave-one-class-out, but careers of these classes were looked at during development
  (docs/nhl_draft_research_2026-12-17/f_predictors.md: a small career signal beyond slot for forwards, AUC +0.013). So this is not
  an independent test. The preregistered career test (H2, 2020-21 classes) was INCONCLUSIVE for forwards.
- **Careers are not only talent.** Draft slot partly creates its own outcome (higher picks get more NHL chances), and team
  development, depth charts, injuries and opportunity all move gp7. A deep NHL roster can keep a good prospect's gp7 low.
- **gp7 era effects:** shortened seasons (2012-13: 48 games; 2019-20 and 2020-21) sit inside many windows; the leave-one-class-out
  slot curve pools eras, so whole-class shifts move hits and misses together. The class-cluster bootstrap and the within-class
  shuffle are meant to absorb that.
- **Central Scouting** lists are public before the draft; teams may anchor on them. The NA/International interleave was fit on
  2008-2019 picks (in-sample). Skaters without a CS final rank (about 18% of 2008-2019 drafted skaters, mostly late picks, plus
  ~25 known name-match misses, see AUDIT_scouts_vs_stats.md) are outside the CS comparison.
- **CIs are slightly narrow:** the class bootstrap holds the leave-one-class-out slot curve fixed (it is not refit in
  each resample), so the bootstrap intervals understate uncertainty a little.
- Drafted players only.

## Method (fixed before any result was computed; script and this section committed before the first run)

**Players.** Drafted skaters of classes 2005-2019 (7 complete NHL seasons after each draft) with a frozen stats rating:
`page_ratings_2005_2026.csv`, label "back-test" (each class rated by the model refit on the other 14 classes, leave-one-class-out).
Goalies excluded. A player drafted twice counts once, in his later class (as in the study).

**Outcome.** gp7 = NHL regular-season games in season start years Y..Y+6 (column `gp7`, draft_lib.py, WINDOW 7). Secondary:
regular = gp7 >= 200 (the study's definition).

**Projected slot** (same method as `scouts_vs_stats_by_round.py`): within each class, sort the set's actual overall picks; the
player ranked k-th by the stats order gets the k-th of those picks. Projected round = the real round of that pick in that class
(records.nhl.com round structure).

**Slot expectation (what a pick usually produces), leave-one-class-out.** For a player taken at overall pick p in class c:
expected gp7 E(p) = kernel-weighted mean of gp7 over all rated skaters of the OTHER 14 classes, weights
exp(-0.5 * ((log p - log p_j) / 0.15)^2) (Gaussian on log pick, bandwidth 0.15 fixed in advance, not tuned: about +-15% of
the pick number, e.g. +-1.5 picks at pick 10, +-15 at pick 100). The same kernel gives the slot's regular rate P(p) and the slot's
typical (weighted median) gp7 M(p). His own class never sets his bar. Forwards and defensemen share one curve (the bar is
"what that pick slot produces"); position differences are handled by the matched null below.

**Beat / fell short.** gp7 > E(p) = beat his slot; gp7 < E(p) = fell short; equal = no result.
- **Zero-game ties, stated plainly:** past about pick 60 most players play 0 NHL games, but E(p) is a mean and stays above 0,
  so a 0-GP late pick always counts as "fell short". This tilts the rule: "projected later" disagreements score hits easily in
  late rounds and "projected earlier" ones rarely do. That is why the baseline is a shuffled order on the same players (below),
  never a flat 50%. Tie sensitivity (`gp7_tie`): a player whose gp7 equals the slot's typical gp7 M(p) (in practice 0 GP where
  the typical late pick plays 0) is "no result" instead of "fell short".
- Regular outcome: beat = became a regular (1 > P(p)), fell short = did not (0 < P(p)).

**Disagreement.** Primary: projected round != actual round. Secondary: |projected slot - actual pick| >= 32 picks.
Direction: **earlier** = projected slot before the actual pick (stats liked him more than the team's slot); **later** = after.
**Hit (owner's rule):** projected later and fell short, or projected earlier and beat his slot. Otherwise miss. No-result rows
are left out. Hit rate = hits / (disagreements with a result).

**Breakdowns:** all; by direction; by disagreement size (|projected slot - actual pick|: 1-31, 32-63, 64-127, 128+ picks);
by actual round band (round 1, round 2, rounds 3-4, rounds 5-7); forwards vs defensemen; direction x band.

**Null (chance baseline).** Shuffle the stats order within each class 1,000 times (seed 20261218), recompute projected slots,
disagreements and hits on the same players and outcomes; report the observed rate vs the null mean and its 2.5-97.5 percentile
range, and the share of shuffles at or above the observed rate. A shuffled order disagrees in different places (more often,
by more, early picks pushed later and late picks pulled earlier), and the hit rate depends heavily on direction and round, so
a **matched excess** is also reported: observed minus null hit rate computed inside strata of position x direction x actual
round band (plus the cell's own variable, e.g. size), weighted by the observed disagreements (null rate per stratum pooled over
all 1,000 shuffles). Its null range comes from scoring each shuffle the same way.

**Uncertainty.** Class-cluster bootstrap (resample the 15 classes, or 12 for Central Scouting, with replacement; 2,000 reps,
same seed) for the observed rate, the raw excess and the matched excess (the null rate re-pooled over the resampled classes).

**Central Scouting (CS) scorecard, classes 2008-2019.** CS order = final North American / International skater rank merged
into one class order with the study's frozen mapping (`css_join` + `css_predict`, as in scouts_vs_stats_by_round.py). Common set
= rated skaters with a CS final rank (unranked drafted skaters drop out). On the common set, projections are recomputed within the
set for BOTH orders (stats and CS) and the same scorecard is run; the shuffled null is the same for both (it ignores the order).
CS minus stats: difference in matched excess and in raw hit rate, same bootstrap draws.

**Lists.** From the stats scorecard (primary disagreement): the 15 largest "projected earlier" disagreements where the player
became a regular (200+ gp7), and the 15 largest "projected later" disagreements where he did not (under 200 gp7). Ordered by
|projected slot - actual pick|. Facts only: name, class, position, projected slot, actual pick (round, team), slot's expected
gp7, gp7, career NHL GP (cache date). All are 2005-2019 draftees (25+ today). No judgment words.

**Reading rule (fixed now).** Headline = primary disagreement, gp7 outcome, all disagreements.
- "Paid off more often than chance": observed hit rate above the null's 97.5th percentile AND the bootstrap 95% CI of the
  matched excess above 0.
- "Paid off less often than chance": below the null's 2.5th percentile AND the matched-excess CI below 0.
- Otherwise "not distinguishable from chance" (and say which part failed).
- Stats vs CS (same players): "CS's disagreements paid off more (less) than the stats'" only if the 95% CI of the difference in
  matched excess excludes 0; otherwise "no clear difference".
- Direction, size, band, position, the regular outcome, the tie rule and the secondary disagreement definition are descriptive
  (no call); they are reported to show whether the headline is consistent across them.

## 1. Slot expectation (leave-one-class-out curves; shown here pooled over all 15 classes for reference)

| overall pick | expected gp7 (mean) | typical gp7 (median) | regular (200+ gp7) rate | 0 NHL GP |
|---|---|---|---|---|
| 1 | 461 | 481 | 100% | 0% |
| 2 | 427 | 462 | 100% | 0% |
| 5 | 354 | 386 | 82% | 0% |
| 10 | 279 | 297 | 76% | 2% |
| 20 | 185 | 183 | 47% | 9% |
| 32 | 127 | 74 | 29% | 19% |
| 50 | 95 | 41 | 22% | 34% |
| 64 | 69 | 5 | 14% | 42% |
| 100 | 43 | 0 | 8% | 57% |
| 128 | 33 | 0 | 6% | 66% |
| 150 | 28 | 0 | 5% | 70% |
| 180 | 23 | 0 | 4% | 74% |
| 210 | 20 | 0 | 3% | 77% |

Rated skaters 2005-2019: 2857 (F 1788, D 1069). Primary disagreements (projected round != actual round): 2002 (70%); of these, 1121 played 0 NHL games in 7 seasons.

**Headline call (stats, primary disagreement, gp7): NOT DISTINGUISHABLE FROM CHANCE (rate above the null range; matched-excess CI includes 0).**

## 2a. Stats scorecard 2005-2019: disagreement = projected round != actual round (primary); outcome = gp7 above / below the slot's expected gp7 (primary)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 2002 | 939 | 46.9% (45%-49%) | 42.1% (41%-44%) | 0.000 | +4.8 (+3.2 to +6.5) | +1.2 (-0.3 to +2.7) | -1.3 to +1.4 |
| projected earlier | 979 | 209 | 21.3% (19%-24%) | 20.0% (19%-22%) | 0.049 | +1.3 (+0.1 to +2.7) | +0.2 (-1.0 to +1.5) | -1.4 to +1.5 |
| projected later | 1023 | 730 | 71.4% (69%-74%) | 64.1% (63%-66%) | 0.000 | +7.3 (+5.0 to +9.5) | +2.2 (+0.3 to +4.1) | -1.4 to +1.5 |
| size 1-31 picks | 543 | 248 | 45.7% (41%-50%) | 47.1% (42%-52%) | 0.713 | -1.4 (-5.3 to +2.2) | -2.5 (-6.1 to +0.9) | -4.4 to +4.0 |
| size 32-63 picks | 785 | 381 | 48.5% (45%-52%) | 45.4% (42%-49%) | 0.054 | +3.1 (-0.1 to +6.7) | +2.1 (-0.7 to +5.0) | -3.2 to +3.3 |
| size 64-127 picks | 593 | 283 | 47.7% (45%-50%) | 41.4% (39%-44%) | 0.000 | +6.3 (+4.0 to +8.6) | +2.6 (-0.2 to +4.9) | -2.4 to +2.5 |
| size 128+ picks | 81 | 27 | 33.3% (26%-41%) | 35.0% (31%-38%) | 0.830 | -1.6 (-9.1 to +6.6) | +2.7 (-2.0 to +8.0) | -3.1 to +3.3 |
| actual round 1 | 174 | 91 | 52.3% (42%-62%) | 47.4% (45%-49%) | 0.000 | +4.9 (-1.6 to +11.7) | +4.5 (-2.3 to +11.5) | -2.1 to +1.9 |
| actual round 2 | 288 | 173 | 60.1% (55%-66%) | 57.0% (53%-61%) | 0.059 | +3.1 (-2.1 to +8.8) | +6.0 (+0.5 to +11.8) | -4.0 to +3.9 |
| actual rounds 3-4 | 653 | 368 | 56.4% (53%-60%) | 53.5% (50%-57%) | 0.064 | +2.9 (-0.6 to +6.4) | +1.1 (-1.6 to +4.0) | -3.3 to +3.3 |
| actual rounds 5-7 | 887 | 307 | 34.6% (33%-37%) | 27.4% (25%-30%) | 0.000 | +7.2 (+5.1 to +9.5) | -0.9 (-2.8 to +1.0) | -1.8 to +1.7 |
| forwards | 1240 | 571 | 46.0% (44%-48%) | 41.9% (40%-44%) | 0.000 | +4.1 (+1.7 to +6.5) | +0.6 (-1.4 to +2.6) | -1.7 to +1.9 |
| defensemen | 762 | 368 | 48.3% (45%-51%) | 42.3% (40%-45%) | 0.000 | +6.0 (+3.4 to +8.4) | +2.2 (-0.5 to +4.6) | -2.2 to +2.2 |
| earlier, actual round 1 | 0 | 0 | - (---) | - (0%-0%) | 0.000 | - (- to -) | - (- to -) | - to - |
| earlier, actual round 2 | 92 | 45 | 48.9% (39%-58%) | 39.4% (28%-50%) | 0.056 | +9.5 (+1.4 to +17.2) | +9.4 (+1.1 to +17.2) | -11.0 to +11.2 |
| earlier, actual rounds 3-4 | 258 | 63 | 24.4% (20%-30%) | 24.9% (21%-29%) | 0.581 | -0.5 (-3.5 to +2.6) | -0.5 (-3.5 to +2.6) | -4.1 to +4.2 |
| earlier, actual rounds 5-7 | 629 | 101 | 16.1% (14%-18%) | 16.9% (16%-18%) | 0.901 | -0.9 (-2.6 to +0.7) | -0.9 (-2.5 to +0.8) | -1.3 to +1.2 |
| later, actual round 1 | 174 | 91 | 52.3% (42%-62%) | 47.4% (45%-49%) | 0.000 | +4.9 (-1.6 to +11.7) | +4.5 (-2.3 to +11.5) | -2.1 to +1.9 |
| later, actual round 2 | 196 | 128 | 65.3% (58%-72%) | 60.8% (58%-64%) | 0.001 | +4.5 (-0.3 to +9.7) | +4.4 (-0.4 to +9.7) | -3.0 to +3.0 |
| later, actual rounds 3-4 | 395 | 305 | 77.2% (73%-82%) | 75.0% (72%-78%) | 0.080 | +2.2 (-0.7 to +5.5) | +2.2 (-0.7 to +5.4) | -3.1 to +3.1 |
| later, actual rounds 5-7 | 258 | 206 | 79.8% (76%-84%) | 81.1% (76%-86%) | 0.704 | -1.2 (-4.2 to +1.8) | -1.2 (-4.2 to +2.0) | -4.9 to +5.1 |

## 2b. Stats scorecard 2005-2019: disagreement = projected round != actual round (primary); outcome = as gp7, but gp7 equal to the slot's typical (median) gp7 = no result (tie sensitivity)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 1060 | 575 | 54.2% (52%-57%) | 53.8% (52%-56%) | 0.345 | +0.4 (-2.1 to +3.2) | +1.1 (-1.3 to +3.8) | -2.0 to +2.0 |
| projected earlier | 401 | 209 | 52.1% (49%-56%) | 53.8% (51%-57%) | 0.835 | -1.7 (-4.8 to +1.7) | +0.6 (-2.4 to +4.1) | -3.1 to +3.4 |
| projected later | 659 | 366 | 55.5% (52%-60%) | 53.8% (52%-56%) | 0.032 | +1.7 (-1.0 to +4.7) | +1.4 (-1.2 to +4.3) | -1.6 to +1.7 |

## 2c. Stats scorecard 2005-2019: disagreement = projected round != actual round (primary); outcome = regular (200+ gp7) vs the slot's regular rate (secondary)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 2002 | 936 | 46.8% (45%-48%) | 39.3% (38%-41%) | 0.000 | +7.5 (+6.1 to +9.0) | +2.1 (+0.9 to +3.3) | -0.9 to +0.9 |
| projected earlier | 979 | 83 | 8.5% (7%-10%) | 6.3% (5%-7%) | 0.000 | +2.1 (+0.9 to +3.3) | +1.2 (+0.1 to +2.2) | -0.9 to +1.0 |
| projected later | 1023 | 853 | 83.4% (81%-86%) | 72.4% (71%-74%) | 0.000 | +11.0 (+9.3 to +12.9) | +3.0 (+1.5 to +4.5) | -1.2 to +1.2 |

## 2d. Stats scorecard 2005-2019: disagreement = |projected slot - actual pick| >= 32 (secondary); outcome = gp7 above / below the slot's expected gp7 (primary)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 1460 | 691 | 47.3% (46%-49%) | 41.2% (40%-43%) | 0.000 | +6.1 (+4.4 to +7.9) | +2.4 (+0.7 to +4.0) | -1.4 to +1.5 |
| projected earlier | 724 | 141 | 19.5% (17%-22%) | 19.3% (18%-21%) | 0.446 | +0.1 (-1.2 to +1.4) | -0.4 (-1.8 to +1.1) | -1.7 to +1.7 |
| projected later | 736 | 550 | 74.7% (72%-78%) | 63.0% (61%-65%) | 0.000 | +11.7 (+8.9 to +14.7) | +5.1 (+2.9 to +7.3) | -1.8 to +1.9 |

## 2e. Stats scorecard 2005-2019: disagreement = |projected slot - actual pick| >= 32 (secondary); outcome = as gp7, but gp7 equal to the slot's typical (median) gp7 = no result (tie sensitivity)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 736 | 426 | 57.9% (55%-61%) | 54.7% (53%-57%) | 0.002 | +3.1 (-0.5 to +7.1) | +2.4 (-0.8 to +5.8) | -2.2 to +2.1 |
| projected earlier | 265 | 141 | 53.2% (48%-59%) | 56.2% (52%-60%) | 0.925 | -3.0 (-7.3 to +2.4) | -1.9 (-5.7 to +2.9) | -3.9 to +3.6 |
| projected later | 471 | 285 | 60.5% (56%-65%) | 54.1% (52%-56%) | 0.000 | +6.4 (+2.8 to +10.6) | +4.8 (+1.5 to +8.3) | -2.0 to +2.0 |

## 2f. Stats scorecard 2005-2019: disagreement = |projected slot - actual pick| >= 32 (secondary); outcome = regular (200+ gp7) vs the slot's regular rate (secondary)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 1460 | 675 | 46.2% (45%-48%) | 38.0% (37%-39%) | 0.000 | +8.2 (+6.6 to +10.0) | +2.2 (+0.8 to +3.6) | -1.0 to +1.0 |
| projected earlier | 724 | 42 | 5.8% (4%-7%) | 5.7% (5%-7%) | 0.434 | +0.1 (-1.6 to +1.7) | -0.3 (-2.0 to +1.3) | -1.0 to +1.0 |
| projected later | 736 | 633 | 86.0% (83%-89%) | 70.5% (69%-72%) | 0.000 | +15.5 (+13.0 to +18.0) | +4.7 (+2.3 to +6.9) | -1.4 to +1.4 |

## 3. Central Scouting vs the stats, same players (2008-2019 rated skaters with a CS final rank)

Common set: 1873 of 2276 rated skaters 2008-2019 (82%). Primary disagreements: stats 1285, CS 1154; both disagree in the same direction 704.

**Call, stats (common set): PAID OFF MORE OFTEN THAN CHANCE.**

**Call, Central Scouting: NOT DISTINGUISHABLE FROM CHANCE (rate above the null range; matched-excess CI includes 0).**

### 3a. Side by side (stats / CS), with CS minus stats in matched excess (95% CI, same class bootstrap draws)

| disagreement | outcome | cell | n stats / CS | hit rate stats / CS | null mean stats / CS | matched excess, pts, stats / CS | CS minus stats, matched (CI) |
|---|---|---|---|---|---|---|---|
| projected round != actual round | gp7 | all | 1285 / 1154 | 46.1% / 45.5% | 40.1% / 40.1% | +2.3 / +0.6 | -1.7 (-4.4 to +0.9) **no clear difference** |
| projected round != actual round | gp7 | projected earlier | 640 / 583 | 22.8% / 22.3% | 20.9% / 20.9% | +1.1 / +0.3 | -0.8 (-3.6 to +2.0) |
| projected round != actual round | gp7 | projected later | 645 / 571 | 69.1% / 69.2% | 59.3% / 59.3% | +3.4 / +0.8 | -2.6 (-6.1 to +0.8) |
| projected round != actual round | gp7 | actual round 1 | 127 / 71 | 46.5% / 49.3% | 42.6% / 42.6% | +3.8 / +6.8 | +3.0 (-6.1 to +12.3) |
| projected round != actual round | gp7 | actual round 2 | 212 / 192 | 59.0% / 56.2% | 54.1% / 54.1% | +6.5 / +3.6 | -2.9 (-9.8 to +3.1) |
| projected round != actual round | gp7 | actual rounds 3-4 | 449 / 422 | 56.3% / 52.8% | 49.3% / 49.3% | +2.3 / -1.1 | -3.5 (-7.5 to -0.5) |
| projected round != actual round | gp7 | actual rounds 5-7 | 497 / 469 | 31.2% / 33.9% | 24.4% / 24.4% | +0.1 / -0.0 | -0.1 (-4.8 to +3.9) |
| projected round != actual round | gp7_tie | all | 722 / 630 | 53.7% / 52.9% | 51.1% / 51.1% | +2.0 / +0.6 | -1.4 (-6.1 to +3.2) |
| projected round != actual round | gp7_tie | projected earlier | 281 / 251 | 52.0% / 51.8% | 51.4% / 51.4% | +1.5 / +1.4 | -0.2 (-7.1 to +6.4) |
| projected round != actual round | gp7_tie | projected later | 441 / 379 | 54.9% / 53.6% | 50.9% / 50.9% | +2.3 / +0.1 | -2.2 (-6.0 to +2.1) |
| projected round != actual round | gp7_tie | actual round 1 | 127 / 71 | 46.5% / 49.3% | 42.6% / 42.6% | +3.8 / +6.8 | +3.0 (-6.1 to +12.3) |
| projected round != actual round | gp7_tie | actual round 2 | 211 / 191 | 58.8% / 56.0% | 54.0% / 54.0% | +6.3 / +3.4 | -2.9 (-9.9 to +3.1) |
| projected round != actual round | gp7_tie | actual rounds 3-4 | 253 / 242 | 52.6% / 49.6% | 52.4% / 52.4% | -0.8 / -4.2 | -3.4 (-8.9 to +1.3) |
| projected round != actual round | gp7_tie | actual rounds 5-7 | 131 / 126 | 55.0% / 56.3% | 59.3% / 59.3% | -1.4 / +2.0 | +3.4 (-7.4 to +15.1) |
| projected round != actual round | reg | all | 1285 / 1154 | 45.4% / 45.9% | 37.2% / 37.2% | +2.8 / +1.7 | -1.1 (-3.1 to +1.1) |
| projected round != actual round | reg | projected earlier | 640 / 583 | 9.4% / 8.4% | 6.9% / 6.9% | +1.8 / +0.7 | -1.1 (-2.9 to +0.7) |
| projected round != actual round | reg | projected later | 645 / 571 | 81.1% / 84.2% | 67.7% / 67.7% | +3.8 / +2.8 | -1.0 (-3.7 to +1.7) |
| projected round != actual round | reg | actual round 1 | 127 / 71 | 48.8% / 56.3% | 36.1% / 36.1% | +12.7 / +20.5 | +7.8 (-1.7 to +17.7) |
| projected round != actual round | reg | actual round 2 | 212 / 192 | 66.0% / 63.0% | 63.8% / 63.8% | +7.7 / +4.5 | -3.2 (-11.5 to +4.1) |
| projected round != actual round | reg | actual rounds 3-4 | 449 / 422 | 57.2% / 55.2% | 48.7% / 48.7% | +1.1 / -0.6 | -1.7 (-4.2 to +0.9) |
| projected round != actual round | reg | actual rounds 5-7 | 497 / 469 | 24.9% / 29.0% | 15.2% / 15.2% | -0.2 / -0.1 | +0.1 (-1.9 to +2.1) |
| |projected slot - actual pick| >= 32 | gp7 | all | 914 / 693 | 47.2% / 44.4% | 39.0% / 39.0% | +3.8 / -0.2 | -4.0 (-7.3 to -0.8) |
| |projected slot - actual pick| >= 32 | gp7 | projected earlier | 455 / 352 | 20.4% / 19.0% | 19.8% / 19.8% | +0.7 / -0.1 | -0.8 (-4.4 to +3.0) |
| |projected slot - actual pick| >= 32 | gp7 | projected later | 459 / 341 | 73.6% / 70.7% | 58.2% / 58.2% | +6.9 / -0.2 | -7.1 (-11.4 to -3.0) |
| |projected slot - actual pick| >= 32 | gp7 | actual round 1 | 71 / 14 | 54.9% / 57.1% | 42.1% / 42.1% | +12.6 / +15.3 | +2.7 (-29.3 to +34.9) |
| |projected slot - actual pick| >= 32 | gp7 | actual round 2 | 127 / 85 | 66.9% / 60.0% | 55.5% / 55.5% | +11.8 / +3.6 | -8.2 (-16.0 to -1.9) |
| |projected slot - actual pick| >= 32 | gp7 | actual rounds 3-4 | 331 / 273 | 58.0% / 57.1% | 49.5% / 49.5% | +2.0 / -0.8 | -2.8 (-8.2 to +2.8) |
| |projected slot - actual pick| >= 32 | gp7 | actual rounds 5-7 | 385 / 321 | 29.9% / 29.0% | 22.1% / 22.1% | +1.1 / -1.3 | -2.4 (-7.6 to +2.2) |
| |projected slot - actual pick| >= 32 | gp7_tie | all | 478 / 335 | 58.2% / 55.8% | 51.8% / 51.8% | +4.1 / -0.1 | -4.2 (-8.9 to +0.8) |
| |projected slot - actual pick| >= 32 | gp7_tie | projected earlier | 172 / 115 | 54.1% / 58.3% | 53.7% / 53.7% | +0.0 / +2.8 | +2.7 (-4.7 to +9.9) |
| |projected slot - actual pick| >= 32 | gp7_tie | projected later | 306 / 220 | 60.5% / 54.5% | 50.9% / 50.9% | +6.3 / -1.6 | -7.9 (-12.7 to -2.8) |
| |projected slot - actual pick| >= 32 | gp7_tie | actual round 1 | 71 / 14 | 54.9% / 57.1% | 42.1% / 42.1% | +12.6 / +15.3 | +2.7 (-29.3 to +34.9) |
| |projected slot - actual pick| >= 32 | gp7_tie | actual round 2 | 126 / 85 | 66.7% / 60.0% | 55.5% / 55.5% | +11.6 / +3.6 | -8.0 (-15.4 to -1.9) |
| |projected slot - actual pick| >= 32 | gp7_tie | actual rounds 3-4 | 180 / 147 | 54.4% / 54.4% | 54.3% / 54.3% | -1.5 / -2.9 | -1.4 (-8.1 to +5.5) |
| |projected slot - actual pick| >= 32 | gp7_tie | actual rounds 5-7 | 101 / 89 | 56.4% / 53.9% | 60.1% / 60.1% | -1.4 / -1.5 | -0.0 (-9.8 to +10.4) |
| |projected slot - actual pick| >= 32 | reg | all | 914 / 693 | 45.8% / 45.6% | 35.7% / 35.7% | +3.2 / +0.7 | -2.5 (-4.0 to -0.9) |
| |projected slot - actual pick| >= 32 | reg | projected earlier | 455 / 352 | 6.6% / 4.8% | 5.9% / 5.9% | +0.7 / -0.6 | -1.3 (-2.7 to +0.2) |
| |projected slot - actual pick| >= 32 | reg | projected later | 459 / 341 | 84.7% / 87.7% | 65.9% / 65.9% | +5.6 / +2.0 | -3.6 (-6.1 to -1.1) |
| |projected slot - actual pick| >= 32 | reg | actual round 1 | 71 / 14 | 57.7% / 71.4% | 34.7% / 34.7% | +22.8 / +37.4 | +14.7 (-10.4 to +38.3) |
| |projected slot - actual pick| >= 32 | reg | actual round 2 | 127 / 85 | 74.8% / 76.5% | 67.9% / 67.9% | +8.7 / +5.7 | -3.0 (-11.4 to +4.8) |
| |projected slot - actual pick| >= 32 | reg | actual rounds 3-4 | 331 / 273 | 59.8% / 60.8% | 49.1% / 49.1% | +0.4 / -1.2 | -1.6 (-4.3 to +1.0) |
| |projected slot - actual pick| >= 32 | reg | actual rounds 5-7 | 385 / 321 | 22.1% / 23.4% | 12.1% / 12.1% | +0.1 / -0.7 | -0.8 (-3.2 to +1.5) |

### 3b. stats on the common set: primary disagreement, gp7 (all cells)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 1285 | 592 | 46.1% (44%-48%) | 40.1% (38%-42%) | 0.000 | +5.9 (+4.1 to +7.8) | +2.3 (+0.6 to +4.0) | -1.7 to +1.6 |
| projected earlier | 640 | 146 | 22.8% (20%-26%) | 20.9% (19%-23%) | 0.018 | +1.9 (+0.3 to +3.5) | +1.1 (-0.2 to +2.5) | -1.8 to +1.7 |
| projected later | 645 | 446 | 69.1% (65%-74%) | 59.3% (57%-61%) | 0.000 | +9.8 (+7.1 to +12.7) | +3.4 (+0.8 to +6.1) | -2.0 to +1.9 |
| size 1-31 picks | 371 | 161 | 43.4% (37%-50%) | 46.2% (40%-52%) | 0.816 | -2.8 (-8.1 to +2.9) | -2.0 (-6.7 to +3.5) | -5.2 to +5.4 |
| size 32-63 picks | 496 | 239 | 48.2% (44%-53%) | 43.6% (39%-48%) | 0.017 | +4.6 (+0.5 to +8.9) | +3.5 (-0.0 to +7.3) | -3.8 to +3.8 |
| size 64-127 picks | 367 | 173 | 47.1% (44%-50%) | 39.2% (36%-42%) | 0.000 | +7.9 (+4.5 to +11.1) | +3.0 (+0.5 to +5.4) | -3.2 to +3.0 |
| size 128+ picks | 51 | 19 | 37.3% (24%-55%) | 31.2% (27%-36%) | 0.003 | +6.1 (-7.0 to +23.6) | +7.1 (-2.7 to +18.6) | -4.4 to +4.5 |
| actual round 1 | 127 | 59 | 46.5% (36%-59%) | 42.6% (40%-45%) | 0.002 | +3.9 (-5.5 to +13.7) | +3.8 (-5.5 to +13.7) | -2.4 to +2.6 |
| actual round 2 | 212 | 125 | 59.0% (52%-66%) | 54.1% (49%-59%) | 0.036 | +4.9 (-1.6 to +11.7) | +6.5 (-0.5 to +13.6) | -5.1 to +5.4 |
| actual rounds 3-4 | 449 | 253 | 56.3% (52%-61%) | 49.3% (45%-53%) | 0.000 | +7.0 (+3.2 to +10.9) | +2.3 (-0.5 to +5.4) | -3.6 to +3.6 |
| actual rounds 5-7 | 497 | 155 | 31.2% (28%-34%) | 24.4% (22%-27%) | 0.000 | +6.7 (+3.1 to +9.9) | +0.1 (-2.9 to +3.1) | -2.4 to +2.1 |
| forwards | 797 | 367 | 46.0% (43%-49%) | 40.5% (38%-43%) | 0.000 | +5.6 (+2.9 to +8.0) | +1.4 (-1.0 to +3.9) | -2.1 to +2.1 |
| defensemen | 488 | 225 | 46.1% (43%-49%) | 39.6% (37%-43%) | 0.000 | +6.5 (+3.5 to +9.1) | +3.7 (+0.2 to +6.9) | -2.7 to +2.5 |
| earlier, actual round 1 | 0 | 0 | - (---) | - (0%-0%) | 0.000 | - (- to -) | - (- to -) | - to - |
| earlier, actual round 2 | 71 | 37 | 52.1% (41%-62%) | 42.7% (32%-54%) | 0.059 | +9.4 (-0.6 to +18.1) | +9.3 (-0.5 to +18.0) | -11.0 to +11.6 |
| earlier, actual rounds 3-4 | 190 | 49 | 25.8% (20%-33%) | 24.4% (21%-28%) | 0.260 | +1.4 (-1.5 to +4.9) | +1.4 (-1.4 to +4.9) | -3.8 to +3.8 |
| earlier, actual rounds 5-7 | 379 | 60 | 15.8% (13%-19%) | 16.5% (15%-18%) | 0.801 | -0.7 (-2.8 to +1.7) | -0.6 (-2.8 to +1.9) | -1.6 to +1.5 |
| later, actual round 1 | 127 | 59 | 46.5% (36%-59%) | 42.6% (40%-45%) | 0.002 | +3.9 (-5.5 to +13.7) | +3.8 (-5.5 to +13.7) | -2.4 to +2.6 |
| later, actual round 2 | 141 | 88 | 62.4% (55%-70%) | 57.4% (53%-62%) | 0.009 | +5.0 (-1.4 to +12.0) | +5.0 (-1.3 to +12.1) | -3.8 to +4.2 |
| later, actual rounds 3-4 | 259 | 204 | 78.8% (74%-84%) | 75.7% (72%-80%) | 0.069 | +3.1 (-0.8 to +7.1) | +3.0 (-0.9 to +7.1) | -4.0 to +4.1 |
| later, actual rounds 5-7 | 118 | 95 | 80.5% (73%-87%) | 79.0% (70%-87%) | 0.373 | +1.5 (-4.0 to +7.1) | +2.1 (-4.0 to +8.5) | -8.9 to +7.9 |

### 3c. CS on the common set: primary disagreement, gp7 (all cells)

| cell | disagreements (with result) | hits | hit rate (95% CI, classes) | null mean (95% range) | share of shuffles >= observed | raw excess, pts (CI) | matched excess, pts (CI) | matched excess null range |
|---|---|---|---|---|---|---|---|---|
| all | 1154 | 525 | 45.5% (44%-48%) | 40.1% (38%-42%) | 0.000 | +5.4 (+3.2 to +7.5) | +0.6 (-0.9 to +1.9) | -1.7 to +1.6 |
| projected earlier | 583 | 130 | 22.3% (20%-25%) | 20.9% (19%-23%) | 0.065 | +1.4 (-0.7 to +3.4) | +0.3 (-1.6 to +2.2) | -1.8 to +1.7 |
| projected later | 571 | 395 | 69.2% (66%-73%) | 59.3% (57%-61%) | 0.000 | +9.8 (+7.1 to +12.4) | +0.8 (-1.4 to +2.8) | -2.0 to +1.9 |
| size 1-31 picks | 461 | 217 | 47.1% (43%-51%) | 46.2% (40%-52%) | 0.381 | +0.9 (-2.4 to +4.4) | +1.0 (-2.4 to +4.2) | -5.2 to +5.4 |
| size 32-63 picks | 437 | 191 | 43.7% (39%-49%) | 43.6% (39%-48%) | 0.474 | +0.1 (-4.5 to +5.0) | -1.1 (-4.3 to +1.9) | -3.8 to +3.8 |
| size 64-127 picks | 246 | 114 | 46.3% (40%-54%) | 39.2% (36%-42%) | 0.000 | +7.1 (+0.4 to +14.3) | +0.5 (-3.8 to +5.2) | -3.2 to +3.0 |
| size 128+ picks | 10 | 3 | 30.0% (0%-50%) | 31.2% (27%-36%) | 0.681 | -1.2 (-31.9 to +19.6) | -10.5 (-54.3 to +16.1) | -4.4 to +4.5 |
| actual round 1 | 71 | 35 | 49.3% (40%-58%) | 42.6% (40%-45%) | 0.000 | +6.7 (-0.8 to +14.0) | +6.8 (-0.4 to +13.9) | -2.4 to +2.6 |
| actual round 2 | 192 | 108 | 56.2% (52%-60%) | 54.1% (49%-59%) | 0.210 | +2.2 (-2.5 to +6.6) | +3.6 (-0.7 to +7.4) | -5.1 to +5.4 |
| actual rounds 3-4 | 422 | 223 | 52.8% (49%-57%) | 49.3% (45%-53%) | 0.053 | +3.5 (-0.9 to +7.2) | -1.1 (-4.0 to +1.0) | -3.6 to +3.6 |
| actual rounds 5-7 | 469 | 159 | 33.9% (30%-37%) | 24.4% (22%-27%) | 0.000 | +9.5 (+6.0 to +13.0) | -0.0 (-3.3 to +2.9) | -2.4 to +2.1 |
| forwards | 724 | 315 | 43.5% (41%-46%) | 40.5% (38%-43%) | 0.005 | +3.0 (-0.7 to +6.5) | -0.6 (-2.8 to +1.4) | -2.1 to +2.1 |
| defensemen | 430 | 210 | 48.8% (43%-55%) | 39.6% (37%-43%) | 0.000 | +9.2 (+4.3 to +14.2) | +2.6 (-1.3 to +6.2) | -2.7 to +2.5 |
| earlier, actual round 1 | 0 | 0 | - (---) | - (0%-0%) | 0.000 | - (- to -) | - (- to -) | - to - |
| earlier, actual round 2 | 64 | 31 | 48.4% (36%-60%) | 42.7% (32%-54%) | 0.152 | +5.7 (-5.3 to +17.6) | +5.4 (-5.6 to +16.2) | -11.0 to +11.6 |
| earlier, actual rounds 3-4 | 181 | 45 | 24.9% (22%-28%) | 24.4% (21%-28%) | 0.422 | +0.5 (-4.0 to +4.1) | +0.2 (-4.0 to +3.5) | -3.8 to +3.8 |
| earlier, actual rounds 5-7 | 338 | 54 | 16.0% (12%-20%) | 16.5% (15%-18%) | 0.744 | -0.5 (-3.0 to +2.1) | -0.5 (-3.0 to +2.0) | -1.6 to +1.5 |
| later, actual round 1 | 71 | 35 | 49.3% (40%-58%) | 42.6% (40%-45%) | 0.000 | +6.7 (-0.8 to +14.0) | +6.8 (-0.4 to +13.9) | -2.4 to +2.6 |
| later, actual round 2 | 128 | 77 | 60.2% (55%-65%) | 57.4% (53%-62%) | 0.091 | +2.8 (-2.6 to +7.5) | +2.7 (-2.9 to +7.3) | -3.8 to +4.2 |
| later, actual rounds 3-4 | 241 | 178 | 73.9% (68%-78%) | 75.7% (72%-80%) | 0.808 | -1.8 (-5.0 to +0.8) | -2.1 (-5.2 to +0.4) | -4.0 to +4.1 |
| later, actual rounds 5-7 | 131 | 105 | 80.2% (73%-87%) | 79.0% (70%-87%) | 0.399 | +1.1 (-5.6 to +7.3) | +1.2 (-5.5 to +7.2) | -8.9 to +7.9 |

## 4. The 15 largest disagreements each way where the regular (200+ gp7) outcome went the stats' way (facts only)

### 4a. Stats projected him much earlier than he was picked; he played 200+ NHL games in 7 seasons

| player | class | pos | stats projected slot | actual pick | slot's expected gp7 | gp7 | career NHL GP |
|---|---|---|---|---|---|---|---|
| Anton Stralman | 2005 | D | 74 (rd 3) | 216 (rd 7, TOR) | 18 | 265 | 938 |
| Andrew Mangiapane | 2015 | F | 45 (rd 2) | 166 (rd 6, CGY) | 24 | 260 | 581 |
| Ondrej Kase | 2014 | F | 84 (rd 3) | 205 (rd 7, ANA) | 20 | 207 | 258 |
| Matt D'Agostini | 2005 | F | 77 (rd 3) | 190 (rd 6, MTL) | 21 | 238 | 324 |
| Mark Stone | 2010 | F | 66 (rd 3) | 178 (rd 6, OTT) | 23 | 249 | 797 |
| Patric Hornqvist | 2005 | F | 125 (rd 4) | 230 (rd 7, NSH) | 17 | 263 | 901 |
| Philipp Kurashev | 2018 | F | 30 (rd 1) | 120 (rd 4, CHI) | 36 | 317 | 360 |
| Brendan Gallagher | 2010 | F | 63 (rd 3) | 147 (rd 5, MTL) | 28 | 324 | 934 |
| Esa Lindell | 2012 | D | 6 (rd 1) | 74 (rd 3, DAL) | 51 | 239 | 793 |
| Will Butcher | 2013 | D | 57 (rd 2) | 123 (rd 5, COL) | 35 | 215 | 275 |
| Yegor Sharangovich | 2018 | F | 79 (rd 3) | 141 (rd 5, NJD) | 29 | 360 | 473 |
| Jamie Benn | 2007 | F | 67 (rd 3) | 129 (rd 5, DAL) | 33 | 344 | 1284 |
| Ondrej Palat | 2011 | F | 147 (rd 5) | 208 (rd 7, TBL) | 18 | 363 | 939 |
| Connor Carrick | 2012 | D | 77 (rd 3) | 137 (rd 5, WSH) | 29 | 201 | 242 |
| Brayden Point | 2014 | F | 22 (rd 1) | 79 (rd 3, TBL) | 50 | 351 | 750 |

### 4b. Stats projected him much later than he was picked; he played under 200 NHL games in 7 seasons

Player-level table omitted from this public copy (named lists of players below their draft slot are held back pending the
owner's decision, PREREG s7). The generator (disagreement_scorecard.py) reproduces it from the data.

Pool sizes: projected earlier and 200+ gp7: 83 of 979 projected-earlier disagreements; projected later and under 200 gp7: 853 of 1023.

These lists use the regular (200+ gp7) outcome. Outcomes can also reflect injuries, opportunity and team depth; the rows describe draft decisions, not players.
