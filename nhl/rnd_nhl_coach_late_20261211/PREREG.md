# Do LATE mid-season NHL coaching changes show a bigger gap beyond matched teams than earlier ones? An out-of-sample test on 1985-86 .. 2003-04 (R&D 2026-12-11) — pre-registration

Research only, descriptive. No model, rule, page, cron or box change. Written and committed alone (with `PREREG.sha256`) after
the Step-0 data check (coach names, game numbers and dates only) and BEFORE `analyze_late.py` reads any result (points,
goals) of any 1985-86 .. 2003-04 before/after window or control.

## Why this test exists
The 12/10 coach-change study (`research/rnd_nhl_coach_change_20261210/`, audited SOUND WITH FIXES; 63 changes 2005-06 ..
2025-26, N = 20-game windows, matched slumping teams that kept their coach) found +4.65 points of points % beyond the
controls. One of its 18 uncorrected, descriptive subgroup numbers: changes in games 42-62 showed +11.83 [+7.40, +15.91]
(n 21) vs games 20-41 +1.06 [-2.76, +4.91] (n 42). That split was found by looking around, so re-testing it on 2005-26
would be circular. This test uses only seasons whose results the 12/10 study never read (it used 1985-2004 coach names only, to label
first-time coaches): **1985-86 .. 2003-04**. Code and Step 0 were committed first (37b47a09); this file is committed alone.

**What I have seen before writing this.** (a) All of the 12/10 study's results (the discovery). (b) A reproduction of the
discovery split with this folder's code on the 2005-26 data, 12/10 spec (`analyze_late.py --reproduce`, `out/reproduce.txt`):
+11.83 [+7.40, +15.91] vs +1.06 [-2.76, +4.91], identical; late minus early +10.77 [+4.92, +16.25] (B = 2,000, seed 1). No
other spec was run on any data. (c) For 1985-2004: Step 0 below (coach names, game numbers, dates; the stats API rows were
checked for completeness and internal consistency by counts only, see Data), and Hockey-Reference team pages reduced to
coach names + games coached (records summed into a games count by a script, never printed). No record, standing, goal or
point total of any 1985-2004 team was looked at. Reported change dates were read from English Wikipedia by a helper agent
told to return names and dates only. `analyze_late.py` was smoke-run once end to end with the discovery data standing in
for 1985-2004 (`LATE_SMOKE=1`), output discarded unread, only to check that it runs. General prior knowledge, disclosed:
I know some famous pre-2005 coaching changes by name (e.g. Montreal 1995-96 Demers -> Tremblay) but no numbers on how those teams did before vs after, beyond
general hockey history.

## Hypothesis
Mid-season head-coach changes made in games 42+ (late) have a larger points %-beyond-control gap over the next 20 games
than changes made in games 20-41 (early).

## Data (all public, cached raw by `fetch_late.py`, cache git-ignored)
- **Coach per team-game:** `api-web.nhle.com/v1/gamecenter/{gameId}/right-rail` -> `gameInfo.{homeTeam,awayTeam}.headCoach.default`,
  **every** regular-season game 1985-86 .. 2003-04 (2004-05: lockout, no season). The 12/10 study only had a bisection
  sample of these games; this test fetched all of them (Step 0 below).
- **Results per team-game:** NHL stats API `team/summary?isGame=true` (same endpoint and fields as 12/10): `points`,
  `goalsFor`, `goalsAgainst`. Completeness/consistency check done in Step 0 by counts only: every season 1985-86 .. 2003-04
  has every team's full schedule (80 games 1985-92, 84 in 1992-94, 48 in 1994-95, 82 after), each game has exactly 2 team
  rows, no null points/goals, `points` = 2 x wins + ties + OT losses on every row, and each row is exactly one of win /
  loss / tie / OT loss. `otLosses` is null (none counted) before 1999-2000. So the per-game source starts at 1985-86 and
  covers every season of the test; no other source was needed.
- **Points before 2005:** a tie was worth 1 point; no OT-loss point before 1999-2000 (an OT loss was a plain loss);
  1999-2000 .. 2003-04: 5-minute 4-on-4 OT, OT loss = 1 point; no shootouts. Points % = points / (2 x games) within the
  window, exactly the 12/10 formula. League-average points % therefore is .500 before 1999-2000 and a little higher after.
  **The primary controls are matched within the same season (below), so the season's points scale is the same for a change
  and its controls and cancels in the comparison.**
- Goal differential per game = (goals for - goals against) / games (no shootouts exist in these seasons).
- No 5-on-5 shot attempts exist before 2009-10, so shot share is not used.

## Step 0 results (done before this prereg; names, game numbers and dates only; `out/build.txt`, `out/changes.csv`)
- **Coverage:** right-rail fetched for all 19,017 regular-season games 1985-86 .. 2003-04 (`out/fetch_log.txt`); head coach
  missing on 0 team-games. Every team has its full schedule (80 / 84 / 48 / 82 games as above).
