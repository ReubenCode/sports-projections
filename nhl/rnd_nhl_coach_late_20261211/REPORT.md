# Do LATE mid-season NHL coaching changes show a bigger gap beyond matched teams? Out-of-sample test, 1985-86 .. 2003-04 (R&D 2026-12-11)

**Verdict against the pre-registered rule: FAIL.** In seasons the lead was not found in, late changes (games 42+) did not
show a bigger gap than early ones; the point estimate goes the other way.

Research only, descriptive. Pre-registered (`PREREG.md`, sha256 `1f8b28a47335f5f4b27f094e28337a52c473d3319964cef39e6e56ada3ddb870`,
commit 4a1cb4a8, committed alone after the Step-0 + code commit 37b47a09 and before the one real run). Blind audit: CONFIRMED
WITH FIXES (`AUDIT.md`; every number reproduced with independent code; fixes were wording only).

## The answer, in plain English
- **The lead.** The 12/10 study (2005-06 .. 2025-26) found, among 18 unplanned subgroup numbers, that teams changing coach in
  games 42-62 did +11.8 points of points % better than matched slumping teams over the next 20 games (n 21), against +1.1 for
  changes in games 20-41 (n 42). Because that split was found by looking around, it needed new data.
- **The new data:** every mid-season head-coach change 1985-86 .. 2003-04 (97 changes; 56 had 20 games on both sides: 32 early,
  24 late), same change rules, same 20-game windows, matched teams that kept their coach.
- **Result (primary, same-season controls):** late changes -0.85 points of points % beyond the controls (95% CI -5.42 to
  +3.79, n 24); early changes +1.69 (CI -2.45 to +5.92, n 32); late minus early -2.54 (CI -8.49 to +3.77). The rule needed
  both the difference and the late group's gap to have CIs above 0; both point estimates are below 0, so it is a FAIL, not a
  PARTIAL. Goal differential agrees: late -0.03 goals a game (CI -0.31 to +0.24), early +0.07 (CI -0.20 to +0.35),
  difference -0.11 (CI -0.48 to +0.29).
- **Same answer with the 12/10 study's own matching** (controls from any 1985-2004 season, the method that produced the lead):
  late -1.25 (CI -5.15 to +2.60), early +3.53 (CI -0.95 to +7.89), difference -4.78 (CI -10.78 to +0.93). Every
  pre-registered version has a late-minus-early difference between -4.8 and -1.2 points.
- **What it means:** the 2005-26 late-change gap did not repeat in 1985-2004. The simplest reading is that the +11.8 was a
  chance high among many splits, possibly helped by something specific to 2005-26 that this data cannot identify. A
  somewhat better result for late changes is not ruled out: this test could only reliably detect a difference of about
  9 points (minimum detectable difference 8.8), and the CI's upper end is +3.8. But the 1985-2004 data give no support to
  the lead, and it should not be quoted as a finding. The two eras' intervals do not overlap (1985-2004 upper end +3.8;
  2005-26 difference +10.8, lower end +4.9), so this is more than sampling noise in one direction; chance in the discovery
  split is the simpler reading, but an era difference cannot be ruled out.
- **The overall bounce was also smaller in 1985-2004:** +0.60 points of points % beyond the controls (CI -2.44 to +3.80,
  n 56) with same-season controls, +1.48 (CI -1.55 to +4.58) with the 12/10 matching, against +4.65 (CI +1.46 to +7.81) in
  2005-26. The changing teams rose from .371 to .465 over the next 20 games (+9.4 points), about what matched teams that
  kept their coach did (+8.8 same-season, +7.9 cross-season): most of the rise is also seen in matched teams that kept their
  coach, so the coach-change gap is small in this era.
- **Not causal, either way.** Teams choose when to fire; changes come with trades, call-ups, goalie changes and injuries
  healing; the controls match records, not rosters.

## Primary result (`out/analyze.txt`, `out/results.json`)
Same-season controls, K = 5, N = 20, 1985-86 .. 2003-04. Bootstrap by change, B = 2,000, seed 1.

| | n | Points % beyond control [95% CI] | Goal diff / game beyond control [95% CI] |
|---|---|---|---|
| Early (change after games 20-41) | 32 | +1.69 [-2.45, +5.92] | +0.07 [-0.20, +0.35] |
| Late (change after game 42+; here 42-62) | 24 | **-0.85 [-5.42, +3.79]** | -0.03 [-0.31, +0.24] |
| **Late minus early** | | **-2.54 [-8.49, +3.77]** | -0.11 [-0.48, +0.29] |

