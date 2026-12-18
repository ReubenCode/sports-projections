# Recon (step 1): undrafted NHL skaters, raw counts only (2026-12-18)

Made by `recon.py` (no network; snapshots listed in its header). **No rating, predicted pick or percentile was computed for any undrafted player.** Survivors only: every player here reached the NHL; the many undrafted players who never did are not in any NHL source and are not counted.

## 1. Source and completeness

- Source: `api.nhle.com/stats/rest/en/skater/bios`, career aggregate over all regular seasons 1917-18 to 2026-27 (pulled 12/18): **7,951 skaters** with 1+ NHL regular-season game, each with draftYear/draftRound/draftOverall, birth date, debut season (firstSeasonForGameType), position, height/weight (current listing) and career GP. Undrafted (draftYear empty): **2,848**.
- Cross-check with records.nhl.com draft lists 1963-2026 (13,152 rows, 12,267 with a playerId): undrafted in bios but on a list = **0**; drafted in bios but on no list = **0**; draft year differs = **0**. List rows without a playerId: 785; of these, 0 match an undrafted skater by last name + birth date.
- Rows flagged supplementalDraft = Y on the lists: 0. The NHL supplemental draft (college players, 1986-1994) is not on records.nhl.com, so a player taken only there shows as undrafted. Only first-eligible years before 2005 can be affected (outside the rated classes). WHA drafts are not counted either.
- Not in the source: goalies (skater report; the rating excludes goalies anyway) and anyone with playoff games only.
- Known examples (all draftYear empty and on no list): see section 6.

## 2. Counts

### 2a. By era (first draft-eligible year, first study's rule: 18 by Sept 15) and position

| First eligible year | undrafted skaters | C | LW | RW | D |
|---|---|---|---|---|---|
| before 1969 (no universal draft) | 1651 | 401 | 401 | 351 | 498 |
| 1969-2004 | 738 | 193 | 168 | 159 | 218 |
| 2005-2026 (rated classes) | 459 | 132 | 97 | 83 | 147 |

### 2b. By debut decade (all skaters vs undrafted)

| Debut decade | all skaters | undrafted | undrafted share |
|---|---|---|---|
| 1910s | 62 | 62 | 100% |
| 1920s | 261 | 261 | 100% |
| 1930s | 272 | 272 | 100% |
| 1940s | 358 | 358 | 100% |
| 1950s | 265 | 265 | 100% |
| 1960s | 358 | 317 | 89% |
| 1970s | 891 | 211 | 24% |
| 1980s | 1066 | 232 | 22% |
| 1990s | 1129 | 160 | 14% |
| 2000s | 1231 | 230 | 19% |
| 2010s | 1299 | 318 | 24% |
| 2020s | 759 | 162 | 21% |

### 2c. Draft era only (first eligible 1969+): NHL regular-season games, by era

| First eligible | n | GP 1-9 | GP 10-99 | GP 100-199 | GP 200-399 | GP 400+ |
|---|---|---|---|---|---|---|
| 1969-2004 | 738 | 186 | 235 | 78 | 101 | 138 |
| 2005-2026 (rated classes) | 459 | 138 | 174 | 52 | 46 | 49 |

### 2d. Rated classes (first eligible 2005-2026): by first-eligible year

