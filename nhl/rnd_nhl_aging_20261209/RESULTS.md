# NHL career aging curves, forwards and defencemen (R&D 2026-12-09): RESULTS

Research only. Nothing ships. Rules: `PREREG.md` (sha256 `70cccba3...`, commit 304ee518, before any code). Code + synthetic
check: commit b10eeb0e. One real run: `out/analyze.txt` (every number below is from it), `out/results.json`, `out/curves.csv`.
**Not yet blind-audited.**

## Short answer for the owner
- **Scoring peaks early and declines from the late 20s.** Points per 60 peak at about **23-24 for forwards and 22-25 for
  defencemen**, and are 5% below peak by about **27-28 (F) and 25-29 (D)**. In the early 30s the fall is about 4-6% a year,
  and 7-10% a year by 34-35. The 16-season check (all situations, 2010-26) gives the same picture with tight intervals.
- **Play-driving (5v5 on-ice xG share) moves much less.** Peak about 22-23 under the headline method (26 under the
  mixed-effects check). The first 1-point drop comes at **26-27 under the headline correction, 30 for survivors, 29-31 in
  the mixed model**. By 30, a forward is 0.3 to 3.4 points below his peak, depending on how players who leave the league
  are treated.
- **Ice time (the coaches' view) peaks later and holds longer:** about **25-26 for F and 25-27 for D**, and first falls 5% below
  peak at about **29-31 (F) and 31-33 (D)**. Coaches keep giving minutes for a few years after per-minute scoring has
  started to slide. The F-vs-D gap in ice-time decline is +2 years, but the interval touches 0.
- **F vs D:** no metric shows a reliable difference in peak age. The intervals of every D-minus-F difference include 0.
- **The survivorship correction moves things earlier: peaks by 0-3 years** (one exception, F 5v5 goals, by 5) and decline
  starts by 1-5 years. The
  direction is as expected; the size is the main uncertainty (see "Survivorship" below).
- **Pre-registered verdict:** for both F and D, the answer is stated for **5v5 xG share only**. The 5v5 points/60 peak
  intervals span 5 ages (F [19, 24], D [20, 25]), one more than the readability rule allows. So 9 seasons of 5v5 data
  alone do not pin the scoring peak. The 16-season all-situations points/60 is readable (F 23 [23, 24], D 22 [21, 23]),
  but it is a secondary metric and not independent of the 12/5 season study.

## Data
- **Tier A (5v5, shift charts + play-by-play, 2017-18 .. 2025-26):** 10,995 regular-season games; 57 games of 2024-25 with no
  shift chart were dropped; 0 attempt mismatches. 8,321 player-seasons; all matched to a Feb-1 age. All-strength TOI and GP
  from the shift charts match the NHL API season file exactly (TOI per game correlation 1.000, mean difference -0.002 min).
  Qualified (>= 250 5v5 min): 3,925 F and 2,153 D seasons; 795 F and 449 D players are in at least one pair.
  Metrics: 5v5 points/60, shots/60, goals/60, on-ice xG share (walk-forward xG, scaled per season; 2017-18 xG in-sample);
  TOI/game.
- **Tier B (all situations, NHL stats API season totals, 2010-11 .. 2025-26):** 14,509 player-seasons; qualified (>= 20 GP and
  >= 250 min) 6,899 F and 3,733 D seasons; 1,222 F and 672 D players in pairs. Metrics: points/60, goals/60, shots/60,
  TOI/game. 2026-27 is not used anywhere.
- Rates are relative to the season's league rate for the position group, so rising league scoring after 2021 is not
  read as aging.

## Methods in one paragraph
Delta method: the same player in consecutive seasons, each pair weighted by the harmonic mean of the two seasons' minutes
(GP for TOI/game). The year-to-year changes are smoothed over 3 ages and added up into a curve. **S** = survivors only.
**IMP** (the headline) adds a "phantom" next season for every qualified player who does not qualify the next year: value =
the lower of his own value and replacement level (10th percentile of qualified seasons), with a small weight. **RE** =
random-intercept (mixed-effects) model on all qualified seasons. **Peak** = the highest point of the curve. **Decline
start** = the first later age >= 5% below peak (xG share: 1.0 point). **Clear decline** = 10% / 2.0 points. 95% intervals
come from a player bootstrap (1,000 draws; RE 200).

## Synthetic check (known truth; `out/synth.txt`)
All must-checks passed before the real run. With no dropout, S, IMP and RE each recovered the planted peak (plateau 25-27) and
the 5%-below-peak age (30) exactly or within a year. The RE fitter matched the within-player estimate (difference 5e-15).
A flat truth gave no decline in 100% of draws. Under a survivor mechanism (bad seasons end careers, plus random retirement from
31), S under-stated the fall (26->31: S -9.6% vs true -11.3%) and IMP over-stated it, badly at old ages (26->37: IMP -50.7% vs
true -38.1%, S -33.3%). The truth lay between S and IMP at 10 of 12 ages, and RE was closest (-39.2%). Peak and decline-start
ages were right in all three methods; only the depth of the old-age decline was off.

## Key numbers (peak / decline start (5%, or 1 pt for xG share) / clear decline (10% / 2 pt); 95% CIs)
| Metric | Grp | IMP peak | IMP decline | IMP clear | S peak | S decline | RE peak / decline | Readable (IMP pk/dc) |
|---|---|---|---|---|---|---|---|---|
| **5v5 points/60** | F | 23 [19, 24] | 27 [21, 28] | 28 [26, 29] | 24 [20, 25] | 28 [26, 30] | 26 / 29 | no / no |
| | D | 22 [20, 25] | 26 [21, 28] | 28 [23, 30] | 25 [20, 28] | 29 [24, 31] | 28 / 29 | no / no |
| **5v5 on-ice xG share** | F | 22 [19, 23] | 26 [24, 28] | 29 [26, 30] | 23 [22, 27] | 30 [28, 31] | 26 / 31 | **yes / yes** |
| | D | 23 [20, 24] | 27 [24, 29] | 29 [26, 31] | 23 [21, 27] | 30 [26, 34] | 26 / 29 | **yes** / no |
| **TOI/game** (5v5 tier) | F | 25 [25, 26] | 30 [29, 31] | 32 [31, 32] | 26 [25, 28] | 31 [31, 32] | 29 / 32 | yes / yes |
| | D | 25 [23, 27] | 32 [30, 32] | 33 [32, 34] | 27 [26, 29] | 33 [32, 34] | 27 / 34 | yes / yes |
| 5v5 shots/60 | F | 23 [20, 25] | 27 [26, 28] | 29 | 25 [24, 26] | 29 [28, 31] | 25 / 29 | no / yes |
| | D | 22 [20, 24] | 27 [23, 30] | 30 | 24 [22, 29] | 32 [28, 35] | 26 / 34 | yes / no |
| 5v5 goals/60 | F | 19 (range start) [19, 24] | 25 [20, 26] | 26 | 24 [19, 25] | 28 [20, 29] | 20 / 21 | no / no |
| | D | 22 [20, 23] | 24 [22, 26] | 25 | 23 [21, 27] | 27 [23, 30] | 23 / 25 | yes / yes |
| points/60, all sit. 2010-26 | F | 23 [23, 24] | 27 [26, 28] | 28 [28, 29] | 24 [23, 25] | 28 [27, 29] | 24 / 30 | yes / yes |
| | D | 22 [21, 23] | 25 [24, 27] | 27 [25, 29] | 23 [22, 25] | 28 [25, 30] | 24 / 29 | yes / yes |
| goals/60, all sit. | F | 23 [20, 23] | 26 [25, 27] | 27 | 23 [23, 25] | 27 [26, 28] | 24 / 29 | yes / yes |
| | D | 21 [20, 23] | 24 [22, 25] | 24 | 22 [21, 27] | 26 [23, 29] | 22 / 25 | yes / yes |
| shots/60, all sit. | F | 23 [21, 24] | 27 [26, 28] | 29 | 25 [24, 25] | 29 [28, 30] | 24 / 29 | yes / yes |
| | D | 22 [20, 23] | 25 [24, 27] | 27 | 23 [22, 24] | 28 [26, 30] | 23 / 29 | yes / yes |
| TOI/game, all sit. | F | 25 [24, 25] | 29 [29, 30] | 31 | 26 [25, 27] | 31 [30, 31] | 28 / 31 | yes / yes |
| | D | 26 [24, 26] | 31 [30, 32] | 33 | 27 [26, 28] | 32 [31, 33] | 27 / 32 | yes / yes |

**How far below peak at each age** (S / IMP / RE; % of peak, xG share in points below peak; 95% CI for S and IMP in `out/curves.csv`):
| Age | F points/60 (2010-26) | D points/60 (2010-26) | F 5v5 xG share | D 5v5 xG share | F TOI/game (2010-26) | D TOI/game (2010-26) |
|---|---|---|---|---|---|---|
| 27 | 96 / 93 / 98 | 96 / 89 / 96 | -0.3 / -1.4 / -0.2 | -0.3 / -1.3 / -0.2 | 100 / 98 / 100 | 100 / 99 / 100 |
| 30 | 86 / 81 / 91 | 87 / 78 / 90 | -1.4 / -3.4 / -0.3 | -1.1 / -2.7 / -0.9 | 95 / 92 / 97 | 98 / 96 / 98 |
| 33 | 75 / 67 / 83 | 74 / 63 / 82 | -2.9 / -5.6 / -1.1 | -2.1 / -4.5 / -1.0 | 86 / 80 / 89 | 91 / 87 / 92 |
| 35 | 64 / 55 / 71 | 65 / 53 / 75 | -3.4 / -7.2 / -2.2 | -2.7 / -5.9 / -1.4 | 78 / 70 / 82 | 85 / 79 / 89 |

Smoothed year-on-year change, F points/60 (2010-26), S / IMP: 24->25 -0.6 / -1.6%, 27->28 -2.6 / -3.6%,
30->31 -4.3 / -5.5%, 33->34 -7.2 / -8.8%, 35->36 -7.1 / -10.0%.

## Survivorship: how much the correction moves things
- **Peaks:** IMP is 0-3 years earlier than S (exception: F 5v5 goals/60, -5, IMP peak at the first age of the range). Points/60: -1 (F), -3 (D, 5v5) / -1 (D, all situations). xG share: -1 (F), 0 (D).
  TOI: -1 to -2.
- **Decline start:** IMP is 1-5 years earlier. xG share -4 (F) and -3 (D); 5v5 shots/60 D -5; Tier B points -1 (F) and -3 (D).
- **The mixed model (RE) usually puts the peak later than S** (5v5 points F 26, D 28; xG share 26/26; TOI F 28-29). Its
  curves are bumpier (no smoothing; its intervals are the widest). "Method-robust" (S, IMP, RE peaks within 2 years) holds
  for all six Tier B scoring rows (points, goals, shots x F, D). It also holds for D TOI (both tiers), 5v5 shots F and 5v5
  goals D. It FAILS for both primary 5v5 metrics (F and D), F TOI (both tiers), 5v5 shots D and 5v5 goals F.
- Reading: S is the floor on decline and IMP the ceiling. The synthetic check supports this bracketing, and IMP overshoots
  most at old ages. IMP also has a young-age bias that the synthetic check did not model: in real life, players sent down at
  20-23 often come back better, but IMP counts every one of them as a decline. That pulls IMP peaks early, and it is why
  several IMP sensitivities (unsmoothed, 500-minute minimum) land on the first age of the range (20). In the main 5v5 runs, 12-30% of IMP bootstrap draws put the peak at
  the first age of the range (S: 1-4%): F xG share 14%, D xG share 12%, F points 22%, D points 30%. **The honest statement is the
  S-to-IMP range, not a single age.**
- Sensitivities (`out/analyze.txt`): replacement at the 25th percentile moves IMP toward S by 0-2 years. Same-team pairs
  only change peaks by 0-1 year in most rows. The 500-minute minimum puts several IMP 5v5 peaks on the first age of the range (F points, shots, goals; D points, goals).

## Era comparison
- **2017-21 vs 2021-26 (5v5 tier):** mostly **unclear**. Each era has only 4 season-pairs, so the intervals are wide. Under IMP,
  points/60 F and goals/60 F and D are "same"; every other row is unclear. Nothing is "differs" under IMP.
- **2010-17 vs 2017-26 (all situations):** forwards' points/60 **differs** under both S and IMP. The peak and decline came
  later in 2017-26 (S peak 23 -> 25, decline 26 -> 29; IMP peak 22 -> 24, decline 25 -> 28). Forwards' shots/60 differs
  under IMP. Defencemen's points, goals and shots are "same" under IMP (D shots "differs" under S). TOI: unclear, except
  D "differs" under S. The study cannot say why (league-wide skill, usage, rule
  changes, or chance across 18 comparisons). Exploratory, one of many reads.

## F vs D
For all 9 metrics, the D-minus-F intervals for peak and decline age include 0. Closest calls: all-situations points/60 IMP
peak -1 [-3, 0] and decline -2 [-3, 0] (D slightly earlier), and TOI/game decline +2 [0, 3] (D holds minutes about 2 years
longer). Neither clears the rule.

## Limits (plain words)
- **Selection: only good old players stay.** A 34-year-old in the data is one a team still wants. The curves describe NHL
  players who are still playing at each age, not everyone born in a given year. The correction brackets this; it does not remove it.
- **Role changes with age.** Points/60 and xG share depend on linemates, power-play time, zone starts and opponents, and
  all of those change as a player ages. A falling curve mixes "plays worse" with "used differently". TOI/game is role, not
  skill. Same-team pairs barely change the picture, but deployment within a team was not controlled.
- **No injury data.** A season lost to injury counts as a dropout (imputed decline under IMP) or as a bad season. Injuries
  rise with age, so some of the late decline may be injury.
- **IMP's young-age bias** (above) and **xG model:** 2017-18 xG is in-sample; the season-to-season xG model change is shared
  by both sides of each event, so xG share is affected less than a rate would be.
- **Tier B is not independent** of the 12/5 season study (same season file, same delta idea; that study found a shots peak of
  about 24-25). Tier A (5v5, per 60, new code) is the new evidence, and its scoring peaks agree.
- No multiplicity correction: 2 groups x 9 metrics x 3 methods are read. Descriptive only; nothing here is causal
  ("tired", "loses a step").

## Content angle (LinkedIn data card; owner posts by hand; no named players)
Safe-looking card, pending the blind audit:
- Title: **"When do NHL players peak?"** One line chart: forwards' points per 60 (all situations, 2010-26) and forwards' ice time
  per game, as % of peak by age 20-36. Survivors curve, with the corrected curve as a lighter line or band.
- Lines: "Scoring rate peaks at about 24 and is 5% below peak by 27-28. Ice time peaks at 25-26 and first drops 5% below peak
  at 29-31. Scoring falls about 4-6% a year in the early 30s." "Defencemen look the same within the data's precision."
  "1,222 forwards and 672 defencemen, 16 seasons; the same player compared with himself year to year; pre-registered."
- Must carry: "only players who stay in the league are measured; ranges show how much that matters." No "fatigue" or
  "decline in skill" wording. The "coaches keep minutes after scoring slides" line is exploratory: the gap between the two
  peaks was not pre-registered as a test.
- Not safe: named players; any per-player projection; "D peak later than F" (not supported); the era split as a trend;
  anything on betting, edge or profit; "AI".

## Reproduce
```
python3 nhl/rnd_nhl_aging_20261209/build.py > nhl/rnd_nhl_aging_20261209/out/build.txt   # ~2 min, 4 workers
python3 nhl/rnd_nhl_aging_20261209/analyze.py --synth > nhl/rnd_nhl_aging_20261209/out/synth.txt
OMP_NUM_THREADS=4 python3 nhl/rnd_nhl_aging_20261209/analyze.py > nhl/rnd_nhl_aging_20261209/out/analyze.txt  # ~25 s
```
Inputs: shift charts `nhl/cache_shiftcharts/`, pbp caches (via `nhl/rnd_linemates_points_20261205/build_onice.py`),
`data/nhl_shots_xg.pkl`, `~/sql_practice/nhl/nhl_skaters.csv`. The cache (`cache/`, 39 MB) is not committed.