- Pass rule: PASS needs late-minus-early CI lower bound > 0 AND late gap CI lower bound > 0; PARTIAL needs both point
  estimates > 0. Both are below 0: **FAIL**.
- Minimum detectable difference (2.8 x bootstrap SE): 8.8 points of points %, 0.55 goals a game (prereg planning: 8.5-10).
- Raw changes: early changers +11.3 points of points % vs controls +9.6; late changers +6.9 vs controls +7.7.
- **Match quality (a weakness of same-season matching in this era):** with only 20-29 other teams a season at the same game
  number, the same-season controls were not as bad as the changing teams: before-window points % 35.5 vs 38.5 (early) and
  39.2 vs 42.1 (late), mean z-distance about 0.5, against 0.07 for the 12/10 cross-season matching. Teams slumping harder tend
  to bounce more, so this tilts both groups' gaps a little upward, roughly equally; the cross-season version (close match on
  both records) gives the same verdict.

## Pre-registered sensitivities (none changes the verdict)
| Version | Early | Late | Late minus early |
|---|---|---|---|
| Primary (same-season, K = 5) | +1.69 [-2.45, +5.92] | -0.85 [-5.42, +3.79] | -2.54 [-8.49, +3.77] |
| 12/10 primary spec (cross-season pool 1985-2004) | +3.53 [-0.95, +7.89] | -1.25 [-5.15, +2.60] | -4.78 [-10.78, +0.93] |
| Same-season, K = 10 | +1.45 [-2.46, +5.59] | +0.25 [-3.69, +4.23] | -1.20 [-6.81, +4.60] |
| Same-season, strict pool | +0.69 [-3.69, +5.27] | -1.85 [-6.04, +2.67] | -2.54 [-8.52, +3.72] |

Points % beyond control; n 32 early, 24 late in every row.

## Descriptive extras (pre-registered, no pass rule)
**Mechanism caveat (deadline / playoff race).** Late changes whose 20-game after window ended by game 74: -0.44 [-5.25,
+4.41] (n 16); ending at game 75 or later: -1.69 [-10.63, +7.25] (n 8). Neither is above 0, so there is no late effect here
for the deadline or the playoff race to explain; n 8 is too small to say anything about end-of-season windows.

**Era split inside 1985-2004** (OT losses began earning a point in 1999-2000; controls are same-season, so each change is
compared on its own season's scale): 1985-86 .. 1998-99 early +1.72 [-4.19, +8.00] (n 16), late -2.09 [-7.25, +3.60]
(n 16); 1999-00 .. 2003-04 early +1.66 [-3.63, +7.19] (n 16), late +1.63 [-7.19, +9.25] (n 8). Neither era shows late
changes doing clearly better than early ones.

**Discovery data (2005-26) under this test's same-season spec:** late +12.38 [+8.17, +16.38] (n 21), early +1.93 [-2.16,
+6.05] (n 42), difference +10.45 [+4.48, +16.20]; the 12/10 spec reproduces exactly (+11.83 / +1.06, difference +10.77
[+4.92, +16.25]). So the choice of matching does not explain the different answer; the data do.

**Combined 1985-2026, INCLUDING the discovery data (not a test):** same-season: early +1.82 [-0.99, +4.85] (n 74), late
+5.32 [+1.76, +8.90] (n 45), difference +3.50 [-1.06, +8.05]; 12/10 spec: early +2.13, late +4.86 [+1.54, +8.22],
difference +2.73 [-1.80, +7.19]. Even with the discovery seasons in, the difference's CI includes 0, and the pooled number
is pulled up by the data that produced the lead.

**Placebo (validity check).** 200 sets of fake "changes" at 1985-2004 positions where the coach did not change, same game
number and slump, same-season matching: late-minus-early mean +1.77 (95% of sets -5.26 to +9.21); 90% of sets are at or above
the real -2.54. Late-group placebo gap mean +0.04 (-4.58 to +4.88). The placebo drifts +1.8 points above 0 (under half the
real CI's half-width of ~6.1, so below the prereg's threshold, but stated): if anything the method leans slightly toward a
late advantage where none exists. Correcting the real difference for it would make it a little more negative; the verdict
does not change.

