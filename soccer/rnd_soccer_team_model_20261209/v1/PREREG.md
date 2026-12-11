# Soccer team ratings and match projections: Premier League + MLS (R&D 2026-12-09) — pre-registration

Research only, descriptive. Nothing ships: no page, cron, box or production change. Purpose: decide whether a FREE
/research/soccer section (same format as /research/nhl and /research/mlb: team ratings, match win/draw/loss %, projected
goals; nothing graded, no betting content) can show team-level projections that are honestly better than "home side,
league average". Written and committed with `PREREG.sha256` BEFORE any model code exists and before any model is fitted.

**Prior knowledge, disclosed.**
- The retired soccer product (`mls/scripts/`, crons removed 2026-09-20, 43 graded games) used a Dixon-Coles fit with
  xi = 0.0065 (half-life ~107 days), a sum-to-zero penalty, API-Sports data (paid) and xG joined from API-Sports for 2023+.
  Its numbers are not trusted or reused; only the model form is borrowed. The /learn/dixon-coles-soccer-model article's
  claims (e.g. "beats markets") are not evidence for anything here.
- Data probes on 2026-12-09 (counts and column names only, no outcomes looked at):
  - football-data.co.uk season files (E0, SP1, D1, I1, F1): results + shots + shots on target for 2005-06 .. 2025-26;
    home/away xG columns (HxG, AxG) appear ONLY in the 2026-27 files (current season), not in 2025-26 or earlier.
  - football-data.co.uk `new/USA.csv` (MLS 2012-2026): results + odds only, no shots, no xG; includes playoffs.
  - American Soccer Analysis (ASA) public API (`app.americansocceranalysis.com/api/v1/mls/...`): every MLS game 2013-2026
    with goals, team xG, a `knockout_game` flag (playoffs) and stadium; 2013: 323 regular-season games, 2026: 510.
  - Understat (free xG for the big five, 2014-15+) answered every request on 2026-12-09 with a maintenance page
    ("We will come back soon"), from two different networks. FBref answers with a Cloudflare challenge (403).
  - ESPN's public soccer API has scoreboards, team box scores and player box stats (goals, assists, shots, shots on target,
    starter / sub flags) for eng.1 and usa.1; no xG seen.

## Question
For the Premier League and MLS (and La Liga, Bundesliga, Serie A, Ligue 1 as extra test leagues): do team ratings fitted
walk-forward from past matches give better-calibrated match probabilities (home win / draw / away win), draw rates and
total-goals probabilities than a home-field-adjusted league average? Which rating method is best, and do ratings fitted to
xG beat ratings fitted to goals?

## Data (read only, free, cached locally in `cache/`, git-ignored)
- **Europe** (football-data.co.uk `mmz4281/<season>/<code>.csv`): E0 Premier League, SP1 La Liga, D1 Bundesliga, I1 Serie A,
  F1 Ligue 1; seasons 2005-06 .. 2025-26. Fields used: Date, HomeTeam, AwayTeam, FTHG, FTAG. 2026-27 is NOT used in any fit
  or metric (partial season); its xG columns are described only in DATA_CHECK_PLAYERS.md.
  - Odds columns are never read into any model or metric (they are dropped at load time).
- **Europe xG** (model d only): Understat league pages for the five leagues, seasons 2014-15 .. 2025-26, joined to the
  football-data rows by (league, date +/- 1 day, home team, away team) with a fixed name map. **If Understat is still
  unreachable when `fetch.py` runs (3 attempts, >= 1 hour apart), model (d) is "not tested" for Europe** and the xG question
  is answered from MLS only. If reachable, any league-season with a join rate < 98% is reported; unjoined matches are left out
  of the xG fit only (all models are still scored on every match).
- **MLS** (ASA API `mls/games`, `mls/games/xgoals`, `mls/teams`), seasons 2013 .. 2026, **regular season only**
  (`knockout_game == False`). Goals and xG (team xG, ASA field `home_team_xgoals` / `away_team_xgoals`) from the same source.
  - The 2020 "MLS is Back" games (non-knockout games dated 2020-07-08 .. 2020-08-11, all at one neutral site) are dropped
    from every fit and metric (no home side). Other 2020 games are kept.
  - Cross-check (reported, not a gate): regular-season game counts per season vs football-data `USA.csv`.
- Behind-closed-doors matches (2020-21 in Europe, late 2020 in MLS) are kept: they are a real test of how fast a home
  advantage estimate adapts, and the per-season table will show them.

## Seasons (fixed now)
| | Burn-in (fit only, never scored) | Tuning (hyperparameters chosen here) | **Test (read once)** |
|---|---|---|---|
| Europe, goals models | 2005-06, 2006-07 | 2007-08 .. 2015-16 (9 seasons) | **2016-17 .. 2025-26** (10 seasons) |
| Europe, xG model (d) | 2014-15, 2015-16 (xG burn-in) | none: uses (c)'s tuned values | **2016-17 .. 2025-26** |
| MLS, all models | 2013, 2014 | 2015 .. 2018 (4 seasons) | **2019 .. 2026** (8 seasons) |

