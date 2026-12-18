# NHL draft: size, age, relative age, handedness, combine (researcher B)

**Corrections after audit (12/17)** (AUDIT_A_to_D.md; recomputed on records.nhl.com birth dates for all 3,883 picks 2008-25):
- Section 2 (overagers) replaced: the name-matched sample missed many overagers. Full data: about 1 draftee in 5 is an
  overager and nearly 1 in 3 in rounds 4-7 (first version: 1 in 5 there). Country order changes (USA above SWE and FIN).
- Section 3: the reading of the Q4 (Oct-Dec) round-1 bump was backwards. Oct-Dec first-time eligibles are the OLDEST in their
  draft class, not "elite drafted young". Two effects are now separated (youth-hockey calendar effect vs age within class).
- Sections 3-4 figures updated to full data (conclusions unchanged). Size figures (section 1) reproduced exactly; the 2023->2024
  height jump may be a measurement/source change.
- Section 5: "Gledhill and colleagues" was not supported (the Guelph release credits Jamie Burr with York co-authors); Burr
  2008's 8.5% and the "7% of draft-order variance" figure are unverifiable; outcome wording fixed.
- New outcome tables for age, birth quarter and size vs NHL careers: e_computed_tables.md 5-7 and f_predictors.md.

Scripts: `fetch.py` (cached pulls into raw/, gitignored), `analyze.py` (writes `results.md`, the full tables). All numbers under "Computed" come from those two scripts.
Data: api-web.nhle.com `/v1/draft/picks/<Y>/all` (2005-2025, 4,532 picks, height/weight present on 99.9%) and `/v1/draft/rankings/<Y>/<1-4>` (Central Scouting final lists 2008-2025; birthDate, shootsCatches). Picks have no player id or birth date, so rankings were joined to picks by normalized name + draft year.

## Coverage and bias (read first)
- Birth date/shot hand matched for 3,160 of 3,876 picks in 2008-2025 (81.5%; 75-80% in 2008-17, 81-88% in 2018-25). Pre-2008 has no rankings, so sections 2-4 are 2008-2025 only.
- Unmatched picks are late-round, often unranked/overage/European players. After the audit, sections 2-4 use records.nhl.com birth dates and shot hands for every pick (n = 3,883, 2008-25); the matched sample is used only for the ranked-pool comparison in section 4.
- Position "F" and combos (C/LW etc., ~160 picks) are excluded from position tables.

