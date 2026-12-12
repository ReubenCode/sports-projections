# NHL aging, part 2: chances FOR vs AGAINST by age, and the effect of linemate quality (R&D 2026-12-11): RESULTS

Research only. Descriptive. Nothing ships. Rules: `PREREG.md` (sha256 `e4672184...`, commit b29630b6, before any code).
Code, synthetic check and build check: commit acc267da. One real run: `out/analyze.txt` (every number below comes from it
unless marked exploratory), `out/results.json`, `out/curves.csv`. **Blind-audited 12/11: SOUND WITH FIXES (AUDIT.md; point estimates reproduced exactly with independent code); wording fixes applied.**

## Short answer for the owner
**Q1: as forwards' scoring slips, does their defensive side hold?** **Among forwards who stay in the league, it holds roughly flat; counting the ones who leave, it looks somewhat worse.
The pre-registered label is "depends on how leavers are treated". No sign of it improving in this sample.** Limits next to this answer: zone starts, score state and deployment are not controlled; descriptive, not causal.
- From age 24 to 30, a forward's 5v5 points/60 fall **11.5%** (95% interval -15.6 to -6.6%).
- His on-ice chances FOR (unblocked shot attempts per 60, relative to league) fall **2.4%** (-4.2 to -0.5%).
- His on-ice chances AGAINST change by **+0.6%** (-1.2 to +2.3%): flat. The pre-registered rule calls this "holds", and the
  mixed-model check agrees (+0.0%, -1.3 to +1.7%).
- So the slow slide in forwards' 5v5 shot share after the mid-20s comes from the **offensive side** (small, not robust: the share change is -0.8 points, -1.5 to -0.1; the chances-for decline is -0.2% with same-team pairs only and -1.3% at a 500-minute minimum; it is clear only after 30, -5.1% from 30 to 34). Defensively they stay
  about where they were. They do not get better without the puck to make up for it.
- **The caveat that matters:** if you also count the forwards who leave the league and assume they would have been
  replacement level (the "dropout correction"), chances against **rise 5.0%** (+3.3 to +6.7%) over the same years. The
  pre-registered rule therefore says the answer **depends on how players who leave are treated**. The survivors' line (holds)
  is the central reading. The aging study's audit found that the correction overstates decline. The truth is probably
  between "holds" and "gets a bit worse" (two adjusted variants lean worse: same-team +2.2%, +0.3 to +4.0; Corsi against
  +1.3%, +0.2 to +2.3). No sign of "improves" in this sample.
- **Defencemen (secondary) are different:** their chances AGAINST **rise 3.3%** (+1.2 to +5.6%) from 24 to 30, while their
  chances FOR hold (-0.8%). For D, the defensive side is the one that slips among survivors (the mixed-model check is unclear: +1.5%, -0.4 to +3.2). (Their 5v5 points/60 interval includes 0:
  "unclear".)

**Q2: does linemate quality explain the age curve?** **For points/60, no: it survives the adjustment (sure). For the small chances-for change, leaning the same; chances against has no raw curve to explain.**
- Linemates clearly matter for a single season. Teammates 10% better at driving shots (measured away from him)
  go with an on-ice chances-for rate about 8% higher (beta 0.85, interval 0.78 to 0.92) and points/60 about 2.6% higher (beta
  0.27, 0.15 to 0.39). This is association, mostly a shared team / system / coach effect, not linemates causing it.
- But adjusting every season-to-season change for the change in linemates barely moves the age curves.
  - Forwards' points/60, 24 to 30: -11.5% raw, **-11.7% adjusted**. The difference is -0.3 points (-0.8 to +0.3). Survival
    share 1.02 (0.98 to 1.09): "the age curve survives" (sure).
  - Forwards' chances FOR: -2.4% raw, **-2.3% adjusted**. Survival share 0.95: "survives" (leaning, because the raw decline is small).
  - Forwards' chances AGAINST: +0.6% raw, **+1.0% adjusted** (-0.4 to +2.4): still "holds".
  - Defencemen: the same (chances against +3.3% raw, +3.7% adjusted).
- Adding the quality of opponents faced as well changes nothing. Forwards' points/60 adjusted with both: -11.8%.
- **Why (exploratory, after the run):** among players who stay in the league, the average quality of a forward's linemates
  hardly changes between 24 and 30. Over the six years it moves 0.3% for scoring quality and 0.3-0.5% for shot quality,
  while a single season's change has a spread of 5-12%. Linemates explain why one year is up or down. They do not explain
  the drift with age. The age curve is not "older forwards get moved down the lineup" in disguise, at least not among
  those who stay.

