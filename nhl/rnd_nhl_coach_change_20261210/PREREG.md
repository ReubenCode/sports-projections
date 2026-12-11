# Does an NHL team play better after a mid-season coaching change than regression to the mean predicts? ("new coach bounce", R&D 2026-12-10) — pre-registration

Research only, descriptive. No model, rule, page, cron or box change. Owner-approved topic (12/10). Written and committed
(with `PREREG.sha256`) after the Step-0 data check (coach names and game numbers only) and BEFORE `analyze.py` reads any
result (points, goals, shot attempts) of any before/after window. `analyze.py` and `synth.py` exist at commit time; `analyze.py` has been run only on synthetic data.

**What I have seen before writing this.** Step 0 (`build.py`, `out/build.txt`, `out/changes.csv`): the coach of every team-game,
the list of mid-season changes with game numbers and dates, and the public lists used to check it. No standings, records,
goals or shot attempts of the changing teams were looked at (the record at firing is computed by `analyze.py`, after this
commit). General prior knowledge, disclosed: published hockey work (e.g. analytics blogs on "coaching bounces") tends to find
that most of the post-firing improvement is regression to the mean; I have no numbers from this data.

## Question
After a mid-season head-coach change, does the team's performance improve by more than comparable slumping teams that kept
their coach improved over the same stretch of games (the regression-to-the-mean baseline)?

## Data (read only, all cached by `fetch.py`, raw caches git-ignored)
- **Coach per team-game:** `api-web.nhle.com/v1/gamecenter/{gameId}/right-rail` -> `gameInfo.{homeTeam,awayTeam}.headCoach.default`,
  every regular-season game 2005-06 .. 2026-27 (2026-27 = games played through the fetch date, Dec. 2026).
  1985-86 .. 2003-04: each team-season's coaches by bisection on its game list (first game, last game, midpoints of any interval
  whose end coaches differ), used ONLY to label first-time vs experienced new coaches.
- **Results per team-game:** NHL stats API `team/summary?isGame=true`: points (2 win, 1 OT/SO loss, 0 regulation loss), goals
  for and against (shootout goals not included; checked on 3 shootout games 2018-19, both teams show the regulation+OT tie).
- **5-on-5 shot attempts per team-game:** NHL stats API `team/summaryshooting?isGame=true` `satFor` / `satAgainst` (5-on-5 shot
  attempts: goals + shots on goal + missed + blocked). Available with game ids from **2010-11** only (2009-10 rows have no game
  ids, earlier seasons are zeros), so the shot-share outcome covers 2010-11 .. 2026-27; points % and goal differential cover
  2005-06 .. 2026-27. Our research xG table is NOT used (it over-rates rebounds and rush shots and is not recalibrated).
- Regular season only. 2012-13 (48 games), 2019-20 (stopped at 68-71) and 2020-21 (56) are kept; the windows below simply need
  enough games.

## Step 0 results (data check, done before this prereg; names and game numbers only)
- **Coverage:** right-rail carries `headCoach` for every sampled season back to 1985-86 (one game per season checked 1985-2023).
  Study seasons 2005-06 .. 2026-27: 25,800 games fetched, coach missing on 2 team-games (TBL 2012-13 games 32-33, the first two
  after Boucher's firing). 2026-27 = 498 games through 2026-12-09.
- **What the field is:** the OFFICIAL head coach, not whoever stood behind the bench: Winnipeg 2023-24 lists Rick Bowness for all
  18 games of his medical leave (Scott Arniel was acting coach), and no 2020-22 COVID-protocol absences show up. One fill-in in
  the whole span (NYI 2007-08: Al Arbour's one-game return, game 10), dropped by the rule below.
- **Changes found:** 98 mid-season changes, 2005-06 .. 2025-26 (none in 2026-27 through Dec. 9; a web search found no 2026-27
  in-season firing either). No spelling variants of one person (236 normalized names 1985-2027, 139 of them 2005-06 .. 2026-27; the 9
  near-matches were checked by hand and are different people: Bob/Bryan Murray, Brent/Brian Sutter, Darryl/Duane Sutter,
  Dave/Derek King, Don/Tony Granato, Eddie/Mike Johnston, Rick Dudley/Rick Ley, Rick/Ron Wilson, Ted/Travis Green), so the
  alias table is empty. GMs who went behind
  the bench (Lamoriello, Gainey, Waddell, Bryan Murray, MacTavish, Bob Murray) count as changes; NJD 2014-15 lists
  "Scott Stevens/Adam Oates" (co-coaches) as one name.
- **Checked against public lists** (Wikipedia season pages, "Coaching changes"): 2008-09 7 of 7 (Lemaire's April 11 resignation
  was after the season), 2015-16 3 of 3, 2018-19 7 of 7, 2021-22 7 of 7, 2023-24 7 of 7 (+ the Bowness leave, correctly not a
  change); 2011-12: the data has 9, the page's list 6; the 3 extra are real (CAR Maurice -> Muller, CBJ Arniel -> Richards, LAK
  interim Stevens -> Sutter). Every date lines up: the outgoing coach's last game is 0-3 days before the announced date (checked for 2015-16, 2018-19,
  2021-22, 2023-24).
