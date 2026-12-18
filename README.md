# Sports projections research

Author: Reuben Ortiz

Public sports-analytics research on player projections, written up with the code, the pre-registered rules and the
audit notes behind every number. The central question in most studies: **can a modern model beat Marcel**, the
deliberately simple projection system (three seasons of weighted history, regressed toward the league average, plus an
age adjustment), and if so by how much, for which players, and is the gain skill or just a shift in the league level?
Failures and nulls are reported as plainly as wins.

> **How this was built.** I chose the questions, the methods to test, the pass/fail rules and what each result means;
> the code and the computation were written with Claude (Anthropic) as a coding and analysis partner, under my direction.
> The independent audits in step 4 are also run by a fresh Claude session that sees only the study folder, not the
> original reasoning. Commits where Claude wrote the code carry a `Co-Authored-By: Claude` line.

Data is public (NHL web and stats APIs, MLB Stats API, Baseball Savant; for soccer, API-Football, football-data.co.uk
results files and the American Soccer Analysis API; ESPN's public injury lists and box scores for the NHL report's
injury section and a soccer data cross-check). Raw API responses are never checked in: the repository holds results
tables and a few derived study tables (season-level aggregates); the fetchers below rebuild everything.

## How the studies are run

1. **Preregistration.** Each study starts with `PREREG.md`: the question, the candidate ideas, the data, the tuning
   seasons, the single test window, the metrics and the pass rule. The file is hashed (`PREREG.sha256`) before any
   test-season data is read. Anything chosen after the test is labelled exploratory.
2. **Reproduce the baseline exactly** (Marcel, or the existing model) before testing anything new.
3. **Tune on older seasons only; read the test seasons once.** Results are reported pooled and per season, with
   bias-removed gains (how much of a gain is just getting the league level right) and bootstrap intervals. Each
   RESULTS file says what the intervals do not cover (for example season-to-season swings with only three test seasons).
4. **Blind recomputation audit.** A separate reviewer (a fresh Claude session, see above), given only the study folder and the data paths, recomputes the
   headline numbers with its own code, hunts for leakage, and checks the preregistration hash and commit order. Its
   notes are in each study's `audit/` folder or at the end of RESULTS.md, and wording fixes are applied back.

## Studies

Error is RMSE or MAE against Marcel unless noted; "better" means lower error. All intervals are 95%.

