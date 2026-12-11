# Free player-level data for the Premier League and MLS: what exists (data check, 2026-12-09)

No outcome testing and no models here: this only says what free per-match player data exists, how far back it goes, how
well the sources agree, and what the terms say. Probes and the reliability sample: `data_check_players.py` ->
`out/data_check_players.txt` (cached raw files in `cache/datacheck/`, git-ignored). Checked 2026-12-09.

## Short answer
- **MLS is well covered.** American Soccer Analysis (ASA) has a free public API with one row per player per game for
  **every MLS game since 2013** (incl. playoffs): minutes, shots, shots on target, goals, primary assists, key passes,
  xG and xA. On a 55-game sample it agreed with ESPN's player box exactly on goals (110/110 team-games) and on shots in
  103/110 team-games (all 7 differences in 2024, mean gap 0.17 shots).
- **The Premier League has no single free source with shots AND minutes AND xG history.** ESPN's player box has goals,
  assists, shots, shots on target and starter/sub flags back to 2005-06, but no minutes (they must be rebuilt from
  substitution events) and its player shot totals are a little short of the team totals in recent seasons. Fantasy Premier
  League has per-match minutes, starts, goals, assists, xG and xA, but only for the current season and no shots. Understat
  (per-match player shots, xG, minutes since 2014-15) was in maintenance all day. FBref lost its Opta data in January 2026.
