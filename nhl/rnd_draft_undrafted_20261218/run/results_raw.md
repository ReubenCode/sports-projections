# Undrafted study: run results (undrafted.py run, read once)

**Survivors only.** Every player here reached the NHL without being drafted. The many undrafted players who never reached the NHL are in no NHL source and are not counted, so this study cannot measure how often the rating places undrafted players early. Class percentile = share of the class's rated drafted skaters the frozen stats rating places ahead of him (0 = first, 1 = behind every drafted skater). Group numbers only; no percentage next to any name. In tables 1-3, 5 and 7 the median and IQR use linear interpolation and the projected-round shares are out of rated players.

Versions: python 3.11.18, numpy 2.4.3, pandas 3.0.1, scikit-learn 1.8.0, scipy 1.17.1. Primary drafted baseline: first-eligible-class draftees only (BASELINE_FIRST_TIME_ONLY = True).

Population: 459 undrafted skaters first eligible 2005-2026 (312 F, 147 D). Label map (43): AH -> NCAA, CHL T1 -> Canadian junior A, COJCHL -> NA midget/prep/junior B, CSHL -> US junior (other), Czech U18 2 -> Czech U18, Czech U20 2 -> Czech U20, Czech3 -> Czech 3rd tier, Czechia4 -> Czech 3rd tier, DNL2 -> Germany junior, Denmark U17 -> Europe other U18, Division 3 -> Sweden 3rd tier, EOJHL -> NA midget/prep/junior B, ETAHL -> NA midget/prep/junior B, France U20 -> Europe other junior, France3 -> Europe other men lower, German-5 -> Germany 3rd tier, Germany2 -> DEL2, HCMAA -> NA midget/prep/junior B, HPHL U16 -> NA midget/prep/junior B, HPHL U18 -> NA midget/prep/junior B, Jr. A Mestis -> Finland U20, Jr. B I-divisioona -> Finland U18, Jr. B SM-sarja -> Finland U18, Jr. B SM-sarja Q -> Finland U18, Jr. B2 SM-sarja -> Finland U18, Jugend-BL -> Europe other U18, Junioren-BL -> Germany junior, KJHL -> NA midget/prep/junior B, Latvia U18 -> Europe other U18, MHL B -> Russia junior (MHL), MWJHL -> NA midget/prep/junior B, NPHL -> US junior (other), Norway2 -> Europe other men lower, OEMHL -> NA midget/prep/junior B, ON-Jr.C -> NA midget/prep/junior B, RAMHL -> NA midget/prep/junior B, Russia2 -> VHL, SCTA -> NA midget/prep/junior B, SCTA U18 -> NA midget/prep/junior B, Sweden-4 -> Sweden 3rd tier, T1EHL U16 -> NA midget/prep/junior B, T1EHL U18 -> NA midget/prep/junior B, USPHL Elite -> US junior (other).

Reproduction check (before any undrafted player was rated):

- Published page rows 2020-2026 (skaters): 1392; frozen-pipeline rows: 1392; rows in only one of them: 0; rated flag differs: 0.
- Rated skaters compared: 1391; max |pred_log_pick difference| = 8.882e-16 (tolerance 1e-09); class ranks that differ: 0.
- **PASS**: the frozen model reproduces the published 2020-2026 predictions.

Run record: marker run/STARTED; code at HEAD 427dfdfb80ac56df76a7955570670899fb1bcf74 (before the marker commit); PREREG.sha256 history:

```
c6df6014 2026-12-18 15:01:32 -0500 Undrafted study: FREEZE (PREREG.sha256 by the PREREG s6 command; 15 files)
```

## 1. Class Y0 (first eligibility, PRIMARY)

| Group | players | not rated | rated | median class percentile | IQR | proj. R1-2 | R3-4 | R5-7 | after every drafted skater |
|---|---|---|---|---|---|---|---|---|---|
| all (1+ GP) | 459 | 17 | 442 | 0.82 | 0.62-0.91 | 17 (4%) | 75 (17%) | 349 (79%) | 1 (0%) |
|   all (1+ GP), F | 312 | 11 | 301 | 0.82 | 0.63-0.92 | 12 (4%) | 47 (16%) | 241 (80%) | 1 (0%) |
|   all (1+ GP), D | 147 | 6 | 141 | 0.81 | 0.60-0.90 | 5 (4%) | 28 (20%) | 108 (77%) | 0 (0%) |
|   all (1+ GP), first eligible 2005-2009 | 145 | 13 | 132 | 0.84 | 0.65-0.93 | 6 (5%) | 22 (17%) | 104 (79%) | 0 (0%) |
|   all (1+ GP), first eligible 2010-2014 | 178 | 3 | 175 | 0.81 | 0.61-0.91 | 7 (4%) | 31 (18%) | 136 (78%) | 1 (1%) |
|   all (1+ GP), first eligible 2015-2022 | 136 | 1 | 135 | 0.81 | 0.65-0.89 | 4 (3%) | 22 (16%) | 109 (81%) | 0 (0%) |
| 100+ GP | 147 | 6 | 141 | 0.80 | 0.61-0.89 | 7 (5%) | 24 (17%) | 109 (77%) | 1 (1%) |
|   100+ GP, F | 93 | 2 | 91 | 0.79 | 0.59-0.88 | 5 (5%) | 16 (18%) | 69 (76%) | 1 (1%) |
|   100+ GP, D | 54 | 4 | 50 | 0.81 | 0.68-0.90 | 2 (4%) | 8 (16%) | 40 (80%) | 0 (0%) |
|   100+ GP, first eligible 2005-2009 | 50 | 5 | 45 | 0.80 | 0.61-0.91 | 3 (7%) | 8 (18%) | 34 (76%) | 0 (0%) |
|   100+ GP, first eligible 2010-2014 | 66 | 1 | 65 | 0.77 | 0.59-0.89 | 2 (3%) | 12 (18%) | 50 (77%) | 1 (2%) |
|   100+ GP, first eligible 2015-2022 | 31 | 0 | 31 | 0.81 | 0.71-0.86 | 2 (6%) | 4 (13%) | 25 (81%) | 0 (0%) |
| 200+ GP | 95 | 6 | 89 | 0.81 | 0.63-0.90 | 3 (3%) | 12 (13%) | 74 (83%) | 0 (0%) |
|   200+ GP, F | 60 | 2 | 58 | 0.80 | 0.63-0.90 | 1 (2%) | 9 (16%) | 48 (83%) | 0 (0%) |
|   200+ GP, D | 35 | 4 | 31 | 0.85 | 0.75-0.92 | 2 (6%) | 3 (10%) | 26 (84%) | 0 (0%) |
|   200+ GP, first eligible 2005-2009 | 37 | 5 | 32 | 0.82 | 0.68-0.91 | 2 (6%) | 5 (16%) | 25 (78%) | 0 (0%) |
|   200+ GP, first eligible 2010-2014 | 47 | 1 | 46 | 0.80 | 0.63-0.90 | 1 (2%) | 7 (15%) | 38 (83%) | 0 (0%) |
|   200+ GP, first eligible 2015-2022 | 11 | 0 | 11 | 0.84 | 0.75-0.89 | 0 (0%) | 0 (0%) | 11 (100%) | 0 (0%) |
| 400+ GP | 49 | 4 | 45 | 0.85 | 0.74-0.90 | 2 (4%) | 6 (13%) | 37 (82%) | 0 (0%) |
|   400+ GP, F | 30 | 2 | 28 | 0.81 | 0.69-0.88 | 1 (4%) | 4 (14%) | 23 (82%) | 0 (0%) |
|   400+ GP, D | 19 | 2 | 17 | 0.87 | 0.79-0.91 | 1 (6%) | 2 (12%) | 14 (82%) | 0 (0%) |
|   400+ GP, first eligible 2005-2009 | 18 | 3 | 15 | 0.81 | 0.72-0.88 | 1 (7%) | 2 (13%) | 12 (80%) | 0 (0%) |
|   400+ GP, first eligible 2010-2014 | 28 | 1 | 27 | 0.85 | 0.70-0.91 | 1 (4%) | 4 (15%) | 22 (81%) | 0 (0%) |
|   400+ GP, first eligible 2015-2022 | 3 | 0 | 3 | 0.85 | 0.82-0.90 | 0 (0%) | 0 (0%) | 3 (100%) | 0 (0%) |