| Study | Folder | Result |
|---|---|---|
| NHL Marcel at the season level | `nhl/rnd_marcel_vs_model_20261205` | Marcel beats "last season only" by 7% (shots), 22% (goals) and 12% (points) per game on 2023-26; splitting goals into shots x regressed shooting % ties plain Marcel. (Season-level part only; the game-level part used private code and is not included.) |
| Can NHL season-level projections beat Marcel? | `nhl/rnd_season_improvements_20261205` | Shots/game 6.1% better as measured, about 3.3% once league-level shift is removed; goals/game 4.0% better; points/game 1.3% better but not clearly (interval crosses zero), fails the rule. Hockey's own aging curve and ice time did most of the work. |
| Points: role and teammates | `nhl/rnd_points_role_20261205` | Points can beat Marcel by about 2-2.7%, mostly ice time and aging already found. New role ideas add only 0.25-0.7%; teammate-quality and team-context ideas show no signal. Below the 3-8% yardstick from baseball. |
| Points: real linemates from shift charts | `nhl/rnd_linemates_points_20261205` | Forwards: an on-ice decomposition is 3.5-3.75% better than Marcel and 1.5-1.8% better than the role model; real linemate information is worth only about 0.4-0.6%. A simple linemate multiplier fails. Defensemen: nothing passes. |
| Goalie save-percentage projection | `nhl/rnd_goalie_projection_20261205` | Barely: Marcel is 1.5% better than calling every goalie league average (interval crosses zero). A season is half signal only at about 4,500 shots. Nothing beat Marcel at ranking goalies. |
| Goalie handedness: glove side, catch hand, shooter hand | `nhl/rnd_goalie_handedness_20261205` | No goalie effect: glove and blocker sides allow goals at the same rate vs expected, right-catching goalies match left-catching ones, and a goalie's own weak side is mostly luck. The real finding is about shooters: off-wing shots beat expected goals by about 8%. |
| Goalie height, weight and AHL record | `nhl/rnd_goalie_size_20261205` | Goalies grew from 5'11" (1990-91) to 6'3" (2025-26), but inside today's NHL height barely relates to save % (about +.0003 per inch, interval includes zero) and does not help projection, even for rookies. The AHL prior passes only by lowering every projection. |
| Goalie reflexes, fatigue and team change | `nhl/rnd_goalie_reflex_fatigue_team_20261206` | No lasting goalie trait. An apparent reflex skill was a change in how play-by-play timestamps rebounds; back-to-back goalies were no worse; part of a season's save % is shared with the team (r about 0.13) but adds nothing to projection. Cross-crease rebounds go in 21% of the time vs 12% same-side (2023-26). |
| MLB hitters: Marcel and five ways to beat it | `mlb_projections/rnd_mlb_marcel_statcast_20261205` | Marcel's wOBA error is 29% below "last season". The preregistered combined model beats it by 6.0% [4.0, 8.0], mostly from part-time and fringe hitters; for established regulars the gain is small (-1.7% to -2.9%). Minor-league translation, Statcast xwOBA and fitted aging pass; two ideas fail. |
| MLB pitchers: Marcel and five ways to beat it | `mlb_projections/rnd_mlb_pitcher_marcel_20261205` | Combined model beats Marcel on ERA by 2.0% [1.1, 2.9], carried by projecting from FIP and the Statcast xwOBA gap. K% sticks, HR and BABIP do not. Fitted aging and starter/reliever targets fail. |
| Sprint speed and the wOBA-xwOBA gap | `mlb_projections/rnd_speed_xwoba_gap_20261205` | **Preregistered test fails.** Speed explains about 3% of the gap and the effect is fading (r from about -0.3 in 2015-19 to about -0.06 in 2025-26); adding it changes error by +0.06% [-0.18, +0.29]. |
| Skill vs luck in MLB hitting stats (Rays focus) | `mlb_projections/rays_skill_luck_20261205` | Exploratory, audited. Year-to-year correlations at 300+ PA: K% 0.83, BB% 0.71, xwOBA 0.67, wOBA 0.49, BABIP 0.40. Includes a table of Rays hitters whose wOBA ran furthest from xwOBA. |
| Lightning shooting above/below normal | `mlb_projections/nhl_lightning_shooting_20261205` | Exploration, not audited. Forward shooting % carries over only at r 0.36 (D 0.23); a regression constant of about 300 shots tested best out of sample. |
| Sprint speed fade: why it happened | `mlb_projections/rnd_speed_fade_why_20261208` | Follow-up to the sprint-speed study. The fade is real, not a Savant method change: Savant's xwOBA gives weakly hit balls about the same speed credit in every season 2015-26, and against my own speed-free expected wOBA (launch speed + angle only) fast hitters' edge also halved (slope 6.9 to 3.5 wOBA points per ft/s). About a quarter of the fade is balls the 2015-19 tracking system missed. |
| NHL play by seconds into a shift | `nhl/rnd_nhl_shift_wall_20261209` | 5-on-5 shifts started on the fly, 2017-18 to 2026-27 (about 11,300 games of shift charts). With each player compared to himself that season, forwards' share of expected goals peaks 15-30 s into a shift (54.5%) and slides to 33.0% at 75-90 s (defensemen 55.7% to 21.9%); opponents' expected goals per 60 roughly double. A steady slide, steepest past 45 s, not a wall. Long shifts are often ones a team could not end, so this is descriptive, not proof of fatigue. The shot-level xG table it reads (`data/nhl_shots_xg.pkl`, walk-forward xG) comes from a private pipeline and is not included. |
| NHL play by minutes played in a game | `nhl/rnd_nhl_game_minutes_20261209` | 11,320 games 2017-26, each skater compared with himself. Under the preregistered controls, 5v5 xG share is about flat as minutes pile up (defensemen 52.3% at minutes 5-10, 52.7% at 20-25; forwards 50.7% to 48.2% on a small sample). The audit added a within-period clock control the study lacked: then about a 1-point decline (defensemen) is within what the data allow, and the apparent 'quieter ice late' was the end-of-period clock. No big wall; a small decline not ruled out. |
| NHL career aging curves | `nhl/rnd_nhl_aging_20261209` | Delta method, same player in back-to-back seasons, about 1,000 forwards 2010-26, with and without a correction for players who leave the league. Scoring rate (points/60) peaks at about 23-24 and is 5% below peak by 27-28, then falls about 4-6% a year in the early 30s. Ice time peaks later (about 25-26) and holds longer (exploratory). 5v5 xG share is flat from about 22 to 27. No reliable forward vs defenseman difference. |
| NHL shot speed vs finishing (hockey's exit velocity?) | `nhl/rnd_nhl_shot_speed_20261209` | NHL EDGE shot-speed season summaries 2021-26, 3,186 player-seasons. Harder average shooters score more than expected goals say (+0.75 goals per 100 shots per SD, raw), but most of that is shot type and location mix: +0.2 to +0.4 after controls. The single hardest shot adds nothing (+0.07). Shot speed is stable year to year (about 0.8); finishing above xG is not (0.29). Side finding: the walk-forward xG table over-rates rebounds and rush shots. Unlike baseball's expected stats, hockey xG does not use shot speed. |
| NHL new coach bounce (mid-season coaching changes) | `nhl/rnd_nhl_coach_change_20261210` | 98 mid-season head-coach changes 2005-26, 63 with 20 games on both sides. About two-thirds of the post-firing jump is regression to the mean (matched slumping teams that kept their coach rose too); about +4.5 points % is left over at 20 games, moderate at best. The 10- and 30-game windows include zero, and 5v5 shot share is flat. Descriptive, not causal. |
| NHL aging, part 2: chances for vs against, and linemate quality | `nhl/rnd_nhl_aging_for_against_20261211` | Follow-up to the aging curves from two reader questions, 5-on-5 shifts 2017-26, delta method. From 24 to 30, forwards' points/60 fall about 11.5% among players who stay in the league, while unblocked shot attempts against them stay roughly flat (with leavers counted at replacement level, about 5% worse by 30). Linemates matter within a season (mostly a shared team effect), but adjusting for linemate quality barely moves the age curve (-11.5% to -11.7%) because average linemate quality hardly changes from 24 to 30. Descriptive. |
| NHL late coaching changes: out-of-sample test | `nhl/rnd_nhl_coach_late_20261211` | The coach-bounce study's biggest unplanned split (changes in games 42-62: +11.8 points % beyond matched teams, n 21) tested on 1985-86 to 2003-04, data the first study never used (19,017 games of coach labels, checked against Hockey-Reference). **Preregistered test fails:** late changes -0.85 [-5.4, +3.8] (n 24) vs early +1.69 (n 32). The overall bounce in that era is also small (about +0.6 to +1.5). A lesson in why subgroup leads need new data. |
| NHL aging, part 3: role or skill? | `nhl/rnd_nhl_aging_role_20261211` | Tests the "volume is efficiency" objection: does more or harder ice time explain the per-60 scoring decline? Among forwards who stay in the league, ice time and opponents' ice time barely change from 24 to 30, forwards who keep the same top-6/bottom-6 role still fall 11.0% (all pairs 11.5%), and an ice-time adjustment leaves -11.7%. Preregistered answer: role explains little of the decline. 5v5 points per game fall too (-11.9%). Includes a synthetic check of how selection on the outcome can bias a "same role" comparison. |
| MLB bat speed: does it beat exit velocity for power? | `mlb_projections/rnd_mlb_bat_speed_20261210` | Statcast bat tracking 2023-26. Bat speed repeats year to year at r .93, the steadiest power stat I tested. The preregistered test fails: it does not beat exit velocity for next-year power (a tie). Adding it to exit velocity helps a little (secondary result). Gains in bat speed are only partly kept the next year. |
| Soccer team ratings, Premier League + MLS (two preregistered rounds) | `soccer/rnd_soccer_team_model_20261209` | Elo and Dixon-Coles attack/defence ratings vs a "home side, league average" baseline, walk-forward, test seasons 2016-17 to 2025-26 (Premier League and four other European leagues) and 2019-2026 (MLS). The ratings pass: in the v2 model, win/draw/loss log loss improves by +0.0956 [+0.0828, +0.1082] in the Premier League and +0.0164 [+0.0103, +0.0223] in MLS (MLS is close to the baseline once ratings are in). Projected goals fail both preregistered rules: v1 under-predicted 3+ goal games and spread totals too wide; v2's league scoring level and extra shrinkage fixed most of that, but the Premier League still misses one 3+ goals band (3.4 points vs 3.0 allowed) and MLS scoring rose faster than the model followed, so projected goals are not shown (v2 is a disclosed second look at the same test seasons). Elo vs Dixon-Coles: can't tell; xG vs goal ratings: mostly can't tell. No betting odds are used anywhere (dropped at load, odds endpoints refused). Subfolders: `v1/`, `v2/`, and their blind audits `audit_v1/`, `audit_v2/`. |
| NHL draft: can public stats rebuild the draft order, and do they add to draft slot for careers? | `nhl/rnd_draft_20261217` | Every pick 2005-2026 (NHL draft records and player pages). A stats-only rating (league-adjusted scoring in the draft season and the one before, age, size, tournaments) was frozen on the 2005-2019 classes before any test class was read. **H1 passes:** on the four test drafts (2023-2026) the rating's order matches the real draft order at a mean within-class Spearman of 0.672 (pass line 0.55; a simple points-per-game rule 0.385; rating minus that rule +0.287, CI +0.219 to +0.343). NHL Central Scouting's final lists, made by scouts who watch the games, reach 0.798 (a benchmark, never a model input); stats leave about 48% of the variance in log(pick) unexplained. **H2 is inconclusive:** for forwards in the 2020-2021 classes, stats beyond draft slot for 100+ NHL games in 5 seasons give gamma 0.68 (-0.53 to 1.89), p 0.135 (42 of 256 reached 100 games); defensemen, secondary only, 1.97 (0.50 to 3.44) on 15 events. **Projected slot** (display only): each rated skater's stats order k is placed at the pick where the k-th rated skater of his class was actually taken, and that pick's round is his projected round (2023-2026: 255 of 789 drafted in their projected round, median gap 30 picks). Four EXPLORATORY follow-ups, chosen after the test read and each blind-audited SOUND WITH FIXES: (1) the stats' projected rounds trickle down (round-1 regular rate 7.8x rounds 5-7; teams' actual rounds 14.7x, a random order 1.0x); (2) both stats and Central Scouting drift from the real pick after round 1, Central Scouting closer in every band (mixed, leaning "late rounds are noisy for everyone"); (3) when the stats and the team disagreed on a round, how often the career went the stats' way was not distinguishable from chance by the rule fixed in advance (+1.2 points like for like, CI -0.3 to +2.7); (4) at the same scoring, a round-1 pick played about 30 more NHL games over his first three NHL seasons than a round-3 pick (CI +20 to +38), which can be opportunity or skills points miss. Limits: drafted players only, box-score stats only (no skating, ice time or video), draft slot partly creates its own outcome, H2 rests on two classes. The recon reports and descriptive tables behind the preregistration, with their audits, are in `recon/`. |
| NHL draft, study A: does the first season after the draft add to what is known on draft day? | `nhl/rnd_draft_dplus_20261218` | Forwards drafted 2014-2019 who had played 9 or fewer NHL games the season after their draft (701 players, 123 reached 200 NHL games within seven seasons). Draft-day picture = draft slot, the first study's frozen stats rating, pre-draft scoring and age; then add the first post-draft season's league-adjusted scoring. Preregistered and frozen on the 2005-2013 classes (gain there +0.041 in AUC), run once on 2014-2019. **Inconclusive:** AUC 0.855 to 0.875, gain +0.020 (95% interval -0.018 to +0.047), positive in five of six classes (2018 went the other way); defensemen, secondary, +0.003 (-0.031 to +0.025), also inconclusive. The first study's rating had seen the 2014-2019 classes' pre-draft data; rebuilt from 2005-2013 only: +0.022, same call. Six draft classes are too few to tell either way. Blind preregistration review, blind test audit (independent recomputation) and a blind review of the write-up are in the folder. See `PUBLIC_COPY_NOTE.md` for the path edits made for publication. |
| NHL draft, study 2: where would the stats-only draft rating have placed NHL skaters who were never drafted? | `nhl/rnd_draft_undrafted_20261218` | **Survivors only:** the 459 skaters who reached the NHL without being drafted and were first draft-eligible 2005-2022; undrafted players who never made the NHL are in no NHL source, so this says nothing about undrafted players in general and does not test whether the rating could pick anyone out. Each player's draft-year box score, age and size went through the first study's frozen rating and he was slotted alone into his real draft class. Preregistered, frozen and run once. Of the 442 the rating could score in their first eligible year, 349 fell in the round 5-7 range, 92 in rounds 1-4 and 1 behind every drafted skater (17 could not be scored, mostly no junior stats on their NHL pages). For the 89 scoreable with 200+ NHL games, the median spot was 0.81 of the way down the class (0 = top, 1 = last), against 0.50 for drafted skaters with similar NHL careers taken in rounds 3-7 of their first draft: a gap of +0.32 (95% interval +0.25 to +0.39), between +0.26 and +0.33 under every sensitivity check. On draft-year stats alone, most undrafted NHL regulars rated like late-round picks or later; that is consistent with development after the draft years (median NHL debut age 23.6), but the study does not test why. The named list of the 200+ game players (rank and projected round only) is in `RESULTS.md`. Blind preregistration review, blind run audit (independent recomputation, 0 differences) and a blind review of the write-up are in the folder. See `PUBLIC_COPY_NOTE.md` for the file left out and the path edits. |
| Premier League pre-match scouting reports | `soccer/scouting_reports` | Descriptive, facts only: a two-page report on each club before a fixture (form, selection and shape, ball and chances vs the league, set pieces, discipline, game flow, home/away, players by involvement), every number a fact about this season's league matches with its sample size; no forecasts or win %. Blind audit recomputed the facts from fresh API pulls with its own code: 6,219 of 6,219 checks matched across all 20 clubs, then two re-audits of the fixes (final verdict SHIP). Example: Manchester City v Chelsea, December 12, 2026 (`reports/`). |