**How sure:** Q1 for forwards: scoring falls clearly. Chances FOR fall slightly and not robustly from 24 to 30; clear only after 30. Sure that chances AGAINST do not improve.
"Holds" vs "gets a bit worse" depends on the dropout assumption. Q2: sure that linemates explain very little of the
24-30 curve for points/60. For the small chances-for and chances-against changes, the adjusted and raw intervals almost
coincide.

## Data
- 5v5 from NHL shift charts + play-by-play, regular season 2017-18 .. 2025-26. That is 10,995 games; the 57 games of 2024-25
  with no shift chart were dropped. 8,321 player-seasons, all matched to a Feb-1 age. Qualified (>= 250 5v5 minutes):
  3,925 F and 2,153 D seasons. Forwards with at least one back-to-back pair: 645 (795 including those who only appear as
  leavers). Defencemen: 363 (449).
- **Build check (`out/check.txt`):** the same games and the same 5v5 minutes by season as the aging study. Its survivor and
  corrected curves for 5v5 points/60 and xG share (F and D) reproduce to within 0.005 (rounding). League FF = FA, CF = CA,
  GF = GA exactly; individual 5v5 goals = on-ice GF / 5.
- "Chances" = **Fenwick** (unblocked attempts: goals, shots on goal, missed shots) at 5v5 while the player is on the ice,
  per 60, relative to the season's league rate for his position group. Corsi (all attempts, including blocked) is the
  check. The research xG table appears only as a labelled exploratory row: it over-rates rebounds and rush shots and has
  not been recalibrated.

## Method in one paragraph
This is the aging study's delta method, with its code reused. It compares the same player in back-to-back seasons
(weighted by minutes), smooths over 3 ages, and adds the changes up into a curve. **S** = survivors only, the central
line. **IMP** = S plus a "phantom" next season for each qualified player who does not qualify the next year (for chances
against: the worse of his own value and the 90th percentile). It is the band and leans toward too much decline. **RE** =
the mixed-model check. The headline number is the change from **age 24 to 30** (W1). Intervals come from a player
bootstrap (1,000 draws; sensitivities 500; RE 200).

**Teammate quality** for each player-season: each 5v5 teammate's own results **when this player was not on the ice** (his
points/60, on-ice Fenwick for/60, Fenwick against/60, relative to league, shrunk toward average with 250 minutes), averaged
by shared 5v5 time. Same season, so it measures his actual linemates, and his own events are left out. **Adjustment:** a
regression of each year-to-year change on the change in linemate quality (with one term per age, so it does not soak up
age) gives beta. The next season is then put back on the previous season's linemate quality, and the curve is rebuilt.
Beta is re-estimated in every bootstrap draw. **Opponents** (secondary) are built the same way from the players on the ice
against him.

## Synthetic check (known truth; `out/synth.txt`; all must-checks passed before the real run)
- Planted linemate effect 0.6, linemates getting worse with age: estimated beta 0.593. The raw 24-30 change was -11.6%; the
  adjusted change was -8.5%, against a true -7.7%. The adjustment removes most of the linemate part.
- No linemate effect: adjusted = raw (-8.75 vs -8.68).
- Flat truth for chances against: the rule says "holds".
- Reported (not required): a case where linemates follow the player's own decline but have no effect. The adjustment
  over-corrected by only 0.2 points there, but that is one simulated mechanism.