- **Expected n:** 63 changes meet the N = 20 window rules (49 in 2010-11+ for shot share); N = 10: 83 (64); N = 30: 25 (19). With
  ~60 changes the minimum detectable bounce in points % will be roughly 4-5 points (from the synthetic runs' SE scaled to n);
  smaller real effects cannot be told from zero.

## Changes (from Step 0, fixed now)
- A team-season's games in date order; coach names normalized (accents, case, punctuation, spaces; plus the alias table in
  `build.py` for spellings of the same person). A **candidate change** = the last game of each listed coach that is not the
  team's last game of the season; the outgoing coach is that coach, the new coach is the next game's listed coach.
- **Fill-ins are not changes:** if the outgoing coach's games lie strictly inside another coach's span that season (the regular
  coach came back: illness, suspension, COVID protocol, family leave), it is dropped. By construction the outgoing coach of a
  kept change never coaches that team again that season, so interim-to-permanent relabels of the same person (same name) are
  never changes.
- Successive changes (A -> interim B -> C) are separate changes; each must meet the window rules below on its own.

## Windows and outcomes
- **N = 20 (primary).** Before window = the team's last 20 games up to and including the outgoing coach's last game (game k);
  after window = the team's next 20 games (k+1 .. k+20), starting with the new coach's first game, whoever coaches them.
- A change is **in the test** if k >= 20, the outgoing coach is listed for the whole before window's span (his first game of the
  season <= k-19), the team has >= k+20 games in that season (played so far, for 2026-27), and the new coach's name is not
  missing. Changes that fail are listed in the descriptive tables and counted, not tested.
- **Outcomes** (each over the 20-game window, summed over games):
  1. **points %** = points / (2 x games) — **primary**;
  2. **goal differential per game** (shootout goals excluded) — secondary;
  3. **5-on-5 shot-attempt share** = satFor / (satFor + satAgainst), 2010-11 on, window must have shot attempts for every game —
     secondary.
- Change for a team = after - before.

## The control: slumping teams that kept their coach (regression-to-the-mean baseline)
- **Pool:** every team position "after game k'" (any team-season 2005-06 .. 2026-27, 20 <= k' <= games - 20) where one coach
  (same normalized name, none missing) is listed for games k'-19 .. k'+1, i.e. the team did NOT change coach at that point.
  Later changes inside its after window are allowed (intention-to-treat; see the strict sensitivity). The changing team's own
  team-season is never its control.
- **Matching (M1):** for each change at game k, candidates with |k' - k| <= 5; distance = Euclidean on z-scored (before-window
  points %, season-to-date points % through game k), each z-scored by its SD over the whole pool; each team-season contributes at
  most one position (its closest); the **K = 5** nearest team-seasons are the controls. The control's change = the mean of the 5
  controls' (after - before) for the same outcome (controls must have the outcome in both windows; shot share = 2010-11 on).
- **Bounce beyond the control** for a change = its change - its controls' change. **Headline = the mean over changes.**

## Pass rule (fixed now)
- **95% CI:** bootstrap by change (resample changes with replacement, each with its fixed controls), B = 10,000, seed 1, percentile.
- **PASS** = the primary outcome (points %) has a mean bounce beyond the control > 0 with the 95% CI lower bound > 0.
  **FAIL** otherwise. Goal differential and shot share are judged the same way and reported as "also above the control" or not;
  they do not change the PASS/FAIL. No multiplicity correction (3 outcomes, several sensitivities, 6 subgroups); a lone
  sensitivity or subgroup that crosses 0 is weak evidence and said so.
