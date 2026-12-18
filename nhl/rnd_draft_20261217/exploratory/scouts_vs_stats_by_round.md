# EXPLORATORY: do scouts or stats fade after round 1? (NHL draft 2008-2026)

**EXPLORATORY.** Owner question 12/17, computed 12/18 after the preregistered test read (PREREG s9: anything chosen after step 4 is exploratory). Not evidence for any preregistered call (P1, P2, P3). Not for the page or posts without a blind audit. Script: `exploratory/scouts_vs_stats_by_round.py`; per-band table: `exploratory/scouts_vs_stats_by_round.csv`.

## Plain-English answer (EXPLORATORY; written after reading the results below; wording corrected per the blind audit
`AUDIT_scouts_vs_stats.md`, no number changed)

**Mixed, leaning "late rounds are noisy for everyone". Central Scouting (CS) stays closer to the real pick in every band.
In picks, its lead is about the same from round 2 on. As a share of the stats' gap, its lead is largest in late round 1 and
round 2 and narrows modestly after that.**

- **Both orders fade.** Median gap between projected slot and real pick, stats / CS, all 2008-2026 (same players for both):
  top 10: 4 / 3; rest of round 1: 13 / 8; round 2: 25 / 17; rounds 3-4: 40 / 30; rounds 5-7: 40 / 32 picks. From late round 1 to
  rounds 3-7, CS's gap grows about 4x (8 to 30-32) and the stats' about 3x (13 to 40).
- **CS is closer in every band (every CI excludes zero).** In picks: median gap difference -5 (rest of round 1), -8 (round 2),
  -10 (rounds 3-4), -8 (rounds 5-7); mean paired difference -15, -10, -8, -10. So CS is about 5 picks closer (median) in round 1
  and about 8-10 closer from round 2 on: no late fade in picks. As a ratio, CS median gap / stats = 0.62, 0.68, 0.75, 0.80, and
  the same-round lead is +19, +10, +6, +4 points: the proportional lead narrows modestly. The ratio CIs of adjacent bands overlap.
- **Fixed reading rule: neither branch is fully met.** "Scouting adds most late" is not met (the relative lead is not larger
  late). "Noisy for everyone" is only partly met: CS's late gaps stay well inside a random order's (CS gap / random gap 0.56 in
  rounds 3-4, 0.42 in rounds 5-7), but those are far from the ~0.1 of late round 1. So late rounds are much noisier for
  everyone, and CS keeps a real lead there. Verdict: mixed, leaning "noisy for everyone". Not a clean finding either way.
- **Coverage is itself a finding:** CS final lists hold 98-100% of round 1-2 skaters but only 58% (2008-19) / 72% (2020-26)
  of round-7 skaters; 29% of round 5-7 skaters were not on a CS final list at all. Late in the draft, teams often pick players
  who are not on the public list.
- **Players the CS final lists missed (rounds 3-7, n 542):** the stats also put them late (82% projected in rounds 5-7, median
  projected slot 177 vs real 170), and are about as close for them as for ranked late picks (median gap 36 vs 39). The stats
  did not "see them coming" early.
- **Era:** 2023-2026 (prereg test window) shows a larger CS lead in rounds 3-4 (ratio 0.61, gaps 44 / 27, wide CI); rounds 5-7
  unchanged (0.82).