## Q1 table: change from age 24 to 30 (W1) and 30 to 34 (W2), survivors [95% interval]; IMP and RE alongside
| Metric | Grp | S W1 | IMP W1 | RE W1 | S W2 (30-34) | Rule label (S / IMP / RE) |
|---|---|---|---|---|---|---|
| **5v5 points/60** | F | **-11.5%** [-15.6, -6.6] | -17.9% [-21.9, -13.6] | -5.8% [-10.0, -1.3] | -15.3% [-20.3, -10.2] | falls / falls / falls |
| **Chances FOR/60 (Fenwick)** | F | **-2.4%** [-4.2, -0.5] | -5.7% [-7.4, -3.9] | -0.8% [-2.5, +0.8] | -5.1% [-7.1, -3.1] | falls / falls / holds |
| **Chances AGAINST/60 (Fenwick)** | F | **+0.6%** [-1.2, +2.3] | +5.0% [+3.3, +6.7] | +0.0% [-1.3, +1.7] | +1.2% [-0.7, +2.9] | **holds** / gets worse / holds |
| Fenwick share (points) | F | -0.8 [-1.5, -0.1] | -2.2 [-2.9, -1.5] | -0.2 [-0.9, +0.4] | -1.6 [-2.4, -0.9] | (context) |
| Corsi FOR/60 | F | -2.2% [-3.9, -0.4] | -5.4% | -0.7% | -4.0% | falls / falls / holds |
| Corsi AGAINST/60 | F | +0.8% [-0.7, +2.2] | +4.7% | +0.1% | +1.1% | holds / gets worse / holds |
| 5v5 points/60 | D | -6.6% [-13.8, +1.9] | -16.4% [-22.9, -8.8] | -4.2% [-11.2, +3.6] | -13.2% [-20.3, -5.6] | unclear / falls / unclear |
| Chances FOR/60 | D | -0.8% [-2.7, +1.3] | -3.6% [-5.5, -1.6] | -0.8% [-2.3, +1.1] | -2.6% [-4.8, -0.3] | holds / falls / holds |
| Chances AGAINST/60 | D | **+3.3%** [+1.2, +5.6] | +6.6% [+4.5, +8.9] | +1.5% [-0.4, +3.2] | +1.9% [-0.4, +4.1] | **gets worse** / gets worse / unclear |
| Corsi AGAINST/60 | D | +2.9% [+0.7, +4.9] | +6.0% | +1.6% | +2.0% | gets worse / gets worse / unclear |
| *Exploratory: xG for/60* | F | -4.3% [-6.6, -2.0] | -8.1% | | -7.1% | |
| *Exploratory: xG against/60* | F | +0.6% [-1.8, +2.7] | +7.3% | | -0.1% | |
| *Exploratory: xG share (pts)* | F | -1.4 [-2.2, -0.4] | -3.0 | | -1.8 | |

"holds" = the interval includes 0 and stays inside ±3%. For chances against, + is worse (more chances allowed). Fenwick
and Corsi agree on every label. The exploratory xG split tells the same story: forwards' xG for falls, xG against is flat
among survivors.

Reading the forward rows together: from 24 to 30, a surviving forward's on-ice shot share slips about 0.8 points. All of
that comes from fewer chances for (-2.4%) rather than more against (+0.6%). From 30 to 34 the slide continues the same
way: chances for -5.1%, against +1.2% (interval includes 0).

## Q2 table: raw vs linemate-adjusted change, age 24 to 30 (survivors, S)
| Metric | Grp | beta [CI] | Raw W1 | Adjusted W1 | Adjusted - raw | Survival share | Label |
|---|---|---|---|---|---|---|---|
| **5v5 points/60** | F | 0.27 [0.15, 0.39] | -11.5% [-15.6, -6.6] | **-11.7%** [-15.8, -7.0] | -0.3 [-0.8, +0.3] | 1.02 [0.98, 1.09] | survives (sure) |
| **Chances FOR/60** | F | 0.85 [0.78, 0.92] | -2.4% [-4.2, -0.5] | **-2.3%** [-3.8, -0.8] | +0.1 [-0.6, +0.9] | 0.95 [0.67, 1.76] | survives (leaning) |
| **Chances AGAINST/60** | F | 0.89 [0.81, 0.96] | +0.6% [-1.2, +2.3] | **+1.0%** [-0.4, +2.4] | +0.4 [-0.3, +1.2] | n/a (no raw curve) | adjusted still "holds" |
| 5v5 points/60 | D | 0.37 [0.16, 0.57] | -6.6% [-13.8, +1.9] | -7.1% [-14.2, +1.0] | -0.6 [-1.8, +0.3] | n/a | adjusted "unclear" |
| Chances FOR/60 | D | 0.92 [0.84, 1.01] | -0.8% [-2.7, +1.3] | -1.0% [-2.6, +0.7] | -0.2 [-1.5, +0.9] | n/a | adjusted "holds" |
| Chances AGAINST/60 | D | 0.86 [0.76, 0.96] | +3.3% [+1.2, +5.6] | +3.7% [+2.0, +5.5] | +0.4 [-0.6, +1.4] | 1.13 [0.88, 1.85] | survives (sure) |

