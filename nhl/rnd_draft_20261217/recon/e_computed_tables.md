# E. Computed tables: NHL draft classes 2005-2019

Script: `analyze_dataset.py` (+ `draft_lib.py`) on `build_dataset.py`'s cache (records.nhl.com draft lists + api-web player pages, fetched 2026-12-17). Replaces the first draft of this file and C's computed section. Blind-audited 12/17 (AUDIT_E_F.md: SOUND WITH FIXES; every recomputed table matched); fixes applied.

## 0. Data and rules

- Picks 2005-2026 in records.nhl.com: 4765. Classes 2005-2019: 3202 rows, of which 2 are FORFEIT rows (no player) and 8 are the first, lapsed selection of a player drafted twice (dropped; his later selection is kept): Jordan Bendfeld 2006 #152; Teigan Zahn 2008 #132; Frederik Andersen 2010 #187; Alan Quine 2011 #85; Brenden Kichton 2011 #127; Lukas Sutter 2012 #39; Conner Bleackley 2014 #23; Adam Mascherin 2016 #38.
- Players analysed: 3192 (F 1790, D 1070, G 332); every one has a career page. F = C/LW/RW and the 163 picks listed as F, C/LW, C/RW or LW/RW.
- Outcome: NHL regular-season games in the first 7 seasons after the draft (season start years Y..Y+6). 'Regular' = 200+ GP in that window. The window contains short seasons: 2012-13 (48 games, classes 2006-12) and 2019-20/2020-21 (about 70 and 56 games, classes 2013-19), so 200 GP is slightly harder for the later classes.
- Draft season = the regular season ending in the draft year (2014-15 for 2015). Its league = the non-tournament league with the most games that season. International events (U18 worlds, Hlinka, WJC, men's worlds, Olympics, select camps, club cups) are never a player's league; they feed separate tournament fields used in f_predictors.md. All USNTDP rows (USHL schedule + U-18/U-17 schedule, or the USDP/NTDP season total) are one 'USNTDP' line. Old/new labels of one league in the same season (e.g. 'Sweden-2' and 'HockeyAllsvenskan') are not summed. PPG tables need 20+ games in that league.
- 'Expected 200+' = the rate predicted from draft slot alone (logistic on log pick and its square, fitted per position on all 2005-2019 picks); O/E above 1 = the group beat its draft slots.

## 1a. Hit rates by draft slot, all positions

| Slot | n | 1+ GP | 100+ | 200+ (95% CI) | 400+ | avg GP (7 seasons) | 100+ GP players: n: median NHL PPG | 200+ career to date |
|---|---|---|---|---|---|---|---|---|
| 1 | 15 | 100% | 100% | 100% (80-100) | 87% | 461 | 15: 0.92 | 100% |
| 2-5 | 60 | 100% | 97% | 92% (82-96) | 55% | 382 | 57: 0.56 | 93% |
| 6-10 | 75 | 100% | 91% | 83% (73-90) | 33% | 319 | 68: 0.46 | 88% |
| 11-20 | 150 | 93% | 75% | 57% (49-64) | 9% | 217 | 111: 0.37 | 69% |
| 21+ (rest of rd 1) | 152 | 93% | 59% | 38% (31-46) | 4% | 162 | 87: 0.38 | 50% |
| Round 2 | 463 | 69% | 38% | 22% (18-26) | 3% | 97 | 166: 0.30 | 34% |
| Round 3 | 451 | 53% | 18% | 9% (6-12) | 0% | 47 | 76: 0.28 | 19% |
| Round 4 | 456 | 41% | 16% | 8% (6-11) | 0% | 41 | 71: 0.32 | 17% |
| Round 5 | 457 | 33% | 10% | 5% (3-7) | 0% | 27 | 41: 0.32 | 12% |
| Round 6 | 455 | 29% | 9% | 4% (3-6) | 0% | 23 | 41: 0.31 | 9% |
| Round 7 | 458 | 21% | 7% | 3% (2-5) | 0% | 17 | 30: 0.27 | 7% |

## 1b. Hit rates by draft slot, forwards

| Slot | n | 1+ GP | 100+ | 200+ (95% CI) | 400+ | avg GP (7 seasons) | 100+ GP players: n: median NHL PPG | 200+ career to date |
|---|---|---|---|---|---|---|---|---|
| 1 | 12 | 100% | 100% | 100% (76-100) | 92% | 465 | 12: 0.95 | 100% |
| 2-5 | 40 | 100% | 100% | 95% (83-99) | 60% | 395 | 40: 0.62 | 95% |
| 6-10 | 51 | 100% | 90% | 84% (72-92) | 27% | 322 | 46: 0.54 | 88% |
| 11-20 | 84 | 92% | 79% | 64% (54-74) | 11% | 235 | 66: 0.45 | 74% |
| 21+ (rest of rd 1) | 99 | 93% | 67% | 47% (38-57) | 6% | 186 | 66: 0.44 | 56% |
| Round 2 | 260 | 70% | 41% | 25% (20-31) | 3% | 108 | 107: 0.35 | 35% |
| Round 3 | 250 | 51% | 21% | 10% (7-14) | 0% | 51 | 52: 0.33 | 19% |
| Round 4 | 261 | 41% | 18% | 10% (7-14) | 0% | 47 | 46: 0.33 | 17% |
| Round 5 | 244 | 36% | 11% | 6% (4-10) | 0% | 32 | 27: 0.37 | 14% |
| Round 6 | 254 | 33% | 11% | 5% (3-9) | 0% | 28 | 28: 0.38 | 11% |
| Round 7 | 235 | 23% | 8% | 3% (1-6) | 0% | 19 | 18: 0.34 | 9% |

## 1c. Hit rates by draft slot, defensemen

| Slot | n | 1+ GP | 100+ | 200+ (95% CI) | 400+ | avg GP (7 seasons) | 100+ GP players: n: median NHL PPG | 200+ career to date |
|---|---|---|---|---|---|---|---|---|
| 1 | 3 | 100% | 100% | 100% (44-100) | 67% | 444 | 3: 0.47 | 100% |
| 2-5 | 19 | 100% | 89% | 84% (62-94) | 47% | 361 | 17: 0.39 | 89% |
| 6-10 | 24 | 100% | 92% | 79% (60-91) | 46% | 310 | 22: 0.41 | 88% |
| 11-20 | 60 | 95% | 75% | 50% (38-62) | 7% | 207 | 45: 0.33 | 65% |
| 21+ (rest of rd 1) | 45 | 93% | 47% | 24% (14-39) | 0% | 125 | 21: 0.25 | 38% |
| Round 2 | 160 | 68% | 37% | 21% (15-28) | 2% | 95 | 59: 0.24 | 32% |
| Round 3 | 142 | 53% | 17% | 8% (4-13) | 0% | 45 | 24: 0.26 | 17% |
| Round 4 | 150 | 42% | 17% | 8% (5-13) | 0% | 39 | 25: 0.24 | 19% |
| Round 5 | 158 | 26% | 9% | 3% (1-7) | 0% | 22 | 14: 0.25 | 11% |
| Round 6 | 139 | 22% | 9% | 4% (2-9) | 0% | 21 | 13: 0.28 | 9% |
| Round 7 | 170 | 19% | 7% | 3% (1-7) | 0% | 17 | 12: 0.23 | 6% |

## 1d. Hit rates by draft slot, goalies

| Slot | n | 1+ GP | 100+ | 200+ (95% CI) | 400+ | avg GP (7 seasons) | 100+ GP players: n: median NHL PPG | 200+ career to date |
|---|---|---|---|---|---|---|---|---|
| 2-5 | 1 | 100% | 100% | 100% (21-100) | 0% | 271 | - | 100% |
| 11-20 | 6 | 83% | 33% | 17% (3-56) | 0% | 70 | - | 33% |
| 21+ (rest of rd 1) | 8 | 100% | 38% | 0% (0-32) | 0% | 74 | - | 50% |
| Round 2 | 43 | 63% | 19% | 2% (0-12) | 0% | 41 | - | 33% |
| Round 3 | 59 | 61% | 10% | 5% (2-14) | 0% | 33 | - | 22% |
| Round 4 | 45 | 36% | 9% | 0% (0-8) | 0% | 18 | - | 13% |
| Round 5 | 55 | 40% | 5% | 2% (0-10) | 0% | 14 | - | 5% |
| Round 6 | 62 | 29% | 0% | 0% (0-6) | 0% | 6 | - | 3% |
| Round 7 | 53 | 23% | 4% | 0% (0-7) | 0% | 7 | - | 2% |

## 1e. Skaters: 200+ GP by slot, classes 2005-11 vs 2012-19

Round 1 grew from 30 to 31-32 picks after 2017 expansions; slot buckets are by pick number.

| Slot | 2005-11 (n: 200+) | 2012-19 (n: 200+) |
|---|---|---|
| 1 | 7: 100% | 8: 100% |
| 2-5 | 27: 96% | 32: 88% |
| 6-10 | 35: 80% | 40: 85% |
| 11-20 | 66: 48% | 78: 67% |
| 21+ (rest of rd 1) | 65: 37% | 79: 43% |
| Round 2 | 197: 22% | 223: 25% |
| Round 3 | 187: 8% | 205: 10% |
| Round 4 | 191: 9% | 220: 9% |
| Round 5 | 186: 5% | 216: 5% |
| Round 6 | 183: 6% | 210: 4% |
| Round 7 | 194: 5% | 211: 1% |

## 2. Draft-season league: time to NHL debut and regulars

Debut season 1 = the season starting the autumn after the draft. Median/IQR among those who debuted within 7 seasons. Leagues with 40+ draftees; rows with 15+ players (12+ for goalies).

| Draft-season league | Pos | n | Debuted within 7 | Median debut season | IQR | avg pick | 200+ GP | expected 200+ (slot) | O/E |
|---|---|---|---|---|---|---|---|---|---|
| OHL | F | 354 | 64% | 3 | 2-4 | 87 | 28% | 25% | 1.11 |
| OHL | D | 189 | 51% | 3 | 2-5 | 100 | 17% | 16% | 1.03 |
| OHL | G | 46 | 48% | 4 | 3-6 | 106 | 2% | 2% | 1.10 |
| WHL | F | 272 | 53% | 3 | 2-4 | 100 | 18% | 20% | 0.89 |
| WHL | D | 178 | 52% | 3 | 3-4 | 96 | 16% | 19% | 0.85 |
| WHL | G | 42 | 60% | 4 | 3-4 | 113 | 5% | 3% | 1.46 |
| QMJHL | F | 197 | 47% | 3 | 2-4 | 99 | 18% | 20% | 0.90 |
| QMJHL | D | 97 | 49% | 4 | 3-4 | 100 | 12% | 14% | 0.91 |
| QMJHL | G | 37 | 35% | 5 | 4-7 | 114 | 0% | 2% | 0.00 |
| USHL | F | 136 | 51% | 4 | 3-6 | 116 | 15% | 14% | 1.12 |
| USHL | D | 80 | 58% | 5 | 3-5 | 116 | 10% | 10% | 1.04 |
| USHL | G | 20 | 35% | 5 | 4-6 | 134 | 0% | 1% | 0.00 |
| US high school/prep | F | 125 | 29% | 5 | 4-6 | 130 | 7% | 11% | 0.68 |
| US high school/prep | D | 87 | 34% | 5 | 4-7 | 127 | 7% | 10% | 0.72 |
| Sweden J20 | F | 103 | 48% | 4 | 3-5 | 114 | 15% | 15% | 1.00 |
| Sweden J20 | D | 73 | 33% | 4 | 3-5 | 116 | 8% | 10% | 0.80 |
| Sweden J20 | G | 26 | 69% | 5 | 4-6 | 111 | 0% | 2% | 0.00 |
| USNTDP | F | 92 | 65% | 4 | 2-5 | 83 | 21% | 26% | 0.80 |
| USNTDP | D | 66 | 62% | 4 | 3-5 | 78 | 26% | 18% | 1.40 |
| USNTDP | G | 12 | 42% | 4 | 3-6 | 93 | 0% | 5% | 0.00 |
| Canadian junior A | F | 87 | 43% | 4 | 3-6 | 130 | 11% | 12% | 0.92 |
| Canadian junior A | D | 61 | 31% | 4 | 4-5 | 122 | 11% | 10% | 1.14 |
| Canadian junior A | G | 18 | 17% | 5 | 5-8 | 159 | 0% | 1% | 0.00 |
| NCAA | F | 68 | 69% | 4 | 2-4 | 110 | 25% | 19% | 1.30 |
| NCAA | D | 54 | 65% | 4 | 3-5 | 113 | 19% | 14% | 1.30 |
| NCAA | G | 15 | 40% | 4 | 4-5 | 132 | 0% | 2% | 0.00 |
| Finland U20 | F | 46 | 35% | 4 | 4-5 | 127 | 2% | 9% | 0.24 |
| Finland U20 | D | 30 | 27% | 4 | 4-5 | 143 | 3% | 5% | 0.62 |
| Finland U20 | G | 18 | 61% | 4 | 3-6 | 113 | 0% | 3% | 0.00 |
| SHL | F | 39 | 74% | 3 | 2-3 | 73 | 31% | 28% | 1.09 |
| SHL | D | 28 | 82% | 3 | 2-4 | 75 | 25% | 28% | 0.88 |
| Russia junior (MHL) | F | 40 | 38% | 5 | 4-6 | 115 | 10% | 13% | 0.74 |
| Russia junior (MHL) | D | 15 | 33% | 4 | 3-5 | 143 | 13% | 6% | 2.31 |
| Russia junior (MHL) | G | 12 | 42% | 5 | 3-6 | 139 | 8% | 3% | 3.31 |
| Liiga | F | 32 | 75% | 3 | 2-4 | 85 | 44% | 34% | 1.27 |
| US junior (other) | F | 17 | 35% | 5 | 4-5 | 139 | 12% | 9% | 1.33 |
| US junior (other) | G | 18 | 33% | 6 | 4-7 | 137 | 6% | 1% | 4.80 |
| KHL | F | 32 | 53% | 3 | 2-3 | 103 | 19% | 21% | 0.91 |
| HockeyAllsvenskan | F | 19 | 68% | 2 | 2-3 | 70 | 58% | 34% | 1.69 |
| HockeyAllsvenskan | D | 21 | 43% | 3 | 2-3 | 118 | 29% | 17% | 1.68 |

### 2b. Same, skaters by league family

| Family | n | Debuted within 7 | Median debut season | avg pick | 200+ GP | expected (slot) | O/E |
|---|---|---|---|---|---|---|---|
| CHL | 1287 | 54% | 3 | 96 | 20% | 20% | 0.98 |
| Europe junior (U20) | 340 | 37% | 4 | 121 | 9% | 11% | 0.82 |
| USHL | 216 | 53% | 4 | 116 | 13% | 12% | 1.10 |
| US high school/prep | 212 | 31% | 5 | 129 | 7% | 10% | 0.69 |
| Europe men's top league | 201 | 66% | 3 | 91 | 29% | 25% | 1.15 |
| USNTDP | 158 | 64% | 4 | 81 | 23% | 23% | 1.01 |
| Canadian junior A | 148 | 38% | 4 | 127 | 11% | 11% | 1.00 |
| NCAA | 122 | 67% | 4 | 111 | 22% | 17% | 1.30 |
| Europe men's 2nd tier | 73 | 52% | 3 | 105 | 26% | 19% | 1.34 |

## 3. Draft-season points per game by league, position and round (20+ GP in that league)

What drafted players scored in their draft season. Raw PPG: compare within a league only (see f_predictors.md for league factors). USNTDP PPG includes its U-18 schedule (NCAA and international opponents) with the USHL games. US high school/prep PPG sums high-school games and Upper Midwest Elite League (autumn league) games of the same season, so it mixes two competitions.

| League | Pos | Round | n | p10 | median | p90 |
|---|---|---|---|---|---|---|
| OHL | F | R1 | 79 | 0.91 | 1.21 | 1.75 |
| OHL | F | R2 | 62 | 0.51 | 0.82 | 1.21 |
| OHL | F | R3 | 57 | 0.47 | 0.74 | 1.12 |
| OHL | F | R4-7 | 155 | 0.29 | 0.66 | 1.10 |
| OHL | D | R1 | 34 | 0.32 | 0.85 | 1.20 |
| OHL | D | R2 | 27 | 0.31 | 0.56 | 0.87 |
| OHL | D | R3 | 30 | 0.16 | 0.40 | 0.81 |
| OHL | D | R4-7 | 96 | 0.13 | 0.34 | 0.65 |
| WHL | F | R1 | 46 | 0.83 | 1.12 | 1.46 |
| WHL | F | R2 | 34 | 0.62 | 0.88 | 1.19 |
| WHL | F | R3 | 48 | 0.42 | 0.71 | 1.00 |
| WHL | F | R4-7 | 142 | 0.36 | 0.79 | 1.17 |
| WHL | D | R1 | 39 | 0.42 | 0.68 | 0.96 |
| WHL | D | R2 | 27 | 0.22 | 0.42 | 0.71 |
| WHL | D | R3 | 27 | 0.17 | 0.42 | 0.65 |
| WHL | D | R4-7 | 82 | 0.10 | 0.34 | 0.65 |
| QMJHL | F | R1 | 33 | 1.05 | 1.40 | 1.69 |
| QMJHL | F | R2 | 36 | 0.79 | 0.99 | 1.26 |
| QMJHL | F | R3 | 23 | 0.69 | 0.91 | 1.26 |
| QMJHL | F | R4-7 | 102 | 0.50 | 0.79 | 1.28 |
| QMJHL | D | R1 | 12 | 0.46 | 0.72 | 1.03 |
| QMJHL | D | R2 | 20 | 0.33 | 0.60 | 0.94 |
| QMJHL | D | R3 | 15 | 0.22 | 0.44 | 0.78 |
| QMJHL | D | R4-7 | 49 | 0.15 | 0.49 | 0.66 |
| USHL | F | R1 | 12 | 0.86 | 1.13 | 1.38 |
| USHL | F | R2 | 15 | 0.83 | 1.05 | 1.18 |
| USHL | F | R3 | 19 | 0.67 | 0.98 | 1.56 |
| USHL | F | R4-7 | 86 | 0.48 | 0.79 | 1.24 |
| USHL | D | R1 | 7 | n<8 | 0.51 | n<8 |
| USHL | D | R2 | 11 | 0.31 | 0.53 | 1.03 |
| USHL | D | R3 | 11 | 0.27 | 0.36 | 0.93 |
| USHL | D | R4-7 | 51 | 0.22 | 0.44 | 0.69 |
| USNTDP | F | R1 | 24 | 0.66 | 1.13 | 1.64 |
| USNTDP | F | R2 | 18 | 0.59 | 0.85 | 1.13 |
| USNTDP | F | R3 | 11 | 0.56 | 0.79 | 0.95 |
| USNTDP | F | R4-7 | 39 | 0.33 | 0.57 | 0.80 |
| USNTDP | D | R1 | 12 | 0.30 | 0.48 | 1.01 |
| USNTDP | D | R2 | 19 | 0.22 | 0.44 | 0.58 |
| USNTDP | D | R3 | 12 | 0.26 | 0.47 | 0.75 |
| USNTDP | D | R4-7 | 23 | 0.21 | 0.38 | 0.58 |
| NCAA | F | R1 | 11 | 0.37 | 0.93 | 1.31 |
| NCAA | F | R2 | 10 | 0.41 | 0.76 | 1.08 |
| NCAA | F | R3 | 6 | n<8 | 1.10 | n<8 |
| NCAA | F | R4-7 | 41 | 0.32 | 0.67 | 1.02 |
| NCAA | D | R1 | 7 | n<8 | 0.62 | n<8 |
| NCAA | D | R2 | 7 | n<8 | 0.36 | n<8 |
| NCAA | D | R3 | 6 | n<8 | 0.49 | n<8 |
| NCAA | D | R4-7 | 33 | 0.11 | 0.39 | 0.66 |
| US high school/prep | F | R1 | 7 | n<8 | 2.38 | n<8 |
| US high school/prep | F | R2 | 10 | 1.62 | 1.79 | 2.70 |
| US high school/prep | F | R3 | 17 | 0.94 | 1.96 | 3.10 |
| US high school/prep | F | R4-7 | 84 | 1.12 | 1.86 | 2.64 |
| US high school/prep | D | R1 | 6 | n<8 | 1.53 | n<8 |
| US high school/prep | D | R2 | 11 | 0.80 | 1.24 | 1.65 |
| US high school/prep | D | R3 | 7 | n<8 | 0.82 | n<8 |
| US high school/prep | D | R4-7 | 62 | 0.57 | 0.94 | 1.58 |
| Canadian junior A | F | R1 | 7 | n<8 | 2.08 | n<8 |
| Canadian junior A | F | R2 | 7 | n<8 | 1.62 | n<8 |
| Canadian junior A | F | R3 | 10 | 1.22 | 1.31 | 1.85 |
| Canadian junior A | F | R4-7 | 63 | 0.86 | 1.21 | 1.59 |
| Canadian junior A | D | R1 | 6 | n<8 | 0.88 | n<8 |
| Canadian junior A | D | R2 | 6 | n<8 | 0.70 | n<8 |
| Canadian junior A | D | R3 | 10 | 0.32 | 0.64 | 0.80 |
| Canadian junior A | D | R4-7 | 38 | 0.35 | 0.51 | 1.04 |
| Sweden J20 | F | R1 | 10 | 0.91 | 1.06 | 1.43 |
| Sweden J20 | F | R2 | 13 | 0.88 | 1.27 | 1.50 |
| Sweden J20 | F | R3 | 17 | 0.66 | 0.89 | 1.29 |
| Sweden J20 | F | R4-7 | 62 | 0.46 | 0.89 | 1.29 |
| Sweden J20 | D | R1 | 7 | n<8 | 0.64 | n<8 |
| Sweden J20 | D | R2 | 9 | 0.34 | 0.72 | 0.85 |
| Sweden J20 | D | R3 | 8 | 0.45 | 0.64 | 1.10 |
| Sweden J20 | D | R4-7 | 48 | 0.18 | 0.36 | 0.84 |
| Finland U20 | F | R1 | 1 | n<8 | 1.38 | n<8 |
| Finland U20 | F | R2 | 4 | n<8 | 1.21 | n<8 |
| Finland U20 | F | R3 | 6 | n<8 | 1.11 | n<8 |
| Finland U20 | F | R4-7 | 30 | 0.48 | 0.82 | 1.18 |
| Finland U20 | D | R2 | 1 | n<8 | 0.78 | n<8 |
| Finland U20 | D | R3 | 3 | n<8 | 0.45 | n<8 |
| Finland U20 | D | R4-7 | 24 | 0.26 | 0.50 | 0.80 |
| Russia junior (MHL) | F | R1 | 3 | n<8 | 0.93 | n<8 |
| Russia junior (MHL) | F | R2 | 5 | n<8 | 0.79 | n<8 |
| Russia junior (MHL) | F | R3 | 6 | n<8 | 0.92 | n<8 |
| Russia junior (MHL) | F | R4-7 | 23 | 0.52 | 0.88 | 1.66 |
| Russia junior (MHL) | D | R2 | 1 | n<8 | 0.38 | n<8 |
| Russia junior (MHL) | D | R3 | 2 | n<8 | 0.29 | n<8 |
| Russia junior (MHL) | D | R4-7 | 9 | 0.25 | 0.35 | 0.73 |
| Czech U20 | F | R1 | 1 | n<8 | 1.19 | n<8 |
| Czech U20 | F | R2 | 1 | n<8 | 0.79 | n<8 |
| Czech U20 | F | R4-7 | 13 | 0.60 | 0.95 | 1.38 |
| Czech U20 | D | R2 | 1 | n<8 | 0.54 | n<8 |
| Czech U20 | D | R4-7 | 2 | n<8 | 0.34 | n<8 |
| SHL | F | R1 | 11 | 0.18 | 0.32 | 0.57 |
| SHL | F | R2 | 12 | 0.03 | 0.26 | 0.33 |
| SHL | F | R3 | 2 | n<8 | 0.35 | n<8 |
| SHL | F | R4-7 | 14 | 0.12 | 0.24 | 0.40 |
| SHL | D | R1 | 10 | 0.09 | 0.17 | 0.49 |
| SHL | D | R2 | 3 | n<8 | 0.11 | n<8 |
| SHL | D | R3 | 2 | n<8 | 0.09 | n<8 |
| SHL | D | R4-7 | 11 | 0.02 | 0.13 | 0.43 |
| HockeyAllsvenskan | F | R1 | 6 | n<8 | 0.68 | n<8 |
| HockeyAllsvenskan | F | R2 | 5 | n<8 | 0.49 | n<8 |
| HockeyAllsvenskan | F | R3 | 1 | n<8 | 0.56 | n<8 |
| HockeyAllsvenskan | F | R4-7 | 3 | n<8 | 0.62 | n<8 |
| HockeyAllsvenskan | D | R1 | 3 | n<8 | 0.25 | n<8 |
| HockeyAllsvenskan | D | R2 | 4 | n<8 | 0.18 | n<8 |
| HockeyAllsvenskan | D | R3 | 1 | n<8 | 0.28 | n<8 |
| HockeyAllsvenskan | D | R4-7 | 13 | 0.06 | 0.28 | 0.42 |
| Liiga | F | R1 | 11 | 0.36 | 0.56 | 0.91 |
| Liiga | F | R2 | 6 | n<8 | 0.33 | n<8 |
| Liiga | F | R3 | 2 | n<8 | 0.51 | n<8 |
| Liiga | F | R4-7 | 12 | 0.13 | 0.25 | 0.53 |
| Liiga | D | R1 | 4 | n<8 | 0.28 | n<8 |
| Liiga | D | R2 | 2 | n<8 | 0.19 | n<8 |
| Liiga | D | R3 | 2 | n<8 | 0.32 | n<8 |
| Liiga | D | R4-7 | 5 | n<8 | 0.27 | n<8 |
| KHL | F | R1 | 6 | n<8 | 0.25 | n<8 |
| KHL | F | R2 | 2 | n<8 | 0.34 | n<8 |
| KHL | F | R3 | 5 | n<8 | 0.21 | n<8 |
| KHL | F | R4-7 | 12 | 0.08 | 0.31 | 0.60 |
| KHL | D | R2 | 3 | n<8 | 0.11 | n<8 |
| KHL | D | R3 | 1 | n<8 | 0.16 | n<8 |
| KHL | D | R4-7 | 3 | n<8 | 0.15 | n<8 |

## 4a. Draft-season PPG of players who became regulars (200+ GP in 7 seasons)

The lowest scorer who still became a regular is named so the floor can be checked by hand.

| League | Pos | n regulars | lowest (player) | p10 | median | median of non-regulars | share regular |
|---|---|---|---|---|---|---|---|
| OHL | F | 99 | 0.22 (Zac Rinaldo, 2008 #178) | 0.57 | 1.05 | 0.75 | 28% |
| OHL | D | 32 | 0.31 (Kevin Bahl, 2018 #55) | 0.40 | 0.84 | 0.38 | 17% |
| WHL | F | 48 | 0.31 (Milan Lucic, 2006 #50) | 0.70 | 1.01 | 0.79 | 18% |
| WHL | D | 28 | 0.28 (Joel Edmundson, 2011 #46) | 0.36 | 0.67 | 0.41 | 16% |
| QMJHL | F | 36 | 0.71 (Mathieu Joseph, 2015 #120) | 0.92 | 1.41 | 0.91 | 19% |
| QMJHL | D | 12 | 0.22 (Marco Scandella, 2008 #55) | 0.43 | 0.68 | 0.51 | 12% |
| USHL | F | 21 | 0.60 (Adam Gaudette, 2015 #149) | 0.76 | 1.15 | 0.84 | 16% |
| USHL | D | 8 | 0.47 (Chris Butler, 2005 #96) | 0.49 | 0.66 | 0.43 | 10% |
| USNTDP | F | 19 | 0.67 (Troy Terry, 2015 #148) | 0.87 | 1.03 | 0.67 | 21% |
| USNTDP | D | 17 | 0.37 (Connor Carrick, 2012 #137) | 0.42 | 0.55 | 0.38 | 26% |
| NCAA | F | 17 | 0.25 (Matt Roy, 2015 #194) | 0.42 | 0.89 | 0.73 | 25% |
| NCAA | D | 10 | 0.16 (Brett Pesce, 2013 #66) | 0.34 | 0.55 | 0.38 | 19% |
| US high school/prep | F | 8 | 1.70 (Nick Bjugstad, 2010 #19) | 1.77 | 2.20 | 1.86 | 7% |
| US high school/prep | D | 6 | 1.18 (Nick Leddy, 2009 #16) | 1.36 | 1.62 | 0.94 | 7% |
| Canadian junior A | F | 10 | 1.09 (Danton Heinen, 2014 #116) | 1.20 | 1.51 | 1.29 | 11% |
| Canadian junior A | D | 7 | 0.41 (Matt Benning, 2012 #175) | 0.58 | 0.79 | 0.59 | 12% |
| Sweden J20 | F | 14 | 0.54 (Joakim Nordstrom, 2010 #90) | 0.82 | 1.16 | 0.93 | 14% |
| Sweden J20 | D | 6 | 0.19 (John Klingberg, 2010 #131) | 0.33 | 0.67 | 0.43 | 8% |
| SHL | F | 12 | 0.18 (Joel Eriksson Ek, 2015 #20) | 0.22 | 0.33 | 0.23 | 31% |
| SHL | D | 7 | 0.09 (Oscar Klefbom, 2011 #19) | 0.09 | 0.17 | 0.15 | 27% |
| HockeyAllsvenskan | F | 9 | 0.26 (Andre Burakovsky, 2013 #23) | 0.27 | 0.38 | 0.59 | 60% |
| HockeyAllsvenskan | D | 6 | 0.17 (Martin Fehervary, 2018 #46) | 0.19 | 0.30 | 0.20 | 29% |
| Liiga | F | 14 | 0.22 (Eetu Luostarinen, 2017 #42) | 0.32 | 0.50 | 0.25 | 45% |
| KHL | F | 5 | 0.09 (Pavel Dorofeyev, 2019 #79) | 0.14 | 0.26 | 0.29 | 20% |

## 4b. Share who became regulars by draft-season PPG band, within league family, split by round

Bands = quartiles of draft-season PPG among that family's drafted players of that position (halves if fewer than 80 players). Cells: n: share with 200+ GP. Higher scorers go earlier and get more chances, so compare within a round column.

### Forwards

| Family | PPG band | n | 200+ all | Round 1 | Rounds 2-3 | Rounds 4-7 |
|---|---|---|---|---|---|---|
| CHL | 0.06-0.65 | 208 | 7% | 3: 33% | 57: 12% | 148: 5% |
| CHL | 0.65-0.86 | 202 | 12% | 11: 45% | 81: 10% | 110: 11% |
| CHL | 0.86-1.10 | 203 | 27% | 46: 63% | 75: 25% | 82: 7% |
| CHL | 1.10-2.71 | 204 | 44% | 98: 71% | 47: 28% | 59: 10% |
| USHL | 0.28-0.70 | 33 | 3% | 1: 0% | 4: 0% | 28: 4% |
| USHL | 0.70-0.89 | 34 | 15% | 1: 0% | 8: 25% | 25: 12% |
| USHL | 0.89-1.11 | 33 | 9% | 3: 67% | 12: 8% | 18: 0% |
| USHL | 1.11-1.76 | 32 | 38% | 7: 100% | 10: 20% | 15: 20% |
| USNTDP | 0.13-0.57 | 23 | 0% | 1: 0% | 4: 0% | 18: 0% |
| USNTDP | 0.57-0.71 | 23 | 4% | 4: 0% | 5: 0% | 14: 7% |
| USNTDP | 0.71-0.97 | 23 | 26% | 4: 75% | 14: 21% | 5: 0% |
| USNTDP | 0.97-2.24 | 23 | 52% | 15: 73% | 6: 17% | 2: 0% |
| NCAA | 0.12-0.75 | 34 | 21% | 3: 67% | 6: 33% | 25: 12% |
| NCAA | 0.75-1.77 | 34 | 29% | 8: 88% | 10: 30% | 16: 0% |
| US high school/prep | 0.00-1.48 | 30 | 0% | - | 7: 0% | 23: 0% |
| US high school/prep | 1.48-1.89 | 29 | 10% | 2: 100% | 7: 14% | 20: 0% |
| US high school/prep | 1.89-2.28 | 29 | 7% | 1: 100% | 5: 0% | 23: 4% |
| US high school/prep | 2.28-3.60 | 30 | 10% | 4: 75% | 8: 0% | 18: 0% |
| Canadian junior A | 0.26-1.08 | 22 | 0% | - | - | 22: 0% |
| Canadian junior A | 1.08-1.29 | 22 | 14% | - | 5: 20% | 17: 12% |
| Canadian junior A | 1.29-1.53 | 21 | 10% | 1: 0% | 5: 40% | 15: 0% |
| Canadian junior A | 1.53-2.28 | 22 | 23% | 6: 67% | 7: 14% | 9: 0% |
| Europe junior (U20) | 0.20-0.73 | 52 | 4% | 1: 0% | 5: 40% | 46: 0% |
| Europe junior (U20) | 0.73-0.95 | 52 | 6% | 4: 75% | 18: 0% | 30: 0% |
| Europe junior (U20) | 0.95-1.20 | 50 | 14% | 7: 57% | 12: 8% | 31: 6% |
| Europe junior (U20) | 1.20-2.79 | 51 | 18% | 3: 67% | 18: 22% | 30: 10% |
| Europe men's top league | 0.00-0.21 | 33 | 9% | 5: 40% | 8: 12% | 20: 0% |
| Europe men's top league | 0.21-0.29 | 32 | 28% | 7: 71% | 11: 18% | 14: 14% |
| Europe men's top league | 0.29-0.47 | 32 | 41% | 9: 78% | 11: 55% | 12: 0% |
| Europe men's top league | 0.47-1.28 | 32 | 53% | 14: 86% | 5: 60% | 13: 15% |
| Europe men's 2nd tier | 0.23-0.46 | 17 | 35% | 2: 100% | 5: 40% | 10: 20% |
| Europe men's 2nd tier | 0.46-1.05 | 16 | 25% | 4: 100% | 7: 0% | 5: 0% |

### Defensemen

| Family | PPG band | n | 200+ all | Round 1 | Rounds 2-3 | Rounds 4-7 |
|---|---|---|---|---|---|---|
| CHL | 0.00-0.29 | 116 | 3% | 5: 20% | 28: 7% | 83: 0% |
| CHL | 0.29-0.45 | 113 | 10% | 9: 56% | 44: 9% | 60: 3% |
| CHL | 0.45-0.64 | 114 | 12% | 18: 39% | 40: 10% | 56: 5% |
| CHL | 0.64-1.56 | 115 | 38% | 53: 57% | 34: 29% | 28: 14% |
| USHL | 0.11-0.33 | 20 | 0% | 1: 0% | 6: 0% | 13: 0% |
| USHL | 0.33-0.45 | 20 | 0% | - | 6: 0% | 14: 0% |
| USHL | 0.45-0.61 | 20 | 15% | 3: 33% | 3: 0% | 14: 14% |
| USHL | 0.61-1.33 | 20 | 25% | 3: 67% | 7: 29% | 10: 10% |
| USNTDP | 0.12-0.44 | 34 | 9% | 4: 25% | 17: 6% | 13: 8% |
| USNTDP | 0.44-1.04 | 32 | 44% | 8: 88% | 14: 43% | 10: 10% |
| NCAA | 0.03-0.41 | 27 | 7% | 3: 0% | 6: 17% | 18: 6% |
| NCAA | 0.41-0.88 | 26 | 31% | 4: 100% | 7: 29% | 15: 13% |
| US high school/prep | 0.19-0.74 | 22 | 0% | - | 4: 0% | 18: 0% |
| US high school/prep | 0.74-1.00 | 22 | 0% | - | 6: 0% | 16: 0% |
| US high school/prep | 1.00-1.31 | 20 | 5% | 1: 100% | 2: 0% | 17: 0% |
| US high school/prep | 1.31-2.30 | 22 | 23% | 5: 60% | 6: 17% | 11: 9% |
| Canadian junior A | 0.21-0.61 | 30 | 3% | 1: 0% | 6: 0% | 23: 4% |
| Canadian junior A | 0.61-1.49 | 30 | 20% | 5: 40% | 10: 20% | 15: 13% |
| Europe junior (U20) | 0.14-0.30 | 30 | 3% | 1: 0% | 1: 0% | 28: 4% |
| Europe junior (U20) | 0.30-0.47 | 29 | 3% | 1: 0% | 7: 14% | 21: 0% |
| Europe junior (U20) | 0.47-0.69 | 29 | 7% | 2: 0% | 6: 17% | 21: 5% |
| Europe junior (U20) | 0.69-1.25 | 30 | 13% | 3: 67% | 11: 18% | 16: 0% |
| Europe men's top league | 0.00-0.17 | 29 | 17% | 5: 40% | 11: 9% | 13: 15% |
| Europe men's top league | 0.17-0.60 | 28 | 32% | 10: 70% | 7: 29% | 11: 0% |
| Europe men's 2nd tier | 0.03-0.23 | 16 | 12% | 2: 50% | 4: 25% | 10: 0% |
| Europe men's 2nd tier | 0.23-0.64 | 16 | 25% | 2: 100% | 1: 0% | 13: 15% |

## 4c. Rank correlation with NHL games (7 seasons), by family

Spearman. 'Earlier pick' = minus overall pick. The pick already contains what scouts saw in the scoring.

| Family | Pos | n | draft-season PPG vs GP | earlier pick vs GP | PPG vs earlier pick |
|---|---|---|---|---|---|
| CHL | F | 817 | 0.37 | 0.57 | 0.46 |
| CHL | D | 458 | 0.41 | 0.62 | 0.45 |
| USHL | F | 132 | 0.34 | 0.39 | 0.31 |
| USHL | D | 80 | 0.40 | 0.54 | 0.13 |
| USNTDP | F | 92 | 0.62 | 0.66 | 0.69 |
| USNTDP | D | 66 | 0.47 | 0.51 | 0.27 |
| NCAA | F | 68 | 0.18 | 0.48 | 0.18 |
| NCAA | D | 53 | 0.37 | 0.40 | 0.25 |
| US high school/prep | F | 118 | 0.18 | 0.34 | 0.11 |
| US high school/prep | D | 86 | 0.25 | 0.53 | 0.29 |
| Canadian junior A | F | 87 | 0.45 | 0.50 | 0.52 |
| Canadian junior A | D | 60 | 0.17 | 0.39 | 0.34 |
| Europe junior (U20) | F | 205 | 0.07 | 0.34 | 0.19 |
| Europe junior (U20) | D | 118 | 0.13 | 0.34 | 0.18 |
| Europe men's top league | F | 129 | 0.35 | 0.69 | 0.24 |
| Europe men's top league | D | 57 | 0.15 | 0.59 | 0.11 |

## 5. Calendar birth quarter (relative age)

Picks 2005-2025 with a birth date: 4537 (all have one). Outcome columns = skaters, classes 2005-2019. Under the Sept 15 cutoff, Q4 (Oct-Dec) first-time eligibles are the OLDEST in their draft class; Q1 over-representation is the youth-hockey (Jan 1) relative age effect.

| Quarter | picks 2005-25 | share | even-spread share | skaters 2005-19 | mean age Sept 15 (first-time elig.) | R1 share | avg pick | 200+ | expected (slot) | O/E | first-time eligible only: n: 200+ / exp = O/E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1596 | 35.2% | 24.7% | 1007 | 18.58 | 16% | 105 | 14% | 17% | 0.83 | 826: 16% / 20% = 0.82 |
| Q2 | 1297 | 28.6% | 24.9% | 820 | 18.34 | 13% | 110 | 16% | 16% | 1.02 | 624: 17% / 18% = 0.92 |
| Q3 | 914 | 20.1% | 25.2% | 572 | 18.29 | 13% | 110 | 19% | 17% | 1.16 | 410: 22% / 20% = 1.08 |
| Q4 | 730 | 16.1% | 25.2% | 461 | 18.85 | 20% | 95 | 24% | 21% | 1.13 | 412: 25% / 23% = 1.07 |

## 6a. Age within the draft class (first-time-eligible skaters, age on Sept 15 of the draft year)

Thirds by age; 'expected' from slot. Production is added in f_predictors.md (the age question is answered there).

| Age third | age range | n | R1 share | avg pick | 200+ | expected (slot) | O/E |
|---|---|---|---|---|---|---|---|
| youngest third | 18.00-18.38 | 753 | 18% | 99 | 20% | 19% | 1.05 |
| middle third | 18.39-18.63 | 761 | 19% | 94 | 15% | 20% | 0.78 |
| oldest third | 18.63-19.00 | 758 | 21% | 93 | 22% | 22% | 1.00 |

Continuous (logistic, 200+ GP on log pick, log pick squared and age): F: odds ratio per year OLDER at the same slot = 0.82 (95% CI 0.44-1.56), n=1402; D: odds ratio per year OLDER at the same slot = 0.92 (95% CI 0.37-2.26), n=870.

## 6b. First-time eligible vs older draftees (skaters)

'1 year older' = 19 on Sept 15 of the draft year (passed over once, or a late-birthday European).

| Round | Group | n | 200+ | expected (slot) | O/E | avg GP |
|---|---|---|---|---|---|---|
| R1 | first-time eligible | 431 | 63% | 63% | 1.00 | 252 |
| R2 | first-time eligible | 394 | 22% | 22% | 1.00 | 100 |
| R2 | 1 year older | 14 | 43% | 21% | 2.02 | 160 |
| R2 | 2 years older | 12 | 42% | 21% | 1.98 | 132 |
| R3 | first-time eligible | 340 | 8% | 12% | 0.67 | 44 |
| R3 | 1 year older | 32 | 16% | 11% | 1.36 | 67 |
| R3 | 2 years older | 20 | 20% | 11% | 1.78 | 97 |
| R4-7 | first-time eligible | 1107 | 4% | 5% | 0.80 | 24 |
| R4-7 | 1 year older | 290 | 8% | 5% | 1.51 | 39 |
| R4-7 | 2 years older | 195 | 8% | 5% | 1.72 | 39 |
| R4-7 | 3+ years older | 19 | 16% | 5% | 3.36 | 66 |
| all | first-time eligible | 2272 | 19% | 20% | 0.95 | 83 |
| all | 1 year older | 340 | 10% | 7% | 1.51 | 48 |
| all | 2 years older | 229 | 11% | 6% | 1.75 | 51 |
| all | 3+ years older | 19 | 16% | 5% | 3.36 | 66 |

## 7a. Height at the draft vs becoming a regular

Draft-time height from records.nhl.com.

| Pos | Height | n | avg pick | R1 share | 200+ | expected (slot) | O/E |
|---|---|---|---|---|---|---|---|
| F | under 5'10" | 133 | 127 | 5% | 17% | 11% | 1.53 |
| F | 5'10"-5'11" | 479 | 112 | 13% | 18% | 17% | 1.09 |
| F | 6'0"-6'1" | 636 | 98 | 18% | 21% | 21% | 0.98 |
| F | 6'2"-6'3" | 427 | 98 | 19% | 20% | 22% | 0.90 |
| F | 6'4"+ | 115 | 103 | 14% | 16% | 18% | 0.85 |
| D | under 5'10" | 27 | 122 | 7% | 26% | 10% | 2.48 |
| D | 5'10"-5'11" | 155 | 110 | 14% | 17% | 14% | 1.24 |
| D | 6'0"-6'1" | 378 | 107 | 13% | 14% | 13% | 1.08 |
| D | 6'2"-6'3" | 356 | 111 | 15% | 13% | 15% | 0.86 |
| D | 6'4"+ | 154 | 102 | 17% | 12% | 16% | 0.77 |
| G | under 6'1" | 55 | 118 | 4% | 0% | 2% | 0.00 |
| G | 6'1"-6'2" | 139 | 125 | 4% | 1% | 2% | 0.88 |
| G | 6'3"-6'4" | 106 | 112 | 8% | 5% | 3% | 1.61 |
| G | 6'5"+ | 32 | 135 | 0% | 0% | 2% | 0.00 |

## 7b. Weight at the draft (quartiles) vs becoming a regular

| Pos | Weight | n | avg pick | 200+ | expected (slot) | O/E |
|---|---|---|---|---|---|---|
| F | 137-176 lb | 448 | 118 | 17% | 14% | 1.18 |
| F | 176-188 lb | 468 | 105 | 19% | 19% | 0.99 |
| F | 188-198 lb | 442 | 100 | 18% | 20% | 0.92 |
| F | 198-250 lb | 432 | 93 | 23% | 24% | 0.97 |
| D | 153-183 lb | 274 | 116 | 14% | 12% | 1.13 |
| D | 183-192 lb | 263 | 110 | 11% | 13% | 0.82 |
| D | 192-203 lb | 282 | 105 | 16% | 14% | 1.11 |
| D | 203-247 lb | 251 | 102 | 16% | 17% | 0.95 |

## 8. Do some teams draft better? Games above slot expectation, 2005-11 vs 2012-19

Expected GP for a pick = mean 7-season GP of all 2005-19 picks within 5 slots. Franchises: PHX/ARI merged, ATL/WPG merged (relocation 2011); Vegas and Seattle excluded (no 2005-11 picks). n = 30 franchises.
- Rank correlation of a team's total games-above-expectation, 2005-11 vs 2012-19: **-0.14**. Null (team labels shuffled among picks of the same class and round, 2,000 times): mean 0.00, 95% range -0.37 to 0.37; one-sided p = 0.77.
- Spread of team totals: observed SD 590 (2005-11) and 500 (2012-19) games vs 629 expected from luck alone (95% range 521-746). If teams differed a lot in skill, the observed spread would sit well above the luck range.
- Power: with 30 franchises only strong persistence (rho above about 0.37) could be detected; this is no evidence of a lasting team drafting advantage, not proof that none exists. Expected GP for 2005 picks 223-230 uses 2005 picks only (no later class goes past pick 217); negligible.

| Team | 2005-11 GP above exp. | 2012-19 | picks 2005-11 | picks 2012-19 |
|---|---|---|---|---|
| CBJ | +974 | +542 | 54 | 51 |
| SJS | +1085 | +205 | 48 | 51 |
| ANA | +252 | +954 | 51 | 50 |
| LAK | +676 | +507 | 57 | 56 |
| OTT | +1255 | -170 | 49 | 50 |
| NSH | +295 | +755 | 51 | 59 |
| CAR | -182 | +635 | 44 | 64 |
| WSH | -489 | +917 | 51 | 48 |
| BOS | -394 | +786 | 45 | 49 |
| NJD | -140 | +516 | 48 | 60 |
| DET | +552 | -249 | 49 | 66 |
| TBL | +292 | -46 | 51 | 60 |
| MTL | -65 | +104 | 47 | 60 |
| TOR | -44 | +50 | 50 | 59 |
| PHI | +92 | -154 | 46 | 62 |
| EDM | -101 | -27 | 51 | 56 |
| MIN | -41 | -141 | 43 | 55 |
| CGY | -407 | +220 | 45 | 50 |
| PIT | -55 | -205 | 42 | 45 |
| BUF | -463 | +174 | 52 | 62 |
| CHI | -363 | +61 | 63 | 64 |
| DAL | +370 | -672 | 41 | 57 |
| STL | -906 | +406 | 57 | 53 |
| NYR | -21 | -514 | 48 | 54 |
| WPG | -927 | +342 | 52 | 55 |
| NYI | +74 | -989 | 58 | 52 |
| COL | -38 | -913 | 52 | 54 |
| ARI | -967 | -116 | 46 | 64 |
| FLA | -699 | -586 | 57 | 53 |
| VAN | -1265 | -147 | 42 | 55 |

## 9. Biggest late-round hits (round 3+, by GP in the first 7 seasons)

| Player | Class | Rd | Pick | Pos | Draft-season league | DS PPG | GP 7 seasons | GP career |
|---|---|---|---|---|---|---|---|---|
| Andrew Shaw | 2011 | 5 | 139 | C | OHL | 0.82 | 441 | 544 |
| Jesper Bratt | 2016 | 6 | 162 | LW/RW | HockeyAllsvenskan | 0.35 | 389 | 663 |
| Viktor Arvidsson | 2014 | 4 | 112 | LW | SHL | 0.80 | 385 | 715 |
| Keith Yandle | 2005 | 4 | 105 | D | US high school/prep | 1.59 | 365 | 1109 |
| Ondrej Palat | 2011 | 7 | 208 | LW | QMJHL | 1.57 | 363 | 939 |
| Jason Demers | 2008 | 7 | 186 | D | QMJHL | 0.96 | 361 | 700 |
| Yegor Sharangovich | 2018 | 5 | 141 | C | KHL | 0.26 | 360 | 473 |
| Craig Smith | 2009 | 4 | 98 | C | USHL | 1.41 | 359 | 987 |
| Matt Martin | 2008 | 5 | 148 | LW | OHL | 0.58 | 358 | 987 |
| Andrew Copp | 2013 | 4 | 104 | C | NCAA | 0.55 | 356 | 812 |
| Anthony Duclair | 2013 | 3 | 80 | LW | QMJHL | 0.91 | 353 | 695 |
| Brayden Point | 2014 | 3 | 79 | C | WHL | 1.26 | 351 | 750 |
| Brett Pesce | 2013 | 3 | 66 | D | NCAA | 0.16 | 350 | 764 |
| Kris Letang | 2005 | 3 | 62 | D | QMJHL | 0.46 | 350 | 1269 |
| Cal Clutterbuck | 2006 | 3 | 72 | RW | OHL | 1.03 | 346 | 1064 |
| Jared Boll | 2005 | 4 | 101 | RW | USHL | 0.80 | 345 | 579 |
| Jamie Benn | 2007 | 5 | 129 | LW | Canadian junior A | 1.23 | 344 | 1284 |
| Kevin Labanc | 2014 | 6 | 171 | RW | OHL | 0.54 | 339 | 512 |
| Kris Russell | 2005 | 3 | 67 | D | WHL | 0.85 | 331 | 912 |
| Jean-Gabriel Pageau | 2011 | 4 | 96 | C | QMJHL | 1.18 | 329 | 902 |
| Marcus Kruger | 2009 | 5 | 149 | C | Sweden J20 | 1.15 | 328 | 520 |
| Brendan Gallagher | 2010 | 5 | 147 | RW | WHL | 1.12 | 324 | 934 |
| Colton Parayko | 2012 | 3 | 86 | D | Canadian junior A | 0.79 | 322 | 833 |
| Aliaksei Protas | 2019 | 3 | 91 | C | WHL | 0.66 | 321 | 352 |
| Cody Eakin | 2009 | 3 | 85 | C | WHL | 0.89 | 319 | 701 |
| Zack Smith | 2008 | 3 | 79 | C | WHL | 0.96 | 319 | 662 |
| Frederik Andersen | 2012 | 3 | 87 | G | SHL | - | 317 | 552 |
| Philipp Kurashev | 2018 | 4 | 120 | C | QMJHL | 1.02 | 317 | 360 |
| Cedric Paquette | 2012 | 4 | 101 | C | QMJHL | 0.76 | 316 | 448 |
| Johnny Gaudreau | 2011 | 4 | 104 | LW | USHL | 1.20 | 312 | 763 |

- Jamie Benn: 2007 round 5 #129, Canadian junior A 1.23 PPG, 344 GP in 7 seasons.
- Mark Stone: 2010 round 6 #178, WHL 0.72 PPG, 249 GP in 7 seasons.
- Ondrej Palat: 2011 round 7 #208, QMJHL 1.57 PPG, 363 GP in 7 seasons.
- Johnny Gaudreau: 2011 round 4 #104, USHL 1.20 PPG, 312 GP in 7 seasons.

## 10. Top-10 picks with the fewest NHL games

Player-level table omitted from this public copy (named list held back pending the owner's decision; the study plan, PREREG
s7, requires an explicit OK before such a list is published). Count kept: 21 of 452 round-1 picks (2005-2019) played 0 NHL
games in their first 7 seasons. The generator (analyze_dataset.py) reproduces the full table from the data.

## Notes

- Draft-season or D-1 league labels not mapped to a league group (row counts): [('NBPEI', 2)].
- Goalie outcome: 200 GP in 7 seasons is a starter's workload, so goalie hit rates are low at every slot; career-to-date 200+ is shown alongside.
