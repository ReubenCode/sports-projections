# Soccer team ratings and match projections, Premier League + MLS (R&D 2026-12-09): RESULTS

Research only. Nothing ships. Rules: `PREREG.md` (sha256 `2069554b...`, commit 0c8f3a98, before any code). Code, synthetic
check and tuning: commit 1ce959f0. Understat attempts: dc4b8d1a. One real run: `out/test.txt` (every test number below
comes from it), `out/results.json`, `out/ratings_latest.csv`. Exploratory follow-up: `posthoc.py` -> `out/posthoc.txt`.
Player data: `DATA_CHECK_PLAYERS.md`. **Blind audit 2026-12-09: SOUND WITH FIXES**
(`research/audit_soccer_team_model_20261209/AUDIT.md`): every headline number reproduces; its fixes are to interpretation
and page use (no win/draw/loss %, ratings re-expressed against the current clubs' mean). Those page rules are applied by the
v2 study and the soccer research pages; the sections below are the study as run.

## Short answer for the owner
- **Team ratings clearly beat "home side, league average" for win/draw/loss in all six leagues, MLS included.** Elo and
  Dixon-Coles ratings cut 1X2 log loss by 0.067-0.110 in the five European leagues and by 0.014 in MLS. Every 95%
  interval is above zero.
- **No model passes the preregistered rule.** The rule needed every league's calibration to be within the stated bands,
  and the failures are calibration, not ranking:
  - **Total goals are off.** Dixon-Coles under-predicts games with 3+ goals in every league, by 1-3 points overall in
    Europe and by 5 points in MLS (54% predicted vs 59% observed). Its projected totals are also too spread out: in
    games it expects to be low-scoring, 3+ goals happens about 4-11 points more often than predicted.
  - **Win/draw/loss.** Calibration holds in most probability bands. Each league has 0-3 bands (mostly the 60-85%
    favourites, sometimes the 10-20% underdogs) where the stated % misses by 3-7 points.
- **Elo vs Dixon-Coles: can't tell in any league.** The differences are 0.001-0.003 log loss, and every interval
  includes 0.
- **xG ratings vs goal ratings (MLS only; no European xG history was reachable): can't tell.** LL(goals) - LL(xG) is
  +0.0005 [-0.0040, +0.0049]. The 50/50 goals+xG blend was best on the point estimate, +0.0022 [-0.0001, +0.0044], still
  an interval touching 0. One real difference: the xG ratings were the only MLS models whose win/draw/loss bands all
  passed.
- **MLS is real but small.** Ratings add about one seventh of what they add in Europe (log loss gain 0.014 vs ~0.09). The
  gain is above the preregistered "tiny" line (0.005) in 6 of 8 seasons; it was 0.001 in 2022 and 0.005 in 2023. A page has to say
  that MLS matches are close to "home side, league average" once ratings are in.
- **What a free page could honestly show now:** team attack and defence ratings, plus home win / draw / away win % for
  the Premier League. There, both rating methods passed the win/draw/loss parts of the rule, a reading of the
  preregistered parts made after the fact. **Not yet: projected goals or "3+ goals" %** from this model. MLS ratings
  only with the "small differences" caveat. **Two blockers before any page:** the pass rule failed (a fixed v2 study
  is needed, RULES.md 2), and football-data.co.uk's terms limit its free data to private, non-commercial use.

## Data
- **Europe:** football-data.co.uk season files 2005-06 .. 2025-26, results only (odds columns dropped at load): 38,023
  league matches. Test seasons 2016-17 .. 2025-26: 17,937 matches. The cancelled 2019-20 Ligue 1 (279 matches) is kept.
- **MLS:** ASA public API, regular season only, 2013-2026: 5,696 games (playoffs dropped; 36 neutral-site "MLS is Back"
  games of 2020 dropped). Counts equal football-data's MLS file minus its playoff/bubble games (`out/fetch.txt`). Test
  2019-2026: 3,605 games. Team xG (ASA) for every game.
- **European xG:** Understat showed a maintenance page on all three preregistered attempts (2026-12-09 23:28,
  2026-12-10 00:29 and 01:30 UTC). So, as preregistered, **model (d) was tested on MLS only**. football-data carries xG
  only for the current 2026-27 season (not used).

## Methods in one paragraph
Every model is refit each week on that league's matches from the previous 3 years, dated before the week's Monday, and
predicts that week. The code asserts it, and a redraw test checked it. (a) **Baseline:** the window's shares of home
wins, draws, away wins and 3+ goal games. (b) **Elo** from goals (World Football Elo margin rule), with an ordered logit
turning rating gaps into win/draw/loss. (c) **Dixon-Coles:** each team has an attack and a defence rating; goals are
Poisson with the low-score correction; older matches count less (half-life); ratings are shrunk toward average, and
promoted clubs start at the relegated clubs' average. (d) The same ratings fitted to xG instead of goals; (d2) fitted to
half goals, half xG. Tuning used 2007-08 .. 2015-16 (Europe, pooled) and 2015-2018 (MLS) only. Chosen settings
(`out/tune.txt`):
- Europe: Elo K 10 / HFA 50 / carry-over 0.2; Dixon-Coles half-life 730 days / prior sd 0.4.
- MLS: Elo K 10 / HFA 50 / 0.4; Dixon-Coles half-life 365 / prior sd 0.2.

Test seasons were read once. Intervals are 95% cluster bootstraps over match-weeks (B = 2000).

## Key numbers (test seasons; 1X2 log loss, lower is better)
| League | n | Baseline (a) | Elo (b) | Dixon-Coles (c) | c gain vs a [95% CI] | 1X2 bands b / c | Draw % pred c / obs | 3+ goals % pred c / obs | Verdict b / c |
|---|---|---|---|---|---|---|---|---|---|
| **EPL** | 3,800 | 1.0654 | 0.9723 | **0.9697** | +0.096 [+0.083, +0.109] | ok / ok | 24.0 / 23.2 | 52.0 / 54.4 (FAIL) | **pass** / fail (totals) |
| **MLS** | 3,605 | 1.0578 | 1.0430 | 1.0439 | +0.014 [+0.008, +0.020] | FAIL / FAIL | 25.0 / 25.4 | 53.9 / 58.7 (FAIL) | fail / fail |
| La Liga | 3,800 | 1.0672 | 0.9820 | 0.9834 | +0.084 [+0.072, +0.095] | FAIL / FAIL | 25.5 / 26.2 (Elo 23.8: FAIL) | 47.2 / 48.0 (bands FAIL) | fail / fail |
| Bundesliga | 3,060 | 1.0712 | 0.9965 | 0.9981 | +0.073 [+0.060, +0.087] | ok / FAIL | 24.8 / 24.8 | 57.2 / 59.8 (FAIL) | **pass** / fail |
| Serie A | 3,800 | 1.0792 | 0.9711 | 0.9693 | +0.110 [+0.098, +0.122] | FAIL / ok | 24.9 / 25.5 | 50.8 / 52.6 (bands FAIL) | fail / fail (totals) |
| Ligue 1 | 3,477 | 1.0717 | 1.0037 | 1.0046 | +0.067 [+0.056, +0.079] | ok / FAIL | 25.4 / 25.2 | 49.3 / 51.8 (FAIL) | **pass** / fail |

**MLS xG models:** (d) xG 1.0434, gain +0.014 [+0.010, +0.019], 1X2 bands ok, draw 26.0 / 25.4 ok, 3+ goals 51.5 / 58.7
FAIL. (d2) blend 1.0417, gain +0.016 [+0.011, +0.021], bands ok, draw 25.5 / 25.4, 3+ goals 52.7 / 58.7 FAIL.

**Preregistered verdict: FAIL for every model.**
- (b) Elo passes in EPL, Bundesliga and Ligue 1, and fails in MLS (1X2 bands), La Liga (bands + draw rate 23.8% vs 26.2%)
  and Serie A (70-80% band: 74.4% stated, 69.0% observed).
- (c) Dixon-Coles fails everywhere on 3+ goals calibration, plus some 1X2 bands in MLS, La Liga, Bundesliga and Ligue 1.
- (d) and (d2) are judged in MLS only and fail on 3+ goals.

**Which calibration bands failed** (stated % / observed %, `out/test.txt`):
- MLS 10-20% band: Elo 17.3 / 21.0, Dixon-Coles 17.0 / 20.7. MLS 40-50% band (Elo): 45.5 / 42.2. MLS 60-70% band: Elo 63.5 / 58.1, Dixon-Coles 63.7 / 58.6.
  Both say MLS ratings are a bit overconfident.
- La Liga 60-70%: Elo 64.6 / 60.0, Dixon-Coles 64.4 / 69.8.
- Bundesliga 80%+: Dixon-Coles 85.3 / 78.0.
- Ligue 1 70-80%: Dixon-Coles 74.5 / 68.2.
- Total goals: in the 30-40% and 40-50% bands of "3+ goals" Dixon-Coles is 4-11 points low in every league (EPL 36.4 /
  43.7; MLS 46.6 / 54.3; Bundesliga 36.6 / 47.7).

**Per season (c's gain over the baseline):**
- EPL 0.05-0.14 every season (lowest 2020-21 without crowds: 0.058, and 2022-23: 0.050).
- MLS: 2019 +0.021, 2020 +0.015, 2021 +0.025, 2022 +0.001, 2023 +0.005, 2024 +0.006, 2025 +0.023, 2026 +0.016.
- Elo in MLS 2022: -0.001.

The interval covers week-to-week sampling, not season-to-season swings; MLS swings a lot.

**Projected goals:** mean absolute error per team-score (c vs baseline):
- EPL 0.923 vs 1.010; MLS 0.946 vs 0.971; La Liga 0.864 vs 0.927.
- Bundesliga 0.979 vs 1.056; Serie A 0.887 vs 0.970; Ligue 1 0.908 vs 0.969.

The numbers are better than league average, but see the bias below.

## xG vs goals (MLS)
| Comparison | Mean LL difference [95% CI] | Reading |
|---|---|---|
| goals (c) - xG (d) | +0.0005 [-0.0040, +0.0049] | can't tell |
| goals (c) - blend (d2) | +0.0022 [-0.0001, +0.0044] | can't tell (just touches 0) |
| xG (d) - blend (d2) | +0.0017 [-0.0005, +0.0040] | can't tell |
| Elo (b) - goals DC (c) | -0.0010 [-0.0032, +0.0012] | can't tell |

The xG ratings were not worse at ranking teams and were better calibrated on win/draw/loss (all bands passed). The
synthetic check also shows the expected direction (xG ratings +0.004 better when xG is less noisy by construction).
Eight MLS seasons are not enough to separate them. European xG history (Understat) is the missing test.

## MLS separately: the "can't tell" reading (as preregistered)
- **Do ratings add anything over home field + league average?** Yes, for every model (intervals above 0). The gain is
  0.014-0.016, above the 0.005 "tiny" line. Plain words: about a seventh of the European gain. MLS favourites win less
  often than ratings suggest, consistent with parity (salary cap, roster churn).
- **Which method is best in MLS?** Can't tell (all model-vs-model intervals include 0).
- **Calibration:** goal-based ratings (Elo, Dixon-Coles) were overconfident at both ends. The xG-based ratings were not.
- **Not modeled or tested:** travel, altitude (Colorado, Salt Lake), rest, conference schedule, mid-season breaks.
  MLS home advantage is large in these fits: Dixon-Coles home factor exp(0.36) = 1.43x home goals in 2026, against about
  1.2x in the EPL. Home 1.72 vs away 1.27 goals a game in the test years.

## Exploratory (after the real run; not preregistered): why total goals miss (`out/posthoc.txt`)
- **Projected totals are too spread out.** Regressing actual total goals on Dixon-Coles' projected total gives slopes of
  0.56-0.77 (1.0 = right spread) in every league. Matches it calls high- or low-scoring are closer to average in reality.
  Prior sd 0.4 / 0.2 was tuned on 1X2 log loss only, which barely punishes noise in the "total" direction of the
  ratings. That likely explains the missed low bands.
- **Level a little low:** projected goals per game is 0.03-0.14 below actual: EPL 2.78 vs 2.84, MLS 2.85 vs 2.99 (MLS
  away goals 1.13 vs 1.27), Bundesliga 3.02 vs 3.10. Scoring rose in several recent seasons (EPL 2023-24 3.28, MLS 2024
  3.15 and 2026 3.25), and a 1-3 year weighted window lags. The plain baseline's level was closer (2.95 in MLS).
- A v2 study would preregister: a separate shrinkage for totals (or a total-goals recalibration step fitted on tuning
  seasons) and a faster-moving league scoring level. These are ideas, not results.

## Synthetic check (`out/synth.txt`)
- **Leak check passed.** Redrawing every result and xG from mid-season 4 left all 570 earlier predictions bit-identical
  for every model, and later predictions changed.
- **Walk-forward check passed.** Dixon-Coles beat the baseline (1.043 vs 1.083) and came within 0.018 of the true
  probabilities' log loss. The tuning loader never loads a test row (max dates 2016-05-17 Europe, 2018-10-28 MLS).
- **Deviation: the preregistered single-seed recovery check FAILED.** Seed 7, one season: attack correlation 0.76,
  defence 0.82, home factor 0.166 vs 0.25.
  - Diagnosis: one 380-match season is too noisy for fixed thresholds (home-factor sd 0.055 across seeds).
  - Replacement gate, set before any real run: (i-b) 20 seeds have median correlations 0.89 / 0.90, home factor bias
    +0.013, rho bias -0.024; 65% of seeds would pass the single-seed rule. (i-c) A 10-season static fit recovers
    0.95 / 0.99, home factor 0.250, rho -0.082. Both pass.
- A harness bug in the first synth run (true probabilities not sorted like the matches) was fixed before (i-b) was
  added. The model code was not changed.

## Other deviations and choices to know
- The Elo tie-break order (smaller K first, then carry-over closest to 0.2, then smaller HFA) was not spelled out in
  PREREG. Within 0.0005 of the best, HFA barely matters, because the ordered logit absorbs it.
- **Grid edges:** Elo K = 10 (smallest tried) was best in both groups; MLS carry-over 0.4 (largest); Europe DC half-life
  730 (largest, chosen by the tie rule; 365 was 0.0005 better). Better settings may lie outside the grids. Not explored.
- ASA kickoff times are UTC; games before 08:00 UTC were dated the previous (US) day.
- `out/ratings_latest.csv` is the last refit of the test window (EPL 2026-05-18, MLS 2026-11-02). It includes clubs that
  were still in the 3-year window but had left the league (e.g. 25 EPL rows). It is a sample only, not page data.
- Predictions file (`cache/preds_test.csv.gz`, 2.6 MB) is not committed. `run.py --test` rebuilds it in seconds.

## Limits in plain words
- Calibration was judged on about 3,000-3,800 matches per league. A 3-point band miss is about 2 standard errors in the
  big bands. With 6 leagues x 9 bands x several models, a few misses are expected by chance; the totals miss is not
  chance (every league, same direction).
- No lineups, injuries, transfers, cup or European fixtures. A club's European midweek does not enter any rating.
- Europe xG untested (Understat down). MLS xG is ASA's model; its definition (e.g. penalties) was not audited.
- **Terms:** football-data.co.uk says its free data is "intended for private individuals only, NOT commercial".
  The site this was built for is commercial, so European ratings from this source need the owner to ask permission (or
  use another source) before any public page. ASA (MLS) has no published data licence: ask and credit.

## What a free research page could show (plain language, once a v2 passes)
- **Team ratings:** "Arsenal: scores about 45% more than an average Premier League side and concedes about 32% less"
  (last refit of the test window, `out/ratings_latest.csv`; descriptive, from past matches).
- **Match win/draw/loss %** with the calibration table next to it: "home win 48%, draw 26%, away win 26%". Plus a
  plain note: "when we said 60-70%, it happened about 58-70% of the time, depending on the league and method".
- **Not projected goals or 3+ goals %** until a v2 fixes the totals calibration.
- **MLS:** the same, with the caveat that rating differences move MLS match chances only a little.
- No picks, prices or "value" language; research notice per RULES.md.