- Under IMP (with leavers), every Q2 row is "survives (sure)" too: the adjustment moves W1 by 0.1-0.5 points.
- **Peak and decline ages after adjustment (forwards' points/60):** peak 24 and 5%-below-peak 28, the same as raw.
- **Opponents (secondary):** adding quality of competition on top of linemates changes the adjusted W1 by at most 0.1 points
  in any row. Forwards'
  points/60: -11.8% adjusted for both. Its own coefficient is noisy for points (2.8, interval 0.5 to 5.3) and about 0 for
  chances for. Opponent quality varies little between players (SD about 0.5-1% vs 4-10% for linemates).

## Sensitivities (B = 500; `out/analyze.txt`)
- **Unsmoothed, shrinkage K = 1000, previous-season linemate quality, 500-minute minimum:** Q2 is the same everywhere
  (survival share 0.97-1.04 for forwards' points). With previous-season quality, beta drops to 0.08 (points) and 0.30 (FF),
  because last year's numbers describe this year's linemates less well. The adjustment then moves nothing.
- **Q1 under sensitivities (forwards, chances against, S raw):** +0.2% unsmoothed, +1.0% previous-season set, -0.0% at 500
  minutes, **+1.2% [-0.9, +3.2] same-team pairs only**. All intervals include 0. Two adjusted variants lean slightly toward
  "worse": the same-team adjusted change is +2.2% [+0.3, +4.0], and Corsi against adjusted is +1.3% [+0.2, +2.3]. Read the
  forward against side as "flat to slightly worse", never "better".
- **Forwards' chances FOR, same-team pairs only:** -0.2% [-2.4, +2.4]. The forward "for" decline is concentrated in players
  who change teams, or the same-team sample is too small to show it. The 500-minute minimum gives -1.3% [-3.2, +0.7].
  The forwards' chances-for decline from 24 to 30 is therefore **small and not robust**. It becomes clear from 30 to 34
  (-5.1%).

## Limits (plain words)
- **Survivors.** A 32-year-old in the data is one a team still dresses. "Holds" describes forwards who keep NHL jobs. The
  dropout correction (IMP) says defence gets about 5% worse if leavers are counted as replacement level; the truth is
  between.
- **Deployment is only partly controlled.** Linemates and opponents are controlled. Zone starts, score state and coaches'
  usage of older forwards in defensive roles are not. "Holds" could partly mean "coaches give older forwards easier
  defensive minutes", or harder ones; this study cannot tell.
- **The demotion caveat.** If a player is moved down because he declined, adjusting for the move removes a real piece of
  aging. Here that hardly matters: survivors' average linemate quality barely changes with age (exploratory,
  `out/explore_lq_by_age.txt`).
- **Attempts are counts, not quality.** Fenwick does not weigh a slot shot over a point shot. The exploratory xG split agrees,
  but that xG is not recalibrated.
- **Not causal, no multiplicity correction** (2 groups x ~9 metrics x 3 methods). Rates are per 60 and relative to league;
  ice time is not in them (the aging study covers it).

## What changed after the run (exploratory, labelled)
- `explore_lq_by_age.py` -> `out/explore_lq_by_age.txt`: average change in linemate quality by age among survivors. From 24
  to 30 it is +0.3% (scoring quality), -0.3% (shot-for quality), -0.5% (shot-against quality), against one-season spreads of
  5-12%. Beta times that drift is 0.1-0.5%, which is the size of the adjustment seen.
- Nothing in the pre-registered analysis was changed or re-run.

## Reproduce
```
nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/build.py > nhl/rnd_nhl_aging_for_against_20261211/out/build.txt   # ~31 min, 4 workers, peak 1.3 GB
~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/analyze.py --synth > .../out/synth.txt
~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/analyze.py --check > .../out/check.txt
OMP_NUM_THREADS=4 nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/analyze.py > .../out/analyze.txt
~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/explore_lq_by_age.py > .../out/explore_lq_by_age.txt   # exploratory
```
Inputs: shift charts `nhl/cache_shiftcharts/` and pbp caches (via `nhl/rnd_linemates_points_20261205/build_onice.py`),
`nhl/rnd_nhl_b2b_how_20261209/cache/shots.pkl` (exploratory xG + alignment check), `~/sql_practice/nhl/nhl_skaters.csv`.
The cache (`cache/tier.pkl`) is not committed. `analyze.py` must be run as a script: it imports the aging study's module,
which is also named `analyze`.
