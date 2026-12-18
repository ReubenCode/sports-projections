# Secondary results (secondary.py, run after the single `study.py test`)

All numbers from the frozen models in frozen/frozen_dev.json. Nothing here was used to choose anything in the test.

Consistency check: mean within-class Spearman recomputed = 0.6719 (test run printed 0.672).

## Counts per class (missing-season rule, PREREG s2)

| Class | drafted players | goalies (not rated) | skaters | rated skaters | unrated skaters | unrated share | draft season carried from D-1 (ds_carry) | D-1 carried from draft season (d1_missing) |
|---|---|---|---|---|---|---|---|---|
| 2020 | 216 | 20 | 196 | 196 | 0 | 0.0% | 2 | 2 |
| 2021 | 223 | 21 | 202 | 202 | 0 | 0.0% | 26 | 2 |
| 2022 | 225 | 20 | 205 | 204 | 1 | 0.5% | 0 | 44 |
| 2023 | 223 | 26 | 197 | 197 | 0 | 0.0% | 0 | 1 |
| 2024 | 225 | 24 | 201 | 201 | 0 | 0.0% | 1 | 1 |
| 2025 | 224 | 24 | 200 | 200 | 0 | 0.0% | 1 | 1 |
| 2026 | 223 | 32 | 191 | 191 | 0 | 0.0% | 0 | 2 |

Drafted 2020-2026 players without a cached player page (dropped by the loader): 0.

Unrated skaters (no production in either season, or no birth date / height / weight): 2022 #215 Kaleb Lawrence (prod no, height yes, weight yes)

## H1 secondary (no pass rule)

Within-class Spearman with the actual overall pick among rated drafted skaters. 'Unexplained' = 1 - R^2 of the prediction on log(pick) (the prediction used as is, no refit); dev reference 0.46 for the rating.

| Class | role | rated n | rating | N1 naive | N2 adj. production | Central Scouting | CSS matched | round-1 overlap (K) | unexplained, rating | unexplained, CSS |
|---|---|---|---|---|---|---|---|---|---|---|
| 2020 | secondary (2020-22) | 196 | 0.663 | 0.338 | 0.341 | 0.776 | 0.87 | 0.67 (30) | 0.43 | 0.30 |
| 2021 | secondary (2020-22) | 202 | 0.584 | 0.347 | 0.421 | 0.742 | 0.90 | 0.55 (29) | 0.57 | 0.26 |
| 2022 | secondary (2020-22) | 204 | 0.667 | 0.442 | 0.421 | 0.768 | 0.84 | 0.75 (32) | 0.46 | 0.29 |
| 2023 | test | 197 | 0.676 | 0.393 | 0.381 | 0.800 | 0.92 | 0.62 (32) | 0.45 | 0.25 |
| 2024 | test | 201 | 0.677 | 0.377 | 0.395 | 0.831 | 0.90 | 0.62 (32) | 0.57 | 0.20 |
| 2025 | test | 200 | 0.692 | 0.368 | 0.364 | 0.787 | 0.88 | 0.77 (30) | 0.38 | 0.20 |
| 2026 | test | 191 | 0.643 | 0.402 | 0.464 | 0.772 | 0.91 | 0.66 (32) | 0.51 | 0.23 |

| Classes | rating | N1 | N2 | CSS | round-1 overlap | unexplained, rating | unexplained, CSS |
|---|---|---|---|---|---|---|---|
| test 2023-2026 | 0.672 | 0.385 | 0.401 | 0.798 | 0.668 | 0.48 | 0.22 |
| secondary 2020-2022 | 0.638 | 0.376 | 0.394 | 0.762 | 0.656 | 0.49 | 0.28 |

Classes 2020-2022, rating minus N1: +0.262 (95% CI +0.195 to +0.327; 2,000 resamples).
Test classes, rating minus Central Scouting benchmark: -0.126 (95% CI -0.165 to -0.090; 2,000 resamples). Central Scouting is a reference, not a competitor: its lists are made by scouts who watch the games.

### EXPLORATORY: does the stats rating add to Central Scouting in explaining the pick?

