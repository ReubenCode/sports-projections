# NHL draft: pre-draft production and what predicts NHL success (area C)

**Corrections after audit (12/17)** (AUDIT_A_to_D.md):
- Section A (computed) is WITHDRAWN. Its sample was 108 resolved players from classes 2008-11 only (not "R1 complete, classes
  2008-2019"), and its cut-offs were far off on full data (e.g. lowest PPG of a CHL forward who became a regular: 0.22, not 0.65;
  CHL forwards at 0.8-1.19 PPG who became regulars: 30%, not 50%). It is replaced by computed tables on every 2005-19 draftee:
  e_computed_tables.md (benchmarks by league, regulars' floors, PPG bands) and f_predictors.md (what predicts beyond slot,
  our own league factors vs Vollman's).
- FlamesNation NHLe page: wrong attribution fixed (it does not mention Desjardins or Vollman and has no "20-30% spread").
- Turtoro spelling; pGPS R2 typo noted; Action Network and THW figures marked unverifiable; Dobber definition fixed
  (100+ GP, 2000-09 drafts, first 210 picks); goalie claims re-attributed; Central Scouting details fixed (Marr's title,
  10 full-time scouts for 2026, 'A' list source).

## A. Computed numbers: withdrawn (see e_computed_tables.md and f_predictors.md)
The old scripts (a_fetch.py, b_analyze.py, analysis_output.md) are kept for the record only; their labelling was wrong but the
draft-season and age-at-Sept-15 code was correct. Headline replacements, classes 2005-19, all draftees:
- Draft slot beats raw draft-season PPG at ranking NHL careers (still true): CHL forwards Spearman with 7-season GP 0.37 (PPG)
  vs 0.57 (pick); CHL D 0.41 vs 0.62 (e_computed_tables.md 4c).
- League-adjusted production does add information beyond slot (forwards odds ratio 1.48 per SD, D 1.92; small gains on
  held-out classes): f_predictors.md.

## B. League equivalency (NHLe), published
- Origin: Gabriel Desjardins' NHL equivalency factors, then Rob Vollman's. Method: ratio of NHL points to league points for players who moved. Caveats (weak for defensemen and defensive roles, factors drift over time; supports the ratio method): https://flamesnation.ca/news/evaluating-player-evaluation-nhle . Correction: that page does not mention Desjardins or Vollman and gives no "20-30% spread"; the Desjardins/Vollman origin is not sourced here. Our own factors, estimated from 2005-19 draftees, are compared with Vollman's in f_predictors.md.
- Vollman (Hockey Abstract, May 2017): KHL 0.74, SHL 0.58, AHL 0.47, Liiga/Swiss NLA/NCHC 0.43, Hockey East 0.38, Big Ten 0.33, OHL 0.30, WHL 0.29, QMJHL 0.25, ECAC 0.23. Wilson Method (Tulloch, 2017): KHL 0.73, SHL 0.67, Liiga 0.60, Allsvenskan 0.46, MHL 0.31, Jr Liiga 0.26, SuperElit 0.25 (counts moves to any league, AHL as proxy). https://theleafsnation.com/2017/06/01/re-approaching-the-methodology-of-nhle
- Network NHLe (CJ Turturo NNHLe; Thibaud Chatel version): coefficients chained through paths weighted by player flow; AHL 0.53, KHL 0.71, SHL 0.543; r2 0.91 vs observed direct coefficients. https://thibaudchatel.substack.com/p/rethinking-nhle . Chatel's 2026 values are paywalled (https://buymeacoffee.com/watchthestats/wts-8-2-fixed-nhle-2026-values), not read.
- Not verified: Byron Bader / Hockey Prospecting factors, Desjardins' original table, current NCAA/USHL/CHL values from a primary source. Sets differ by method and year; do not mix.

## C. What predicts NHL success (published; summaries only)
- pGPS (Jeremy Davis, Canucks Army): matches player-seasons on age, stature, production (150k+ seasons, 25+ leagues, era-adjusted); outcome 200 NHL GP; R2 0.35 vs NHL GP on the 2007-08 OHL (the page prints "R2 = 035", a typo); success drops sharply below 6 ft; author says it needs more testing; no F/D split. https://canucksarmy.com/news/the-return-of-draft-analytics-the-prospect-graduation-probabilities-system-pgps
- Chatel projection model: NHLe over 3 seasons weighted 60/25/15, grouped by league/age/position; no accuracy metrics in the piece. https://thibaudchatel.substack.com/p/projecting-prospects-2024-model-update
- Draft-year NHLe: under 10% of the lowest-scoring cohort succeeded vs over 50% at 15+ NHLe/82 (no age adjustment); one scout's CHL regression gives +0.167 PPG per year of age. UNVERIFIABLE: search summary of https://www.actionnetwork.com/nhl/2022-nhl-draft-preview-research-nhle-prospect-value (403 to fetch).
- Draft rates: 94% of R1 picks 2000-17 played 1+ game, 79% of those 82+; 25% of 7th-rounders played 1+ (UNVERIFIABLE, 403; the page now appears to use 1963-2024 data, so these figures may be out of date: https://thehockeywriters.com/success-rates-of-nhl-draft-picks/). Dobber: 74% of R1 and 34% of R2 reach 100 NHL GP (2000-09 drafts, first 210 picks; https://dobberprospects.com/2020/05/16/nhl-draft-pick-probabilities/). Our own 2005-19 rates: e_computed_tables.md 1.
- Defensemen: NHLe weak for D (FlamesNation above). Full data: CHL D who became regulars scored as low as 0.22-0.31 PPG in their draft season (e_computed_tables.md 4a). No published accuracy split found.
- Goalies: first-round goalies lag F/D in success (https://www.pensionplanpuppets.com/nhl-draft-myth-busters-do-you-have-to-draft-goalies-in-the-first-round/ ; its "after R1 similar or higher than skaters" line quotes Dobber). Canucks Army: about 20% of drafted goalies start 200 games (https://canucksarmy.com/news/a-recent-history-of-drafted-goaltenders). Our 2005-19 goalie rates: e_computed_tables.md 1d.
- Impact score (PPG relative to teammates) helps mostly in round 1 (abstract only): https://instrepo-prod7.cc.uregina.ca/items/d0f5f5c2-bf49-4d3e-819e-4faaa4f84b3c . Size, relative age, team share of scoring: not sourced (Eliteprospects relative-age piece returned 403).

## D. Scouts and Central Scouting
- Preliminary watch list in the fall (24 'A' players in 2025: verified via The Hockey News/Yahoo, not via the cited Daily Faceoff page https://www.dailyfaceoff.com/news/top-takeaways-from-nhl-central-scoutings-2025-draft-watch-list), midterm rankings in January, final rankings in spring; judged on ice only, no interviews (VERIFIED). Dan Marr is vice president and director of Central Scouting. Number of full-time scouts: NHL.com gives 10 for 2026 (the first version's "8 at the final meeting" is unverifiable). https://www.nhl.com/news/scouting-meeting-nhl-central-scouting-work-vital-to-nhl-draft
- API categories (verified, https://api-web.nhle.com/v1/draft/rankings/2015/1): 1 North American skater, 2 International skater, 3 NA goalie, 4 Intl goalie; fields midtermRank, finalRank, size, birth date, last club.
- Teams use midterm lists to build consensus on the top 20-25. A/B/C rating definitions not verified.
- Scout surveys: hockey sense and physicality/compete top answers for forwards (https://www.mckeenshockey.com/?p=195101); size raises odds of an NHL role; skating prized but coachable (https://www.si.com/nhl/2015/06/24/nhl-draft-scout-assessing-prospect-talent-skill-speed-size).

## Gaps
Computed part now in e_computed_tables.md / f_predictors.md. Published F vs D model accuracy not found; Bader/Desjardins tables unread.
