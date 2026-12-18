# EXPLORATORY: does the stats projection trickle down by round, like the teams' rounds? (NHL draft 2005-2019)

**EXPLORATORY.** Owner question 12/17, method committed then computed 12/18, after the preregistered test read (PREREG s9). Not evidence for any preregistered call. Not for the page or posts without a blind audit. Script: `exploratory/trickle_down.py`; all cells with CIs: `exploratory/trickle_down.csv`.

## Plain-English answer (written after reading the results below; method committed first, commit f9f88633)

**Yes, our projection trickles down, clearly, but less steeply than the teams' actual rounds. By the fixed rule it is also
less steep than Central Scouting's (CS) projection for all skaters and forwards: CS puts more of the eventual regulars in its
rounds 1-2 (76% vs 72%; +4.7 points, CI +0.5 to +8.5, lower bound near 0). The round-1 / rounds 5-7 ratio alone is about equal
(CS 8.8x, stats 8.7x). Defensemen: as steep as CS.**

- **The table (2,857 skaters drafted 2005-2019; share who became NHL regulars, 200+ games in 7 seasons):**

| round | teams' actual round | our stats-projected round | random order (no information) |
|---|---|---|---|
| 1 | 62% | 53% | 17% |
| 2 | 24% | 22% | 17% |
| 3 | 9% | 15% | 17% |
| 4 | 9% | 8% | 18% |
| 5 | 5% | 8% | 17% |
| 6 | 5% | 6% | 17% |
| 7 | 3% | 6% | 17% |

  Every ranking has the same number of players in each round (about 390-440); only who is in which round differs. A random
  order gives about 17% in every round: that is what "no information" looks like.
- **How steep.** Round-1 regular rate divided by rounds 5-7: teams 14.7x (CI 10.7-22.2), our stats 7.8x (6.1-10.9), random
  1.0x (0.8-1.3). Share of all regulars placed in rounds 1-2: teams 75%, stats 66%, random 30%. By the rule fixed in advance the
  stats **trickle down** (far above random) and are **less steep than the teams** (actual minus stats: +6.9x, CI +3.8 to +12.4;
  +9.5 points, CI +6.2 to +13.0). Where the stats lose ground: their round 1 has fewer regulars (53% vs 62%), and their rounds
  3 and 5-7 hold more (players the teams took earlier and who made it).
- **Forwards and defensemen both trickle down:** forwards 7.1x / 65% (teams 14.2x / 75%), defensemen 9.3x / 68% (teams 15.3x /
  74%). Both less steep than the teams.
- **Central Scouting, same 1,873 players (2008-2019, CS-ranked):** steepness CS 8.8x vs stats 8.7x (difference +0.1x, CI -2.1
  to +3.0: the same); share of regulars in rounds 1-2 CS 76% vs stats 72% (+4.7 points, CI +0.5 to +8.5; by the rule, stats
  "less steep than CS" on that one number). Teams on that subset: 17.2x and 80%. By position: forwards CS +7.6 points (CI +2.6
  to +12.1), defensemen no difference (-1.7, CI -7.8 to +5.0).
- **The teams' column has a built-in head start.** Draft round partly causes the outcome: a first-rounder gets more ice time,
  call-ups and patience than a seventh-rounder with the same talent. The stats and CS columns get no such help (a player we put
  in round 1 whom a team took in round 5 is handled like a 5th-rounder). So "less steep than the teams" is expected even for a
  ranking as good as the teams'; how much of the gap is the head start cannot be separated here.
- **Preliminary (2020-2021 classes, short careers, 100+ games in 5 seasons):** same shape. Round 1: teams 64%, stats 54%, random
  14%; rounds 1-2 share of 100-game players: teams 93%, stats 74%, random 30%. Short windows magnify the head start (early NHL
  games go to high picks). Defensemen here are too few to read (14-27 per round; the teams had none in rounds 5-7, so their
  steepness is unbounded; the first run printed those D steepness CIs as "nan" and a D call of "as steep", see the note in
  section 3). Class 2022 is too early (its 5-season window ends with 2026-27).
- **Bottom line:** grouping players by our projected round sorts NHL careers strongly (round 1 is 8x round 5-7, random is 1x).
  By the fixed rule it is less steep than the teams' actual rounds (which carry their own head start) and, for all skaters and
  forwards, less steep than Central Scouting's lists: CS concentrates slightly more regulars in rounds 1-2 (+4.7 points, CI
  lower bound near 0), though its round-1 / rounds 5-7 ratio is the same as ours. Defensemen: as steep as CS. Preliminary
  2020-21 defensemen rows: too small to read. Development classes, drafted players only.

## Caveats

- **EXPLORATORY.** Chosen and run after the preregistered test read (PREREG s9). Not evidence for P1/P2/P3.
- **Head start for the teams' column.** Draft round partly causes the outcome: a first-rounder gets more ice time, more call-ups
  and more patience than a seventh-rounder with the same talent. The actual-round column carries that built-in head start; the
  stats and CS columns have none (a player the stats put in round 1 but the team took in round 5 is treated like a 5th-rounder).
- **Development classes.** 2005-2019 are the classes the rating was built on. The back-test ratings are leave-one-class-out and
  the fit target was draft order, not careers, but careers of these classes were looked at during development.
- **Drafted players only.** Undrafted players who made the NHL are not in any column.
- CS lists are public and teams may anchor on them; the CS-ranked subset drops the ~18% of drafted skaters CS did not rank (mostly
  late picks) and ~25 known name-match misses (AUDIT_scouts_vs_stats.md). The class bootstrap holds the projections fixed.