## Data and verification (Step 0, `out/build.txt`, `out/changes.csv`, `out/validate_hr.txt`)
- Coach per game: `api-web.nhle.com/v1/gamecenter/{id}/right-rail` `gameInfo.*.headCoach`, all 19,017 regular-season games
  1985-86 .. 2003-04; missing on 0 team-games. In these seasons the field appears to name the coach behind the bench game by
  game (NYR 1986-87 alternates Esposito and Webster during Webster's illness, matching Hockey-Reference's 19 / 18 / 43 games
  split); from 2005 the 12/10 study found it names the official coach. The 12/10 fill-in rule handles this (1 fill-in of 98
  candidates).
- Checked against Hockey-Reference team pages (names + games coached only; 1986-87, 1989-90, 1991-92, 1995-96, 1998-99,
  2000-01, 2002-03): all 39 multi-coach teams match coach order and games coached exactly; single-coach counts match; one
  labelling difference (DET 1998-99 co-coaches: one name in the feed, two on Hockey-Reference, same 5 games).
- Checked against reported dates (English Wikipedia, names and dates only): 8 changes in 4 seasons (1989-90 PIT, WSH; 1995-96
  OTT, DAL; 2000-01 TBL to the month; 2002-03 COL, NYR, CBJ): outgoing coach's last game 0-4 days before each reported date.
- Results per game: NHL stats API `team/summary?isGame=true` (`points`, `goalsFor`, `goalsAgainst`), complete for every
  season 1985-86 .. 2003-04 (full schedules, 2 rows a game, no missing values, points = 2W + T + OTL on every row); seasons
  before 1985-86 were outside the scope. Tie = 1 point; no OT-loss point before 1999-2000; 4-on-4 OT 1999-2004; no shootouts;
  points % = points / (2 x games). Two events recomputed by hand (BUF 1985-86 Schoenfeld -> Bowman: 45.0 -> 52.5, goal diff
  -0.20 -> +0.05; NYR 2002-03 Trottier -> Sather: 45.0 -> 52.5, -0.30 -> +0.35) match `out/events.csv`.
- No 5-on-5 shot attempts before 2009-10, so the 12/10 shot-share outcome is not available here.

## Limits
- Small n, modest power (24 late, 32 early; detectable difference ~9 points). A FAIL means "no support in new data", not
  "proven zero"; the CI allows a late advantage up to about +3.8 points.
- Different era (ties, fewer teams, different trade-deadline habits). A 2005-26-only pattern cannot be ruled out, but the lead
  was one of 18 unplanned splits; chance is the simpler explanation.
- Same-season matching is looser in this era; the closely matched cross-season version agrees.
- Coach field definition differs by era (behind-the-bench pre-2005, official from 2005); only fill-in handling is affected.
- Intention-to-treat on "the coach behind the bench changed": a very short interim stint counts as a change (LAK 1987-88:
  Murphy -> Vachon at game 27, Vachon coached 1 game, then Ftorek), so an after window can contain a second change.
- Selection, not experiment: teams choose when to fire; the control matches records, not rosters, injuries, goalies or schedule.

## Deviations and disclosures
- Primary matching is same-season, not the 12/10 primary (cross-season): decided in the prereg (the brief asked for
  within-season matching so each era's points scale cancels); the 12/10 spec was pre-registered as a sensitivity and agrees.
- `analyze_late.py` was smoke-run once on the discovery data standing in for 1985-2004 (output discarded unread) before the
  prereg commit; disclosed in the prereg. Otherwise one real run, every number above from it.

## Files and reproduction
`fetch_late.py` (reuses the 12/10 fetcher; 5 req/s, 3 threads; `cache/` git-ignored) -> `build_late.py` (Step 0; 12/10
`build.py` imported) -> `validate_hr.py` -> `analyze_late.py --reproduce` -> `analyze_late.py` (the one run; 12/10 `analyze.py`
imported). Outputs in `out/`: `fetch_log.txt`, `build.txt`, `changes.csv`, `coach_history.csv`, `validate_hr.txt`,
`reproduce.txt`, `analyze.txt`, `results.json`, `events.csv`. The discovery team-game table is the 12/10 study's
`cache/team_games.csv.gz`, copied to `cache/discovery/`. No betting framing; nothing here is a pick or advice.