| First eligible | n | F | D | GP 1-9 | GP 10-99 | GP 100-199 | GP 200-399 | GP 400+ |
|---|---|---|---|---|---|---|---|---|
| 2005 | 30 | 18 | 12 | 11 | 11 | 1 | 2 | 5 |
| 2006 | 31 | 22 | 9 | 11 | 11 | 4 | 4 | 1 |
| 2007 | 25 | 17 | 8 | 11 | 10 | 1 | 1 | 2 |
| 2008 | 33 | 21 | 12 | 9 | 7 | 5 | 7 | 5 |
| 2009 | 26 | 14 | 12 | 4 | 10 | 2 | 5 | 5 |
| 2010 | 35 | 27 | 8 | 8 | 12 | 6 | 0 | 9 |
| 2011 | 32 | 25 | 7 | 9 | 14 | 3 | 3 | 3 |
| 2012 | 37 | 25 | 12 | 10 | 14 | 3 | 5 | 5 |
| 2013 | 36 | 22 | 14 | 11 | 12 | 3 | 1 | 9 |
| 2014 | 38 | 26 | 12 | 11 | 11 | 4 | 10 | 2 |
| 2015 | 23 | 15 | 8 | 6 | 11 | 2 | 2 | 2 |
| 2016 | 33 | 21 | 12 | 9 | 15 | 6 | 2 | 1 |
| 2017 | 28 | 17 | 11 | 7 | 12 | 7 | 2 | 0 |
| 2018 | 13 | 9 | 4 | 3 | 7 | 3 | 0 | 0 |
| 2019 | 13 | 10 | 3 | 3 | 7 | 1 | 2 | 0 |
| 2020 | 14 | 13 | 1 | 6 | 8 | 0 | 0 | 0 |
| 2021 | 7 | 7 | 0 | 4 | 2 | 1 | 0 | 0 |
| 2022 | 5 | 3 | 2 | 5 | 0 | 0 | 0 | 0 |
| 2023 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2024 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2025 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

- Age at NHL debut season (Sept 15), first eligible 2005-2026: median 23.6, 10th pct 21.7, 90th pct 26.8.
- Under 21 today (12/18/2026): **0** of 459 (born 1986-10-02 to 2004-05-19). Youngest: born 2004-01-07, born 2004-05-06, born 2004-05-19 (no names here).

## 3. Player pages (api-web landing) and the seasons the rating would use