## 1. Size (computed)
- All draftees, mean height: 73.4 in (2005), 73.0 (2008), 72.1 (2020 low), 74.0 (2024), 73.8 (2025). Mean weight fell from 197.8 lb (2005) to ~182-184 (2018-20) and has recovered to 188-189 (2024-25). Median height is 73 in (6'1") in nearly every year, 74 in 2024-25.
- Skater linear trend 2005-2025: height -0.05 in/decade (flat), weight -5.0 lb/decade. R1 skaters: -0.25 in/decade, -6.2 lb/decade.
- Round groups (skaters, mean h / w) 05-09 -> 15-19 -> 20-25: R1 73.5/199 -> 72.7/189 -> 73.0/188; R2-3 73.3/196 -> 72.5/188 -> 73.1/187; R4-7 72.9/193 -> 72.4/185 -> 72.9/185.
- By pick bucket (skaters, all years): picks 1-10 73.2 in / 194 lb; 11-32 73.0 / 190; 33-64 73.0 / 190; 65-100 72.8 / 188; 101-250 72.7-72.8 / 187. Premium is small (about half an inch top-10 vs late).
- By position, 05-09 -> 15-19 -> 20-25 (mean height): C 72.4 -> 72.1 -> 72.5; D 73.8 -> 73.0 -> 73.8; LW 73.2 -> 72.3 -> 72.7; RW 72.7 -> 72.1 -> 72.4; G 73.8 -> 74.6 -> 74.9 (share of G at 6'4"+: 20% -> 26% -> 30%).
- First-rounders (skaters) under 5'10": 1.4% (05-09), 0.7% (10-14), 4.0% (15-19), 2.7% (20-25). 6'3"+ : 28.9%, 22.8%, 18.7%, 21.6%. First-round D 6'3"+: 46%, 44%, 18%, 37%.
- Answer: size premium shrank through 2018-20 (weight especially), then partly rebounded in 2021-25; no monotone shrinking. Caveat: the +0.9 in jump in mean height from 2023 to 2024 is the largest one-year move in the series; a change in source or measurement has not been ruled out. The 2020-era low overlaps small-sample years (about 30 R1 skaters per year), so year-level noise is about +/-0.3 in. Smaller forwards (the sub-5'10" share, 2015-25) are drafted more than in 2005-14, but still under 5% of R1.

## 2. Age at draft (computed; REPLACED after audit with full records.nhl.com birth dates, n = 3,883 picks 2008-25)
- Eligibility: age at draft counted at June 27 of the draft year. "First-time eligible" = turned 18 by Sept 15 of the draft year (born Sept 16 of Y-19 through Sept 15 of Y-18); overage = drafted 1, 2, 3+ cohorts later.
- The first version used the 81.5% name-matched sample, which missed many late-round overagers. Full data:

| measure | first version (81.5% sample) | full data |
|---|---|---|
| First-time eligible, R1 | 99.4% | 99.3% |
| First-time eligible, R2-3 | 92.8% | 91.2% |
| First-time eligible, R4-7 | 80.4% | **69.3%** |
| R4-7 overage: 1 yr / 2 yr / 3+ yr | 13.7 / 5.7 / 0.2% | **17.8 / 11.6 / 1.3%** |
| R4-7 overager share by era (08-12 / 13-17 / 18-21 / 22-25) | 17 / 21 / 19 / 21% | **32 / 32 / 28 / 30%** |
| Yearly overager share | 8.8-18% | **16-25%** |
| Overager share by position | G 18.1, RW 14.2, C 12.7, LW 11.9, D 10.4 | **G 26.1, RW 21.4, LW 20.7, C 19.6, D 18.0** |
| Overager share by country | CAN 9.7, USA 13.2, FIN 14.6, SWE 15.1, RUS 16.5 | **CAN 17.4, USA 22.4, SWE 20.2, FIN 19.2, RUS 25.7** |

- About one draftee in five is an overager, and nearly one in three in rounds 4-7. R1 is essentially all first-time eligible.
- Mean age at draft: first-time eligibles 18.3 in all rounds; overagers 19.6-19.7.
- Goalies are the most often overage (they develop late); by country USA now sits above SWE and FIN.
- Outcomes (e_computed_tables.md 6b, classes 2005-19): overagers drafted in rounds 4-7 became 200+ GP regulars 1.5-1.7x as often as their draft slots predict (8% vs 5%).
- Published rule (https://en.wikipedia.org/wiki/NHL_entry_draft): eligible if 18 on or before September 15 of the draft year and not older than 20 by Dec 31 of the draft year (the same rule as "not 21 by Dec 31"); non-North Americans may be drafted at 21. Wikipedia is the only source I read; the NHL's own rulebook was not checked.

## 3. Relative age effect (computed; recomputed on full data after audit, 2008-25)
- Birth month, all draftees 2008-25, share by month Jan..Dec: 12.4, 11.0, 11.5, 10.5, 10.0, 8.3, 7.3, 6.6, 6.5, 6.3, 5.2, 4.6%. Day-weighted uniform would be 8.5% a month. Chi-square vs uniform = 370 (p < 1e-60). Q1 births 34.8% vs 25% uniform; Q4 16.0%.
- Caveat: the comparison base here is a uniform-by-days calendar, not actual birth counts. Real births have mild seasonality (a few percent between months), far too small to explain a 2.7:1 Jan:Dec ratio. I did not pull a population birth table, so the exact baseline is unverified.
- By round, R1 quarters (Q1 / Q2 / Q3 / Q4): 37.6 / 24.1 / 15.6 / 22.8%. Canada-listed draftees show the strongest skew: R1 Q1 40.2%.
- **Two different age effects (corrected interpretation).** The first version said the R1 Q4 bump came from "Sept 16-Dec births, the elite who were drafted young" and that Q4 being drafted earliest was "consistent with only exceptional late-year births surviving". Both readings were wrong. Under the Sept 15 cutoff, a first-time-eligible Oct-Dec birth is the OLDEST player in his draft class (about 18.84 on Sept 15); he is youngest only in the Jan-1 youth-hockey cohort. So:
  1. Q1 over-representation among all draftees = the calendar-year relative age effect from youth hockey.
  2. Within the draft class (age on Sept 15 of the draft year), older players are drafted higher. That is why Oct-Dec births do well in round 1.

| birth quarter (first-time eligibles 2008-25) | n | mean age on Sept 15 of draft year | share drafted in R1 |
|---|---|---|---|
| Q1 Jan-Mar | 1,108 | 18.59 | 18.7% |
| Q2 Apr-Jun | 852 | 18.34 | 15.5% |
| Q3 Jul-Sep* | 583 | 18.27 | 14.4% |
| Q4 Oct-Dec | 558 | **18.84 (oldest)** | **22.6% (highest)** |

*Q3 mixes the youngest births (Jul-Sept 15) with Sept 16-30 births, who are 19.0 and the oldest of all.

| age-within-class third (age on Sept 15) | n | R1 rate | share of first-time-eligible R1 picks |
|---|---|---|---|
| youngest third (18.00-18.38) | 1,028 | 15.0% | 28.1% |
| middle third (18.38-18.63) | 1,029 | 16.8% | 31.5% |
| oldest third (18.63-19.00) | 1,044 | **21.3%** | **40.4%** |

- Mean pick of first-time eligibles by birth quarter (full data): Q1 96.4, Q2 101.8, Q3 102.6, Q4 92.2 (Q4 = oldest in class, drafted earliest).
- Late-birthday (Sept 1-15, youngest in the draft class): 131 picks = 3.4% vs 4.1% uniform; 11 first-rounders (2.0%); mean pick 114.0 vs 108.6 for all picks. Sept 16-30 (oldest in the next class): 121 picks, mean pick 103.6. No late-birthday premium in the data.
- Do younger-in-class players outperform their slot later? See e_computed_tables.md 5-6 and f_predictors.md: at the same slot and league-adjusted production, younger forwards do somewhat better (weak evidence); no effect found for defensemen.
- By position: G has the lowest Q1 share (first version: 30.2%, matched sample; not recomputed).

## 4. Shooting hand (computed; recomputed on full data after audit, draftees 2008-25)
- Left shot share: C 67.3%, LW 88.4%, RW 30.3%, D 60.4% (right-shot D 39.6%, 511 of 1,291).
- R-shot D share by era: 41.4% (08-12), 36.7% (13-17), 39.9% (18-21), 40.6% (22-25). By round: R1 39.9%, R2-3 41.4%, R4-7 38.6%. Mean overall pick: R-shot D 106.9 vs L-shot D 111.7.
- Among all Central Scouting-ranked D 2008-25 (including undrafted, n=2,485 rows / 2,307 unique players): 36.3% R (36.7% by unique player). Drafted D (39.6% R) are part of that ranked pool, so the fair comparison is drafted vs undrafted ranked D (not done). By country: USA 44.9%, CAN 42.2%, FIN 36.2%, SWE 36.0%, RUS 17.8%.
- Outcome: right-shot D become regulars at about the rate their slots predict (f_predictors.md: odds ratio 1.08 per SD after slot, p = 0.44).
- Not tested: population share of R-shot D in the NHL or in junior leagues, so "scarce" vs "over-represented" is only relative to the ranked pool.

## 5. NHL Scouting Combine (published; not computed)
- Tests (https://en.wikipedia.org/wiki/NHL_draft_combine): body composition (height, wingspan, weight, calipers body fat, BodPod); grip strength both hands; VO2 max (bike, mask); Wingate anaerobic bike (45 s since 2018); standing long jump plus force-plate vertical jumps; bench press at 50% body weight (velocity/power); pull-ups; pro-agility shuttle; Functional Movement Screen; Y-balance; medical exam and echocardiogram (since 2009); psychological and cognitive tests (since 2007); plus team interviews (left out of the first version). About 100 prospects invited.
- Predictive evidence:
  - "Relationship of Fitness Combine Results and NHL Performance: A 25-Year Analysis", Int J Sports Physiol Perform 2022, 17(6):908-916 (https://journals.humankinetics.com/view/journals/ijspp/17/6/article-p908.xml). The University of Guelph news release credits Jamie Burr with York University co-authors; the full author list was not fetched (the first version's "Gledhill and colleagues" is not supported). VERIFIED findings: data from 1994-2007; leg power and VO2 max predict league entry and early success; models explain 2-16% of variance; for 5- and 10-season careers, high performance was linked to LOWER upper-body strength.
  - Burr et al. 2008, J Strength Cond Res 22(5) (https://www.researchgate.net/publication/23181495): earlier combine study; standing long jump was a significant predictor of DRAFT ORDER (not "playing potential"). The 8.5% figure is UNVERIFIABLE (ResearchGate 403).
  - A review of the 2008 combine: about 7% of draft-order variance explained by Wingate peak power, fatigue rate, broad jump and body index (UNVERIFIABLE: search summary; primary not seen). Wikipedia (VERIFIED) also cites a 2009 composite-score study (90th percentile = 72% chance of NHL play within four years for D, 60% for F) and sources calling the Wingate of limited use.
- Takeaway: aerobic capacity and leg power show modest, selected-sample (invitees only) associations; grip and upper-body strength show none or inverse. Effect sizes are small (single-digit % variance).

## Not verified
Population birth-month baseline; NHL rulebook text; primary text of the combine papers (only abstract-level secondary summaries). Resolved after the audit: birth dates now come from records.nhl.com for every pick (2005-07 included), so the matched-sample bias no longer affects sections 2-4.
