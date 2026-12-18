# NHL draft: rules, hit rates, post-draft path (area D), 2026-12-17

**Corrections after audit (12/17)** (AUDIT_A_to_D.md):
- ELC maximum salary fixed: $950,000 was the cap for the 2022-23 draft classes, not the current figure.
- The 2025 CBA draft-rights rule is now dated: it applies from the 2027 draft class (CBA in force Sept 16, 2026); 2025 and
  2026 draftees stay under the old rules.
- Dobber "all picks 28.5%" marked as derived; slide-rule citation fixed; CHL-AHL 2029 extension marked unverifiable.
- Sections 2-3 (hit rates by slot, time to debut) are now COMPUTED on every 2005-19 draftee: e_computed_tables.md 1-2 (data:
  build_dataset.py, records.nhl.com + player pages; the fetch_d.py 429 problem is moot). Section 4 (undrafted share) is still
  not done: our data holds drafted players only.

STATUS: sections 1 and 5 and the published comparison for section 2 are from web sources; computed numbers for sections 2-3
are in e_computed_tables.md (summary below).

## Data plan (not run)
- (Superseded: build_dataset.py now uses records.nhl.com, which has playerId and birth dates.)
- Picks: api-web.nhle.com/v1/draft/picks/<Y>/all has NO playerId (name, pos, amateur league/club only).
- Draft fields + GP per player: api.nhle.com/stats/rest/en/{skater,goalie}/bios, aggregate, one call set per season, built with
  nhl/scouting_reports/nhl_data.py stats_url(path,'seasonId=S and gameTypeId=2',aggregate=True,game=False). Rows carry
  draftYear/draftRound/draftOverall, gamesPlayed, firstSeasonForGameType, positionCode. Verified working (2010-11: 891 skaters, 87 goalies).
- Sum GP over seasons 2005-06..2026-27, join to picks on (draftYear, overallPick); undrafted = draftYear null.
  Time to debut = firstSeasonForGameType start year - draft year; source league from picks' amateurLeague.