- Career points depend on career length (older classes have had longer careers); compare columns within a table, not across eras.

## Method (fixed before any result was computed; script and this section committed before the first run)

**Players (main).** Drafted skaters of classes 2005-2019 with a frozen back-test stats rating (`page_ratings_2005_2026.csv`,
label "back-test": each class rated by the model refit on the other 14 classes). Same set as the disagreement scorecard
(2,857). Goalies excluded.

**Rankings compared (same players):**
- **Actual:** the round the team drafted him in.
- **Stats:** projected round from the projected-slot method (scouts_vs_stats_by_round.py / disagreement_scorecard.py): within each
  class, sort the set's actual overall picks; the k-th player by `rating_rank` gets the k-th pick; projected round = that pick's
  real round. So every ranking puts exactly as many players in each round of a class as the teams did; only WHO differs.
- **Central Scouting (CS), 2008-2019:** final North American / International skater rank merged into one class order by the
  study's frozen mapping (`css_join` + `css_predict`). Only on the CS-ranked subset (rated skaters with a CS final rank); on that
  subset the stats and actual rounds are recomputed within the subset and shown side by side.
- **Random baseline:** the class order shuffled 1,000 times (seed 20261218), same slot method. Shows what "no information" looks
  like: every round gets roughly the overall rate.