Not rated (count only; reasons grouped): no regular-season row for the draft season or the season before: 13; under 10 games in leagues with a factor in both seasons: 4.
Size source of rated players: NHL listing adjusted: 308; CS list: 134.

## 2. Class Y0+1 (secondary)

| Group | players | not rated | rated | median class percentile | IQR | proj. R1-2 | R3-4 | R5-7 | after every drafted skater |
|---|---|---|---|---|---|---|---|---|---|
| all (1+ GP) | 459 | 1 | 458 | 0.94 | 0.81-0.98 | 12 (3%) | 38 (8%) | 382 (83%) | 26 (6%) |
|   all (1+ GP), F | 312 | 1 | 311 | 0.96 | 0.86-0.98 | 5 (2%) | 23 (7%) | 263 (85%) | 20 (6%) |
|   all (1+ GP), D | 147 | 0 | 147 | 0.90 | 0.72-0.97 | 7 (5%) | 15 (10%) | 119 (81%) | 6 (4%) |
|   all (1+ GP), first eligible 2005-2009 | 145 | 1 | 144 | 0.94 | 0.82-0.98 | 4 (3%) | 7 (5%) | 122 (85%) | 11 (8%) |
|   all (1+ GP), first eligible 2010-2014 | 178 | 0 | 178 | 0.95 | 0.81-0.98 | 6 (3%) | 17 (10%) | 144 (81%) | 11 (6%) |
|   all (1+ GP), first eligible 2015-2022 | 136 | 0 | 136 | 0.93 | 0.81-0.98 | 2 (1%) | 14 (10%) | 116 (85%) | 4 (3%) |
| 100+ GP | 147 | 0 | 147 | 0.93 | 0.76-0.98 | 6 (4%) | 15 (10%) | 119 (81%) | 7 (5%) |
|   100+ GP, F | 93 | 0 | 93 | 0.95 | 0.80-0.98 | 3 (3%) | 9 (10%) | 77 (83%) | 4 (4%) |
|   100+ GP, D | 54 | 0 | 54 | 0.90 | 0.68-0.97 | 3 (6%) | 6 (11%) | 42 (78%) | 3 (6%) |
|   100+ GP, first eligible 2005-2009 | 50 | 0 | 50 | 0.93 | 0.82-0.97 | 2 (4%) | 4 (8%) | 41 (82%) | 3 (6%) |
|   100+ GP, first eligible 2010-2014 | 66 | 0 | 66 | 0.95 | 0.77-0.98 | 3 (5%) | 7 (11%) | 52 (79%) | 4 (6%) |
|   100+ GP, first eligible 2015-2022 | 31 | 0 | 31 | 0.90 | 0.73-0.97 | 1 (3%) | 4 (13%) | 26 (84%) | 0 (0%) |
| 200+ GP | 95 | 0 | 95 | 0.94 | 0.81-0.98 | 4 (4%) | 9 (9%) | 75 (79%) | 7 (7%) |
|   200+ GP, F | 60 | 0 | 60 | 0.95 | 0.84-0.98 | 3 (5%) | 4 (7%) | 49 (82%) | 4 (7%) |
|   200+ GP, D | 35 | 0 | 35 | 0.92 | 0.79-0.97 | 1 (3%) | 5 (14%) | 26 (74%) | 3 (9%) |
|   200+ GP, first eligible 2005-2009 | 37 | 0 | 37 | 0.93 | 0.87-0.98 | 1 (3%) | 3 (8%) | 30 (81%) | 3 (8%) |
|   200+ GP, first eligible 2010-2014 | 47 | 0 | 47 | 0.95 | 0.76-0.98 | 3 (6%) | 5 (11%) | 35 (74%) | 4 (9%) |
|   200+ GP, first eligible 2015-2022 | 11 | 0 | 11 | 0.84 | 0.77-0.96 | 0 (0%) | 1 (9%) | 10 (91%) | 0 (0%) |
| 400+ GP | 49 | 0 | 49 | 0.92 | 0.84-0.97 | 2 (4%) | 5 (10%) | 38 (78%) | 4 (8%) |
|   400+ GP, F | 30 | 0 | 30 | 0.92 | 0.79-0.97 | 2 (7%) | 2 (7%) | 23 (77%) | 3 (10%) |
|   400+ GP, D | 19 | 0 | 19 | 0.93 | 0.87-0.97 | 0 (0%) | 3 (16%) | 15 (79%) | 1 (5%) |
|   400+ GP, first eligible 2005-2009 | 18 | 0 | 18 | 0.91 | 0.87-0.94 | 0 (0%) | 3 (17%) | 15 (83%) | 0 (0%) |
|   400+ GP, first eligible 2010-2014 | 28 | 0 | 28 | 0.94 | 0.77-0.98 | 2 (7%) | 2 (7%) | 20 (71%) | 4 (14%) |
|   400+ GP, first eligible 2015-2022 | 3 | 0 | 3 | 0.94 | 0.89-0.95 | 0 (0%) | 0 (0%) | 3 (100%) | 0 (0%) |