- **Audit checks (auditor's own runs, not in this script):** (a) fixing 25 name-match misses by hand (birth date + fuzzy
  name; 16 in rounds 3-7, 9 in rounds 1-2, incl. Stutzle and Despres): only the rounds 5-7 CS median gap moves (32 to 33);
  nothing else changes. (b) 2020-2026 alone, where the frozen NA/International mapping is out of sample: rounds 3-4 stats / CS
  41 / 29, rounds 5-7 40 / 33, so the in-sample mapping does not inflate CS. (c) All rated skaters, unranked players placed
  last (the study's constant): rounds 3-4 41 / 31, rounds 5-7 37 / 28. So the CS lead is larger, not smaller, when the players
  CS did not rank are included.

**Caveats.** CS ranks are public before the draft and teams may anchor on them, so CS agreement partly reflects influence, not
only skill. Nothing here shows that scouts "see" talent. Drafted players only. The shared player set drops the 29% of round
5-7 picks CS did not rank. The direction of that selection effect is unknown: with those players placed last, CS's late lead
grows (audit check c). The NA/International interleave was fit on 2008-2019 picks (in-sample there; audit check b finds no
inflation). About 25 of the 517 "not on a CS list" players are name-match misses (spelling variants, e.g. Voynov/Voinov,
Fast/Fasth). Two are round-1 picks, so round-1 coverage is 99-100% only after the fix. These misses are left in this script
because the join is the study's own (audit check a: no result moves). Within-band Spearman is range-restricted. Late projected
slots are capped at the end of the draft, which compresses gaps for both orders.

## Method (fixed before any result was computed; script committed before its first run)

- **Classes** 2008-2026 (Central Scouting final lists available). **Skaters only** (goalies dropped).
- **Stats order:** the frozen stats rating exactly as on the page (`page_ratings_2005_2026.csv`, used as-is: leave-one-class-out
  back-test ratings for 2008-2019, frozen model for 2020-2026). Order = `rating_rank`.
- **Central Scouting (CS) order:** final rank on the North American (list 1) or International (list 2) skater list, joined to
  drafted players with study.py's `css_join` (birth date + normalised full name; fallback birth date + last name when unique).
  The two lists are merged into one class order exactly as the study's CS benchmark does (`css_predict` with the frozen dev
  mapping): predicted log pick = 0.804 + 0.860 log(NA rank) or 2.066 + 0.731 log(International rank), sorted ascending. Within a
  list the order is the CS rank itself; the mapping only decides how the two lists interleave (e.g. International #1 sits
  between NA #4 and #5). That interleave was fit on 2008-2019 picks (in-sample for those classes): a small edge for CS there.
- **Player set (same for both orders):** drafted skaters with a stats rating AND a CS final rank. Coverage (drafted skaters
  without a CS final rank) is reported per round. Unranked players are split into "midterm rank only" (on a CS list, dropped
  before the final) and "not on a CS list" by running the same join against every list entry.
- **Projected slot** (as the page does it, but within this set): in each class sort the set's actual overall picks; the player
  at position k of an order gets the k-th of those picks. Projected round = the real round of that pick.
- **Bands by ACTUAL pick:** top 10 (picks 1-10); rest of round 1 (pick 11 to the end of round 1: 30, 31 or 32 picks by year);
  round 2; rounds 3-4; rounds 5-7.
- **Per band and order:** median |projected slot - actual pick|; % projected in the same round; % within one round;
  within-band Spearman of order vs actual pick, per class then averaged over classes with 5+ players in the band (range
  restriction: inside a band the spread of picks is narrow, so these are low for every order and only comparable across orders
  within a band, not across bands).
- **Random-order baseline (reference):** the same metrics for a random order of the same set, mean over 200 permutations per
  class. This is what "pure noise" looks like in each band.
- **Paired comparison per band:** CS minus stats, for (a) mean paired difference |CS slot - pick| - |stats slot - pick| in
  picks, (b) difference of median gaps, (c) difference in % same round. Also (d) ratio of median gaps CS / stats.
  95% CI from a cluster bootstrap resampling classes with replacement, 2,000 reps, seed 20261218.
  Negative (a)-(b), positive (c), ratio < 1 = CS closer.
- **Eras:** all 2008-2026; 2008-2019; 2020-2026; 2023-2026 shown separately (the preregistered test window).
- **Unranked late picks:** drafted skaters in rounds 3-7 with no CS final rank vs those with one: where the page's stats order
  places them (page projection: slot among ALL rated skaters of the class, k = rating_rank), median projected slot, % projected
  in rounds 1-2 / 3-4 / 5-7, % same round, median gap.
- **Reading rule (fixed now):** "scouting adds most late" if in rounds 3-4 and 5-7 the CS gap is clearly smaller than the
  stats gap (CI of (a) below 0) AND CS's relative advantage there (ratio (d), and (c)) is at least as large as in round 2;
  "noisy for everyone" if CS's late-round gaps approach the random baseline and the CS-vs-stats ratio moves toward 1; mixed
  otherwise.

## 1. Coverage: drafted skaters with a Central Scouting final rank, by actual round

| Era | Round | drafted skaters | stats-rated | CS final rank | % with CS rank | midterm rank only | not on a CS list | in the common set |
|---|---|---|---|---|---|---|---|---|
| 2008-2019 | 1 | 353 | 353 | 350 | 99% | 0 | 3 | 350 |
| 2008-2019 | 2 | 335 | 335 | 328 | 98% | 0 | 7 | 328 |
| 2008-2019 | 3 | 311 | 311 | 283 | 91% | 1 | 27 | 283 |
| 2008-2019 | 4 | 329 | 329 | 276 | 84% | 3 | 50 | 276 |
| 2008-2019 | 5 | 321 | 321 | 249 | 78% | 8 | 64 | 249 |
| 2008-2019 | 6 | 309 | 309 | 202 | 65% | 11 | 96 | 202 |
| 2008-2019 | 7 | 318 | 318 | 185 | 58% | 7 | 126 | 185 |
| 2020-2026 | 1 | 217 | 217 | 216 | 100% | 0 | 1 | 216 |
| 2020-2026 | 2 | 203 | 203 | 199 | 98% | 1 | 3 | 199 |
| 2020-2026 | 3 | 201 | 201 | 195 | 97% | 0 | 6 | 195 |
| 2020-2026 | 4 | 189 | 189 | 170 | 90% | 1 | 18 | 170 |
| 2020-2026 | 5 | 188 | 188 | 166 | 88% | 2 | 20 | 166 |
| 2020-2026 | 6 | 196 | 196 | 148 | 76% | 3 | 45 | 148 |
| 2020-2026 | 7 | 198 | 197 | 143 | 72% | 4 | 51 | 143 |

Not-on-a-list counts include any name/birth-date join misses (same join as the study's benchmark).

## 2. Per band (common set: drafted skaters with both a stats rating and a CS final rank)

Each cell: stats / Central Scouting / random order (random = mean of 200 shuffles of the same set).

| Era | Actual band | n | drafted with CS rank | median gap (picks) | % same round | % within 1 round | within-band Spearman (stats / CS) |
|---|---|---|---|---|---|---|---|
| all 2008-2026 | top 10 | 189 | 99% | 4 / 3 / 91 | 92 / 97 / 18 | 98 / 99 / 36 | 0.50 / 0.57 |
| all 2008-2026 | rest of round 1 | 377 | 99% | 13 / 8 / 79 | 51 / 70 / 18 | 77 / 95 / 35 | 0.37 / 0.45 |
| all 2008-2026 | round 2 | 527 | 98% | 25 / 17 / 63 | 34 / 43 / 17 | 74 / 85 / 50 | 0.13 / 0.30 |
| all 2008-2026 | rounds 3-4 | 924 | 90% | 40 / 30 / 54 | 21 / 27 / 15 | 56 / 70 / 45 | 0.20 / 0.31 |
| all 2008-2026 | rounds 5-7 | 1093 | 71% | 40 / 32 / 77 | 23 / 27 / 12 | 57 / 65 / 33 | 0.10 / 0.22 |
| 2008-2019 | top 10 | 120 | 100% | 4 / 2.5 / 89 | 90 / 98 / 19 | 98 / 100 / 37 | 0.53 / 0.64 |
| 2008-2019 | rest of round 1 | 230 | 99% | 14 / 8 / 76 | 50 / 70 / 19 | 77 / 96 / 37 | 0.37 / 0.43 |
| 2008-2019 | round 2 | 328 | 98% | 23 / 17 / 61 | 35 / 41 / 17 | 74 / 84 / 51 | 0.18 / 0.35 |
| 2008-2019 | rounds 3-4 | 559 | 87% | 39 / 30 / 53 | 20 / 25 / 15 | 55 / 69 / 45 | 0.18 / 0.26 |
| 2008-2019 | rounds 5-7 | 636 | 67% | 41 / 32 / 76 | 22 / 26 / 12 | 56 / 65 / 32 | 0.07 / 0.20 |
| 2020-2026 | top 10 | 69 | 99% | 3 / 3 / 97 | 96 / 97 / 18 | 99 / 99 / 34 | 0.45 / 0.46 |
| 2020-2026 | rest of round 1 | 147 | 100% | 11 / 8 / 83 | 52 / 69 / 17 | 78 / 93 / 33 | 0.38 / 0.49 |
| 2020-2026 | round 2 | 199 | 98% | 28 / 17 / 68 | 31 / 47 / 16 | 72 / 86 / 49 | 0.05 / 0.22 |
| 2020-2026 | rounds 3-4 | 365 | 94% | 41 / 29 / 57 | 22 / 30 / 15 | 59 / 72 / 44 | 0.24 / 0.39 |
| 2020-2026 | rounds 5-7 | 457 | 79% | 40 / 33 / 79 | 25 / 28 / 13 | 57 / 66 / 34 | 0.14 / 0.26 |
| 2023-2026 (prereg test window) | top 10 | 40 | 100% | 3 / 3 / 98 | 98 / 98 / 18 | 98 / 98 / 34 | 0.44 / 0.45 |
| 2023-2026 (prereg test window) | rest of round 1 | 86 | 100% | 11 / 8 / 85 | 52 / 71 / 18 | 81 / 94 / 33 | 0.45 / 0.50 |
| 2023-2026 (prereg test window) | round 2 | 111 | 99% | 25 / 16 / 69 | 30 / 50 / 16 | 79 / 91 / 49 | 0.07 / 0.24 |
| 2023-2026 (prereg test window) | rounds 3-4 | 209 | 95% | 44 / 27 / 58 | 22 / 34 / 15 | 57 / 74 / 43 | 0.21 / 0.38 |
| 2023-2026 (prereg test window) | rounds 5-7 | 267 | 81% | 40 / 33 / 79 | 25 / 30 / 13 | 57 / 66 / 34 | 0.08 / 0.20 |

## 3. Paired comparison, CS minus stats (95% CI, cluster bootstrap over classes, 2,000 reps)

Negative gaps / positive same-round / ratio below 1 = Central Scouting closer to the real pick.

| Era | Actual band | n | mean paired gap diff (picks) | median gap diff (picks) | same-round diff (pts) | median gap ratio CS / stats |
|---|---|---|---|---|---|---|
| all 2008-2026 | top 10 | 189 | -4.1 (-5.6 to -2.7) | -1.0 (-2.5 to +0.0) | +5 (+2 to +9) | 0.75 (0.50 to 1.00) |
| all 2008-2026 | rest of round 1 | 377 | -15.3 (-19.4 to -11.6) | -5.0 (-8.0 to -3.0) | +19 (+14 to +25) | 0.62 (0.46 to 0.73) |
| all 2008-2026 | round 2 | 527 | -9.9 (-12.4 to -7.4) | -8.0 (-10.5 to -5.0) | +10 (+4 to +15) | 0.68 (0.61 to 0.79) |
| all 2008-2026 | rounds 3-4 | 924 | -8.2 (-10.3 to -6.1) | -10.0 (-13.0 to -8.0) | +6 (+2 to +10) | 0.75 (0.68 to 0.80) |
| all 2008-2026 | rounds 5-7 | 1093 | -10.4 (-12.3 to -8.4) | -8.0 (-11.0 to -5.0) | +4 (+1 to +7) | 0.80 (0.74 to 0.88) |
| 2008-2019 | top 10 | 120 | -4.2 (-6.4 to -2.2) | -1.5 (-3.5 to +0.0) | +7 (+3 to +12) | 0.62 (0.25 to 1.00) |
| 2008-2019 | rest of round 1 | 230 | -16.0 (-20.8 to -11.6) | -6.0 (-9.0 to -4.0) | +20 (+13 to +28) | 0.57 (0.40 to 0.69) |
| 2008-2019 | round 2 | 328 | -8.8 (-12.4 to -5.1) | -6.0 (-10.0 to -3.0) | +6 (+0 to +12) | 0.74 (0.60 to 0.87) |
| 2008-2019 | rounds 3-4 | 559 | -8.3 (-11.1 to -5.6) | -9.0 (-12.0 to -5.0) | +5 (+0 to +10) | 0.77 (0.69 to 0.86) |
| 2008-2019 | rounds 5-7 | 636 | -9.7 (-12.4 to -6.8) | -9.0 (-13.0 to -4.5) | +4 (-0 to +9) | 0.78 (0.70 to 0.88) |
| 2020-2026 | top 10 | 69 | -4.0 (-5.7 to -2.4) | +0.0 (-2.5 to +1.0) | +1 (+0 to +4) | 1.00 (0.44 to 1.50) |
| 2020-2026 | rest of round 1 | 147 | -14.1 (-22.2 to -8.6) | -3.0 (-9.0 to -2.0) | +17 (+9 to +26) | 0.73 (0.44 to 0.82) |
| 2020-2026 | round 2 | 199 | -11.9 (-14.4 to -9.5) | -11.0 (-15.0 to -6.5) | +16 (+6 to +25) | 0.61 (0.52 to 0.76) |
| 2020-2026 | rounds 3-4 | 365 | -7.9 (-11.7 to -4.5) | -12.0 (-18.0 to -7.0) | +8 (+2 to +14) | 0.71 (0.60 to 0.81) |
| 2020-2026 | rounds 5-7 | 457 | -11.5 (-13.7 to -9.1) | -7.0 (-9.5 to -2.0) | +4 (+0 to +8) | 0.82 (0.77 to 0.95) |
| 2023-2026 (prereg test window) | top 10 | 40 | -3.5 (-5.5 to -1.6) | +0.0 (-2.0 to +2.0) | +0 (+0 to +0) | 1.00 (0.60 to 2.00) |
| 2023-2026 (prereg test window) | rest of round 1 | 86 | -10.9 (-14.4 to -6.0) | -3.0 (-8.0 to -1.5) | +19 (+9 to +31) | 0.73 (0.44 to 0.88) |
| 2023-2026 (prereg test window) | round 2 | 111 | -10.0 (-11.9 to -7.5) | -9.0 (-13.0 to -3.0) | +21 (+16 to +28) | 0.64 (0.55 to 0.86) |
| 2023-2026 (prereg test window) | rounds 3-4 | 209 | -10.4 (-15.3 to -5.9) | -17.0 (-21.0 to -6.0) | +12 (+4 to +19) | 0.61 (0.55 to 0.82) |
| 2023-2026 (prereg test window) | rounds 5-7 | 267 | -11.6 (-13.9 to -9.2) | -7.0 (-10.0 to +0.0) | +4 (-2 to +11) | 0.82 (0.76 to 1.00) |

## 4. Drafted in rounds 3-7: players the scouts' final lists missed vs players they ranked

Page projection here (slot among all rated skaters of the class), since unranked players are outside the common set.

| Era | group | n | median projected slot | median actual pick | stats projects rounds 1-2 | rounds 3-4 | rounds 5-7 | same round as actual | median gap (picks) |
|---|---|---|---|---|---|---|---|---|---|
| 2008-2019 | no CS final rank | 393 | 172 | 167 | 4% | 15% | 81% | 28% | 37 |
| 2008-2019 | has CS final rank | 1195 | 119 | 127 | 16% | 36% | 48% | 22% | 39 |
| 2020-2026 | no CS final rank | 149 | 189 | 178 | 1% | 15% | 84% | 28% | 35 |
| 2020-2026 | has CS final rank | 822 | 130 | 136 | 16% | 33% | 51% | 23% | 40 |
| all 2008-2026 | no CS final rank | 542 | 177 | 170 | 3% | 15% | 82% | 28% | 36 |
| all 2008-2026 | has CS final rank | 2017 | 123 | 131 | 16% | 35% | 49% | 22% | 39 |