**Outcomes (per player):** regular = 200+ NHL regular-season games in season start years Y..Y+6 (gp7, the study's definition);
played any NHL game (gp7 > 0); 100+ gp7; median gp7; mean career NHL regular-season points per player (all seasons on the cached
player page, 0 for players with no NHL games; career length differs by class, so this column favours older classes equally for
every ranking).

**Per round 1-7 and ranking:** n and each outcome. 95% CIs: class-cluster bootstrap (resample classes with replacement, 2,000 reps,
same seed) for rates and mean points (none for medians); random baseline: mean and 2.5-97.5 percentile range over shuffles.

**Summary numbers per ranking (all, forwards, defensemen):**
- **Steepness:** round-1 regular rate / rounds 5-7 regular rate (pooled rounds 5-7).
- **Concentration:** share of all regulars that the ranking put in its rounds 1-2.
- Paired differences (same bootstrap draws): actual minus stats, and (CS subset) CS minus stats, for both numbers.

**Forwards vs defensemen:** projected rounds are computed on the full class set (as on the page), then rows are split by position.

**Preliminary (short careers):** classes 2020-2021 (frozen model, "not used for fitting"; rated skaters), outcome 100+ NHL GP in
the first 5 seasons (gp5, the H2 outcome), any NHL game in 5 seasons, median gp5, mean career points; same rankings including CS
on its subset. Class 2022: its 5-season window ends with 2026-27 (in progress), so it is reported as too early. With 2 classes,
the cluster bootstrap has only 2 clusters, so CIs there use a player bootstrap within class instead (stated as such).

**Reading rule (fixed now).**
- "Our projection trickles down": the stats ranking's steepness CI lower bound and concentration CI lower bound are both above the
  random baseline's 97.5th percentile. Otherwise "no clear trickle-down".
- "As steep as the teams' rounds": the CI of actual minus stats includes 0 for both numbers; "less steep" if either CI is above
  0 (actual steeper); "steeper" if either is below 0 and neither above. Same wording for CS vs stats.
- Monotone check (descriptive): number of rounds 2-7 whose regular rate is below the previous round's.
- Teams' rounds partly cause their own outcomes (round-1 picks get more NHL chances), so the actual column has a built-in head
  start that the stats and CS columns do not; "as steep as teams" is therefore a high bar.

## 1. Main: 2005-2019 rated skaters (2,857), actual round vs stats-projected round

Career points: NHL regular-season points on the cached player pages (0 rated skaters without a cached page in any set, counted as 0).

### 2005-2019: all skaters, regular (200+ gp7) by round

| round | actual: regular (200+ gp7) (95% CI) | stats: regular (200+ gp7) (95% CI) | random: regular (200+ gp7) (95% range) |
|---|---|---|---|
| 1 | 62% (58%-66%), n 437 | 53% (48%-57%), n 437 | 17% (14%-21%) |
| 2 | 24% (21%-26%), n 420 | 22% (18%-27%), n 420 | 17% (14%-21%) |
| 3 | 9% (6%-13%), n 390 | 15% (12%-18%), n 390 | 17% (14%-21%) |
| 4 | 9% (6%-12%), n 411 | 8% (5%-11%), n 411 | 18% (14%-21%) |
| 5 | 5% (3%-7%), n 402 | 8% (6%-10%), n 402 | 17% (14%-21%) |
| 6 | 5% (3%-7%), n 393 | 6% (4%-9%), n 393 | 17% (14%-21%) |
| 7 | 3% (1%-5%), n 404 | 6% (3%-9%), n 404 | 17% (14%-21%) |

### 2005-2019: other outcomes by round (all skaters; CIs in the CSV)

| round | actual: any NHL game (7 seasons) | actual: 100+ gp7 | actual: median gp7 | actual: career pts / player | stats: any NHL game (7 seasons) | stats: 100+ gp7 | stats: median gp7 | stats: career pts / player | random: any NHL game (7 seasons) | random: 100+ gp7 | random: median gp7 | random: career pts / player |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 95% | 77% | 273 | 279 | 85% | 63% | 226 | 240 | 49% | 27% | 1 | 76 |
| 2 | 69% | 40% | 52 | 81 | 64% | 36% | 29 | 83 | 49% | 27% | 1 | 75 |
| 3 | 52% | 19% | 1 | 50 | 52% | 27% | 1 | 65 | 49% | 27% | 1 | 76 |
| 4 | 42% | 17% | 0 | 36 | 45% | 20% | 0 | 41 | 49% | 27% | 1 | 76 |
| 5 | 32% | 10% | 0 | 26 | 35% | 15% | 0 | 34 | 49% | 27% | 1 | 76 |
| 6 | 29% | 10% | 0 | 24 | 31% | 11% | 0 | 27 | 49% | 27% | 1 | 75 |
| 7 | 21% | 7% | 0 | 15 | 30% | 11% | 0 | 22 | 49% | 27% | 1 | 75 |

### 2005-2019: summary (all skaters)

| ranking | steepness: round-1 / rounds 5-7 regular (200+ gp7) rate (95% CI) | concentration: share of all regulars in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 14.7x (10.7x to 22.2x) | 75% (71%-79%) | 6 |
| stats | 7.8x (6.1x to 10.9x) | 66% (61%-70%) | 5 |
| random | 1.0x (0.8x to 1.3x) | 30% (27%-34%) | - |

- Stats trickle-down (all): **TRICKLES DOWN** (steepness CI low 6.1x vs random high 1.3x; concentration CI low 61% vs random high 34%).
- actual minus stats (all): steepness +6.9x (+3.8x to +12.4x); concentration +9.5 pts (+6.2 to +13.0): **stats LESS STEEP than actual**.

### 2005-2019: forwards, regular (200+ gp7) by round

| round | actual: regular (200+ gp7) (95% CI) | stats: regular (200+ gp7) (95% CI) | random: regular (200+ gp7) (95% range) |
|---|---|---|---|
| 1 | 68% (62%-74%), n 286 | 54% (49%-60%), n 296 | 19% (15%-24%) |
| 2 | 25% (21%-30%), n 260 | 23% (17%-30%), n 267 | 19% (15%-24%) |
| 3 | 10% (6%-15%), n 249 | 18% (14%-23%), n 250 | 19% (15%-24%) |
| 4 | 10% (7%-12%), n 261 | 9% (5%-13%), n 243 | 19% (15%-24%) |
| 5 | 6% (3%-10%), n 244 | 9% (6%-12%), n 241 | 19% (15%-24%) |
| 6 | 5% (2%-8%), n 254 | 6% (3%-10%), n 250 | 19% (15%-24%) |
| 7 | 3% (1%-5%), n 234 | 7% (4%-12%), n 241 | 19% (15%-24%) |

### 2005-2019: summary (forwards)

| ranking | steepness: round-1 / rounds 5-7 regular (200+ gp7) rate (95% CI) | concentration: share of all regulars in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 14.2x (9.6x to 23.1x) | 75% (71%-80%) | 6 |
| stats | 7.1x (5.2x to 10.4x) | 65% (59%-70%) | 4 |
| random | 1.0x (0.7x to 1.3x) | 30% (26%-35%) | - |

- Stats trickle-down (F): **TRICKLES DOWN** (steepness CI low 5.2x vs random high 1.3x; concentration CI low 59% vs random high 35%).
- actual minus stats (F): steepness +7.1x (+3.5x to +14.4x); concentration +10.7 pts (+5.7 to +15.9): **stats LESS STEEP than actual**.

### 2005-2019: defensemen, regular (200+ gp7) by round

| round | actual: regular (200+ gp7) (95% CI) | stats: regular (200+ gp7) (95% CI) | random: regular (200+ gp7) (95% range) |
|---|---|---|---|
| 1 | 52% (42%-62%), n 151 | 50% (42%-56%), n 141 | 14% (9%-19%) |
| 2 | 21% (15%-27%), n 160 | 21% (14%-28%), n 153 | 14% (9%-19%) |
| 3 | 8% (3%-14%), n 141 | 10% (5%-15%), n 140 | 14% (9%-19%) |
| 4 | 8% (4%-13%), n 150 | 6% (2%-10%), n 168 | 14% (9%-20%) |
| 5 | 3% (0%-7%), n 158 | 6% (3%-9%), n 161 | 14% (9%-19%) |
| 6 | 4% (2%-7%), n 139 | 6% (2%-11%), n 143 | 14% (9%-19%) |
| 7 | 3% (1%-6%), n 170 | 4% (1%-9%), n 163 | 14% (9%-19%) |

### 2005-2019: summary (defensemen)

| ranking | steepness: round-1 / rounds 5-7 regular (200+ gp7) rate (95% CI) | concentration: share of all regulars in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 15.3x (10.1x to 29.8x) | 74% (66%-83%) | 4 |
| stats | 9.3x (7.1x to 14.0x) | 68% (61%-74%) | 5 |
| random | 1.0x (0.6x to 1.5x) | 30% (23%-37%) | - |

- Stats trickle-down (D): **TRICKLES DOWN** (steepness CI low 7.1x vs random high 1.5x; concentration CI low 61% vs random high 37%).
- actual minus stats (D): steepness +6.0x (+2.3x to +16.5x); concentration +6.6 pts (+1.4 to +12.3): **stats LESS STEEP than actual**.

## 2. Central Scouting subset: 2008-2019 rated skaters with a CS final rank (1873 of 2276); all rankings recomputed within the subset

### CS subset 2008-2019: all skaters, regular (200+ gp7) by round

| round | actual: regular (200+ gp7) (95% CI) | stats: regular (200+ gp7) (95% CI) | CS: regular (200+ gp7) (95% CI) | random: regular (200+ gp7) (95% range) |
|---|---|---|---|---|
| 1 | 65% (61%-69%), n 350 | 56% (51%-60%), n 350 | 62% (59%-65%), n 350 | 21% (17%-24%) |
| 2 | 25% (22%-28%), n 328 | 24% (19%-29%), n 328 | 23% (21%-25%), n 328 | 20% (17%-25%) |
| 3 | 10% (7%-13%), n 283 | 16% (13%-20%), n 283 | 10% (7%-14%), n 283 | 21% (16%-25%) |
| 4 | 8% (5%-11%), n 276 | 8% (4%-13%), n 276 | 6% (4%-8%), n 276 | 20% (16%-25%) |
| 5 | 5% (2%-7%), n 249 | 6% (4%-8%), n 249 | 9% (5%-13%), n 249 | 21% (16%-25%) |
| 6 | 5% (2%-9%), n 202 | 6% (3%-10%), n 202 | 6% (2%-11%), n 202 | 21% (15%-27%) |
| 7 | 1% (0%-2%), n 185 | 8% (4%-12%), n 185 | 5% (2%-9%), n 185 | 20% (15%-26%) |

### CS subset 2008-2019: other outcomes by round (all skaters; CIs in the CSV)

| round | actual: any NHL game (7 seasons) | actual: 100+ gp7 | actual: median gp7 | actual: career pts / player | stats: any NHL game (7 seasons) | stats: 100+ gp7 | stats: median gp7 | stats: career pts / player | CS: any NHL game (7 seasons) | CS: 100+ gp7 | CS: median gp7 | CS: career pts / player | random: any NHL game (7 seasons) | random: 100+ gp7 | random: median gp7 | random: career pts / player |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 97% | 80% | 280 | 274 | 88% | 68% | 240 | 247 | 95% | 75% | 264 | 256 | 54% | 31% | 4 | 86 |
| 2 | 73% | 43% | 65 | 84 | 68% | 38% | 42 | 79 | 68% | 39% | 40 | 86 | 54% | 31% | 4 | 86 |
| 3 | 52% | 21% | 1 | 50 | 54% | 30% | 3 | 68 | 49% | 22% | 0 | 49 | 54% | 31% | 4 | 86 |
| 4 | 41% | 17% | 0 | 33 | 45% | 19% | 0 | 37 | 39% | 17% | 0 | 29 | 54% | 31% | 4 | 84 |
| 5 | 34% | 10% | 0 | 23 | 33% | 14% | 0 | 32 | 35% | 18% | 0 | 38 | 54% | 31% | 5 | 85 |
| 6 | 29% | 12% | 0 | 28 | 34% | 14% | 0 | 28 | 31% | 10% | 0 | 24 | 54% | 31% | 5 | 85 |
| 7 | 15% | 4% | 0 | 10 | 27% | 12% | 0 | 24 | 30% | 11% | 0 | 31 | 54% | 31% | 5 | 85 |

### CS subset 2008-2019: summary (all skaters)

| ranking | steepness: round-1 / rounds 5-7 regular (200+ gp7) rate (95% CI) | concentration: share of all regulars in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 17.2x (12.2x to 28.5x) | 80% (77%-84%) | 5 |
| stats | 8.7x (6.4x to 13.1x) | 72% (67%-76%) | 4 |
| CS | 8.8x (6.1x to 13.9x) | 76% (72%-80%) | 5 |
| random | 1.0x (0.8x to 1.3x) | 36% (32%-40%) | - |

- Stats trickle-down (all): **TRICKLES DOWN** (steepness CI low 6.4x vs random high 1.3x; concentration CI low 67% vs random high 40%).
- actual minus stats (all): steepness +8.5x (+4.1x to +18.6x); concentration +8.9 pts (+5.4 to +12.5): **stats LESS STEEP than actual**.
- CS minus stats (all): steepness +0.1x (-2.1x to +3.0x); concentration +4.7 pts (+0.5 to +8.5): **stats LESS STEEP than CS**.

### CS subset 2008-2019: forwards, regular (200+ gp7) by round

| round | actual: regular (200+ gp7) (95% CI) | stats: regular (200+ gp7) (95% CI) | CS: regular (200+ gp7) (95% CI) | random: regular (200+ gp7) (95% range) |
|---|---|---|---|---|
| 1 | 67% (61%-73%), n 233 | 58% (52%-64%), n 230 | 62% (55%-68%), n 238 | 22% (17%-27%) |
| 2 | 26% (20%-32%), n 202 | 24% (16%-32%), n 207 | 26% (23%-29%), n 210 | 22% (18%-28%) |
| 3 | 12% (8%-16%), n 175 | 19% (14%-25%), n 179 | 10% (6%-15%), n 176 | 22% (17%-28%) |
| 4 | 9% (6%-12%), n 180 | 9% (4%-14%), n 163 | 6% (4%-8%), n 174 | 22% (16%-28%) |
| 5 | 6% (2%-10%), n 148 | 9% (5%-14%), n 144 | 13% (7%-19%), n 151 | 23% (17%-28%) |
| 6 | 6% (2%-11%), n 128 | 6% (3%-9%), n 131 | 8% (3%-13%), n 116 | 22% (15%-30%) |
| 7 | 1% (0%-3%), n 108 | 9% (5%-14%), n 120 | 5% (1%-10%), n 109 | 22% (16%-30%) |

### CS subset 2008-2019: summary (forwards)

| ranking | steepness: round-1 / rounds 5-7 regular (200+ gp7) rate (95% CI) | concentration: share of all regulars in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 14.3x (9.9x to 24.3x) | 79% (75%-83%) | 5 |
| stats | 7.1x (4.8x to 11.7x) | 69% (63%-74%) | 5 |
| CS | 7.1x (4.8x to 10.8x) | 77% (72%-81%) | 5 |
| random | 1.0x (0.7x to 1.3x) | 36% (31%-41%) | - |

- Stats trickle-down (F): **TRICKLES DOWN** (steepness CI low 4.8x vs random high 1.3x; concentration CI low 63% vs random high 41%).
- actual minus stats (F): steepness +7.1x (+2.5x to +16.0x); concentration +9.9 pts (+4.4 to +15.6): **stats LESS STEEP than actual**.
- CS minus stats (F): steepness -0.1x (-3.1x to +2.5x); concentration +7.6 pts (+2.6 to +12.1): **stats LESS STEEP than CS**.

### CS subset 2008-2019: defensemen, regular (200+ gp7) by round

| round | actual: regular (200+ gp7) (95% CI) | stats: regular (200+ gp7) (95% CI) | CS: regular (200+ gp7) (95% CI) | random: regular (200+ gp7) (95% range) |
|---|---|---|---|---|
| 1 | 61% (52%-69%), n 117 | 52% (45%-60%), n 120 | 62% (54%-68%), n 112 | 17% (12%-23%) |
| 2 | 24% (17%-31%), n 126 | 25% (18%-31%), n 121 | 19% (13%-24%), n 118 | 17% (11%-23%) |
| 3 | 7% (2%-14%), n 108 | 12% (5%-19%), n 104 | 10% (6%-15%), n 107 | 17% (11%-25%) |
| 4 | 6% (2%-11%), n 96 | 6% (2%-13%), n 113 | 7% (3%-12%), n 102 | 17% (11%-24%) |
| 5 | 3% (0%-8%), n 101 | 1% (0%-3%), n 105 | 3% (0%-6%), n 98 | 17% (10%-24%) |
| 6 | 4% (0%-8%), n 74 | 7% (2%-13%), n 71 | 5% (0%-12%), n 86 | 18% (10%-26%) |
| 7 | 0% (0%-0%), n 77 | 5% (0%-9%), n 65 | 7% (1%-12%), n 76 | 17% (9%-26%) |

### CS subset 2008-2019: summary (defensemen)

| ranking | steepness: round-1 / rounds 5-7 regular (200+ gp7) rate (95% CI) | concentration: share of all regulars in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 25.5x (13.4x to 133.0x) | 83% (77%-91%) | 5 |
| stats | 14.1x (10.4x to 22.3x) | 77% (72%-83%) | 5 |
| CS | 13.3x (7.6x to 37.9x) | 75% (68%-83%) | 4 |
| random | 1.0x (0.6x to 1.6x) | 36% (28%-45%) | - |

- Stats trickle-down (D): **TRICKLES DOWN** (steepness CI low 10.4x vs random high 1.6x; concentration CI low 72% vs random high 45%).
- actual minus stats (D): steepness +11.4x (+0.9x to +116.3x); concentration +6.6 pts (+0.8 to +13.1): **stats LESS STEEP than actual**.
- CS minus stats (D): steepness -0.7x (-4.6x to +19.6x); concentration -1.7 pts (-7.8 to +5.0): **stats AS STEEP AS CS (CIs include 0)**.

## 3. PRELIMINARY (short careers): classes 2020-2021, 100+ NHL GP in 5 seasons

Frozen model (not used for fitting). Only 2 classes: CIs are a player bootstrap within class, not a class bootstrap. Class 2022: too early (its 5-season window ends with 2026-27, still in progress). n = 398.

Note (display fix after the first run): where a ranking has 0 qualifying players in rounds 5-7 the steepness ratio is unbounded. The first run interpolated bootstrap percentiles across those infinite values and printed 'nan'; this version takes the nearest percentile when infinities are present and prints 'unbounded'. That changed the two defensemen 'actual minus stats' calls in this section from 'as steep' to 'less steep' (teams had no 100-game defensemen in rounds 5-7) and moved the third decimal of one 2008-2019 defensemen CI (CSV); no other number changed. The preliminary defensemen rows are too small to read either way.

### 2020-2021 (preliminary): all skaters, 100+ gp5 by round

| round | actual: 100+ gp5 (95% CI) | stats: 100+ gp5 (95% CI) | random: 100+ gp5 (95% range) |
|---|---|---|---|
| 1 | 64% (52%-76%), n 59 | 54% (41%-67%), n 59 | 14% (7%-22%) |
| 2 | 25% (14%-37%), n 60 | 17% (8%-27%), n 60 | 14% (7%-22%) |
| 3 | 2% (0%-6%), n 56 | 7% (2%-14%), n 56 | 14% (7%-23%) |
| 4 | 4% (0%-10%), n 54 | 9% (2%-18%), n 54 | 14% (6%-22%) |
| 5 | 0% (0%-0%), n 58 | 3% (0%-9%), n 58 | 14% (7%-22%) |
| 6 | 2% (0%-6%), n 55 | 4% (0%-9%), n 55 | 14% (7%-24%) |
| 7 | 0% (0%-0%), n 56 | 4% (0%-9%), n 56 | 14% (7%-23%) |

### 2020-2021 (preliminary): other outcomes by round (all skaters; CIs in the CSV)

| round | actual: any NHL game (5 seasons) | actual: 200+ gp5 | actual: median gp5 | actual: career pts / player | stats: any NHL game (5 seasons) | stats: 200+ gp5 | stats: median gp5 | stats: career pts / player | random: any NHL game (5 seasons) | random: 200+ gp5 | random: median gp5 | random: career pts / player |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 92% | 36% | 169 | 110 | 76% | 32% | 163 | 91 | 36% | 6% | 0 | 23 |
| 2 | 60% | 5% | 6 | 31 | 48% | 7% | 0 | 25 | 36% | 6% | 0 | 23 |
| 3 | 29% | 0% | 0 | 7 | 34% | 2% | 0 | 13 | 36% | 6% | 0 | 23 |
| 4 | 19% | 0% | 0 | 4 | 35% | 0% | 0 | 14 | 36% | 6% | 0 | 23 |
| 5 | 21% | 0% | 0 | 1 | 17% | 0% | 0 | 5 | 36% | 6% | 0 | 23 |
| 6 | 11% | 0% | 0 | 1 | 20% | 0% | 0 | 7 | 36% | 6% | 0 | 23 |
| 7 | 16% | 0% | 0 | 1 | 18% | 0% | 0 | 2 | 36% | 6% | 0 | 23 |

### 2020-2021 (preliminary): summary (all skaters)

| ranking | steepness: round-1 / rounds 5-7 100+ gp5 rate (95% CI) | concentration: share of all 100+ gp5s in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 108.8x (33.2x to unbounded (0 in rounds 5-7)) | 93% (86%-99%) | 4 |
| stats | 15.3x (7.9x to 49.9x) | 74% (62%-84%) | 4 |
| random | 1.0x (0.4x to 2.0x) | 30% (19%-40%) | - |

- Stats trickle-down (all): **TRICKLES DOWN** (steepness CI low 7.9x vs random high 2.0x; concentration CI low 62% vs random high 40%).
- actual minus stats (all): steepness +93.6x (+9.5x to unbounded (0 in rounds 5-7)); concentration +19.3 pts (+6.3 to +33.0): **stats LESS STEEP than actual**.

### 2020-2021 (preliminary): forwards, 100+ gp5 by round

| round | actual: 100+ gp5 (95% CI) | stats: 100+ gp5 (95% CI) | random: 100+ gp5 (95% range) |
|---|---|---|---|
| 1 | 64% (50%-78%), n 45 | 56% (41%-71%), n 41 | 16% (6%-28%) |
| 2 | 26% (12%-40%), n 39 | 24% (10%-39%), n 33 | 16% (6%-28%) |
| 3 | 3% (0%-12%), n 29 | 9% (0%-20%), n 35 | 16% (6%-28%) |
| 4 | 3% (0%-10%), n 33 | 12% (3%-25%), n 32 | 17% (6%-28%) |
| 5 | 0% (0%-0%), n 37 | 6% (0%-15%), n 35 | 17% (6%-28%) |
| 6 | 3% (0%-10%), n 36 | 3% (0%-10%), n 37 | 16% (6%-29%) |
| 7 | 0% (0%-0%), n 37 | 2% (0%-8%), n 43 | 16% (6%-29%) |

### 2020-2021 (preliminary): summary (forwards)

| ranking | steepness: round-1 / rounds 5-7 100+ gp5 rate (95% CI) | concentration: share of all 100+ gp5s in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 70.9x (19.9x to unbounded (0 in rounds 5-7)) | 93% (84%-100%) | 5 |
| stats | 16.1x (7.3x to 79.6x) | 74% (60%-87%) | 5 |
| random | 1.1x (0.3x to 2.2x) | 30% (17%-43%) | - |

- Stats trickle-down (F): **TRICKLES DOWN** (steepness CI low 7.3x vs random high 2.2x; concentration CI low 60% vs random high 43%).
- actual minus stats (F): steepness +54.8x (-33.1x to unbounded (0 in rounds 5-7)); concentration +19.0 pts (+4.0 to +35.1): **stats LESS STEEP than actual**.

### 2020-2021 (preliminary): defensemen, 100+ gp5 by round

| round | actual: 100+ gp5 (95% CI) | stats: 100+ gp5 (95% CI) | random: 100+ gp5 (95% range) |
|---|---|---|---|
| 1 | 64% (38%-90%), n 14 | 50% (27%-73%), n 18 | 10% (0%-25%) |
| 2 | 24% (6%-43%), n 21 | 7% (0%-19%), n 27 | 11% (0%-25%) |
| 3 | 0% (0%-0%), n 27 | 5% (0%-17%), n 21 | 11% (0%-25%) |
| 4 | 5% (0%-16%), n 21 | 5% (0%-15%), n 22 | 10% (0%-25%) |
| 5 | 0% (0%-0%), n 21 | 0% (0%-0%), n 23 | 10% (0%-23%) |
| 6 | 0% (0%-0%), n 19 | 6% (0%-17%), n 18 | 11% (0%-25%) |
| 7 | 0% (0%-0%), n 19 | 8% (0%-25%), n 13 | 10% (0%-25%) |

### 2020-2021 (preliminary): summary (defensemen)

| ranking | steepness: round-1 / rounds 5-7 100+ gp5 rate (95% CI) | concentration: share of all 100+ gp5s in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | unbounded (0 in rounds 5-7) (unbounded (0 in rounds 5-7) to unbounded (0 in rounds 5-7)) | 93% (77%-100%) | 3 |
| stats | 13.5x (4.6x to unbounded (0 in rounds 5-7)) | 73% (50%-94%) | 4 |
| random | 1.2x (0.0x to 3.8x) [1 of 1000 shuffles undefined, mean of the rest] | 30% (7%-53%) | - |

- Stats trickle-down (D): **NO CLEAR TRICKLE-DOWN** (steepness CI low 4.6x vs random high 3.8x; concentration CI low 50% vs random high 53%).
- actual minus stats (D): steepness unbounded (0 in rounds 5-7) (unbounded (0 in rounds 5-7) to unbounded (0 in rounds 5-7)); concentration +20.0 pts (-6.6 to +44.5): **stats LESS STEEP than actual**.

### 2020-2021 CS subset (352 of 398; CS mapping out of sample here)

### 2020-2021 CS subset (preliminary): all skaters, 100+ gp5 by round

| round | actual: 100+ gp5 (95% CI) | stats: 100+ gp5 (95% CI) | CS: 100+ gp5 (95% CI) | random: 100+ gp5 (95% range) |
|---|---|---|---|---|
| 1 | 64% (52%-76%), n 58 | 53% (41%-66%), n 58 | 60% (47%-74%), n 58 | 16% (7%-24%) |
| 2 | 25% (15%-37%), n 59 | 17% (8%-27%), n 59 | 15% (7%-25%), n 59 | 16% (7%-24%) |
| 3 | 2% (0%-7%), n 52 | 8% (2%-16%), n 52 | 10% (2%-19%), n 52 | 16% (8%-25%) |
| 4 | 2% (0%-6%), n 51 | 10% (2%-19%), n 51 | 6% (0%-13%), n 51 | 15% (8%-24%) |
| 5 | 0% (0%-0%), n 53 | 4% (0%-10%), n 53 | 2% (0%-6%), n 53 | 16% (8%-25%) |
| 6 | 2% (0%-8%), n 41 | 5% (0%-12%), n 41 | 2% (0%-8%), n 41 | 16% (7%-27%) |
| 7 | 0% (0%-0%), n 38 | 3% (0%-9%), n 38 | 3% (0%-9%), n 38 | 16% (5%-26%) |

### 2020-2021 CS subset (preliminary): other outcomes by round (all skaters; CIs in the CSV)

| round | actual: any NHL game (5 seasons) | actual: 200+ gp5 | actual: median gp5 | actual: career pts / player | stats: any NHL game (5 seasons) | stats: 200+ gp5 | stats: median gp5 | stats: career pts / player | CS: any NHL game (5 seasons) | CS: 200+ gp5 | CS: median gp5 | CS: career pts / player | random: any NHL game (5 seasons) | random: 200+ gp5 | random: median gp5 | random: career pts / player |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 91% | 34% | 169 | 104 | 76% | 31% | 140 | 85 | 83% | 34% | 166 | 100 | 38% | 7% | 0 | 25 |
| 2 | 59% | 5% | 6 | 32 | 47% | 7% | 0 | 26 | 56% | 3% | 2 | 23 | 38% | 7% | 0 | 24 |
| 3 | 31% | 0% | 0 | 7 | 37% | 2% | 0 | 15 | 35% | 0% | 0 | 13 | 38% | 7% | 0 | 25 |
| 4 | 16% | 0% | 0 | 4 | 35% | 0% | 0 | 15 | 24% | 2% | 0 | 9 | 38% | 6% | 0 | 24 |
| 5 | 21% | 0% | 0 | 1 | 19% | 0% | 0 | 6 | 23% | 0% | 0 | 2 | 38% | 7% | 0 | 25 |
| 6 | 10% | 0% | 0 | 1 | 22% | 0% | 0 | 8 | 15% | 0% | 0 | 4 | 38% | 6% | 0 | 25 |
| 7 | 18% | 0% | 0 | 2 | 16% | 0% | 0 | 1 | 13% | 0% | 0 | 2 | 38% | 6% | 0 | 24 |

### 2020-2021 CS subset (preliminary): summary (all skaters)

| ranking | steepness: round-1 / rounds 5-7 100+ gp5 rate (95% CI) | concentration: share of all 100+ gp5s in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 84.2x (24.4x to unbounded (0 in rounds 5-7)) | 95% (88%-100%) | 4 |
| stats | 14.1x (7.0x to 64.4x) | 75% (62%-85%) | 4 |
| CS | 26.6x (11.4x to unbounded (0 in rounds 5-7)) | 80% (69%-90%) | 4 |
| random | 1.0x (0.4x to 2.0x) | 33% (24%-45%) | - |

- Stats trickle-down (all): **TRICKLES DOWN** (steepness CI low 7.0x vs random high 2.0x; concentration CI low 62% vs random high 45%).
- actual minus stats (all): steepness +70.1x (+1.6x to unbounded (0 in rounds 5-7)); concentration +20.0 pts (+8.0 to +34.3): **stats LESS STEEP than actual**.
- CS minus stats (all): steepness +12.4x (-28.3x to unbounded (0 in rounds 5-7)); concentration +5.5 pts (-10.5 to +22.4): **stats AS STEEP AS CS (CIs include 0)**.

### 2020-2021 CS subset (preliminary): forwards, 100+ gp5 by round

| round | actual: 100+ gp5 (95% CI) | stats: 100+ gp5 (95% CI) | CS: 100+ gp5 (95% CI) | random: 100+ gp5 (95% range) |
|---|---|---|---|---|
| 1 | 64% (49%-77%), n 44 | 55% (40%-69%), n 40 | 62% (47%-76%), n 42 | 19% (8%-30%) |
| 2 | 26% (13%-41%), n 38 | 25% (11%-41%), n 32 | 21% (9%-35%), n 38 | 18% (6%-30%) |
| 3 | 4% (0%-12%), n 27 | 9% (0%-21%), n 33 | 12% (3%-24%), n 34 | 18% (7%-31%) |
| 4 | 3% (0%-11%), n 31 | 14% (3%-27%), n 29 | 8% (0%-20%), n 24 | 18% (6%-31%) |
| 5 | 0% (0%-0%), n 33 | 6% (0%-15%), n 34 | 2% (0%-8%), n 41 | 19% (6%-31%) |
| 6 | 4% (0%-12%), n 26 | 4% (0%-13%), n 26 | 0% (0%-0%), n 25 | 19% (7%-32%) |
| 7 | 0% (0%-0%), n 24 | 3% (0%-12%), n 29 | 0% (0%-0%), n 19 | 18% (4%-35%) |

### 2020-2021 CS subset (preliminary): summary (forwards)

| ranking | steepness: round-1 / rounds 5-7 100+ gp5 rate (95% CI) | concentration: share of all 100+ gp5s in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | 52.8x (15.2x to unbounded (0 in rounds 5-7)) | 93% (84%-100%) | 5 |
| stats | 12.2x (5.8x to 58.3x) | 73% (60%-86%) | 5 |
| CS | 52.6x (15.5x to unbounded (0 in rounds 5-7)) | 83% (70%-94%) | 5 |
| random | 1.1x (0.3x to 2.1x) | 33% (20%-46%) | - |

- Stats trickle-down (F): **TRICKLES DOWN** (steepness CI low 5.8x vs random high 2.1x; concentration CI low 60% vs random high 46%).
- actual minus stats (F): steepness +40.6x (-20.6x to unbounded (0 in rounds 5-7)); concentration +19.5 pts (+3.5 to +34.6): **stats LESS STEEP than actual**.
- CS minus stats (F): steepness +40.4x (-18.0x to unbounded (0 in rounds 5-7)); concentration +9.8 pts (-9.1 to +27.0): **stats AS STEEP AS CS (CIs include 0)**.

### 2020-2021 CS subset (preliminary): defensemen, 100+ gp5 by round

| round | actual: 100+ gp5 (95% CI) | stats: 100+ gp5 (95% CI) | CS: 100+ gp5 (95% CI) | random: 100+ gp5 (95% range) |
|---|---|---|---|---|
| 1 | 64% (36%-90%), n 14 | 50% (26%-73%), n 18 | 56% (31%-80%), n 16 | 11% (0%-24%) |
| 2 | 24% (6%-43%), n 21 | 7% (0%-19%), n 27 | 5% (0%-16%), n 21 | 11% (0%-26%) |
| 3 | 0% (0%-0%), n 25 | 5% (0%-17%), n 19 | 6% (0%-19%), n 18 | 11% (0%-25%) |
| 4 | 0% (0%-0%), n 20 | 5% (0%-14%), n 22 | 4% (0%-12%), n 27 | 10% (0%-25%) |
| 5 | 0% (0%-0%), n 20 | 0% (0%-0%), n 19 | 0% (0%-0%), n 12 | 11% (0%-24%) |
| 6 | 0% (0%-0%), n 15 | 7% (0%-22%), n 15 | 6% (0%-22%), n 16 | 11% (0%-27%) |
| 7 | 0% (0%-0%), n 14 | 0% (0%-0%), n 9 | 5% (0%-17%), n 19 | 11% (0%-29%) |

### 2020-2021 CS subset (preliminary): summary (defensemen)

| ranking | steepness: round-1 / rounds 5-7 100+ gp5 rate (95% CI) | concentration: share of all 100+ gp5s in its rounds 1-2 (95% CI) | rounds 2-7 below the round before (of 6) |
|---|---|---|---|
| actual | unbounded (0 in rounds 5-7) (unbounded (0 in rounds 5-7) to unbounded (0 in rounds 5-7)) | 100% (100%-100%) | 2 |
| stats | 21.5x (5.8x to unbounded (0 in rounds 5-7)) | 79% (56%-100%) | 5 |
| CS | 13.2x (4.2x to unbounded (0 in rounds 5-7)) | 71% (45%-94%) | 4 |
| random | 1.2x (0.0x to 4.3x) [1 of 1000 shuffles undefined, mean of the rest] | 34% (14%-57%) | - |

- Stats trickle-down (D): **NO CLEAR TRICKLE-DOWN** (steepness CI low 5.8x vs random high 4.3x; concentration CI low 56% vs random high 57%).
- actual minus stats (D): steepness unbounded (0 in rounds 5-7) (unbounded (0 in rounds 5-7) to unbounded (0 in rounds 5-7)); concentration +21.4 pts (+0.0 to +43.8): **stats LESS STEEP than actual**.
- CS minus stats (D): steepness -8.3x (-unbounded to unbounded (0 in rounds 5-7)); concentration -7.1 pts (-40.0 to +25.0): **stats AS STEEP AS CS (CIs include 0)**.
