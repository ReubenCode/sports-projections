# NHL "new coach bounce": do teams do better after a mid-season coaching change than regression to the mean predicts? (R&D 2026-12-10)

Research only, descriptive. Pre-registered (`PREREG.md`, sha256 `801648345c4e61f22f147d0dab26b6fc47c408dcd228e1ec9f174f83e39964f6`,
commit 22cabbb0, committed alone after the Step-0 code commit d538f798 and before the one real run). Blind-audited 12/11: SOUND WITH FIXES (see `AUDIT.md`).

## The answer, in plain English
- **Yes, a little, on results; no, on shot share.** Across 63 mid-season head-coach changes (2005-06 .. 2025-26) that had
  20 games on both sides of the change, the teams' points % rose from .426 to .564 over the next 20 games (+13.8 points).
  Matched slumping teams that kept their coach, at the same point of the season with the same records, rose from .427 to
  .518 (+9.1) over the same stretch. **So about two-thirds of the famous "bounce" is regression to the mean, and the part left
  over is +4.7 points of points % (95% CI +1.5 to +7.8), about 1.9 extra standings points per 20 games.**
  **PASS** on the pre-registered rule (CI lower bound above 0).
- **Goal differential** says the same: +0.29 goals per game beyond the control (CI +0.12 to +0.46), about 6 goals over 20 games.
- **5-on-5 shot-attempt share did not move:** -0.1 points beyond the control (CI -1.0 to +0.8, n = 49, 2010-11 on). The extra
  results came with no change in 5v5 shot-attempt share, so they look like more goals per attempt (finishing, goaltending, or
  special teams, which the 5v5 share does not cover), not out-shooting opponents. This data cannot tell
  whether that is a real change (a new system, a goalie change, players back from injury) or luck that happened to turn.
  An exploratory check (after the run) that also matched controls on before-window shot share left the gap in place
  (+4.4 points %, CI +0.4 to +8.4).
- **How sure:** moderate at best; treat it as a likely-positive gap of uncertain size, not a measured number. The result holds for every alternative control (K = 10, same-season only, strict, regression
  baseline: +4.5 to +5.8, all CIs above 0) and the placebo sits at 0. But it is **not robust to the window length**: over 10
  games (n = 83) +2.2 (CI -1.6 to +6.2) and over 30 games (n = 25) +2.4 (CI -2.6 to +6.8), both CIs include 0. With 63
  changes the smallest bounce this test could reliably detect is about 4.5 points, about the size of what it found, so the
  data fit anything from about +1.5 to +8 points of points %; at 10 and 30 games the estimates are about half as large
  (+2 and +2.5) and a gap of zero is not ruled out. Only goal differential stays above 0 at all three window lengths
  (and at N = 10 its lower bound is +0.00).
- **Not causal.** Teams choose when to fire, coaching changes come with other moves (trades, call-ups, goalie changes, injured
  players returning), and the control matches records, not rosters. The fair sentence is "teams that changed coach did a bit
  better over the next 20 games than teams with the same record that did not", not "firing the coach works".

## Primary result (N = 20, K = 5 matched controls, intention-to-treat pool; `out/analyze.txt`)
| Outcome | n | Changing teams: before -> after (change) | Matched controls: before -> after (change) | Beyond the control [95% CI] |
|---|---|---|---|---|
| **Points %** (primary) | 63 | 42.6 -> 56.4 (+13.8) | 42.7 -> 51.8 (+9.1) | **+4.65 [+1.46, +7.81]** |
| Goal differential / game | 63 | -0.68 -> +0.03 (+0.71) | -0.65 -> -0.22 (+0.42) | **+0.29 [+0.12, +0.46]** |
| 5v5 shot-attempt share % | 49 | 49.7 -> 49.5 (-0.3) | 48.6 -> 48.4 (-0.1) | -0.12 [-1.00, +0.76] |

- Match quality: changing teams' before-window points % 42.6 and season-to-date 46.5; controls 42.7 and 46.6 (mean z-distance
  0.05). 6.3% of controls changed coach themselves inside their after window (allowed by design; this pulls the estimate
  slightly toward 0).
- Minimum detectable effect (2.8 x bootstrap SE): points % 4.5, goal differential 0.24, shot share 1.3.
- 35 of the 98 changes were not testable: 19 came before game 20, 12 had fewer than 20 games left, 4 replaced a coach who had
  himself coached fewer than 20 games that season.