Partial Spearman correlation with the pick, holding the other one fixed (PREREG s3 lists this as exploratory).

| Class | rating, holding CSS fixed | CSS, holding rating fixed |
|---|---|---|
| 2020 | 0.291 | 0.593 |
| 2021 | 0.308 | 0.618 |
| 2022 | 0.332 | 0.585 |
| 2023 | 0.128 | 0.589 |
| 2024 | 0.051 | 0.656 |
| 2025 | 0.346 | 0.599 |
| 2026 | 0.232 | 0.591 |

## What teams reward vs what predicts careers (dev classes 2005-2019; descriptive)

Draft column = frozen H1 ridge coefficient per SD, sign flipped so + = drafted earlier. Career columns = L2 logistic of 100+ NHL GP in 5 seasons on the same features (per SD, log-odds), without and with draft slot (log pick + square).

| Feature | F draft | F career, no slot | F career, with slot | D draft | D career, no slot | D career, with slot |
|---|---|---|---|---|---|---|
| draft-season league-adjusted points/GP (log) | -0.796 | +0.545 | +0.212 | -0.188 | +0.354 | +0.240 |
| prod_sq | +1.317 | +0.584 | +0.156 | +0.655 | +0.368 | +0.196 |
| D-1 season adjusted points/GP (log) | +0.116 | +0.339 | +0.162 | +0.155 | +0.215 | +0.041 |
| no D-1 season stats | -0.028 | -0.379 | -0.259 | -0.024 | +0.085 | +0.143 |
| goal_share_f | +0.045 | +0.073 | +0.006 | +0.034 | +0.091 | +0.068 |
| raw_ppg_f | +0.005 | -0.048 | -0.099 | -0.043 | +0.134 | +0.091 |
| age within class (0 = youngest, 1 = oldest) | -0.052 | -0.260 | -0.203 | -0.020 | +0.066 | +0.061 |
| years older than first-time eligible (0-3) | -0.427 | -0.653 | +0.050 | -0.349 | -0.178 | +0.152 |
| height (SD) | +0.221 | +0.197 | -0.113 | +0.244 | +0.047 | -0.206 |
| weight (SD) | +0.068 | +0.204 | +0.083 | +0.083 | +0.149 | +0.081 |
| games_f | -0.000 | +0.060 | +0.058 | -0.020 | +0.028 | +0.068 |
| played U18 worlds/Hlinka | -0.002 | -0.175 | -0.198 | +0.104 | +0.116 | +0.040 |
| points/GP at U18 worlds/Hlinka | +0.130 | +0.184 | +0.026 | +0.077 | +0.198 | +0.138 |
| played WJC or men's worlds/Olympics | +0.134 | +0.160 | +0.025 | +0.114 | +0.183 | +0.078 |
| from USHL/USNTDP (vs CHL) | -0.013 | -0.047 | -0.054 | -0.011 | -0.002 | +0.050 |
| from NCAA (vs CHL) | -0.011 | -0.019 | -0.009 | -0.000 | +0.000 | +0.015 |
| from a European men's league (vs CHL) | +0.020 | +0.233 | +0.171 | +0.034 | +0.100 | +0.105 |
| from a European junior league (vs CHL) | -0.061 | -0.074 | -0.009 | -0.050 | -0.086 | +0.002 |
| from US HS / Jr A / midget (vs CHL) | -0.011 | -0.100 | -0.065 | +0.028 | -0.125 | -0.107 |
| listed at center | +0.030 | +0.132 | +0.083 | - | - | - |
| right shot | - | - | - | -0.023 | -0.006 | +0.009 |

## H2 secondary (no call)

Outcome: 100+ NHL regular-season games in season start years Y..Y+4. Classes 2020 + 2021, rated skaters. Paired bootstrap (players, 2,000 resamples) for AUC gain and log-loss change, lean model vs slot model.

| Pos | n | reached 100 GP | rate | slot model mean p | AUC gain (95% CI) | log-loss change (95% CI) |
|---|---|---|---|---|---|---|
| F | 256 | 42 | 0.164 | 0.177 | -0.001 (-0.017 to +0.019) | -0.0003 (-0.0109 to +0.0110) |
| D | 142 | 15 | 0.106 | 0.112 | +0.009 (-0.035 to +0.046) | -0.0236 (-0.0555 to +0.0038) |