- **What the field is in these seasons:** unlike 2005-on (where the 12/10 study found the field is the *official* coach), the
  pre-2005 field appears to record the coach behind the bench game by game: NYR 1986-87 alternates Esposito and Webster
  (Webster's illness), exactly matching Hockey-Reference's games-coached split (Sator 19, Webster 18, Esposito 43). The
  12/10 fill-in rule handles this: Webster's stints lie inside Esposito's span, so that one candidate is a fill-in (the only
  one, 1 of 98 candidates). Co-coach labels exist (DET 1998-99 "Barry Smith/Dave Lewis", games 1-5).
- **Names:** 0 spellings of one person (no aliases needed). Same-surname pairs checked by hand, different people: Andy /
  Bryan / Terry Murray, Brian / Darryl / Duane Sutter, Rick Wilson (DAL interim 2001-02) / Ron Wilson, "Barry Smith/Dave
  Lewis" (co-coach label) / Dave Lewis.
- **Changes found:** 97 mid-season changes in 19 seasons (98 candidates minus 1 fill-in).
- **Checked against a public source** (Hockey-Reference team-season pages; `validate_hr.py`, output `out/validate_hr.txt`,
  coach names + games coached only): 7 seasons, 1986-87, 1989-90, 1991-92, 1995-96, 1998-99, 2000-01, 2002-03. Every
  multi-coach team in those seasons (5 + 3 + 4 + 7 + 4 + 8 + 8 = 39 teams) has the same coaches in the same order with the
  same games coached, so every change's game number matches exactly; the single-coach team counts also match (no change
  missed, none invented). The only labelling difference: Hockey-Reference credits DET 1998-99's first 5 games to Lewis and
  Smith separately (5 each); the feed lists them as one co-coach name for the same 5 games (that change is at game 5, not
  testable either way).
- **Dates vs reported dates** (English Wikipedia coach / team pages, names and dates only, read by a helper agent):
  1989-90 PIT Ubriaco -> Patrick (December 1989; cited article Dec. 6) vs data last game Dec. 2 / new coach from Dec. 6;
  WSH B. Murray -> T. Murray (Washington Post, Jan. 15, 1990) vs Jan. 13 / Jan. 16. 1995-96 OTT Allison -> Martin (Martin
  hired and first game Jan. 24, 1996) vs new coach from Jan. 24; DAL Gainey -> Hitchcock (Jan. 8, 1996) vs last game Jan. 8 /
  new from Jan. 10. 2000-01 TBL Ludzik -> Tortorella ("January 2001", month only) vs Jan. 4 / Jan. 7. 2002-03 COL Hartley ->
  Granato (Dec. 17 or 18, 2002) vs Dec. 16 / Dec. 19; NYR Trottier fired Jan. 29, 2003 vs Jan. 28 / Jan. 30; CBJ King ->
  MacLean (Jan. 7, 2003) vs Jan. 6 / Jan. 8. All consistent (the outgoing coach's last game is 0-4 days before the reported
  date). Four others had no day on the pages read (BUF 1986-87, LAK 1986-87, SJS 1995-96, MTL 2000-01; Ted Sator's page
  dates his Buffalo job 1987-88, but Hockey-Reference and the feed both give him 47 games in 1986-87). Across all 97
  changes the new coach's first game is 1-19 days after the outgoing coach's last (19 = NYR 1997-98 across the Olympic break).
- **Eligibility for the N = 20 test (game numbers only):** 56 changes in the test; excluded: 19 before game 20, 17 with
  fewer than 20 games left, 5 that replaced a coach who had coached fewer than 20 games that season.
  **Early (k 20-41): 32. Late (k >= 42): 24** (k = 42-62; none above 62, so the 84-game seasons add none beyond the 12/10
  range). Late changes whose after window ends by game 74: 16; at game 75 or later: 8. By era: 1985-86 .. 1998-99 in test
  32 (early 16, late 16); 1999-00 .. 2003-04 in test 24 (early 16, late 8).

## Changes, windows, eligibility (identical to 12/10; the 12/10 code is imported, not rewritten)
- Changes: `build.py` of the 12/10 study (`norm`, `find_changes`): a candidate change = the last game of each listed coach
  that is not the team's last game; the new coach = the next game's listed coach; fill-ins (the outgoing coach's games lie
  strictly inside another coach's span that season) are not changes. Successive changes are separate events.
- Windows (12/10 `analyze.make_events`, N = 20): before = the team's games k-19 .. k (k = the outgoing coach's last game),
  after = k+1 .. k+20. In the test if k >= 20, the outgoing coach is listed from game k-19 or earlier, the team has >= k+20
  games that season, and the new coach's name is present.
- **Groups (the 12/10 subgroup rule):** early = k <= 41; late = k >= 42. The 12/10 label "games 42-62" came from 82-game
  seasons; with the window rule, k can reach 60 in 80-game seasons and 64 in 84-game seasons (1992-93, 1993-94). The rule is
  the code's `k >= 42`, not a season fraction.

## Control and gap (12/10 code: `build_pool`, `pool_arrays`, `match`, `run_spec`)
- Pool: every 1985-86 .. 2003-04 team position after game k' (20 <= k' <= games - 20) with one listed coach for games
  k'-19 .. k'+1 (no change at that point; later changes allowed, intention-to-treat). Own team-season never a control.