## Sensitivities (pre-registered; none replaces the primary)
| Version | Points % | Goal diff / game | Shot share % |
|---|---|---|---|
| Primary | +4.65 [+1.46, +7.81] | +0.29 [+0.12, +0.46] | -0.12 [-1.00, +0.76] |
| K = 10 controls | +5.27 [+2.23, +8.27] | +0.32 [+0.16, +0.48] | +0.12 [-0.81, +1.05] |
| M2: also match on the outcome's before value | +4.65 (same as primary) | +0.32 [+0.16, +0.49] | +0.23 [-0.66, +1.09] |
| Same-season controls only | +5.41 [+2.06, +8.60] | +0.35 [+0.18, +0.51] | -0.10 [-1.06, +0.86] |
| Strict controls (no change in either window) | +4.52 [+1.44, +7.54] | +0.29 [+0.12, +0.46] | -0.15 [-1.05, +0.75] |
| Regression baseline (OLS over all pool positions) | +5.82 [+2.85, +8.74] | +0.34 [+0.21, +0.48] | +0.30 [-0.47, +1.04] |
| Without 2026-27 | identical (no 2026-27 change yet) | | |
| **N = 10** (n = 83 / 64) | **+2.22 [-1.58, +6.16]** | +0.21 [+0.00, +0.42] | +0.46 [-0.45, +1.38] |
| **N = 30** (n = 25 / 19) | **+2.39 [-2.63, +6.79]** | +0.29 [+0.02, +0.53] | -0.18 [-1.64, +1.31] |

Goal differential stays at or above 0 in every version, including N = 10 and N = 30 (lower bounds +0.00 and +0.02); points %
does not clear 0 at N = 10 or N = 30. Shot share never moves.

## Validity checks
- **Placebo** (200 sets of fake "changes" at no-change positions with the same slump): points % mean -0.01 (95% of sets
  -3.6 to +3.9); 1.0% of placebo sets reach the real +4.65. Goal differential: mean +0.01, 0.5% reach +0.29. Shot share: mean
  -0.08, 58% reach the real -0.12. The method shows no gap where there is none.
- **Synthetic check** (`out/synth.txt`, run before the prereg commit): with no true bounce the primary was -0.6, +1.4 and -0.1
  (three seeds, every CI contains 0); with a true +7.4-point bounce it found +4.5 (PASS), i.e. the design understates a real
  bounce when many controls also fire their coach (about 40% in that simulation vs 6% in the real data), and did not invent one.

## When does the gap show? (pre-registered, descriptive)
| After-window games | Points % | Goal diff / game | Shot share % |
|---|---|---|---|
| Games 1-10 after the change | +3.37 [-1.33, +8.08] | +0.23 [-0.01, +0.47] | +0.05 [-0.90, +1.00] |
| Games 11-20 after the change | +5.94 [+1.85, +9.88] | +0.35 [+0.15, +0.55] | -0.29 [-1.48, +0.85] |

No sign of an instant jolt that fades: if anything the gap is larger in games 11-20, but the two CIs overlap heavily.

## Exploratory (post-hoc, not in the prereg; `explore.py`, `out/explore.txt`)
The changing teams had a better before-window shot share than their controls (49.7 vs 48.6) at the same record, i.e. they had
been losing more on finishing/goaltending, which can bounce back on its own. Adding before-window shot share to the match
(2010-11 on, n = 49): points % +4.36 [+0.35, +8.35], goal differential +0.33 [+0.11, +0.54], shot share +0.23 [-0.66, +1.09].
Adding before-window goal differential as well: +4.95 [+1.29, +8.59], +0.33 [+0.15, +0.51], +0.28 [-0.56, +1.06]. The gap does
not come from the controls being worse shot-share teams.

## Descriptive extras (all 98 changes)
**How many and when.** 98 mid-season changes in 21 seasons, about 4-5 a season (0 in 2017-18, 1 in 2022-23, 9 in 2011-12; none
so far in 2026-27 through Dec. 9). The outgoing coach's last game: median game 31 (quartiles 21-47); games 1-20: 23, 21-41: 43,
42-61: 22, 62+: 10. By month: Oct. 6, **Nov. 25, Dec. 25**, Jan. 13, Feb. 17, Mar. 10, Apr. 2; half of all changes come in
November and December.

**Record at firing.** Season points % median .475 (IQR .375-.527); last 10 games median .350; season goal differential median
-0.44 a game; league rank by points % median 25th; 42 of 98 were in the bottom five on that date, 11 were in the top half, and
42 had a points % of .500 or better (overtime-loss points included). The trigger is usually a recent slide (last-10 .350)
more than a bad season overall.