Not rated (count only; reasons grouped): under 10 games in leagues with a factor in both seasons: 1.
Size source of rated players: NHL listing adjusted: 324; CS list: 134.

## 3. Class Y0+2 (secondary)

| Group | players | not rated | rated | median class percentile | IQR | proj. R1-2 | R3-4 | R5-7 | after every drafted skater |
|---|---|---|---|---|---|---|---|---|---|
| all (1+ GP) | 459 | 1 | 458 | 0.97 | 0.87-0.99 | 16 (3%) | 33 (7%) | 324 (71%) | 85 (19%) |
|   all (1+ GP), F | 312 | 1 | 311 | 0.98 | 0.90-0.99 | 8 (3%) | 17 (5%) | 220 (71%) | 66 (21%) |
|   all (1+ GP), D | 147 | 0 | 147 | 0.94 | 0.74-0.99 | 8 (5%) | 16 (11%) | 104 (71%) | 19 (13%) |
|   all (1+ GP), first eligible 2005-2009 | 145 | 1 | 144 | 0.97 | 0.84-0.99 | 3 (2%) | 9 (6%) | 101 (70%) | 31 (22%) |
|   all (1+ GP), first eligible 2010-2014 | 178 | 0 | 178 | 0.97 | 0.90-0.99 | 6 (3%) | 10 (6%) | 134 (75%) | 28 (16%) |
|   all (1+ GP), first eligible 2015-2022 | 136 | 0 | 136 | 0.96 | 0.77-0.99 | 7 (5%) | 14 (10%) | 89 (65%) | 26 (19%) |
| 100+ GP | 147 | 0 | 147 | 0.96 | 0.84-0.99 | 8 (5%) | 13 (9%) | 97 (66%) | 29 (20%) |
|   100+ GP, F | 93 | 0 | 93 | 0.98 | 0.89-0.99 | 4 (4%) | 7 (8%) | 61 (66%) | 21 (23%) |
|   100+ GP, D | 54 | 0 | 54 | 0.92 | 0.78-0.98 | 4 (7%) | 6 (11%) | 36 (67%) | 8 (15%) |
|   100+ GP, first eligible 2005-2009 | 50 | 0 | 50 | 0.97 | 0.82-0.99 | 2 (4%) | 4 (8%) | 34 (68%) | 10 (20%) |
|   100+ GP, first eligible 2010-2014 | 66 | 0 | 66 | 0.97 | 0.89-0.99 | 3 (5%) | 4 (6%) | 46 (70%) | 13 (20%) |
|   100+ GP, first eligible 2015-2022 | 31 | 0 | 31 | 0.96 | 0.68-0.99 | 3 (10%) | 5 (16%) | 17 (55%) | 6 (19%) |
| 200+ GP | 95 | 0 | 95 | 0.97 | 0.86-0.99 | 4 (4%) | 6 (6%) | 67 (71%) | 18 (19%) |
|   200+ GP, F | 60 | 0 | 60 | 0.98 | 0.88-0.99 | 2 (3%) | 3 (5%) | 43 (72%) | 12 (20%) |
|   200+ GP, D | 35 | 0 | 35 | 0.92 | 0.78-0.98 | 2 (6%) | 3 (9%) | 24 (69%) | 6 (17%) |
|   200+ GP, first eligible 2005-2009 | 37 | 0 | 37 | 0.97 | 0.81-0.99 | 1 (3%) | 2 (5%) | 27 (73%) | 7 (19%) |
|   200+ GP, first eligible 2010-2014 | 47 | 0 | 47 | 0.95 | 0.87-0.99 | 2 (4%) | 3 (6%) | 34 (72%) | 8 (17%) |
|   200+ GP, first eligible 2015-2022 | 11 | 0 | 11 | 0.96 | 0.84-0.99 | 1 (9%) | 1 (9%) | 6 (55%) | 3 (27%) |
| 400+ GP | 49 | 0 | 49 | 0.95 | 0.81-0.99 | 2 (4%) | 3 (6%) | 37 (76%) | 7 (14%) |
|   400+ GP, F | 30 | 0 | 30 | 0.98 | 0.86-0.99 | 2 (7%) | 1 (3%) | 22 (73%) | 5 (17%) |
|   400+ GP, D | 19 | 0 | 19 | 0.93 | 0.81-0.98 | 0 (0%) | 2 (11%) | 15 (79%) | 2 (11%) |
|   400+ GP, first eligible 2005-2009 | 18 | 0 | 18 | 0.95 | 0.79-0.98 | 0 (0%) | 2 (11%) | 14 (78%) | 2 (11%) |
|   400+ GP, first eligible 2010-2014 | 28 | 0 | 28 | 0.94 | 0.86-0.99 | 2 (7%) | 1 (4%) | 20 (71%) | 5 (18%) |
|   400+ GP, first eligible 2015-2022 | 3 | 0 | 3 | 0.98 | 0.89-0.98 | 0 (0%) | 0 (0%) | 3 (100%) | 0 (0%) |