- Also reported: the raw change of the changing teams, the controls' change, match quality (mean before and season points % of
  changes vs controls), the share of controls that changed coach inside their after window, and the minimum detectable effect (2.8 x bootstrap SE, i.e. ~80% power at 5% two-sided).

## Sensitivities (all reported; none replaces the primary)
1. K = 10 controls.
2. M2: also match on the before-window value of the outcome itself (goal differential, shot share).
3. Same-season controls only.
4. Strict controls: same coach listed through the whole after window too (removes teams that fired their coach a few games later;
   this pool is biased the other way: it keeps teams whose slump ended, so it understates the bounce).
5. Regression baseline: OLS over every pool position, change ~ before value of the outcome + before points % + season points %
   + game number; bounce = actual change - predicted change; same bootstrap.
6. Without 2026-27 (season in progress).
7. N = 10 and N = 30 (re-qualifying changes and pool with the same rules).

## Validity checks
- **Synthetic check (run before the real run, `synth.py`, printout `out/synth.txt`):** 20 simulated seasons x 30 teams, team
  strength = season level + a slow random walk (form swings that partly persist), coaches fired on an observed slump (last-20
  points % < .420, 6% a game, games 20-62). Null world (no bounce; seeds 7, 8, 9): the primary's 95% CI must contain 0 in each
  seed. Real world (+0.35 log-odds after the change; seed 7): the primary must PASS; its estimate is compared with the simulated
  true gain. Must-checks; if one fails the code is fixed and rerun before the real run, and the failure is reported.
  Known direction of bias, stated now: under a real bounce the primary UNDERSTATES it (some intention-to-treat controls fire
  their coach inside their after window and get the bounce too); the strict pool is biased low under no bounce (it drops teams
  whose slump continued long enough to get a firing). Neither inflates a bounce that is not there.
  (A first synthetic run, before this prereg was committed, showed a placebo drawn from the strict pool is biased upward under no
  bounce, +3 points %, because it conditions on the team not being fired later; the placebo below therefore uses the primary
  pool.)
- **Placebo:** 200 placebo sets: for each change in the test, one random primary-pool position (no coach change at that point)
  with |k' - k| <= 5, before points % within 0.05 and season points % within 0.05 of the change; same matching and estimate.
  Reported: placebo mean, 2.5-97.5% range, and the share of placebo sets at or above the real estimate (an empirical
  one-sided p-value against "a same-slump team that did not change coach at that point"). If the placebo mean is off 0 by more
  than half the real CI's half-width, it is said plainly and the real estimate is also shown minus that offset.

## Descriptive extras (no pass rule)
- When changes happen: per season counts; game-number buckets (1-20, 21-41, 42-61, 62-82); month of the outgoing coach's last game.
- The team's record at firing: season points % and goal differential per game through game k, last-10 points %, league rank by
  points % on that date (all teams' games on or before it).
- **Interim vs permanent (proxy):** "kept" = the new coach coached the team's first game of the next season; "replaced again same
  season"; "not kept"; unknown for 2026-27 and when the team's abbreviation changed (relocation). A proxy: the official
  interim title is not in the data, and some interims were kept, some "permanent" hires were let go after the season.
- **First-time vs experienced:** experienced = the new coach is listed as an NHL head coach in any earlier season since 1985-86
  (or for another team earlier the same season). Coaching before 1985-86 is not seen; fill-in stints inside a pre-2005 season can
  be missed by the bisection.
- Subgroup bounce beyond control (kept vs not, experienced vs first-time, change in games 20-41 vs 42-62), bootstrap CI, B = 2,000,
  descriptive only.
- Persistence: the beyond-control change measured on after-window games 1-10 and 11-20 separately (same 20-game before window).

## Wording rules
- No betting framing (no odds, lines, picks, "value", "edge"). No "AI".
- No causal overclaiming: even a PASS says "teams did better than matched teams that kept their coach", not "firing the coach
  causes"; the change also coincides with other moves (trades, call-ups, goalie changes, injuries healing), and teams choose when
  to fire. Expect a small n (a handful of changes a season); say what the CI cannot rule out.
- REPORT.md: plain-English summary first (the answer, with numbers and n), then tables. The blind audit is run by the main
  session after this branch is pushed.
