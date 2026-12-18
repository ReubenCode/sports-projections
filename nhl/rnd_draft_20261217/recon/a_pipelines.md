# NHL draft: where prospects come from (research area A)

**Corrections after audit (12/17)** (AUDIT_A_to_D.md; numbers recomputed there from records.nhl.com):
- Top-10 picks 2005-25: 210, not 224 (CHL 125, Europe 48, USNTDP 16, NCAA 15, Canadian Jr A 3, US HS 2, USHL 1).
- Round-1 picks drafted from NCAA schools: 34 for 2005-25 (39 with 2026), not 35.
- 2005 was a 7-round draft: its 20 extra picks sit inside rounds 2-7 (30-37 picks each), not in an extra round.
- Added Thayer Academy (No. 19, 2018) to the US high-school round-1 list; US HS round-1 shares now given per bin with a noise warning.
- Europe junior/Sweden growth is quoted as a share of picks (bins have unequal sizes); the api-web picks list drops 9 first
  selections of re-drafted players (4,532 vs 4,541 on records.nhl.com); KHL clubs outside Russia are filed under RUSSIA;
  RPI/Rensselaer not merged (4 picks).
- Big Ten (23-24) and NCHC 2025 counts marked unverifiable as cited.

Computed numbers: `draft_sources.py` (this folder) on `raw/2005.json`..`raw/2025.json` (+2026 as an extra), pulled once each from
`https://api-web.nhle.com/v1/draft/picks/<YEAR>/all`. Full year-by-year tables: `out/tables.md`; normalised pick file: `out/picks_normalised.csv`;
raw-label -> bucket mapping table is the first table in `out/tables.md`. Published claims are marked WEB with a URL. 4,532 picks (2005-25; 2005 had 230 picks spread over the usual 7 rounds, 2021+ 224-225 because of expansion). The api-web list drops the first selection of 9 players who were later drafted again (e.g. 2010 #187 Frederik Andersen, 2012 #39 Lukas Sutter, 2014 #23 Conner Bleackley, 2016 #38 Adam Mascherin); records.nhl.com has 4,541 picks for 2005-25, so "every pick" is off by under 0.2 points.
raw/ is 3 MB total, committed.

## 1. Method and label mapping (computed)

`amateurLeague` is messy (128 distinct strings; 5 null). Mapping used (rules in `classify()`):
- USNTDP: labels `NTDP`, `NTDP - USHL`, `USA`, `USDP`, and any `USHL` row whose club is "USA U-18" (78 picks labelled plain USHL). Only way to detect it is the club name.
- USHL = remaining `USHL`. CHL = OHL, WHL, QMJHL (+1 stray "CHL").
- NCAA = H-EAST, CCHA, WCHA, ECAC, BIG10, NCHC (+1 "US WEST" St. Cloud State). Club field = school; I merged spellings ("U. of Michigan"/"Michigan", "Boston" = Boston University).
- US HS/prep = `HIGH-<state>` (US states), USHSE, USHSW, "US EAST" (Kimball Union), 1 null label (Lawrenceville). Sub-split: Minnesota/West (HIGH-MN + USHSW) vs East/other. Shattuck-St. Mary's (MN prep) is inside it, counted by club name.
- Canadian prep (HIGH-ON, HIGH-QC, CCL) separate: 13 picks. Canadian Jr A/other = BCHL, AJHL, OJHL, CCHL, MJHL, SJHL, KIJHL, etc. US other junior = NAHL, EJHL, USPHL, US midget (AAA) labels.
- Europe: league country from the label prefix; tier "junior" if label contains JR/J20/U18/U20 or is MHL/SJL; "lower pro" if suffix -2/-3 (e.g. SWEDEN-2 Allsvenskan, RUSSIA-2 VHL, SWISS-2); else "top pro" (SHL, Liiga, KHL, NL, DEL, Czech Extraliga...). Caveat: RUSSIA-3 (Yaroslavl 2, CSKA 2 etc.) assumed lower-pro/farm; unverified. Sweden-3 and Finland-2 lumped as lower pro.
- Other/unknown: 5 picks.

## 2. Source of draftees (computed, `draft_sources.py`)

Share of all picks (all rounds), 5-year bins (yearly table in out/tables.md):

| bin | n | CHL | USHL | USNTDP | NCAA | US HS/prep | Cdn Jr A/other | Europe |
|---|---|---|---|---|---|---|---|---|
| 2005-09 | 1074 | 46% | 6% | 5% | 5% | 8% | 7% | 21% |
| 2010-14 | 1048 | 48% | 7% | 5% | 4% | 8% | 5% | 21% |
| 2015-19 | 1072 | 40% | 10% | 6% | 4% | 5% | 4% | 30% |
| 2020-25 | 1338 | 37% | 11% | 6% | 3% | 4% | 3% | 35% |
| all | 4532 | 42% (1918) | 8% (385) | 5% (248) | 4% (179) | 6% (283) | 5% (209) | 27% (1236) |

First round only:

| bin | n | CHL | USHL | USNTDP | NCAA | US HS/prep | Europe |
|---|---|---|---|---|---|---|---|
| 2005-09 | 150 | 56% | 6% | 5% | 5% | 5% | 18% |
| 2010-14 | 149 | 65% | 3% | 9% | 1% | 2% | 17% |
| 2015-19 | 153 | 47% | 3% | 11% | 7% | 2% | 26% |
| 2020-25 | 191 | 46% | 5% | 8% | 8% | 1% | 29% |
| all | 643 | 53% (341) | 5% (29) | 8% (54) | 5% (34) | 2% (16) | 23% (148) |

Findings:
- CHL still dominates (42% of all picks, 53% of round 1; 125 of the 210 top-10 picks 2005-25, Europe 48, USNTDP 16, NCAA 15, Canadian Jr A 3, US HS 2, USHL 1) but fell from 46-48% (2005-14) to 33-37% (2019-23), then ticked up to 39-40% in 2024-25 (2025 round 1: 21 of 32 = 66%, the highest since 2013-14).
- Europe rose from ~21% to ~35%, driven by junior-level players (Europe junior: 8.6% of all picks in 2005-09 vs 23.3% in 2020-25, i.e. 92 vs 312 picks; top-pro 103 vs 117; lower-pro 34 vs 34; the 2020-25 bin has 6 drafts and 1,338 picks vs 1,074, so compare shares, not counts). 2025: 61 of 73 European picks were from junior leagues. Round 1 Europe peaked 2022 (15 of 32) and 2023 (13).
- By league country (all years): Sweden 523, Russia 282, Finland 244, Czechia 87, Switzerland 32, Germany 25, Slovakia 23. 2020-25 vs 2005-09 Europe picks: Sweden 175 vs 91, Russia 133 vs 47, Finland 92 vs 39, Czechia 24 vs 25 (counts; the later bin is 25% bigger, so Sweden is 13.1% vs 8.5% of picks). KHL clubs outside Russia (e.g. Minsk) are filed under RUSSIA here.
- USHL rose from 6% to 11-12% of picks (2023-25: 26, 25, 27), but only ~5% of round 1. USNTDP is steady at 5-6% of all picks and 8-11% of round 1 (2019: 8 of 31, 17 total). NCAA (drafted while at school) is small and falling: 5% to 3%, though round 1 is 7-8% since 2015 (34 round-1 picks drafted from NCAA schools in 2005-25, 39 with 2026; list in out/tables.md).
- Canadian Jr A (BCHL, AJHL etc.) fell from 7% to 3%; US other junior (NAHL, EJHL, midget) from ~2% to ~0% (0 picks in 2024-25).

## 3. Country (computed; `countryCode` field)

Assumed to be birth/nationality country as the API reports it; dual-national cases not checked. Share of all picks:

| bin | CAN | USA | SWE | RUS | FIN | CZE | SVK | DEU | CHE |
|---|---|---|---|---|---|---|---|---|---|
| 2005-09 | 48% | 27% | 8% | 5% | 4% | 3% | 2% | 1% | 1% |
| 2010-14 | 43% | 29% | 11% | 5% | 4% | 3% | 1% | 1% | 1% |
| 2015-19 | 35% | 25% | 12% | 9% | 8% | 4% | 1% | 1% | 1% |
| 2020-25 | 37% | 22% | 12% | 11% | 6% | 4% | 1% | 1% | 1% |

- Canada fell about 11 points (low: 29% in 2019; 2025: 39%); USA fell from ~28% to 22% (2024: 17%, 39 picks, the low); Russia more than doubled (5% to 11%, 29 picks in 2021); Sweden 8% to 12%; Finland 4% to 6-8%. Belarus 17 picks in 2020-25 vs 3 in 2005-09.
- Round 1 2020-25: CAN 50%, USA 16%, SWE 11%, RUS 9%. Full yearly + round-1 tables in out/tables.md.

## 4. Top clubs/programs (computed, 2005-25, all rounds; r1 = round-1 picks)

- CHL: London (OHL) 67 (22 r1), Portland 51, Sault Ste. Marie 51, Windsor 46 (15 r1), Owen Sound 44, Saginaw 44, Guelph 42, Kitchener 41, Kelowna 40, Ottawa 40. Top QMJHL: Halifax 36, Saint John 30, Rimouski 29.
- USHL (excl. USNTDP): Chicago 36, Waterloo 34, Muskegon 31, Lincoln 30, Sioux Falls 29, Sioux City 28, Tri-City 26. Very flat; no dominant club.
- US HS/prep: Shattuck-St. Mary's 27 (0 round 1) of 283, Edina 12, Eden Prairie 9 (2 r1), Kimball Union 9, Nobles 8, Minnetonka 8, Avon Old Farms 7, Salisbury 7, St. Sebastian's 7, Warroad 6 (2 r1). Minnesota/West sub-bucket 47 (2005-09) -> 34 (2020-25) ; East prep 38 -> 23.
- Canadian Jr A: Penticton (BCHL) 17, St. Michael's 10, Victoria 10.
- Europe (club, any tier): Frolunda Jr. 50, Djurgarden Jr. 30, Linkoping Jr. 28, Brynas Jr. 25, Farjestad Jr. 23, Skelleftea Jr. 22, HV71 Jr. 21, Modo Jr. 21, Yaroslavl 2 20, Karpat Jr. 20, CSKA 2 19. Swedish junior (J20) club teams dominate.
- NCAA schools, players drafted while enrolled (all rounds / r1): Michigan 17 (8), Boston University 13 (7), Wisconsin 11 (4), Denver 9 (1), Boston College 8 (2), UMass 8 (0), Miami 7, (RPI and Rensselaer are not merged: 4 picks in total), Minnesota 6 (3), Michigan State 6, Providence 6, Western Michigan 6, St. Cloud State 6. Conference label: Hockey East 52, CCHA 32, WCHA 30, ECAC 24, Big Ten 23, NCHC 17. Michigan has 8 round-1 picks (2021 Nos. 1, 2, 5 included; list in out/tables.md).
- Committed-to-school draftees (picked out of junior, then to a school): NOT computable from this API (it lists only the team at draft time). Published partial figures (WEB, low confidence on exact counts, taken from search summaries): 76 current, committed or former D-I players were selected in 2025, the most since the 7-round format began in 2005 (https://www.collegehockeyinc.com/2025/06/day-2-of-nhl-draft-features-plenty-of-college-hockey-flavor , https://www.uscho.com/2025/06/28/nhl-draft-second-day-adds-64-more-college-players-or-recruits-selected); Boston University had 7 selections, second-most among schools (https://hockeyeastonline.com/men/articles/2025/06/2025-nhl-draft-concludes-historic-2024-25-nhl-season-for-hockey-east.php); Big Ten school-linked picks 23-24 in 2025 (UNVERIFIABLE as cited: https://bigten.org/mhky/article/74/ returns 404; two other Big Ten pages give 23 and 24); NCHC (UNVERIFIABLE as stated: the cited page https://nchchockey.com/news/2025/6/30/mens-ice-hockey-eight-current-incoming-nchc-players-taken-on-day-two-of-2025-nhl-draft.aspx covers day two only: Denver 2, Arizona State 1, North Dakota 1). The most complete per-school source is the College Hockey Inc 2025 draft guide PDF (https://www.collegehockeyinc.com/wp/wp-content/uploads/2025/06/2025NHLDraftGuide.pdf), not parsed here. To get a multi-year per-school list one would need to scrape College Hockey Inc / USCHO draft-day reports or hockeydb (not done; 2005-2024 per-school counts remain a gap).

## 5. The 2025-26 CHL-NCAA rule change (WEB)

- What changed: on Nov 7, 2024 the NCAA Division I Council made players who have played in OHL, WHL or QMJHL eligible for Division I from Aug 1, 2025 (2025-26 season), provided they were not paid beyond actual and necessary expenses. Before, CHL players were deemed professionals. Division III not covered. Players who signed NHL contracts and returned to the CHL remain ineligible (https://www.nhl.com/news/chl-players-to-be-eligible-to-play-ncaa-hockey-beginning-in-2025-26 ; https://www.cbc.ca/1.7378169 ; https://www.eliteprospects.com/news/ncaa/ncaa-div-1-council-alters-rule-granting-chl-players-eligibility). The CHL and NHL still had to rework their transfer agreement.
- Early effects: AP (Sept 29, 2025) citing College Hockey Insider: nearly 325 CHL players committed to US colleges for this season and beyond, about 150 for 2025-26, 87% of those 2025-26 ones skipping an over-age season or finished with eligibility; CHL said nearly 250 players joined its teams from the USHL and Junior A; commentators project college share of NHL players rising from about one-third (https://www.ksat.com/sports/2025/09/29/ncaa-rule-change-leads-to-canadian-hockey-league-players-making-mass-exodus-to-us-colleges/ ; one source says over 250 commitments, so counts disagree). NHL.com: 13 of the first 15 picks in 2025 were CHL, three of those chose NCAA (Porter Martone to Michigan State, Roger McQueen to Providence, Jackson Smith to Penn State), CHL teams may carry three imports (up from two), about 220 new players entered the CHL (https://www.nhl.com/news/ncaa-college-hockey-becoming-major-pathway-to-nhl). Same source: Gavin McKenna (projected 2026 No. 1) committed to Penn State, Keaton Verhoeff to North Dakota.
- 2025 draft in the API (computed): CHL 90 picks (40%) and 21 of 32 round-1 picks (66%); NCAA-at-draft round 1 = 5 (Boston College, Wisconsin, Michigan, Boston University, Arizona State) - the highest round-1 NCAA count of any year; USHL 27 picks (12%, the highest of the 21 years) so no USHL drop in the draft itself yet: the effect on recruiting shows in commitments, not yet in draft sources.
- 2026 draft (already held; computed in the EXTRA table, 2026 pulled for context only): CHL 102 picks (46%), round-1 14 of 32; Europe 67 (30%); USHL 23; USNTDP 9; NCAA-at-draft 11 (5 in round 1, including No. 1 McKenna labelled Penn State/BIG10, No. 9 North Dakota, No. 11 Boston University, No. 14 Boston College, No. 20 Miami). The "NCAA" label from 2026 on will be inflated by CHL players who moved to college after being draft-eligible; the label in the old data was an overage/European-style exception, so pre- and post-2025 NCAA shares are not like-for-like. Treat 2026 as one data point.
- Not verified: the draft-rights consequences (a drafted CHL player's NHL rights vs NCAA, the CHL-NHL agreement rewrite), exact CHL-to-NCAA departure counts, USHL pipeline impact beyond commentary.

## 6. High school vs USHL vs USNTDP (computed)

Straight from US high school/prep: 85 picks (8%) in 2005-09 vs 57 (4%) in 2020-25; 22 in 2010 down to 6 each in 2024 and 2025 (3%). In round 1: 8 picks (5%) 2005-09 -> 2 (1%) 2020-25 (from 2018 on: Thayer Academy C at No. 19 in 2018, Chaska D at No. 25 in 2022 and Edina C at No. 29 in 2025). Of US-born draftees (n per bin ~270-300):

| bin | USNTDP | USHL | US HS/prep | NCAA | CHL |
|---|---|---|---|---|---|
| 2005-09 | 18% | 20% | 25% | 13% | 15% |
| 2010-14 | 18% | 19% | 26% | 9% | 22% |
| 2015-19 | 22% | 25% | 19% | 10% | 15% |
| 2020-25 | 26% | 34% | 17% | 8% | 12% |

US-born round-1 picks: USNTDP 43% in 2010-14, 40% 2015-19, 43% 2020-25 vs 19% in 2005-09; US HS 19.0% / 10.0% / 7.1% / 6.7% across the four bins. These round-1 subgroups have only 30-42 picks per bin, so swings of 8 points or more can be noise. So the American path has consolidated into USNTDP (top-end) and USHL (volume). USHL+USNTDP is 60% of US-born picks in 2020-25 vs 38% in 2005-09. Caveat: many US HS draftees (Minnesota high-school players) are now played in the USHL in their draft year, which is a labelling shift as much as a real change.

## Confidence and gaps
- High: counts/shares from the API given my mapping. Medium: Europe tier (RUSSIA-3, Sweden-3), prep vs public school (kept together), NCAA name merges (checked on top ~25 names).
- API reports the player's team in the draft year only; it cannot show NCAA commitments, later transfers, or outcomes.
- 2005 has 230 picks (still 7 rounds; rounds 2-7 had 30-37 picks each) so is slightly bigger than later years.
- Web numbers for the 2025 college draft total and school counts come from search-result summaries; each page was not individually fetched, so treat as medium confidence. 2005-24 per-school committed counts not obtained.