Each class alone (gamma = the P2 statistic on that class only; small n):

| Pos | Class | n | events | gamma (95% CI) | one-sided p | AUC gain | log-loss change |
|---|---|---|---|---|---|---|---|
| F | 2020 | 135 | 23 | 0.71 (-1.10 to 2.53) | 0.221 | +0.008 | -0.0005 |
| F | 2021 | 121 | 19 | 0.51 (-1.17 to 2.19) | 0.276 | -0.015 | -0.0001 |
| D | 2020 | 61 | 7 | 1.07 (-1.64 to 3.78) | 0.219 | -0.032 | +0.0055 |
| D | 2021 | 81 | 8 | 2.75 (0.46 to 5.04) | 0.009 | +0.043 | -0.0454 |

Excluding players whose draft season was carried from D-1 (`ds_carry`, mostly OHL 2020-21; COVID sensitivity):

| Pos | n | events | gamma (95% CI) | one-sided p | AUC gain |
|---|---|---|---|---|---|
| F | 243 | 40 | 0.62 (-0.61 to 1.85) | 0.163 | -0.001 |
| D | 127 | 15 | 1.88 (0.41 to 3.35) | 0.006 | +0.004 |

The 200+ GP in 7 seasons outcome cannot be tested on 2020-2021 until after 2026-27 / 2027-28.

## Largest gaps between stats-rating rank and actual pick, test classes (top 5 each way per class)

Describes the draft decision, not the player; neutral wording for every player, no judgment (PREREG s7).