Research notes behind this work (a survey of public projection systems and the scouting-report design research) are
available on request.

## Generators

- `nhl/research/` builds rest-of-season NHL skater projections and goalie save-percentage estimates
  (`build_projections.py`, `build_goalies.py`, `inseason.py`).
- `mlb_projections/research/` builds 2027 hitter and pitcher projections and the Rays roster tables.
- `nhl/scouting_reports/` builds a two-page print opponent scouting report from public play-by-play and shift
  charts (`build_report.py --team TBL --opp CBJ --date 2026-12-07 --template P`). A sample output is in `reports/`.
  Rendering uses `render.mjs` and a headless Chrome. Every figure is a fact about this season, not a forecast.
- `soccer/scouting_reports/` builds the Premier League two-page scouting reports (`build_scouting_reports.py --from
  2026-12-12 --to 2026-12-14`; needs an API-Football key in `API_SPORTS_KEY`; about 3
  calls a run). It reuses the NHL report's `render.mjs` and fonts. A sample output is in `reports/`.

## Fetching data

All sources are free and public. Raw data stays out of the repository.

```
export DATA_DIR=~/sql_practice            # where season tables are written/read (default shown)
export REPO_DATA_ROOT=~/sports-projections  # root for play-by-play and shift-chart caches (nhl/cache_*)

python mlb_projections/fetch_data.py            # MLB hitting + Savant expected stats -> $DATA_DIR/mlb
python mlb_projections/fetch_pitching.py        # MLB pitching seasons
python mlb_projections/fetch_sprint_speed.py    # Savant sprint speed
python mlb_projections/fetch_statcast.py 2025-03-27 2025-11-02   # pitch-level Statcast, one gz file per day
python mlb_projections/fetch_nhl.py             # NHL skater and goalie seasons -> $DATA_DIR/nhl
python nhl/scripts/fetch_shiftcharts.py         # NHL shift charts (who was on the ice)
```

