# Blind audit: NHL draft research reports A-D (2026-12-17)

## How the audit was done
- Every number was recomputed with fresh code, not the reports' scripts. Sources:
  - `raw/<year>.json`: the api-web draft picks, cached by A.
  - `cache/records_draft_<year>.json`: the full records.nhl.com pick list, with birth dates for 3,883 of 3,887 picks in 2008-25.
  - `cache/landing/*.json.gz`: player landing pages. They cover all 270 round-1 picks and 1,625 of 1,627 later picks for 2008-16.
  - B's Central Scouting rankings cache in the `nhl-draft-b` worktree.
  - C's resolved-sample cache in the `nhl-draft-c` worktree.
- No calls were made to api-web or api.nhle.com.
- Published claims were checked by fetching the cited URL. A search was used only when the cited page failed. Each claim is marked with its status.
- The draft heights in the picks files are draft-time values, not current bio heights: 40% differ from today's landing height, which is about 1 in taller on average. Size trends are therefore valid.

---

## A. a_pipelines.md: SOUND WITH FIXES

These all reproduce exactly:
- The all-round and round-1 source shares (all five bins).
- The country table.
- Europe by country and tier (junior 92 -> 312, top-pro 103 -> 117, lower-pro 34 -> 34; 2025: 61 of 73 junior).
- The top CHL, USHL, US HS, Canadian Jr A and European clubs.
- The NCAA school merges (Michigan 17 (8), BU 13 (7), Wisconsin 11, Denver 9, UMass 8).
- Conference counts.
- The yearly CHL, USHL and USNTDP figures.
- The US-born path table (USHL+USNTDP 37.8% -> 59.7%).
- The 2025 and 2026 extras.

The label mapping checks out. USNTDP = 248, made up of 91 NTDP + 31 USDP + 26 NTDP-USHL + 21 USA + 78 plain USHL "USA U-18" + 1 "U.S. National Team".

FAIL
1. "125 of the 224 top-10 picks 2005-25": there are 210 top-10 picks (21 drafts x 10). The split is CHL 125, Europe 48, USNTDP 16, NCAA 15, Canadian Jr A 3, US HS 2, USHL 1. The report leaves out the 3 Canadian Jr A picks.
2. "35 round-1 picks drafted from NCAA schools": the correct figure is 34 for 2005-25, matching A's own table. It is 39 if 2026 is included.
3. "2005 had 230 picks (extra round-lockout year)": 2005 was a 7-round draft. The extra 20 picks were added within rounds (rounds 2-7 had 30-37 picks each). It was not an extra round.

WARN
- "since 2018 only Chaska D at No. 25 in 2022 and Edina C at No. 29 in 2025": this leaves out Thayer Academy C at No. 19 in 2018, if 2018 counts as "since".
- US-born round-1 US HS share: the report says "19% -> 7% -> 7%", but the bins are 19.0 / 10.0 / 7.1 / 6.7%. These round-1 subgroups have only 30-42 picks per bin, so treat the swings of 8 points or more as noise.
- Raw counts compare a 5-year bin with a 6-year bin that has more picks per year (1,074 vs 1,338 picks). Examples: Europe junior 92 vs 312; Sweden 91 vs 175. As a share of picks, Europe junior is 8.6% -> 23.3%. The finding stands, but quote shares, not counts.
- The api-web picks endpoint drops the first selection of 9 players who were later drafted again. Examples:
  - 2010 #187 Frederik Andersen
  - 2012 #39 Lukas Sutter
  - 2014 #23 Conner Bleackley
  - 2016 #38 Adam Mascherin

  records.nhl.com has 4,541 picks for 2005-25, against A's 4,532. The effect is under 0.2 points, but "every pick" is not literally true.
- "League country" files KHL clubs outside Russia under RUSSIA (for example Minsk). RPI and Rensselaer are not merged (4 picks in total). Both are minor.