**Interim vs permanent (proxy: did the new coach run the next season's opener?).** Kept 58, not kept 35, replaced again the
same season 5.

**First-time vs experienced (any NHL head-coach game since 1985-86).** Experienced 56, first-time 42.

**Subgroups of the 63 tested changes** (descriptive, bootstrap B = 2,000, 6 subgroups x 3 outcomes with no multiplicity
correction; shot share in `out/analyze.txt`, no subgroup moves it):
| Subgroup | n | Points % beyond control | Goal diff / game |
|---|---|---|---|
| New coach kept into next season | 38 | +8.57 [+5.04, +12.22] | +0.44 [+0.24, +0.67] |
| Not kept / replaced again | 25 | -1.30 [-6.00, +3.50] | +0.06 [-0.21, +0.32] |
| Experienced new coach | 37 | +3.82 [-0.33, +7.72] | +0.26 [+0.04, +0.48] |
| First-time new coach | 26 | +5.83 [+0.96, +10.77] | +0.33 [+0.07, +0.61] |
| Change in games 20-41 | 42 | +1.06 [-2.76, +4.91] | +0.08 [-0.11, +0.27] |
| Change in games 42-62 | 21 | +11.83 [+7.40, +15.91] | +0.71 [+0.45, +0.95] |

How to read them:
- **Kept vs not kept is circular:** a team keeps the new coach partly BECAUSE results improved, so this split is selected on
  the outcome. It does not show that "permanent" hires do better.
- Experienced vs first-time: the CIs overlap almost completely; no difference shown.
- Later changes (games 42-62) show a much bigger gap than earlier ones (games 20-41). It is the largest split, but it is one of
  18 subgroup numbers with no correction, n = 21, and its after window runs into the last quarter of the season (schedules,
  playoff races and sellers change then). A lead for a future pre-registered test, not a finding.

## Data and how the changes were verified (Step 0, `out/build.txt`, `out/changes.csv`)
- Coach per game: `api-web.nhle.com/v1/gamecenter/{id}/right-rail` `gameInfo.*.headCoach`, all 25,800 regular-season games
  2005-06 .. 2026-27 (through 2026-12-09), plus 1985-86 .. 2003-04 by bisection for coaching history. Coach missing on 2
  team-games. The field is the **official** head coach: Winnipeg 2023-24 lists Bowness through his 18-game leave, and no
  COVID-protocol absences appear; the one fill-in in the data (Al Arbour's one game for NYI, 2007-08) was dropped by rule.
- Checked against Wikipedia's season "Coaching changes" lists: 2008-09 7/7, 2015-16 3/3, 2018-19 7/7, 2021-22 7/7, 2023-24 7/7
  (Bowness leave correctly not a change); 2011-12 the data has 9 vs 6 listed, and the 3 extra are real (CAR Maurice -> Muller,
  CBJ Arniel -> Richards, LAK interim Stevens -> Sutter). The outgoing coach's last game is 0-3 days before each announced date
  (checked 2015-16, 2018-19, 2021-22, 2023-24). The 2025-26 Vegas (Cassidy -> Tortorella) and Islanders (Roy -> DeBoer) changes
  match news reports found by search; no 2026-27 in-season firing was found.
- Results: NHL stats API `team/summary` (points; goals without shootout goals) and `team/summaryshooting` (5v5 shot attempts,
  2010-11 on). Two events recomputed by hand from the raw team-game table (EDM 2018-19 McLellan -> Hitchcock: points % 47.5 ->
  55.0, shot share 50.17 -> 48.27; NYI 2023-24 Lambert -> Roy: 50.0 -> 57.5, 47.32 -> 49.16) match `out/events.csv`.

## Limits (what this cannot tell)
- **Small n:** 63 changes (49 for shot share). The CI runs from about +1.5 to +8 points of points %; the detectable effect is
  about the size of the estimate. Pooled over 21 seasons; season-to-season differences are not covered by the CI.
- **Window length matters:** 20 games passes, 10 and 30 games do not (points %). Goal differential is positive in all three.
- **Selection, not experiment:** the control matches the record, not the roster, injuries, goalie health, trades or schedule.
  Teams that fire may also make other moves at the same time; the data cannot separate the coach from them.
- **Shot share unchanged:** the gain is in goals per attempt. Whether that is skill (system, goalie, finishing) or luck that
  would have turned anyway cannot be split here (no shot-quality or goalie-level breakdown; our research xG table was
  deliberately not used).
- **"Head coach" = the official one** in the NHL feed, so acting coaches during leaves are not counted as changes.
- **Interim label is a proxy** (who coached the next opener), and that split is outcome-conditioned.
- **First-time label** only sees NHL head coaching since 1985-86; bisection can miss short fill-in stints inside a pre-2005 season.

## Files and reproduction
`fetch.py` (cached fetch, 5 req/s max, `cache/` git-ignored) -> `build.py` (Step 0) -> `synth.py` (synthetic check) ->
`analyze.py` (the one pre-registered run) -> `explore.py` (post-hoc check). Outputs in `out/`: `build.txt`, `changes.csv`,
`coach_history.csv`, `fetch_log.txt`, `synth.txt`, `analyze.txt`, `results.json` (every number above), `events.csv` (one row
per change), `explore.txt`. Order: d538f798 (Step 0 + code) -> 22cabbb0 (PREREG alone) -> the run + this report.
No betting framing; nothing here is a pick or advice. The blind audit is run by the main session.