Tuning runs read only rows dated before the first test season starts (2016-07-01 Europe, 2019-01-01 MLS); the loader
enforces this cut in tuning mode. The test seasons are scored once, in one run, after the tuned values are committed.

## Walk-forward protocol (all models)
- Refit weekly: for every (league, ISO week with matches), each model is fitted on that league's matches dated strictly
  before the Monday 00:00 of that week, then predicts every match of the week. A match never sees its own result or any
  later result. The code asserts max(train date) < min(predicted date) on every refit.
- Fit window: matches in the 1,095 days before the refit date (all models and the baseline).
- One league at a time (no cross-league data).
- **Newcomers** (a team that played no match in this league in the previous season: promoted clubs in Europe, expansion clubs
  in MLS): the prior for its ratings during its first season = the mean rating of the teams that left the league after the
  previous season (relegated), taken from the first refit of the new season. If no team left (MLS), the mean of the 3 lowest
  teams by overall rating at that refit. Same rule for Elo (rating) and Dixon-Coles (attack and defense separately).

## Models
**(a) Baseline: home-field-adjusted league average.** P(home win), P(draw), P(away win) = the observed shares in the fit
window; P(over 2.5 goals) = observed share in the window; projected goals = mean home goals and mean away goals in the
window. Every match of a league-week gets the same numbers.

**(b) Elo from goals.** World Football Elo form: expected score E = 1 / (1 + 10^(-(R_home + HFA - R_away)/400)); after each
match R += K * G * (S - E) with S = 1 / 0.5 / 0 and goal-margin multiplier G = 1 (margin <= 1), 1.5 (margin 2),
(11 + margin)/8 (margin >= 3). All teams start at 1500 at the first burn-in match; newcomers per the rule above. Between
seasons every rating is pulled toward the league mean by a fraction r. Ratings update match by match, but a week's
predictions use the ratings as of the Monday (same leak rule). 1X2 probabilities: an ordered logit of the outcome on
d = R_home + HFA - R_away (one slope, two cut points), refit at each season's first refit on all matches of the league from the
second burn-in season up to that refit date (pre-match d, as the walk-forward produced it). Elo gives no goal numbers, so it is
not scored on totals or projected goals.
Tuning grid: K in {10, 20, 30, 40}, HFA in {50, 75, 100}, r in {0, 0.2, 0.4} (36 combinations).

**(c) Dixon-Coles attack/defense from goals.** home goals ~ Poisson(lambda = exp(att_home + def_away + gamma)), away goals
~ Poisson(mu = exp(att_away + def_home)), with the Dixon-Coles low-score correction tau(rho) on 0-0, 1-0, 0-1, 1-1.
Weighted log-likelihood, weight = 0.5^(days before the refit date / half-life). Ridge prior: att, def ~ Normal(prior
mean, sigma^2) (prior mean 0 = league average for teams that were in the league last season; the newcomer prior otherwise)
plus a sum-to-zero penalty on att. Maximized with L-BFGS-B (analytic gradient). 1X2, P(over 2.5) and projected goals
from the joint score grid 0..10 x 0..10 (renormalized).
Tuning grid: half-life in {90, 180, 365, 730} days, sigma in {0.1, 0.2, 0.4} (12 combinations).

**(d) Dixon-Coles attack/defense from xG.** Same as (c) but each team's xG replaces its goals in the Poisson
quasi-likelihood (x log lambda - lambda, x = xG, not rounded), without the tau term. Prediction: lambda, mu from the xG fit;
tau uses rho from the same-week (c) goals fit. Hyperparameters = (c)'s tuned values (no separate tuning). Matches without xG
are left out of the xG fit only.

**(d2) secondary, not in the pass rule:** as (d) but x = 0.5 * goals + 0.5 * xG.

Tuning choice: lowest mean 1X2 log loss over the tuning seasons, pooled over the five European leagues (one set for
Europe) and separately for MLS (one set for MLS). Ties within 0.0005: the simpler setting (longer half-life, larger sigma,
smaller K, r = 0.2). The whole tuning table is reported.

## Metrics (test seasons, per league; pooled over test seasons and per season)
- **1X2 log loss** (primary; natural log, mean per match) and 3-outcome Brier score (sum of squared errors).
- **Improvement over baseline**: dLL = LL(a) - LL(model). 95% CI by cluster bootstrap over (league, ISO week) clusters,
  B = 2000, seed 1, percentile. Same for model-vs-model differences (b vs c, c vs d, d vs d2).