## 1. Rules (secondary sources; CBA Article 8/9 text itself not read - verify before relying)
- 7 rounds since 2005-era format (Wikipedia https://en.wikipedia.org/wiki/NHL_entry_draft). 32 picks per round in round 1.
- Eligibility: age 18 by Sept 15 of draft year and not 21 before Dec 31 (i.e. 18-20 North American); Europeans/internationals
  aged 21+ and never drafted also eligible (Wikipedia; https://hockeyanswered.com/?p=198). Older undrafted players sign as free agents.
- Lottery (since 2022, per Wikipedia): two drawings (picks 1 and 2); only the 11 worst teams can win pick 1; a winner moves up at
  most 10 spots; a team can win only twice in five years; worst team 25.5% for pick 1. Hockeyanswered's 3-draw/18.5% text is the
  older format.
- Rights: CHL players - team holds rights 2 years if player stays in CHL through 20 (Aird Berlis, current CBA 8.6(a),
  https://www.airdberlis.com/insights/publications/publication/newly-ratified-nhl-and-nhlpa-collective-bargaining-agreement--standardized-retention-of-draft-pick-rights;
  FlamesNation: until second June 1). NCAA - until Aug 15 after graduation, or 30 days after leaving school (same Aird Berlis, 8.6(c)).
  Europe - conflicting: The Hockey News/CapFriendly say 4 years for leagues with a transfer agreement; Hockeyanswered says 2 years;
  KHL-type leagues without agreement: indefinite (PuckPedia). The 2025 CBA standardizes (VERIFIED, Aird & Berlis and
  Mondaq): drafted at 18 -> rights to the fourth June 1; 19+ -> third June 1; CHL, NCAA and Europe treated alike. It applies
  from the **2027 draft class** (the CBA takes effect Sept 16, 2026). 2025 and 2026 draftees stay under the old rules (CHL: to
  the second June 1; NCAA: to Aug 15 after graduation or 30 days after leaving school). Europe rights under the old CBA
  (2 vs 4 years; KHL indefinite) remain unresolved; that stops mattering from the 2027 class. Undrafted-after-lapse: re-enter draft (Daily Faceoff 2026 re-entry piece).
- Entry-level contract: 3 years if signed at 18-21, 2 years at 22-23, 1 year at 24+ (Elite Prospects
  https://www.eliteprospects.com/page/nhl-entry-level-contract-how-rookie-deals-work; older 2005 CBA FAQ). Max base salary
  (corrected): $950,000 was the maximum for the 2022-23 draft classes; $975,000 for 2024-25 draftees and $1,000,000 for 2026
  draftees; from 2027 the maximum is the league minimum + $175,000 (PuckPedia entry-level maximum and 2025-CBA pages,
  https://puckpedia.com/salary-cap/2025-cba, confirmed through search results because both pages return 403 to fetch;
  ProFootballNetwork). The 3/2/1-year ELC length by signing age is unchanged by the 2025 CBA.
- Slide: an 18-19 year old (age on Sept 15 of the signing year) on an ELC who plays fewer than 10 NHL games (regular + playoffs;
  AHL not counted) has the contract year slide (rule as stated is right per the audit; source = PuckPedia's slide page or the
  CBA, not re-fetched here). The DK Pittsburgh primer
  (https://www.dkpittsburghsports.com/2021/08/17/nhl-chl-transfer-agreement-faq-rules-penguins-tlh) covers only the 9-game
  rule for CHL players (game 10 starts the contract), not the slide.
- CHL-NHL transfer agreement: drafted (NHL-owned) OHL/WHL/QMJHL players cannot be assigned to AHL/ECHL until 20 by Dec 31 or after
  four CHL seasons; undrafted CHL players, and players from Europe/college, are not bound; European-drafted players who later join
  a CHL team are exempt (DK Pittsburgh above). Reports: from 2026-27 each club may place one 19-year-old CHL player on its AHL
  roster, 18-year-olds not eligible (VERIFIED as reported by Daily Faceoff
  https://www.dailyfaceoff.com/news/19-year-old-chl-players-allowed-play-in-ahl-starting-2026-27-nhl; final wording unconfirmed);
  agreement reportedly extended to June 30, 2029 (UNVERIFIABLE: one outlet, inconsistent snippets).

## 2. Hit rates by slot - COMPUTED (e_computed_tables.md 1), classes 2005-19, NHL GP in the first 7 seasons
| Slot | n | 1+ GP | 100+ | 200+ | 400+ |
|---|---|---|---|---|---|
| 1 | 15 | 100% | 100% | 100% | 87% |
| 2-5 | 60 | 100% | 97% | 92% | 55% |
| 6-10 | 75 | 100% | 91% | 83% | 33% |
| 11-20 | 150 | 93% | 75% | 57% | 9% |
| 21+ (rest of round 1) | 152 | 93% | 59% | 38% | 4% |
| Round 2 | 463 | 69% | 38% | 22% | 3% |
| Round 3 | 451 | 53% | 18% | 9% | 0% |
| Round 4 | 456 | 41% | 16% | 8% | 0% |
| Round 5 | 457 | 33% | 10% | 5% | 0% |
| Round 6 | 455 | 29% | 9% | 4% | 0% |
| Round 7 | 458 | 21% | 7% | 3% | 0% |

All positions; F / D / G splits, career-to-date rates and confidence intervals in e_computed_tables.md 1a-1e. Our 100+ GP
rates (round 1 76%, round 2 38%, all picks 25%; 7-season window) sit close to Dobber's 2000-09 figures below.

Published comparators
- Dobber Prospects, 2000-2009 drafts, 100+ GP: round 1 74%, round 2 34%, all picks 28.5% (derived: 598 of 2,100; not printed in the article), picks 1-5 100%, pick 15 40%
  (https://dobberprospects.com/2020/05/16/nhl-draft-pick-probabilities/ ; 200/300 GP per-pick values are in images only).
- Schuckers 2011 "What's an NHL Draft Pick Worth?" (https://myslu.stlawu.edu/~msch/sports/Schuckers_NHL_Draft.pdf): value =
  expected career NHL games, pick 1 ~917; over 50% of drafted players at each position never play an NHL game (via search summary, verify).
- FlamesNation fit to Schuckers: value ~ -0.1824 ln(pick) + 0.995 (https://flamesnation.ca/news/nhl-draft-pick-value-review).

## 3. Time to debut - COMPUTED (e_computed_tables.md 2)
By draft-season league (median debut season among those who debut within 7 seasons; season 1 = the autumn after the draft):
CHL draftees season 3 (QMJHL D: 4); USNTDP, NCAA, Swedish J20, Canadian Jr A and USHL forwards season 4 (USHL D: 5); US
high-school draftees season 5. Draftees already in a European men's league debut earliest and most often: SHL F/D, Liiga F
and Allsvenskan F at season 2-3 with 68-82% debuting (Allsvenskan D: 43%). Only 29-34% of US high-school draftees debut.

## 4. Undrafted share - NOT DONE (our dataset holds drafted players only; plan above).

## 5. Do some teams draft better than luck?
- Schuckers and Argeris (arXiv 1411.5754, 1998-2002 drafts): "no individual team outperformed the others in terms of draft
  performance"; team scouting beats NHL Central Scouting rankings on average (est. $1.8-5.2M/yr per team)
  (https://arxiv.org/abs/1411.5754). Short window; no multi-decade persistence study found.
- Our own check (e_computed_tables.md 8): games above slot expectation per franchise, 2005-11 vs 2012-19, rank correlation
  -0.14 (luck-only range -0.37 to +0.37); the spread between teams is no bigger than shuffled picks produce. No sign that
  a team's drafting edge persists.