Not rated (count only; reasons grouped): under 10 games in leagues with a factor in both seasons: 1.
Size source of rated players: NHL listing adjusted: 324; CS list: 134.

## 4. Comparison with drafted skaters who had similar NHL careers (Y0, PREREG 5a; descriptive, no pass line)

Drafted baseline: drafted in their first-eligible class only; rated skaters of classes 2005-2022 with first-eligible year 2005-2022; their class percentile from the published page ratings (back-test 2005-2019, frozen 2020-2022). Matched by position group x first-eligible band x NHL-games band; baseline weighted to the undrafted strata mix; undrafted players in a stratum with no drafted player are dropped (count shown); undrafted players not rated in Y0 are not in the comparison (count shown; reasons in table 1). Medians here = smallest value whose cumulative weight reaches half. Difference = undrafted minus drafted (+ = undrafted placed later); stratified bootstrap 95% interval, 2000 resamples, seed 20261218.

| NHL games | baseline | undrafted n | undrafted not rated (Y0) | drafted n | undrafted dropped | undrafted median | drafted median | difference (95% interval) |
|---|---|---|---|---|---|---|---|---|
| 100-199 GP | first-eligible draftees, all rounds | 52 | 0 | 180 | 0 | 0.74 | 0.33 | +0.41 (+0.31 to +0.51) |
| 100-199 GP | first-eligible draftees, rounds 3-7 | 52 | 0 | 74 | 0 | 0.74 | 0.45 | +0.29 (+0.18 to +0.40) |
| 200-399 GP | first-eligible draftees, all rounds | 44 | 2 | 229 | 0 | 0.77 | 0.28 | +0.49 (+0.38 to +0.58) |
| 200-399 GP | first-eligible draftees, rounds 3-7 | 44 | 2 | 74 | 0 | 0.77 | 0.49 | +0.28 (+0.19 to +0.40) |
| 400+ GP | first-eligible draftees, all rounds | 45 | 4 | 434 | 0 | 0.85 | 0.20 | +0.65 (+0.58 to +0.69) |
| 400+ GP | first-eligible draftees, rounds 3-7 | 45 | 4 | 106 | 0 | 0.85 | 0.51 | +0.34 (+0.25 to +0.41) |
| 200+ GP | first-eligible draftees, all rounds | 89 | 6 | 663 | 0 | 0.81 | 0.25 | +0.56 (+0.52 to +0.62) |
| 200+ GP | first-eligible draftees, rounds 3-7 | 89 | 6 | 180 | 0 | 0.81 | 0.50 | +0.32 (+0.25 to +0.39) |
| 100+ GP | first-eligible draftees, all rounds | 141 | 6 | 843 | 0 | 0.80 | 0.28 | +0.52 (+0.47 to +0.55) |
| 100+ GP | first-eligible draftees, rounds 3-7 | 141 | 6 | 254 | 0 | 0.80 | 0.49 | +0.31 (+0.27 to +0.37) |

Sensitivities (difference, 95% interval): drafted percentile from the frozen model in-sample; drafted 'mixed' (his published prediction inserted among in-sample classmates, the undrafted construction); undrafted with size switched off (dev mean height/weight); the other baseline (incl. overage draftees).

| NHL games | baseline | baseline in-sample | baseline mixed | undrafted size off | incl. overage draftees |
|---|---|---|---|---|---|
| 100-199 GP | first-eligible draftees, all rounds | +0.42 (+0.32 to +0.50) | +0.41 (+0.32 to +0.51) | +0.41 (+0.27 to +0.47) | +0.36 (+0.26 to +0.46) |
| 100-199 GP | first-eligible draftees, rounds 3-7 | +0.26 (+0.18 to +0.38) | +0.30 (+0.17 to +0.40) | +0.29 (+0.13 to +0.36) | +0.25 (+0.13 to +0.35) |
| 200-399 GP | first-eligible draftees, all rounds | +0.49 (+0.39 to +0.59) | +0.49 (+0.38 to +0.58) | +0.57 (+0.43 to +0.61) | +0.43 (+0.34 to +0.55) |
| 200-399 GP | first-eligible draftees, rounds 3-7 | +0.28 (+0.19 to +0.41) | +0.29 (+0.19 to +0.41) | +0.36 (+0.24 to +0.45) | +0.23 (+0.13 to +0.34) |
| 400+ GP | first-eligible draftees, all rounds | +0.65 (+0.58 to +0.69) | +0.65 (+0.58 to +0.69) | +0.59 (+0.43 to +0.64) | +0.60 (+0.52 to +0.65) |
| 400+ GP | first-eligible draftees, rounds 3-7 | +0.33 (+0.25 to +0.41) | +0.33 (+0.24 to +0.40) | +0.28 (+0.09 to +0.35) | +0.27 (+0.20 to +0.35) |
| 200+ GP | first-eligible draftees, all rounds | +0.57 (+0.51 to +0.62) | +0.56 (+0.52 to +0.62) | +0.55 (+0.49 to +0.61) | +0.52 (+0.46 to +0.59) |
| 200+ GP | first-eligible draftees, rounds 3-7 | +0.31 (+0.25 to +0.40) | +0.31 (+0.25 to +0.39) | +0.30 (+0.24 to +0.38) | +0.26 (+0.20 to +0.33) |
| 100+ GP | first-eligible draftees, all rounds | +0.52 (+0.47 to +0.55) | +0.52 (+0.47 to +0.55) | +0.50 (+0.44 to +0.53) | +0.47 (+0.42 to +0.51) |
| 100+ GP | first-eligible draftees, rounds 3-7 | +0.31 (+0.26 to +0.37) | +0.31 (+0.27 to +0.37) | +0.30 (+0.24 to +0.35) | +0.26 (+0.21 to +0.32) |

## 5. Size switched off (dev mean height/weight), class Y0