- **1X2 calibration by probability band** (H, D and A probabilities pooled): bands [0, .1), [.1, .2), ..., [.7, .8), [.8, 1].
  A band with n >= 100 **passes** if |observed share - mean predicted| <= max(0.03, 2 * sqrt(p(1-p)/n)) with p = mean
  predicted. Bands with n < 100 are shown, not judged.
- **Draw rate calibration**: |mean predicted P(draw) - observed draw share| <= 0.02 (pooled test seasons). Also shown: draw
  share in predicted-draw bands [<.22, .22-.26, .26-.30, >= .30] (not judged).
- **Total goals (a, c, d)**: P(over 2.5) band calibration (same bands and rule as 1X2) and |mean predicted - observed| <=
  0.02; over/under log loss vs baseline with CI (reported).
- **Projected goals** (a, c, d): mean absolute error of projected home and away goals vs actual (reported).

## Pass rule (fixed now)
A model **PASSES** if in **every one of the six test leagues** (EPL, MLS, La Liga, Bundesliga, Serie A, Ligue 1):
1. the 95% CI of dLL vs the baseline is entirely above 0, AND
2. every judged 1X2 band passes, AND
3. the draw-rate rule passes, AND
4. (c, d only) every judged P(over 2.5) band and the over-2.5 mean rule pass.
Per-league results are reported for every model whatever the verdict. Model (d) is judged only in the leagues where it
has xG test data; if that is MLS only, its verdict is stated as "MLS only".

**xG vs goals:** per league, CI of LL(c) - LL(d): above 0 = xG ratings better; below 0 = goals ratings better; otherwise
"can't tell". **Elo vs Dixon-Coles:** same with LL(b) - LL(c).

**What "can't tell" looks like for MLS (stated now).** MLS has fewer seasons (8 test, ~3,900 games), high parity (salary
cap, allocation money, roster churn between seasons), an unbalanced conference schedule, long travel, altitude (Colorado,
Salt Lake) and mid-season breaks. Ratings may carry little signal. For MLS:
- if a model's dLL CI includes 0, the answer is "can't tell whether this model adds anything over the home-field league
  average in MLS" (and the model FAILS the all-league pass rule);
- if dLL is above 0 but its point estimate is under 0.005 (a tiny improvement), it is reported as "small but real" and the
  page copy must say the ratings move match probabilities only a little;
- if model-vs-model CIs include 0, "can't tell which method is better in MLS".
Travel, altitude, rest and conference effects are NOT modeled and NOT tested here (named as limits).

**What a free page could show (decided from the results, wording rule fixed now):** only numbers from a model that passed
in that league; plain language ("home win 48%, draw 26%, away win 26%", "projected goals 1.6 - 1.1", "attack: scores about
20% more than an average team"); calibration table shown next to the numbers; no picks, odds, edges or "value" language.

## Synthetic check (before the one real run; `run.py --synth`, output `out/synth.txt`)
1. **Plant and recover.** A 20-team double round-robin league, 6 seasons, true att/def ~ N(0, 0.3^2) with a slow weekly
   random walk (sd 0.01), gamma = 0.25, rho = -0.08, goals drawn from the true Dixon-Coles distribution, plus xG = true rate
   * Gamma(shape 8, mean 1) noise. MUST: (i) a static fit (no decay, sigma = 10) on one season recovers att and def with
   correlation >= 0.8 and gamma within 0.07; (ii) in walk-forward seasons 3-6, model (c) log loss is lower than baseline (a)
   and within 0.02 of the log loss of the TRUE probabilities. Reported, not required: (d) vs (c) on the same data (xG
   should win because it is less noisy by construction), Elo log loss.
2. **Leak check.** Run the full walk-forward (a, b, c, d) on the synthetic league; then replace every result and xG dated on
   or after a cut date T (mid season 4) with new random draws and rerun. MUST: every prediction for matches in weeks that
   start before T is bit-identical across the two runs (and some later prediction differs, proving the test can fail).
3. The tuning-mode date cut and the max(train date) < min(predict date) assertion are exercised in both runs.
If a MUST check fails, the code is fixed and the synthetic check rerun before the real run; the failure is reported.

## Reporting
RESULTS.md: short answer for the owner; per-league table (LL, Brier, dLL with CI per model, calibration pass/fail, draw
rate, over 2.5); xG vs goals; MLS separately with the "can't tell" reading; per-season dLL; what a free page could honestly
show; limits. DATA_CHECK_PLAYERS.md (no outcome testing): free player-level data for the Premier League and MLS (per-match
shots, shots on target, goals, assists, minutes, lineups; seasons, reliability, terms) and a recommendation for a later
preregistered player-projection study. No "AI", no betting, edge, profit or sportsbook wording. The blind audit is run by
the main session after this branch is pushed.