For the NHL draft study (`nhl/rnd_draft_20261217`), run from `nhl/rnd_draft_20261217/recon/`:
`python build_dataset.py --last-class 2026` (draft lists and player pages, one request a second, resumable, into `recon/cache/`)
and `python fetch.py 2026` (draft picks and Central Scouting lists into `recon/raw/`). Those are `study.py`'s default paths;
`PE_DRAFT_CACHE` and `PE_DRAFT_RANKINGS` point it elsewhere.

Play-by-play caches used by the NHL studies are fetched by the study folders' own fetch scripts (for example
`nhl/rnd_season_improvements_20261205/fetch_pbp_old.py`). The first run takes a while; the fetchers are polite and
resumable. Studies are run from inside their folder (see the "Reproduce" section of each RESULTS.md).

## Requirements

Python 3.10+; `pip install -r requirements.txt`. Node and a headless Chrome are only needed to render scouting reports.

## Notes on this public copy

- Some scripts import helper modules from a larger private codebase (`sog_features`, `train_nhl_sog_rnd`,
  `predict_nhl_sog`). Those studies' committed tables and write-ups can be read and checked, but the affected steps will
  not rerun from this repository alone.
- Documents refer to "the author" (some study notes say "the owner", meaning the same person). Paths in code are
  relative or set through `DATA_DIR` / `REPO_DATA_ROOT` / `AUDIT_SCRATCH`; a few older scripts still point at the
  author's local research checkout under `~/projects/` and need that path changed to rerun elsewhere.