- Pages wanted (undrafted, first eligible 2000+): 596; in the snapshot: 596. Rated classes (2005-2026): 459 of 459.
- Season terms (draft_lib): class Y's draft season = the regular season ending in June of Y (start Y-1); D-1 = start Y-2. A row counts only if regular season (gameTypeId 2) with a games field; tournaments never count as a league.
- 'Rateable season' below = 10+ games in leagues that have a frozen factor (the first study's production rule), counted from raw rows only; nothing is computed from the points.

- Landing pages that carry a draftDetails block (a drafted player): 0 of 596 (expected 0).

### 3a. Rated classes (first eligible 2005-2026): draft-season rows by eligible year

| Class rated | players (class <= 2026) | any row in draft season | domestic league row | 10+ GP in leagues with a factor | D-1: 10+ GP with a factor | either (first study's carry rule) | a row with no factor / unmapped |
|---|---|---|---|---|---|---|---|
| first eligible (class Y0) | 459 | 442 (96%) | 439 (96%) | 401 (87%) | 331 (72%) | 419 (91%) | 36 (8%) |
| 2nd (Y0+1, 1 yr overage) | 459 | 456 (99%) | 456 (99%) | 438 (95%) | 401 (87%) | 454 (99%) | 13 (3%) |
| 3rd (Y0+2) | 459 | 456 (99%) | 455 (99%) | 446 (97%) | 438 (95%) | 457 (100%) | 4 (1%) |
| 4th (Y0+3) | 459 | 456 (99%) | 456 (99%) | 449 (98%) | 446 (97%) | 457 (100%) | 7 (2%) |

### 3b. First-eligible draft season by period (incl. 2000-2004, outside the rated classes)

| First eligible | players | any row | 10+ GP with a factor | either season rateable |
|---|---|---|---|---|
| 2000-2004 | 137 | 121 (88%) | 104 (76%) | 110 (80%) |
| 2005-2009 | 145 | 135 (93%) | 114 (79%) | 121 (83%) |
| 2010-2014 | 178 | 174 (98%) | 157 (88%) | 164 (92%) |
| 2015-2019 | 110 | 110 (100%) | 110 (100%) | 110 (100%) |
| 2020-2026 | 26 | 23 (88%) | 20 (77%) | 24 (92%) |

### 3c. League family of the first-eligible draft season (most games; rated classes)

| Family | players |
|---|---|
| CHL | 111 |
| Europe junior (U20) | 67 |
| Canadian junior A | 64 |
| USHL | 48 |
| US high school/prep | 43 |
| (no mapped domestic row) | 41 |
| US junior (other) | 25 |
| NA midget/prep/junior B | 24 |
| Europe U18 | 12 |
| Europe men's lower tier | 9 |
| Europe men's top league | 6 |
| USNTDP | 4 |
| Europe men's 2nd tier | 3 |
| NCAA | 2 |

### 3d. Labels in that season the frozen table cannot use (rated classes)

Unmapped labels (no group in draft_lib): T1EHL U18 (8), Jr. B SM-sarja (6), Jr. B SM-sarja Q (4), MHL B (3), HPHL U18 (2), CSHL (1), AH (1), MWJHL (1), SCTA U18 (1), ON-Jr.C (1), Norway2 (1), ETAHL (1), Division 3 (1), Russia2 (1), MDHL (1), MNHP (1), Jugend-BL (1), Junioren-BL (1), France U20 (1), France3 (1).

Mapped but no factor in frozen_dev.json: CzRep-3 (Czech 3rd tier) (1).

## 4. Height and weight (the rating uses the DRAFT-DAY listing; undrafted players have none)

- Central Scouting final skater lists cached for 2008-2026 (12/17 snapshot). Match = last name + birth date, on a list in any of the player's first four eligible years.

| First eligible | players with pages | on a CS final list | with CS height + weight | NHL page height + weight (today's listing) |
|---|---|---|---|---|
| 2005-2007 | 86 | 4 (5%) | 4 | 86 |
| 2008-2026 | 373 | 140 (38%) | 140 | 373 |

- Drafted NHL skaters, classes 2005-2022 (n 1687): today's NHL listing minus the draft-day listing: height median +1 in (10th-90th pct +0 to +1), weight median +10 lb (-1 to +25). So using today's listing for an undrafted player would make him look bigger than he was at 18.

## 5. Age traps

- Drafted skaters 2005-2026 by years past first eligibility (records.nhl.com birth dates; the rating's `overage_years`): 0: 3431 (81%), 1: 484 (11%), 2: 319 (7%), 3+: 26 (1%).
- An undrafted player was passed over in every draft he was eligible for. For first eligible 2005-2026, eligible classes inside 2005-2026 per player: first-eligible year Y0 always; Y0+1 for 459; Y0+2 for 459; Y0+3 for 459.
- Undrafted skaters first eligible 2002-2004 could enter a rated class (2005-2007) only as 1-3 year overagers: 93 skaters (outside the recommended population).

## 6. Spot checks (adults; facts only, no rating)

| Player | born | first eligible | NHL debut | NHL GP | first-eligible draft season rateable |
|---|---|---|---|---|---|
| Artemi Panarin | 1991-10-30 | 2010 | 2015-16 | 858 | yes (20 dom. GP, 20 with factor) |
| Jonathan Marchessault | 1990-12-27 | 2009 | 2012-13 | 805 | yes (62 dom. GP, 62 with factor) |
| Torey Krug | 1991-04-12 | 2009 | 2011-12 | 778 | yes (59 dom. GP, 59 with factor) |
| Tyler Johnson | 1990-07-29 | 2008 | 2012-13 | 747 | yes (69 dom. GP, 69 with factor) |
| Mark Giordano | 1983-10-03 | 2002 | 2005-06 | 1148 | yes (48 dom. GP, 48 with factor) |
| Martin St. Louis | 1975-06-18 | 1993 | 1998-99 | 1134 | - |

## 7. Comparison-baseline sizes (drafted rated skaters 2005-2026 by NHL career GP, from page_ratings_2005_2026.csv)

| Career NHL GP | drafted rated skaters | undrafted (first eligible 2005-2026) |
|---|---|---|
| 0 | 2468 | - |
| 1-9 | 273 | 138 |
| 10-99 | 502 | 174 |
| 100-199 | 232 | 52 |
| 200-399 | 271 | 46 |
| 400+ | 502 | 49 |