| Class | direction | player | pos | round/overall | team | stats-rating rank | pick rank among rated skaters | draft-season league |
|---|---|---|---|---|---|---|---|---|
| 2023 | drafted earlier than the stats rating | Dmitriy Simashev | D | 1/6 | ARI | 130 | 6 | Russia junior (MHL) (Europe junior (U20)) |
| 2023 | drafted earlier than the stats rating | Felix Nilsson | F | 2/43 | NSH | 160 | 40 | Sweden J20 (Europe junior (U20)) |
| 2023 | drafted earlier than the stats rating | Florian Xhekaj | F | 4/101 | MTL | 195 | 94 | OHL (CHL) |
| 2023 | drafted earlier than the stats rating | Easton Cowan | F | 1/28 | TOR | 127 | 28 | OHL (CHL) |
| 2023 | drafted earlier than the stats rating | Jonathan Castagna | F | 3/70 | ARI | 161 | 64 | NA midget/prep/junior B (NA midget/prep/junior B) |
| 2023 | drafted later than the stats rating | Connor Levis | F | 7/210 | WPG | 56 | 184 | WHL (CHL) |
| 2023 | drafted later than the stats rating | Daniil Karpovich | D | 6/186 | NJD | 35 | 162 | Russia junior (MHL) (Europe junior (U20)) |
| 2023 | drafted later than the stats rating | Kristian Kostadinski | D | 7/220 | BOS | 91 | 194 | Sweden J20 (Europe junior (U20)) |
| 2023 | drafted later than the stats rating | Rodwin Dionicio | D | 5/129 | ANA | 18 | 119 | OHL (CHL) |
| 2023 | drafted later than the stats rating | Luke Mittelstadt | D | 7/197 | MTL | 72 | 173 | NCAA (NCAA) |
| 2024 | drafted earlier than the stats rating | Aatos Koivu | F | 3/70 | MTL | 171 | 65 | Finland U20 (Europe junior (U20)) |
| 2024 | drafted earlier than the stats rating | Trevor Hoskin | F | 4/106 | CGY | 194 | 97 | Canadian junior A (Canadian junior A) |
| 2024 | drafted earlier than the stats rating | Jack Pridham | F | 3/92 | CHI | 180 | 84 | Canadian junior A (Canadian junior A) |
| 2024 | drafted earlier than the stats rating | Victor Johansson | D | 4/120 | TOR | 201 | 108 | Sweden J20 (Europe junior (U20)) |
| 2024 | drafted earlier than the stats rating | Gregor Biber | D | 4/98 | UTA | 178 | 90 | Sweden J20 (Europe junior (U20)) |
| 2024 | drafted later than the stats rating | Darels Uljanskis | D | 7/214 | ANA | 28 | 191 | Sweden J20 (Europe junior (U20)) |
| 2024 | drafted later than the stats rating | Mac Swanson | F | 7/207 | PIT | 52 | 184 | USHL (USHL) |
| 2024 | drafted later than the stats rating | Jakub Fibigr | D | 7/202 | SEA | 55 | 180 | OHL (CHL) |
| 2024 | drafted later than the stats rating | Christian Humphreys | F | 7/215 | COL | 74 | 192 | USNTDP (USNTDP) |
| 2024 | drafted later than the stats rating | Anthony Romani | F | 6/162 | VAN | 25 | 142 | OHL (CHL) |
| 2025 | drafted earlier than the stats rating | Kieren Dervin | F | 3/65 | VAN | 169 | 60 | NA midget/prep/junior B (NA midget/prep/junior B) |
| 2025 | drafted earlier than the stats rating | Liam Pettersson | D | 2/61 | BOS | 162 | 56 | Sweden J20 (Europe junior (U20)) |
| 2025 | drafted earlier than the stats rating | Noah Read | F | 3/72 | ANA | 165 | 67 | OHL (CHL) |
| 2025 | drafted earlier than the stats rating | Will Reynolds | D | 3/68 | SEA | 158 | 63 | QMJHL (CHL) |
| 2025 | drafted earlier than the stats rating | Ilyas Magomedsultanov | D | 4/115 | SJS | 195 | 104 | Russia junior (MHL) (Europe junior (U20)) |
| 2025 | drafted later than the stats rating | Filip Ekberg | F | 7/221 | CAR | 42 | 198 | OHL (CHL) |
| 2025 | drafted later than the stats rating | Carlos Handel | D | 6/177 | MTL | 29 | 160 | QMJHL (CHL) |
| 2025 | drafted later than the stats rating | Jan Chovan | F | 6/184 | LAK | 36 | 166 | Finland U20 (Europe junior (U20)) |
| 2025 | drafted later than the stats rating | Ludvig Johnson | D | 6/174 | UTA | 33 | 157 | Swiss NL (Europe men's top league) |
| 2025 | drafted later than the stats rating | Charlie Paquette | F | 7/222 | DAL | 80 | 199 | OHL (CHL) |
| 2026 | drafted earlier than the stats rating | Joe Iginla | F | 3/65 | CGY | 179 | 61 | WHL (CHL) |
| 2026 | drafted earlier than the stats rating | Malcom Gastrin | F | 3/84 | EDM | 169 | 75 | Sweden J20 (Europe junior (U20)) |
| 2026 | drafted earlier than the stats rating | Tomas Kralovic | D | 3/90 | TBL | 173 | 79 | Slovak Extraliga (Europe men's top league) |
| 2026 | drafted earlier than the stats rating | Cooper Cleaves | D | 3/93 | MTL | 176 | 82 | NCAA (NCAA) |
| 2026 | drafted earlier than the stats rating | Jayden Kurtz | D | 2/45 | ANA | 136 | 44 | US high school/prep (US high school/prep) |
| 2026 | drafted later than the stats rating | Alexander Karmanov | D | 7/201 | SJS | 17 | 172 | OHL (CHL) |
| 2026 | drafted later than the stats rating | Jasper Kuhta | F | 7/197 | DAL | 34 | 168 | OHL (CHL) |
| 2026 | drafted later than the stats rating | Lucas Ambrosio | D | 7/223 | LAK | 68 | 190 | OHL (CHL) |
| 2026 | drafted later than the stats rating | Lars Steiner | F | 6/171 | STL | 30 | 146 | QMJHL (CHL) |
| 2026 | drafted later than the stats rating | Jonas Woo | D | 6/185 | CBJ | 43 | 159 | WHL (CHL) |