- **Primary matching (this test): same-season controls** (`run_spec(..., same_season=True)`, a pre-registered 12/10
  sensitivity): candidates from the same season, |k' - k| <= 5, distance on z-scored (before-window points %, season-to-date
  points %), one position per team-season, K = 5 nearest. Why same-season and not the 12/10 primary (pool across all
  seasons): the brief for this test asks for within-season matching so the pre-1999 / 1999-2004 points scales cancel. The
  12/10 primary (cross-season pool, here restricted to 1985-2004) is reported as sensitivity S1, and the discovery data are
  also shown under the same-season spec (descriptive), so the reader can see whether the spec matters.
- Gap for a change = (after - before) of the changing team - the mean (after - before) of its 5 controls, for points % and
  for goal differential / game.

## Primary test and pass rule (fixed now)
- **Primary statistic:** late-group mean gap minus early-group mean gap, points %, same-season spec, 1985-86 .. 2003-04.
- **95% CI:** bootstrap, B = 2,000, seed 1, percentile; changes are the unit; each group resampled with replacement on its own
  (each change keeps its fixed controls). Each group's own gap: `boot_mean`, B = 2,000, seed 1 (the 12/10 subgroup bootstrap).
- **PASS** = late-minus-early CI lower bound > 0 AND the late group's own gap CI lower bound > 0.
  **PARTIAL** = both point estimates > 0 (late minus early > 0 and late gap > 0) but at least one of those two CIs includes 0.
  **FAIL** = otherwise (late minus early <= 0 or late gap <= 0).
- Goal differential per game: the same three numbers (each group's gap + CI, the difference + CI) are reported; they do not
  change the verdict.
- **Expected n and power:** n = 24 late vs 32 early (56 changes). Planning SD of a change's gap: from the 12/10 data (discovery, already
  seen), 12.9 points of points % for early changes and 9.9 for late ones (13.0 pooled). SE of the difference about
  sqrt(12.9^2/32 + 9.9^2/24) = 3.0 to sqrt(13^2/32 + 13^2/24) = 3.5 points, so the **minimum detectable difference
  (2.8 x SE, ~80% power at 5% two-sided) is about 8.5-10 points of points %**; the late group's own gap is detectable down
  to about 5.5-7.5 points. The discovery difference was +10.8, but a number picked as the largest of 18 subgroup splits is
  likely inflated (winner's curse): if the true difference were half of it (~5 points), this test would detect it only about
  a third of the time. **So a FAIL or PARTIAL here does not rule out a modest real difference; a PASS would need a
  difference about as large as the discovery's.** Same-season matching uses fewer candidate controls (20-29 teams a season)
  than the 12/10 cross-season pool, which may widen the spread a little; the realized MDE is printed by the run. n is
  not too small to run (late n 24 >= 10), but it is small: this is a test with modest power, stated now.

## Also reported (descriptive, no pass rule)
1. **Sensitivities** of the split (none changes the verdict): S1 the 12/10 primary spec (cross-season pool 1985-2004, +-5
   games); S2 same-season K = 10; S3 same-season, strict pool (same coach through the control's after window too).
2. **Mechanism caveat:** later changes' after windows run into the trade deadline and the playoff race. Late changes whose
   after window ends by game 74 (k + 20 <= 74) vs at game 75 or later (k + 20 >= 75): gap + CI per group if n >= 5, else
   n and mean only. Era split inside 1985-2004 (1985-86 .. 1998-99 vs 1999-00 .. 2003-04): early and late gaps, n >= 5 for a
   CI.
3. **Overall bounce 1985-2004** (all in-test changes; B = 10,000, seed 1, the 12/10 primary bootstrap), same-season spec and
   the 12/10 cross-season spec, next to the 2005-26 +4.65 [+1.46, +7.81].
4. **Discovery data under this test's spec:** the 2005-26 split with same-season controls (and the 12/10 spec, which
   reproduces +11.83 / +1.06).
5. **Combined 1985-2026, labelled as including the discovery data:** gaps pooled across both eras (each era's changes matched
   within its own data), late minus early + CI, same-season and 12/10 specs. Not a test.
6. **Placebo (validity):** 200 sets of fake "changes" at 1985-2004 no-change positions with |k' - k| <= 5 and before and
   season points % within .05 of each real change (the 12/10 placebo draw), same-season matching; the late-minus-early
   difference and the late-group gap of each set: mean, 2.5-97.5% range, share of sets at or above the real difference.
   If the placebo difference's mean is off 0 by more than half the real CI's half-width, it is said plainly.

## Wording rules
- No betting framing (no odds, lines, picks, "value", "edge"). Never "AI".
- Not causal: teams choose when to fire, changes come with other moves (trades, call-ups, goalies, injuries), and late
  windows include the deadline and the playoff race. A PASS says "late changes were followed by a bigger gap over matched
  teams than early ones, in seasons the lead was not found in", not "firing late works".
- REPORT.md: headline says PASS / PARTIAL / FAIL against this rule, then plain-English numbers with n and CIs.