Published claims
- NCAA D-I Council, Nov 7 2024: CHL players eligible from Aug 1 2025 if not paid above actual and necessary expenses; NHL-contract players excluded; D-III not covered. VERIFIED (NHL.com, CBC, AP/ADN, Daily Faceoff).
- AP Sept 29 2025: about 325 commitments, about 150 for 2025-26, 87%, about 250 joined the CHL. VERIFIED (ksat.com).
- NHL.com pathway piece: 13 of the first 15 picks from the CHL, 3 to the NCAA, three imports, about 220 new players, McKenna to Penn State, Verhoeff to North Dakota. VERIFIED. The names Martone (#6), McQueen (#10) and Smith (#14) are confirmed against the 2025 pick list.
- 76 current, committed or former D-I players: VERIFIED (USCHO). BU with 7 selections, second-most: VERIFIED (hockeyeastonline).
- Big Ten 23-24: UNVERIFIABLE. The cited bigten.org URL returns 404; two other Big Ten pages give 23 and 24.
- NCHC "Arizona State, Denver, North Dakota two each": UNVERIFIABLE. The cited page covers day two only (Denver 2, ASU 1, UND 1).

## B. b_size_age_combine.md: SOUND WITH FIXES (the overage section must be replaced)

These reproduce exactly from the picks:
- Size: yearly means and medians.
- Round group x era.
- Position x era.
- Round-1 shares under 5'10" and 6'3"+.
- Round-1 D 6'3"+ (46 / 44 / 18 / 37%).
- Goalie 6'4"+ (20 / 17 / 26 / 30%).
- The trend (-0.05 in and -5.0 lb per decade; round 1 -0.25 in and -6.2 lb).
- The pick buckets.

The ranked-D right-shot share of 36.3% (n=2,485 rows) reproduces from B's rankings cache. It is 36.7% across 2,307 unique players.

Does full coverage change the conclusions?
- Yes for overagers: B's name-match sample missed a large share of overagers.
- No for relative age and handedness.

FAIL
1. Overager shares, all from records.nhl.com, n=3,883, 2008-25:

   | measure | B (81.5% sample) | full data |
   |---|---|---|
   | First-time eligible, R1 | 99.4% | 99.3% |
   | First-time eligible, R2-3 | 92.8% | 91.2% |
   | First-time eligible, R4-7 | 80.4% | **69.3%** |
   | R4-7 overage: 1 yr / 2 yr / 3+ yr | 13.7 / 5.7 / 0.2% | **17.8 / 11.6 / 1.3%** |
   | R4-7 overager share by era | 17 / 21 / 19 / 21% | **32 / 32 / 28 / 30%** |
   | Yearly overager share | 8.8-18% | **16-25%** |
   | Overager share by position | G 18.1, RW 14.2, C 12.7, LW 11.9, D 10.4 | **G 26.1, RW 21.4, LW 20.7, C 19.6, D 18.0** |
   | Overager share by country | CAN 9.7, USA 13.2, FIN 14.6, SWE 15.1, RUS 16.5 | **CAN 17.4, USA 22.4, SWE 20.2, FIN 19.2, RUS 25.7** |

   - About one draftee in five is an overager, and nearly one in three in rounds 4-7.
   - By country, the order changes: USA moves above SWE and FIN.
   - Mean age at draft for overagers is 19.6-19.7 (B said 19.5-19.6).

2. The relative-age interpretation is backwards.
   - Line 31 says the R1 Q4 bump comes from "Sept 16-Dec births, the elite who were drafted young".
   - Line 33 says Q4 being drafted earliest is "consistent with only exceptional late-year births surviving".
   - **Both are wrong.** Under the Sept 15 cutoff, a first-time-eligible Oct-Dec birth (for example born Oct 2006, 2025 class) is the OLDEST in the draft class. Such a player is about 18.7 at the June draft and 18.84 on Sept 15. These players are the youngest only in the Jan-1 calendar-year youth-hockey cohort.
   - B mixes two effects:
     1. The calendar-year relative age effect from youth hockey, which shows up as Q1 over-representation among all draftees.
     2. Age within the draft class. Measured on Sept 15 of the draft year, the oldest are Sept 16-Dec births and the youngest are Jul-Sept 15 births.
   - The R1 Q4 bump and Q4's early mean pick are effect (2): an age-at-draft advantage. They are not survivor elites "drafted young". Full data, first-time eligibles 2008-25, n = 3,101:

   | birth quarter | n | mean age on Sept 15 of draft year | share drafted in R1 |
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

   - With fixed bands, Sept 16-Jan 15 births make up 28.5% of first-time-eligible picks but 34.4% of R1 picks, with a mean pick of 93.8. May 16-Sept 15 births make up 27.2% of picks but 22.4% of R1, with a mean pick of 103.4.
   - Correct reading: Q1 over-representation reflects the youth-hockey cutoff. Within the draft class, older players are drafted higher, which is why Oct-Dec births do well in round 1.
   - B's mean-pick-by-quarter result holds on full data: Q1 96.4, Q2 101.8, Q3 102.6, Q4 92.2. Only the explanation must change.

Recomputed relative-age figures (the conclusions hold)
- Birth month, Jan to Dec: 12.4, 11.0, 11.5, 10.5, 10.0, 8.3, 7.3, 6.6, 6.5, 6.3, 5.2, 4.6%.
- Chi-square vs a day-weighted uniform calendar = 370 (B: 338). Q1 34.8%, Q4 16.0%.
- R1 quarters: 37.6 / 24.1 / 15.6 / 22.8%. CAN R1 Q1: 40.2%.
- Sept 1-15 births: 131 (3.4% vs 4.1% uniform). 11 of these are first-rounders (2.0%). Mean pick 114.0 vs 108.6 for all picks. Sept 16-30 births: 121 picks, mean pick 103.6 (B: 95.1).
- The "no late-birthday premium" conclusion holds.

Handedness on full data (the conclusions hold)
- Share left-shot: C 67.3%, LW 88.4%, RW 30.3%, D 60.4% (right-shot D 39.6%, 511 of 1,291).
- Right-shot D share by era: 41.4 / 36.7 / 39.9 / 40.6%. By round group: R1 39.9%, R2-3 41.4%, R4-7 38.6%. (B's R1 figure was 41.1%.)
- Mean pick: right-shot D 106.9 vs left-shot D 111.7 (B: 98.1 vs 104.6).
- By country: USA 44.9%, CAN 42.2%, FIN 36.2%, SWE 36.0%, RUS 17.8%.

WARN
- Comparing 39.6% of drafted D with 36.3% of all ranked D puts the drafted players inside both groups. Compare drafted D with undrafted ranked D instead.
- The jump in mean height from 2023 to 2024 (+0.9 in in one year) is the largest year-to-year move in the series. B calls it a "rebound", but a change in the source or in how players are measured has not been ruled out.
- The eligibility wording is right: "not older than 20 before Dec 31" is the same rule as "not 21 by Dec 31".

Published claims
- Wikipedia eligibility wording: VERIFIED.
- Combine test list (B1): VERIFIED (Wikipedia). It leaves out the interviews.
- IJSPP 2022, "Relationship of Fitness Combine Results and NHL Performance: A 25-Year Analysis", 17(6):908-916.
  - Findings VERIFIED: leg power and VO2max predict league entry and early success; models explain 2-16% of variance; data from 1994-2007; for 5- and 10-season careers, high performance was linked to lower upper-body strength.
  - "Gledhill and colleagues": NOT SUPPORTED. The Guelph news release credits Jamie Burr with York co-authors, and the full author list could not be fetched (PubMed blocked).
  - "Cumulative points" is not the source's wording.
- Burr et al. 2008, JSCR 22(5) (B3): the paper exists and standing long jump is a significant predictor. The 8.5% figure is UNVERIFIABLE (ResearchGate 403). The outcome is draft order, not "playing potential".
- "About 7% of draft-order variance" (B4): UNVERIFIABLE. Wikipedia's 72% (D) / 60% (F) composite-score figure and "Wingate of limited use": VERIFIED.

## C. c_production_predictors.md: UNSOUND (computed section); published section SOUND WITH FIXES

FAIL: the sample is not what the report says
- The report says classes 2008-2019 were queued, with results for "classes <=2016". `analysis_output.md` says "R1 complete, R2-7 is a 25/yr sample".
- C's cache (`nhl-draft-c/.../raw/res_*.json`) shows something else:
  - Only 192 picks were attempted, all from classes 2008-2011.
  - 108 resolved. Only 62 of the 115 round-1 picks attempted resolved; 2011 was round 1 only, with 9 resolved.
- Round 1 is not complete, the sample is not spread across 2008-16, and the failed name searches may not be random.

Recomputed on all picks 2008-16 (same rules as C: the draft season is the non-NHL league with the most games, at least 10; "regular" = 200+ NHL games)

| C's statement | C | full data (n) |
|---|---|---|
| CHL R1 F median PPG / p10 / p90 | 1.19 / 0.97 / 1.68 | 1.21 / 0.91 / 1.68 (105). Holds. |
| CHL R1 F share with 200+ GP | 78% | 70% |
| CHL R1 D median PPG; share with 200+ GP | 0.74; 77% | 0.72; 70% (56) |
| CHL F regulars: lowest PPG / p10 | **0.65 / 0.97** | **0.22 / 0.54** (156). C's floor is far too high. |
| CHL D regulars: lowest PPG / p10 | 0.29 / 0.36 | 0.18 / 0.33 (76) |
| CHL F at 0.8-1.19 PPG who became regulars | **50%** (18) | **30%** (203) |
| CHL F under 0.8 PPG who became regulars | 12% (8) | 18% (232) |
| CHL D under 0.8 PPG who became regulars | **38%** (13) | **20%** (256) |
| CHL later-round F who became regulars | 14% (14) | 20% (422) |
| All later-round F / D with 200+ GP | **8% / 12%** | **21% / 17%** (880 / 560) |
| R1 F / D with 200+ GP | 78% / 74% | 74% / 72% (177 / 86) |
| R1 F / D with 1+ GP | 97% / 100% | 96% / 100% |
| Spearman correlation with NHL games, CHL F / D: draft-year PPG | 0.61 / 0.53 | 0.39 / 0.42 (527 / 293) |
| Spearman correlation with NHL games, CHL F / D: draft slot | 0.78 / 0.75 | 0.54 / 0.59 |

- The qualitative point that draft slot beats raw PPG holds.
- The cut-offs and success rates by PPG band should not be used. Rerun them on the full landing cache and add league and age adjustment.
- The code bug is limited to labelling: `b_analyze.py` computes the draft season (`y-1`,`y`) and the age at Sept 15 correctly.

Published claims
- Vollman and Tulloch/Wilson NHLe values: VERIFIED (theleafsnation, embedded tweets).
- FlamesNation "evaluating NHLe": WRONG attribution. The page does not mention Desjardins or Vollman and has no "20-30% spread". It does support the ratio method, the weakness for defencemen and defensive roles, and the drift.
- Network NHLe (AHL 0.53, KHL 0.71, SHL 0.543, r² 0.91): VERIFIED. The name is spelled Turturo, not Turtoro.
- pGPS description: VERIFIED. The page prints "R2 = 035", a typo for 0.35.
- Chatel 60/25/15 weighting: VERIFIED.
- Action Network figures (<10% vs >50%, +0.167 PPG per year): UNVERIFIABLE (403).
- THW 94% / 79% / 25%: UNVERIFIABLE (403). The page now appears to use 1963-2024 data, so the figures may be out of date.
- Dobber 74% / 34%: VERIFIED. The definition is 100+ NHL games, 2000-09 drafts, first 210 picks. "Become NHL players" should say "reach 100 GP".
- Goalie claims: PARTLY. The "20% of goalie picks starting 200 games" claim belongs to Canucks Army, and it is 20% of goalie picks. The PPP line "after R1 similar or higher" quotes Dobber.
- Impact-score thesis (round 1): VERIFIED from the abstract.
- Central Scouting:
  - "24 'A' players in 2025": VERIFIED via The Hockey News/Yahoo, not via the cited Daily Faceoff page.
  - Midterm in January and on-ice only, no interviews: VERIFIED.
  - Marr's title is vice president and director, not "chairs".
  - "8 full-time scouts at the final meeting": UNVERIFIABLE. NHL.com gives 10 full-time scouts for 2026.
- McKeen's and SI scout surveys: VERIFIED.

## D. d_rules_outcomes.md: SOUND WITH FIXES (sections 2-4 not computed; partial report)

FAIL
1. "Max base salary $950,000 per Elite Prospects": $950K was the maximum for the 2022-23 draft classes. The maximum is **$975,000 for 2024-25 draftees and $1,000,000 for 2026 draftees**, and league minimum + $175K from 2027 (PuckPedia entry-level maximum and 2025-CBA pages; ProFootballNetwork). Both PuckPedia pages return 403 to fetch; the figures were confirmed through search results.

WARN
- The 2025 CBA draft-rights rule (drafted at 18: rights to the fourth June 1; 19+: to the third June 1; CHL, NCAA and Europe treated alike) is VERIFIED from Aird & Berlis and Mondaq. The report gives no effective date: the rule applies from the **2027 draft class**, and the CBA takes effect Sept 16, 2026.
  - 2025 and 2026 draftees stay under the old rules: CHL to the second June 1; NCAA to Aug 15 after graduation or 30 days after leaving school.
  - State this, or readers will apply the new rule to current prospects.
- Dobber "all picks 28.5%" is not printed in the article; it is derived (598 / 2,100).
- The slide rule is right as stated (age as of Sept 15 of the signing year; fewer than 10 NHL games including playoffs), but the cited DK Pittsburgh page covers only the 9-game rule, not the slide. Use PuckPedia's slide page or the CBA.
- The CHL-AHL change for 2026-27 is VERIFIED as reported (Daily Faceoff): one 19-year-old per organisation per season, 18-year-olds not eligible. The final wording is unconfirmed. The extension to June 30, 2029 is UNVERIFIABLE (one outlet, inconsistent snippets).
- Europe rights under the current CBA (2 vs 4 years; KHL indefinite): UNRESOLVED. This stops mattering from the 2027 class onward.

VERIFIED
- 7 rounds since 2005.
- Eligibility: 18 by Sept 15, not 21 by Dec 31; non-North Americans can be drafted at 21.
- 2022+ lottery:
  - two drawings
  - a winner moves up at most 10 places, so only the bottom 11 can pick first
  - no team can win more than twice in five years
  - the worst team has a 25.5% chance at the No. 1 pick (18.5% draw odds plus the redistributed odds of seeds 12-16; NHL.com, TSN, The Hockey News for 2025 and 2026)
- ELC length 3 / 2 / 1 years by signing age (18-21 / 22-23 / 24+), unchanged by the 2025 CBA; checked through a search snippet, since Elite Prospects returns 403.
- AHL restriction (age 20 by Dec 31 or four CHL seasons): VERIFIED (DK Pittsburgh).
- Schuckers 2011: pick 1 = 917, and more than 50% of drafted players at each position never play an NHL game.
- FlamesNation fit, -0.1824 ln(pick) + 0.995.
- Schuckers & Argeris (arXiv 1411.5754): 1998-2002 drafts; "no individual team outperformed"; teams beat Central Scouting; $1.8-5.2M a year.
- Re-entry after rights lapse: VERIFIED (Daily Faceoff and PuckPedia 2026 re-entry lists).

## Cross-report notes
- B's overage floor and C's sample are the two places where coverage changed the result. A's API-based shares, B's size and handedness, and D's rules hold up with the fixes above.
- C and D both still need the hit-rate-by-slot work done. `cache/landing` already covers classes 2008-16 fully, so neither needs more API calls.