| Group | players | not rated | rated | median class percentile | IQR | proj. R1-2 | R3-4 | R5-7 | after every drafted skater |
|---|---|---|---|---|---|---|---|---|---|
| all (1+ GP) | 459 | 17 | 442 | 0.78 | 0.56-0.88 | 27 (6%) | 91 (21%) | 324 (73%) | 0 (0%) |
| 100+ GP | 147 | 6 | 141 | 0.78 | 0.53-0.87 | 11 (8%) | 29 (21%) | 101 (72%) | 0 (0%) |
| 200+ GP | 95 | 6 | 89 | 0.80 | 0.57-0.89 | 6 (7%) | 16 (18%) | 67 (75%) | 0 (0%) |
| 400+ GP | 49 | 4 | 45 | 0.79 | 0.52-0.88 | 4 (9%) | 10 (22%) | 31 (69%) | 0 (0%) |

Not rated: same players and reasons as table 1 (size does not change who is rated).

## 6. The same players in Y0, Y0+1, Y0+2 (rated in all three; description only)

Y0+1 / Y0+2 placements include the rating's overage step (about +0.66 F / +0.56 D log pick per year), so they are later than Y0 even with unchanged scoring. Table 6 is description only; no late-development reading is made from it.

| Group | players | median Y0 | median Y0+1 | median Y0+2 | median change Y0 -> Y0+1 | median change Y0 -> Y0+2 |
|---|---|---|---|---|---|---|
| undrafted, all (1+ GP) | 440 | 0.82 | 0.93 | 0.97 | 0.08 | 0.10 |
| drafted reference (first-eligible-class draftees, rounds 3-7), all (1+ GP) | 570 | 0.50 | 0.58 | 0.69 | 0.07 | 0.12 |
| undrafted, 100+ GP | 141 | 0.80 | 0.93 | 0.96 | 0.08 | 0.10 |
| drafted reference (first-eligible-class draftees, rounds 3-7), 100+ GP | 254 | 0.49 | 0.56 | 0.56 | 0.03 | 0.05 |
| undrafted, 200+ GP | 89 | 0.81 | 0.94 | 0.96 | 0.06 | 0.08 |
| drafted reference (first-eligible-class draftees, rounds 3-7), 200+ GP | 180 | 0.52 | 0.56 | 0.54 | 0.01 | 0.02 |
| undrafted, 400+ GP | 45 | 0.85 | 0.92 | 0.94 | 0.06 | 0.08 |
| drafted reference (first-eligible-class draftees, rounds 3-7), 400+ GP | 106 | 0.54 | 0.45 | 0.44 | -0.03 | -0.07 |

Left out (not rated in at least one of Y0..Y0+2): 19; by first unrated class and reason: Y0+0, no regular-season row for the draft season or the season before: 13; Y0+0, under 10 games in leagues with a factor in both seasons: 4; Y0+1, under 10 games in leagues with a factor in both seasons: 1; Y0+2, under 10 games in leagues with a factor in both seasons: 1.
Drafted reference rows: the same pseudo-record path, draft-day listing, own pages, inserted among the class without himself; grouped by NHL games, not reweighted to the undrafted strata.

## 7. Class Y0 by draft-season league family (description only)

| Group | players | not rated | rated | median class percentile | IQR | proj. R1-2 | R3-4 | R5-7 | after every drafted skater |
|---|---|---|---|---|---|---|---|---|---|
| CHL | 111 | 0 | 111 | 0.79 | 0.57-0.89 | 6 (5%) | 21 (19%) | 84 (76%) | 0 (0%) |
| Europe junior | 87 | 0 | 87 | 0.81 | 0.63-0.91 | 2 (2%) | 17 (20%) | 68 (78%) | 0 (0%) |
| Europe men's | 19 | 0 | 19 | 0.54 | 0.44-0.74 | 2 (11%) | 8 (42%) | 9 (47%) | 0 (0%) |
| NCAA | 3 | 0 | 3 | 0.76 | 0.52-0.84 | 1 (33%) | 0 (0%) | 2 (67%) | 0 (0%) |
| Other NA (HS/Jr A/midget) | 171 | 0 | 171 | 0.85 | 0.70-0.93 | 6 (4%) | 22 (13%) | 142 (83%) | 1 (1%) |
| USHL/USNTDP | 51 | 0 | 51 | 0.85 | 0.71-0.91 | 0 (0%) | 7 (14%) | 44 (86%) | 0 (0%) |
| (not rated in Y0) | 17 | 17 | 0 | - | - | - | - | - | - |

Not rated in Y0 (count only; reasons grouped): no regular-season row for the draft season or the season before: 13; under 10 games in leagues with a factor in both seasons: 4.

## 8. Named list: undrafted skaters with 200+ NHL games (adults; rank and projected round only)

Rank = his place among the class's rated drafted skaters plus himself (inserted alone). Projected round = the round in which the class's skater at that rank was actually taken. A fact about one player, not evidence.