- **API-Football** (the project's API-Sports key) has per-player match stats with minutes, shots and lineups for both
  leagues, but the key is on the Free plan (100 requests/day, ends 2026-12-13); a Premier League + MLS backfill is
  ~9,000-18,000 calls, i.e. about one month of the $19 Pro plan. Season coverage on Free was not verified here (my probe
  was blocked by the permission system).
- **Recommendation:** run the first player-projection study on **MLS shots and shots on target** (ASA, 2013-2026), and
  treat the Premier League as "data not ready" until Understat is back or the owner decides on an API-Football backfill.

## Source by source

| Source | League | Per match, per player | Seasons | Lineups / minutes | Access | Terms |
|---|---|---|---|---|---|---|
| **ASA API** `app.americansocceranalysis.com/api/v1/mls/players/xgoals?split_by_games=true` | MLS (also NWSL, USL) | minutes, shots, shots on target, goals, primary assists, key passes, xG, xA, "goals added" | **2013-2026, every game** (2013: 338 games / 9,345 rows; 2026: 535 games / 16,506 rows) | minutes yes; starter flag no (a starter can be inferred from minutes + team kickoff only roughly); `general_position` | JSON, no key; responses capped at 10,000 rows, so page by month (largest month 2,637 rows) | No published data licence found (the client package is MIT; that covers code, not data). **Ask ASA before a public page; credit them.** |
| **ESPN site API** `site.api.espn.com/apis/site/v2/sports/soccer/{eng.1,usa.1}/summary?event=` | EPL, MLS (+ other leagues) | goals, assists, shots, shots on target, fouls, cards, saves; appearance + sub-in flags | EPL 2005-06 on, MLS 2010 on (probed) | **starters + formation slot yes; minutes NO** (rebuild from substitution key events, which carry the clock and both players) | JSON, no key, undocumented | Unofficial, undocumented API with no published data licence (ESPN's general site terms apply; not checked in detail). Fine for research; not a licensed feed for a public page. |
| **Fantasy Premier League API** `fantasy.premierleague.com/api/element-summary/<id>/` | EPL | minutes, starts, goals, assists, xG, xA, xGI, saves, cards | **current season only** per match; past seasons as season totals | minutes + starts yes | JSON, no key, unofficial | Premier League's game terms; not meant as a data feed. Community archives of past seasons exist (not checked, not official). |
| **Understat** | EPL + big four, RFPL | shots, goals, xG, xA, key passes, minutes, position (match roster) | 2014-15 on (when up) | minutes yes | HTML/JSON | **Maintenance page ("We will come back soon") on every attempt on 2026-12-09.** No stated licence; widely scraped. |
| **FBref** | many | basic box only now | - | - | Cloudflare challenge (HTTP 403) to scripts | Opta data (xG, progressive passes, detailed shooting) removed in January 2026 after Opta ended the arrangement; Sports Reference terms forbid scraping. **Not usable.** |
| **API-Football v3** (API-Sports; project key `API_SPORTS_KEY` in the repo `.env`) | EPL, MLS, ~1,000 competitions | `fixtures/players`: per player per match minutes, starter/sub, rating, shots, shots on target, goals, assists, passes, key passes, cards; `fixtures/lineups`; `fixtures/statistics` (team box; team xG only from 2023, per the retired `mls/scripts/join_xg_to_fd.py`); `injuries` | Paid tiers: many seasons. **Free plan: season access may be limited (not verified by this study)**; the lead confirmed 2024 EPL injuries (3,168 rows) on Free | lineups + minutes yes | JSON with key; Free = 100 requests/day; the key's Free plan ends 2026-12-13 (status endpoint, per the lead) | Commercial API with paid plans; terms not reviewed here. The only candidate with EPL minutes + shots per player in one feed. |
| **football-data.co.uk** | EPL, big four, MLS | **team** totals only (shots, shots on target, corners, cards); no players | team shots EPL since 2000-01; MLS file = results + odds only | none | CSV | "free, however its use is intended for private individuals only, NOT commercial or data training products using automated bots/scrapers/AI." **This matters for any public page (see below).** |

## Reliability sample (`out/data_check_players.txt`)
**Premier League (ESPN vs ESPN team box vs football-data), 2 match dates per season:**
| Season | Games | ESPN player shots sum = ESPN team shots | ESPN team shots = football-data | Player goals (+ opponent own goals) = score | Assists recorded / goals |
|---|---|---|---|---|---|
| 2010-11 | 12 | 23/24 | **0/11** (mean gap 2.3 shots per team; SOT gap 2.4) | 12/12 | 28 / 41 |
| 2015-16 | 13 | 26/26 | 11/12 (gap 0.12) | 13/13 | 12 / 24 |
| 2020-21 | 8 | 14/16 | 7/7 | 8/8 | 19 / 22 |
| 2024-25 | 6 | 8/12 (gap 0.42) | 6/6 | 6/6 | 10 / 14 |

Reading: goals are reliable everywhere. Team shot counts from ESPN and football-data are the same source in recent seasons
but **differ before ~2012** (different shot definitions or providers), so pre-2012 shot data cannot be mixed with recent
data without a check. ESPN's per-player shots sometimes miss a shot or two that the team total has (4 of 12 team-games in
2024-25). ESPN assists are incomplete in some seasons (12 for 24 goals in the 2015-16 sample). Minutes are not given.

**MLS (ESPN player box vs ASA), 2 match dates per season:**
| Season | Games joined | Shots equal (team-game sums) | SOT equal | Goals equal | Players used per team-game | ASA minutes per team-game |
|---|---|---|---|---|---|---|
| 2014 | 14/14 | 28/28 | 28/28 | 28/28 | 13.7 / 13.7 | 1,067 |
| 2019 | 14/14 | 28/28 | 28/28 | 28/28 | 13.8 / 13.8 | 1,078 |
| 2024 | 27/27 | 47/54 (gap 0.17) | 46/54 | 54/54 | 15.7 / 15.7 | 1,126 |

Reading: two independent free sources agree, minutes look right (11 players x ~97 minutes incl. stoppage time; the rise
in 2024 = five substitutes + longer stoppage time). Assists differ slightly by definition (ESPN counts some secondary
assists; ASA's "primary assists" do not).

## API-Football (candidate, added at the lead's request)
- **What was checked, and by whom.** The lead confirmed on 2026-12-09 that the project's `API_SPORTS_KEY` works on API-Football
  v3: Free plan, 100 requests/day, ends 2026-12-13; `/injuries?league=39&season=2024` returned 3,168 Premier League injury
  rows (per fixture, "Missing Fixture" with a reason). This study's own probe (about 9 calls: `/status`, `/leagues` for
  39 and 253 to read the per-season coverage flags, one fixture list plus `fixtures/players` and `fixtures/lineups` for
  2021 and 2024) **was blocked by the session's permission system** (it reads the key from `.env`), so the following are
  **not verified here**: which seasons the Free plan can open, and the first season with per-player match stats for EPL
  and MLS. The next session should run those 9 calls by hand or with the owner's approval.
- **Covers (API docs + the retired `mls/scripts/` fetchers, which used it):** fixtures, lineups (starting XI + bench +
  formation), per-player match stats (minutes, substitute flag, shots total/on target, goals, assists, key passes,
  passes, cards, rating), team match stats (team xG only from 2023), injuries. One feed has minutes AND shots per player
  for both leagues, which neither ESPN nor ASA alone gives for the Premier League.
- **Backfill cost (estimate, list prices from the RapidAPI listing; not checked against the dashboard):** one
  `fixtures/players` call per match (it includes minutes and the starter/sub flag, so lineups are optional) plus one
  fixture-list call per league-season. EPL 2016-17 .. 2025-26 = ~3,800 calls; MLS 2016-2026 = ~5,000 calls (4,980 games incl.
  playoffs, per football-data's MLS file); ~8,800 calls in all, ~17,600 with lineups for every match. **Free (100/day):
  ~90-180 days, and the key's Free plan
  ends 2026-12-13, so not feasible.** Pro ($19/month, 7,500/day): 2-3 days, so one month covers the backfill and daily
  updates (~20 calls/day in season). Ultra ($29) / Mega ($39) are not needed. Plan or billing changes are the owner's call.
- **Caveats:** per-player shot counts and minutes need the same cross-check as above (vs ESPN / ASA / football-data team
  totals) before use; terms for showing derived numbers on a public page must be checked.

## What this means for a later player-projection study (recommendation)
1. **Start with MLS, shots and shots on target per 90, then goals and assists.** ASA gives 14 seasons of per-game
   minutes + shots + xG for free, cross-checked against ESPN. Preregister: per-player rate models (shrunk toward position
   means, minutes model separate), walk-forward by week, tested on whole seasons (e.g. tune 2015-2021, test 2022-2026);
   metrics = calibration of P(1+ shot), P(1+ shot on target), P(goal) and P(assist) by band, log loss vs a "position
   average per 90" baseline with a cluster bootstrap by game week. The minutes model (starter or not, sub minutes) is the
   hard part: lineups are not published by ASA before kickoff, so a page could only show "if he starts" rates.
2. **Premier League: not ready.** Options in order: (a) wait for Understat to return and re-check (it has shots, xG and
   minutes since 2014-15); (a2) API-Football `fixtures/players` (minutes + shots per player in one feed; needs one month of a
   paid plan for the backfill, owner's call; verify season coverage first, section above); (b) ESPN player box (2005-06 on) with minutes rebuilt from substitution events, plus a
   per-season check of player sums vs team totals; (c) FPL for current-season minutes/xG only. Do not use FBref.
3. **Terms before anything public.** football-data.co.uk says its free data is for private individuals, not commercial
   products; the site this was built for is commercial even if /research is free, so the European team ratings in this
   study should not feed a public page without the owner first asking football-data for permission (or switching to a
   source whose terms allow it). Ask ASA the same for MLS, with credit on the page. ESPN/FPL/Understat are unofficial
   feeds: fine for research, not a dependable or clearly licensed feed for a public page.