- Preregistration files are kept byte-identical to their hashes.
- The soccer team-ratings study was two folders and two audit folders in the original research tree; here they sit in
  one folder as `v1/`, `v2/`, `audit_v1/` and `audit_v2/`. Their documents still cite the original folder names.
- NHL draft study: `study.py` differs from the hash in its PREREG table only in the data-path defaults (docstring lines 8-10
  and the `CACHE` / `RANKINGS` lines, which pointed at the author's local checkout); putting those back gives the
  preregistered sha256 (c2e43179...). `draft_lib.py` carries the league-label mapping made at test step 1 (RESULTS s4), so
  its hash differs from the PREREG table by design; with the frozen version, `study.py dev` reproduces all three frozen
  output hashes. The public reference page's builder, its refresh job and its page audits are not included. `recon/` was
  `docs/nhl_draft_research_2026-12-17/` in the original tree; the recon C sample fetcher and the recon D season fetcher
  are not included (C's output is kept as `analysis_output.md`), and `fetch.py` waits one second between requests here.
- API keys are read from the environment only (`API_SPORTS_KEY`); nothing is stored in the repository.

## License

Code and write-ups: MIT, see `LICENSE`. The fonts in `nhl/scouting_reports/fonts/` (IBM Plex Sans, Source Serif 4)
are under the SIL Open Font License 1.1. Data belongs to its providers above and is used under their terms.