| Player | born | first eligible | draft-season line (league GP-G-A-P) | class Y0 | class Y0+1 | class Y0+2 | NHL GP |
|---|---|---|---|---|---|---|---|
| Brandon Bollig | 1987-01-31 | 2005 | US junior (other) 48-25-31-56 | 112 of 207, round 4 | 181 of 186, round 7 | 191 of 191, after every drafted skater | 241 |
| David Schlemko | 1987-05-07 | 2005 | WHL 65-5-24-29 | 95 of 207, round 4 | 104 of 186, round 4 | 121 of 191, round 5 | 415 |
| Derek Ryan | 1986-12-29 | 2005 | WHL 71-14-32-46 | 176 of 207, round 7 | 166 of 186, round 7 | 189 of 191, round 7 | 606 |
| Jordie Benn | 1987-07-26 | 2005 | Canadian junior A 4-0-1-1 | not rated: under 10 games in leagues with a factor in both seasons | 180 of 186, round 7 | 186 of 191, round 7 | 607 |
| Mats Zuccarello | 1987-09-01 | 2005 | Europe other junior 27-19-17-36 | 205 of 207, round 7 | 169 of 186, round 7 | 168 of 191, round 7 | 986 |
| Nick Holden | 1987-05-15 | 2005 | Canadian junior A 4-0-0-0 | not rated: under 10 games in leagues with a factor in both seasons | 161 of 186, round 7 | 175 of 191, round 7 | 654 |
| Ryan Wilson | 1987-02-03 | 2005 | OHL 68-13-24-37 | 49 of 207, round 2 | 36 of 186, round 2 | 49 of 191, round 2 | 230 |
| Brad Hunt | 1988-08-24 | 2006 | Canadian junior A 3-0-0-0 | not rated: under 10 games in leagues with a factor in both seasons | 191 of 191, after every drafted skater | 185 of 188, round 7 | 288 |
| Brian Flynn | 1988-07-26 | 2006 | US high school/prep 29-31-22-53 | 113 of 186, round 5 | 178 of 191, round 7 | 185 of 188, round 7 | 275 |
| Brian Gibbons | 1988-02-26 | 2006 | US high school/prep 20-17-19-36 | 168 of 186, round 7 | 191 of 191, after every drafted skater | 181 of 188, round 7 | 204 |
| Kevan Miller | 1987-11-15 | 2006 | US high school/prep 35-2-7-9 | 175 of 186, round 7 | 187 of 191, round 7 | 185 of 188, round 7 | 352 |
| Matt Irwin | 1987-11-29 | 2006 | Canadian junior A 56-3-6-9 | 175 of 186, round 7 | 177 of 191, round 7 | 175 of 188, round 7 | 461 |
| Carter Rowney | 1989-05-10 | 2007 | Canadian junior A 42-7-12-19 | 178 of 191, round 7 | 181 of 188, round 7 | 189 of 190, round 7 | 249 |
| Lucas Glendening | 1989-04-28 | 2007 | - | not rated: no regular-season row for the draft season or the season before | 185 of 188, round 7 | 190 of 190, after every drafted skater | 948 |
| Michael Raffl | 1988-12-01 | 2007 | Europe other junior 21-23-24-47 | 135 of 191, round 5 | 177 of 188, round 7 | 189 of 190, round 7 | 590 |
| Antoine Roussel | 1989-11-21 | 2008 | QMJHL 70-13-24-37 | 175 of 188, round 7 | 188 of 190, round 7 | 187 of 190, round 7 | 607 |
| Brandon Manning | 1990-06-04 | 2008 | Canadian junior A 58-7-19-26 | 157 of 188, round 6 | 169 of 190, round 7 | 146 of 190, round 6 | 255 |
| Chad Ruhwedel | 1990-05-07 | 2008 | - | not rated: no regular-season row for the draft season or the season before | 190 of 190, after every drafted skater | 190 of 190, after every drafted skater | 369 |
| Chris Tanev | 1989-12-20 | 2008 | Canadian junior A 49-2-15-17 | 160 of 188, round 6 | 165 of 190, round 7 | 77 of 190, round 3 | 894 |
| Danny DeKeyser | 1990-03-07 | 2008 | NA midget/prep/junior B 25-1-13-14 | 168 of 188, round 7 | 183 of 190, round 7 | 186 of 190, round 7 | 547 |
| JT Brown | 1990-07-02 | 2008 | US high school/prep 24-32-35-67 | 97 of 188, round 4 | 166 of 190, round 7 | 177 of 190, round 7 | 365 |
| Jan Rutta | 1990-07-29 | 2008 | Czech U20 43-3-15-18 | 139 of 188, round 6 | 174 of 190, round 7 | 183 of 190, round 7 | 417 |
| Jayson Megna | 1990-02-01 | 2008 | US high school/prep 25-8-19-27 | 179 of 188, round 7 | 188 of 190, round 7 | 190 of 190, after every drafted skater | 204 |
| Josh Jooris | 1990-07-14 | 2008 | NA midget/prep/junior B 34-17-16-33 | 169 of 188, round 7 | 189 of 190, round 7 | 168 of 190, round 7 | 213 |
| Melker Karlsson | 1990-07-18 | 2008 | Sweden J18 16-10-8-18 | 175 of 188, round 7 | 189 of 190, round 7 | 187 of 190, round 7 | 396 |
| Michal Kempny | 1990-09-08 | 2008 | - | 175 of 188, round 7 | 189 of 190, round 7 | 190 of 190, after every drafted skater | 247 |
| Tyler Johnson | 1990-07-29 | 2008 | WHL 69-13-22-35 | 153 of 188, round 6 | 165 of 190, round 7 | 129 of 190, round 5 | 747 |
| Andrej Sustr | 1990-11-29 | 2009 | US junior (other) 36-1-7-8 | 96 of 190, round 4 | 123 of 190, round 5 | 150 of 190, round 6 | 361 |
| Brenden Dillon | 1990-11-13 | 2009 | WHL 70-0-10-10 | 152 of 190, round 6 | 178 of 190, round 7 | 148 of 190, round 6 | 1078 |
| Christian Folin | 1991-02-09 | 2009 | Sweden J18 27-6-17-23 | 144 of 190, round 6 | 152 of 190, round 6 | 187 of 190, round 7 | 244 |
| Joel Hanley | 1991-06-08 | 2009 | Canadian junior A 50-14-24-38 | 148 of 190, round 6 | 170 of 190, round 7 | 138 of 190, round 5 | 333 |
| Jonathan Marchessault | 1990-12-27 | 2009 | QMJHL 62-18-35-53 | 166 of 190, round 7 | 175 of 190, round 7 | 185 of 190, round 7 | 805 |
| Nate Schmidt | 1991-07-16 | 2009 | US high school/prep 25-21-24-45 | 72 of 190, round 3 | 124 of 190, round 5 | 190 of 190, after every drafted skater | 845 |
| Ryan Carpenter | 1991-01-18 | 2009 | NA midget/prep/junior B 46-19-13-32 | 168 of 190, round 7 | 185 of 190, round 7 | 190 of 190, after every drafted skater | 392 |
| Tim Schaller | 1990-11-16 | 2009 | US junior (other) 45-16-23-39 | 135 of 190, round 5 | 183 of 190, round 7 | 187 of 190, round 7 | 276 |
| Torey Krug | 1991-04-12 | 2009 | USHL 59-10-37-47 | 150 of 190, round 6 | 106 of 190, round 4 | 103 of 190, round 4 | 778 |
| Trevor van Riemsdyk | 1991-07-24 | 2009 | US high school/prep 29-11-47-58 | 37 of 190, round 2 | 83 of 190, round 3 | 155 of 190, round 6 | 768 |
| Artemi Panarin | 1991-10-30 | 2010 | KHL 20-1-8-9 | 12 of 190, round 1 | 15 of 190, round 1 | 19 of 187, round 1 | 858 |
| Brandon Tanev | 1991-12-31 | 2010 | - | not rated: no regular-season row for the draft season or the season before | 190 of 190, after every drafted skater | 187 of 187, after every drafted skater | 608 |
| Conor Sheary | 1992-06-08 | 2010 | US high school/prep 31-30-41-71 | 161 of 190, round 6 | 190 of 190, after every drafted skater | 167 of 187, round 7 | 656 |
| Garnet Hathaway | 1991-11-23 | 2010 | US high school/prep 28-17-20-37 | 155 of 190, round 6 | 180 of 190, round 7 | 187 of 187, after every drafted skater | 701 |
| Jordan Oesterle | 1992-06-25 | 2010 | NA midget/prep/junior B 47-5-25-30 | 178 of 190, round 7 | 190 of 190, after every drafted skater | 187 of 187, after every drafted skater | 409 |
| Nikita Zaitsev | 1991-10-29 | 2010 | KHL 40-0-1-1 | 172 of 190, round 7 | 187 of 190, round 7 | 185 of 187, round 7 | 482 |
| Noel Acciari | 1991-12-01 | 2010 | US high school/prep 26-18-20-38 | 175 of 190, round 7 | 187 of 190, round 7 | 187 of 187, after every drafted skater | 619 |
| Tomas Nosek | 1992-09-01 | 2010 | Czech U18 5-4-8-12 | 112 of 190, round 5 | 144 of 190, round 6 | 160 of 187, round 6 | 514 |
| Yanni Gourde | 1991-12-15 | 2010 | QMJHL 59-11-17-28 | 181 of 190, round 7 | 183 of 190, round 7 | 114 of 187, round 5 | 701 |
| Austin Czarnik | 1992-12-12 | 2011 | USHL 46-20-14-34 | 128 of 190, round 5 | 30 of 187, round 2 | 134 of 191, round 5 | 205 |
| Barclay Goodrow | 1993-02-26 | 2011 | OHL 65-24-15-39 | 65 of 190, round 3 | 62 of 187, round 3 | 138 of 191, round 6 | 768 |
| Evan Rodrigues | 1993-07-28 | 2011 | Canadian junior A 37-21-33-54 | 106 of 190, round 4 | 185 of 187, round 7 | 149 of 191, round 6 | 649 |
| Freddy Gaudreau | 1993-05-01 | 2011 | NA midget/prep/junior B 42-14-25-39 | 186 of 190, round 7 | 187 of 187, after every drafted skater | 191 of 191, after every drafted skater | 511 |
| Kevin Rooney | 1993-05-21 | 2011 | US high school/prep 25-12-14-26 | 175 of 190, round 7 | 184 of 187, round 7 | 191 of 191, after every drafted skater | 331 |
| Radim Simek | 1992-09-20 | 2011 | Czech U20 36-1-9-10 | 187 of 190, round 7 | 186 of 187, round 7 | 191 of 191, after every drafted skater | 209 |
| Alex Iafallo | 1993-12-21 | 2012 | USHL 58-17-15-32 | 160 of 187, round 6 | 170 of 191, round 7 | 174 of 189, round 7 | 696 |
| Alexander Barabanov | 1994-06-17 | 2012 | Russia junior (MHL) 48-18-21-39 | 92 of 187, round 4 | 94 of 191, round 4 | 81 of 189, round 3 | 206 |
| Drake Caggiula | 1994-06-20 | 2012 | USHL 4-1-1-2 | 147 of 187, round 6 | 184 of 191, round 7 | 180 of 189, round 7 | 289 |
| Frank Vatrano | 1994-03-14 | 2012 | USNTDP 60-16-19-35 | 147 of 187, round 6 | 179 of 191, round 7 | 187 of 189, round 7 | 712 |
| Ilya Lyubushkin | 1994-04-06 | 2012 | Russia junior (MHL) 47-3-2-5 | 170 of 187, round 7 | 185 of 191, round 7 | 172 of 189, round 7 | 487 |
| Kurtis MacDermid | 1994-03-25 | 2012 | NA midget/prep/junior B 20-3-6-9 | 117 of 187, round 5 | 181 of 191, round 7 | 187 of 189, round 7 | 307 |
| Liam O'Brien | 1994-07-29 | 2012 | QMJHL 67-10-16-26 | 145 of 187, round 6 | 181 of 191, round 7 | 186 of 189, round 7 | 282 |
| Ross Johnston | 1994-02-18 | 2012 | QMJHL 38-2-5-7 | 81 of 187, round 4 | 160 of 191, round 6 | 184 of 189, round 7 | 330 |
| Troy Stecher | 1994-04-07 | 2012 | Canadian junior A 53-5-37-42 | 160 of 187, round 6 | 179 of 191, round 7 | 186 of 189, round 7 | 660 |
| Zachary Aston-Reese | 1994-08-10 | 2012 | USHL 53-5-10-15 | 177 of 187, round 7 | 185 of 191, round 7 | 178 of 189, round 7 | 416 |
| David Kampf | 1995-01-12 | 2013 | Czech U20 24-8-7-15 | 121 of 191, round 5 | 139 of 189, round 6 | 161 of 188, round 6 | 576 |
| Eric Robinson | 1995-06-14 | 2013 | NA midget/prep/junior B 40-16-26-42 | 168 of 191, round 7 | 174 of 189, round 7 | 186 of 188, round 7 | 487 |
| Ilya Mikheyev | 1994-10-10 | 2013 | Russia junior (MHL) 57-15-22-37 | 154 of 191, round 6 | 85 of 189, round 4 | 186 of 188, round 7 | 461 |
| Kiefer Sherwood | 1995-03-31 | 2013 | NA midget/prep/junior B 34-28-19-47 | 170 of 191, round 7 | 181 of 189, round 7 | 186 of 188, round 7 | 367 |
| Mason Marchment | 1995-06-18 | 2013 | NA midget/prep/junior B 27-23-16-39 | 90 of 191, round 4 | 146 of 189, round 6 | 186 of 188, round 7 | 406 |
| Neal Pionk | 1995-07-29 | 2013 | US high school/prep 45-15-25-40 | 167 of 191, round 7 | 174 of 189, round 7 | 178 of 188, round 7 | 623 |
| Nico Sturm | 1995-05-03 | 2013 | Germany junior 33-11-22-33 | 172 of 191, round 7 | 181 of 189, round 7 | 185 of 188, round 7 | 402 |
| Ryan Lomberg | 1994-12-09 | 2013 | NCAA 32-7-7-14 | 146 of 191, round 6 | 169 of 189, round 7 | 186 of 188, round 7 | 415 |
| Sean Walker | 1994-11-13 | 2013 | Canadian junior A 53-4-20-24 | 181 of 191, round 7 | 167 of 189, round 7 | 174 of 188, round 7 | 510 |
| Trevor Moore | 1995-03-31 | 2013 | USHL 62-20-43-63 | 92 of 191, round 4 | 106 of 189, round 5 | 96 of 188, round 4 | 515 |
| Andrei Kuzmenko | 1996-02-04 | 2014 | Russia junior (MHL) 36-13-18-31 | 120 of 189, round 5 | 141 of 188, round 6 | 171 of 193, round 7 | 284 |
| Artem Zub | 1995-10-03 | 2014 | Russia junior (MHL) 14-1-1-2 | 171 of 189, round 7 | 185 of 188, round 7 | 176 of 193, round 7 | 415 |
| Bobby McMann | 1996-06-15 | 2014 | Canadian junior A 54-11-11-22 | 141 of 189, round 6 | 185 of 188, round 7 | 184 of 193, round 7 | 247 |
| Cole Smith | 1995-10-28 | 2014 | US high school/prep 41-25-30-55 | 120 of 189, round 5 | 186 of 188, round 7 | 192 of 193, round 7 | 326 |
| Darren Raddysh | 1996-02-28 | 2014 | OHL 60-3-10-13 | 169 of 189, round 7 | 96 of 188, round 4 | 163 of 193, round 7 | 285 |
| Dryden Hunt | 1995-11-24 | 2014 | WHL 62-21-19-40 | 107 of 189, round 5 | 90 of 188, round 4 | 72 of 193, round 3 | 238 |
| Jalen Chatfield | 1996-05-15 | 2014 | NA midget/prep/junior B 37-11-15-26 | 146 of 189, round 6 | 181 of 188, round 7 | 177 of 193, round 7 | 369 |
| Joel Kiviranta | 1996-03-23 | 2014 | Finland U20 38-18-19-37 | 136 of 189, round 6 | 179 of 188, round 7 | 192 of 193, round 7 | 374 |
| Logan O'Connor | 1996-08-14 | 2014 | USHL 59-3-7-10 | 174 of 189, round 7 | 186 of 188, round 7 | 193 of 193, after every drafted skater | 378 |
| Michael Carcone | 1996-05-19 | 2014 | Canadian junior A 49-12-25-37 | 180 of 189, round 7 | 186 of 188, round 7 | 182 of 193, round 7 | 251 |
| Pius Suter | 1996-05-24 | 2014 | OHL 66-9-15-24 | 150 of 189, round 6 | 29 of 188, round 1 | 37 of 193, round 2 | 464 |
| Zack MacEwen | 1996-07-08 | 2014 | Canadian junior A 50-9-5-14 | 86 of 189, round 4 | 167 of 188, round 7 | 188 of 193, round 7 | 263 |
| Mathieu Olivier | 1997-02-11 | 2015 | QMJHL 33-3-4-7 | 172 of 188, round 7 | 188 of 193, round 7 | 197 of 197, after every drafted skater | 333 |
| Philippe Myers | 1997-01-25 | 2015 | QMJHL 60-2-6-8 | 134 of 188, round 5 | 79 of 193, round 3 | 23 of 197, round 1 | 233 |
| Tanner Jeannot | 1997-05-29 | 2015 | WHL 52-1-4-5 | 148 of 188, round 6 | 185 of 193, round 7 | 193 of 197, round 7 | 404 |
| Zach Whitecloud | 1996-11-28 | 2015 | Canadian junior A 57-3-7-10 | 178 of 188, round 7 | 181 of 193, round 7 | 159 of 197, round 6 | 435 |
| Blake Lizotte | 1997-12-13 | 2016 | USHL 54-12-34-46 | 164 of 193, round 7 | 165 of 197, round 6 | 185 of 189, round 7 | 468 |
| Drew O'Connor | 1998-06-09 | 2016 | NA midget/prep/junior B 42-19-22-41 | 162 of 193, round 6 | 188 of 197, round 7 | 189 of 189, after every drafted skater | 360 |
| Sam Malinski | 1998-07-27 | 2016 | US high school/prep 25-4-18-22 | 188 of 193, round 7 | 196 of 197, round 7 | 189 of 189, after every drafted skater | 214 |
| Parker Kelly | 1999-05-14 | 2017 | WHL 72-21-22-43 | 119 of 197, round 5 | 131 of 189, round 5 | 173 of 196, round 7 | 373 |
| Simon Benoit | 1998-09-19 | 2017 | QMJHL 64-2-10-12 | 161 of 197, round 6 | 149 of 189, round 6 | 106 of 196, round 4 | 372 |
| Arber Xhekaj | 2001-01-30 | 2019 | OHL 59-2-1-3 | 142 of 196, round 6 | 162 of 197, round 6 | 180 of 203, round 7 | 264 |
| Tye Kartye | 2001-04-30 | 2019 | OHL 64-4-20-24 | 170 of 196, round 7 | 150 of 197, round 6 | 195 of 203, round 7 | 239 |

