# Blind audit: soccer team ratings + match projections (study `research/rnd_soccer_team_model_20261209`, 2026-12-09)

Auditor: fresh agent. Inputs: the study's raw cached files (football-data CSVs, ASA JSON, ESPN JSON), PREREG.md, RESULTS.md,
DATA_CHECK_PLAYERS.md, code, out/. I rebuilt the match table, the walk-forward models and every headline metric with my own code
(`a_*.py` here; outputs in `out/`). Caveat on independence: I read their `models.py` before writing mine, so the model
specification and tie rules are shared; what is independent is the data build, the implementation (own analytic gradient,
checked numerically), the leak test on real data, the tuning replication and all diagnostics. Their files were not edited.

## VERDICT: SOUND WITH FIXES

The numbers reproduce, nothing leaks, the preregistration is honest, and the "FAIL for every model" verdict is correct. Fixes
are needed to the interpretation and to what a page may show (section 5). Nothing in the headline results has to change.

## 1. Their numbers next to mine (test seasons, same tuned values, my code)

| League | n | LL base a (theirs / mine) | Elo b | Dixon-Coles c | c gain vs a, mine [95% CI] | 3+ goals pred c / obs (theirs) | mine |
|---|---|---|---|---|---|---|---|
| EPL | 3,800 | 1.0654 / 1.0654 | 0.9723 / 0.9723 | 0.9697 / 0.9697 | +0.0957 [+0.0830, +0.1086] | 52.0 / 54.4 | 52.0 / 54.4 |
| MLS | 3,605 | 1.0578 / 1.0578 | 1.0430 / 1.0430 | 1.0439 / 1.0439 | +0.0138 [+0.0075, +0.0200] | 53.9 / 58.7 | 53.9 / 58.7 |
| La Liga | 3,800 | 1.0672 / 1.0672 | 0.9820 / 0.9820 | 0.9834 / 0.9834 | +0.0838 [+0.0715, +0.0952] | 47.2 / 48.0 | 47.2 / 48.0 |
| Bundesliga | 3,060 | 1.0712 / 1.0712 | 0.9965 / 0.9965 | 0.9981 / 0.9981 | +0.0731 [+0.0595, +0.0868] | 57.2 / 59.8 | 57.2 / 59.8 |
| Serie A | 3,800 | 1.0792 / 1.0792 | 0.9711 / 0.9711 | 0.9693 / 0.9693 | +0.1099 [+0.0980, +0.1218] | 50.8 / 52.6 | 50.8 / 52.6 |
| Ligue 1 | 3,477 | 1.0717 / 1.0717 | 1.0037 / 1.0037 | 1.0046 / 1.0046 | +0.0671 [+0.0555, +0.0788] | 49.3 / 51.8 | 49.3 / 51.8 |

- Match by match, my predictions differ from `cache/preds_test.csv.gz` by a mean of 0.00000 and a maximum of 0.0001 in
  probability (all three models, all six leagues). The table above is therefore identical to four decimals.
- MLS xG model (d): LL 1.0434 (mine) vs 1.0434; goals-vs-xG LL(c)-LL(d) +0.0005 [-0.0040, +0.0049] (identical). MLS Elo vs
  DC -0.0010 [-0.0032, +0.0012]; EPL Elo vs DC +0.0026 [-0.0020, +0.0072]. All "can't tell" readings reproduce.
- Brier, draw rates, band pass/fail flags and the per-league pass/fail table in RESULTS.md all reproduce (`out/metrics.txt`).
  Elo passes EPL, Bundesliga and Ligue 1 and fails MLS, La Liga (bands and draw rule: 0.0246 vs 0.02), Serie A (bands). DC
  fails the 3+ goals rule in all six leagues. The cross-league verdict (FAIL for every model) follows the pass rule.
- Dataset: my rebuild from the raw files equals their `matches.csv.gz` row for row (43,719 rows; same dates, including my
  own UTC-8 date rule for ASA kickoffs). Counts quoted in RESULTS.md (38,023 Europe, 17,937 test, 5,696 MLS, 3,605 MLS test) are right.
  Odds columns are never read (the loader's `usecols` is dates, teams, goals only).

EPL win/draw/loss calibration bands (pooled H+D+A, rule band-by-band, n>=100), mine:

- Elo b: 0.0-0.1 n563 .073/.076; 0.1-0.2 n1943 .155/.170; 0.2-0.3 n4216 .261/.256; 0.3-0.4 n1456 .342/.353; 0.4-0.5 n1103 .448/.451;
  0.5-0.6 n866 .548/.536; 0.6-0.7 n629 .648/.641; 0.7-0.8 n418 .746/.718; 0.8+ n206 .841/.820. All pass.
- DC c: n402 .072/.085; n1681 .159/.144; n4333 .251/.252; n1740 .345/.344; n1272 .450/.457; n905 .546/.527; n613 .648/.679;
  n329 .745/.766; n125 .845/.872. All pass.
- EPL 3+ goals, DC c: predicted 0.364 vs observed 0.437 (30-40% band, n414) and 0.455 vs 0.500 (40-50% band, n1047) fail; draw rate 24.0 vs 23.2 passes.

## 2. No leakage, tuning clean

- **Leak test on real data** (`a_leak.py`, `out/leak_real.txt`): I permuted every result and xG dated on/after 2022-01-15 (EPL) and
  2022-07-09 (MLS) among those rows, then reran Elo, DC and baseline in both my code and the study's own `models.py`
  (imported unchanged). Predictions for all 2,091 (EPL) and 1,368 (MLS) scored matches in earlier weeks are bit-identical in
  every model in both codebases; later predictions changed by up to 0.6. Ratings use only matches dated before the Monday of
  the prediction week; the Elo ordered logit is refit only on earlier pre-match gaps.
- **Tuning only on tuning seasons.** `run.py` `load("tune")` drops every row on/after 2016-07-01 (Europe) and 2019-01-01 (MLS)
  and asserts it. My own tuning replication restricted the same way reproduces their chosen settings, including the tie
  rules: Europe Elo (10, 50, 0.2), Europe DC (365 best, 730 within 0.0005, picked by the stated rule), MLS Elo grid-best (10, 100, 0.4) with
  (10, 50, 0.4) inside the 0.0005 tie, MLS DC (365, 0.2) (`out/tune_replication.txt`).
- The tuned values and the code were committed (1ce959f0, 18:34) before the only real run (ac89cb17, 20:33); `run.py` and `models.py` are
  byte-identical between those commits.

## 3. Preregistration check

| Item | Finding |
|---|---|
| sha256 | `sha256sum PREREG.md` = `2069554b...cd77d`, equals `PREREG.sha256` and RESULTS.md |
| Before any fit | PREREG.md + .sha256 committed in 0c8f3a98 (18:24); first code and first fit in 1ce959f0 (18:34). PREREG.md has no later commit. |
| Understat attempts | 3 attempts logged 23:28, 00:29, 01:30 UTC, >= 1 h apart as preregistered; model (d) MLS-only follows the stated fallback |
| Replaced recovery check | The preregistered single-seed check (i) failed (att 0.763, def 0.823, gamma 0.166, rho -0.200 at its bound). It was replaced by a 20-seed gate (i-b) and a 10-season static fit (i-c). Disclosed in RESULTS.md and in the committed `out/synth.txt` (the failing line is still printed), and made in 1ce959f0, two hours **before** the real run (test.txt first appears in ac89cb17). Honest. Caveats: the new gate was designed after seeing the failure (65% of seeds would pass the old rule), and the line "ALL MUST CHECKS: PASS" skips check (i). It is a code sanity gate, not a result gate; my independent implementation matching theirs to 1e-4 is stronger evidence that the fitter is correct. |
| Verdicts follow pass rules | Yes (section 1). Borderline cases: Ligue 1 Elo draw margin 0.0188 (limit 0.02) still passes; La Liga Elo 0.0246 fails. |
| "Page could show" reading | Labelled in RESULTS.md as "a reading of the preregistered parts made after the fact". But that reading breaks PREREG's own wording rule ("only numbers from a model that passed in that league"): in EPL, Elo (b) passed, DC (c) did not, and the proposal pairs EPL attack/defence ratings (only DC produces these) with win/draw/loss %. See section 5. |
| Elo tie-break order | Not in PREREG; disclosed. Immaterial (best-3 settings differ by <0.0002 in tuning). |

## 4. Problems hunted

1. **Grid edges (resolved, not a problem).** The study flagged K=10, carry-over 0.4 and half-life 730 as edge picks and said
   outside-grid values were "not explored". I explored them on tuning rows (`out/tune_replication.txt`): Europe Elo K 14 .99309,
   8 .99317, 6 (r .4) .99329 are all worse than K=10 .99291, so K=10 is an interior optimum; DC half-life 1095 (.99326) and prior sd 0.6 (.99364)
   are worse than 730 / 0.4; MLS Elo K 4-8, r 0.6 are flat (within 0.0003). Europe DC half-life 365 was 0.0005 better than the chosen 730
   (rule picked the longer), and 0.001 better on the test seasons: harmless to every conclusion. The totals miss does not
   shrink with any outside-grid setting (3+ bias -0.018 to -0.048 throughout).
2. **Promoted/relegated and expansion clubs: no leak, small residual bias.** Newcomers get the mean of the leavers' ratings
   (bottom three in MLS) from data before the season. First-season newcomers (team-games, expected vs actual points per game, DC c):
   EPL 0.916 vs 0.904; La Liga 1.023 vs 1.050; Serie A 0.905 vs 0.912; Ligue 1 0.986 vs 1.073 (+0.09, 2.1 se); Bundesliga 0.938 vs
   1.062 (+0.12, 2.6 se); MLS 1.169 vs 1.277 (+0.11, 1.1 se, n=213). Newcomers are mildly under-rated outside EPL. Goals scored by newcomers are
   under-projected in all six leagues (0.03-0.13). Small effect, not a validity issue.
3. **MLS.** Per-season gains (c): 2019 +0.021, 2020 +0.015, 2021 +0.025, 2022 +0.001, 2023 +0.005, 2024 +0.006, 2025 +0.023, 2026 +0.016 (matches theirs).
   Season-level t interval (their CI resamples weeks only): +0.0140 [+0.0065, +0.0216], still above 0, 8 of 8 seasons positive;
   Europe 10/10 seasons positive in every league. 2020 (256 non-bubble games, 15-23 games per team, relocated and no-fan home games) behaves like the others.
   Conference membership and travel are not in the cached data, so conference and schedule quirks are untested here and stay a stated limit.
   Home goals per game by season 1.64-1.84 and away 1.07-1.41 swing a lot; the 365-day half-life plus level bias (below) is the main weakness.
4. **Totals miss: real, not a scoring bug.** My independent grid sum and a plain Poisson sum at the same projected means give the same
   P(3+) as theirs (EPL 0.5196, MLS 0.5394). The miss is negative in 9/10 EPL, 8/8 MLS, 9/10 Bundesliga seasons. Two causes, one the study missed:
   - **No unpenalised league-scoring level.** The ridge prior shrinks every defence rating toward 0 (exp(0) = 1.0 goals) and nothing else
     carries the league level, so scoring is pulled toward 1.0 per side. MLS away goals project at 1.128 vs 1.265 actual.
     The study's explanation (a 1-3 year window lags rising scoring) cannot be the main cause: the baseline uses the same window and misses far less
     (MLS 2.951 vs actual 2.986; DC 2.849). Post-hoc fix, same tuned values (`out/centre_exploratory.txt`, exploratory only): defence prior mean = log league away rate
     lifts MLS projected total 2.849 -> 2.957 (actual 2.986), MLS 3+ bias -0.048 -> -0.023, EPL -0.024 -> -0.017, and MLS gain over baseline +0.0138 -> +0.0163.
   - **Spread too wide** (actual-on-projected slope 0.56-0.77 in every league, MLS 0.63; unchanged by the fix). Fixing the level alone does not pass the totals rule.
5. **Ratings sentence in RESULTS.md is mis-referenced.** `attack_vs_avg_pct` and `concede_vs_avg_pct` are exp(rating)-1 with the reference rating 0. Attack
   is near the league mean (EPL mean +0.09) but the defence mean is +0.13 (MLS +0.15) because the level sits in the defence ratings. "Arsenal concedes
   about 32% less than an average side" is, against the 2025-26 league mean, 41% less; Man City attack "54% more" is 41% more, Arsenal 45% -> 33%
   (`out/ratings_check.txt`). `ratings_latest.csv` also keeps 5 departed EPL clubs. Any page number must be re-expressed against the league mean of current clubs.
6. **Pooled bands hide direction (EPL Elo).** Elo b under-predicts away wins in every band: mean away 29.5% predicted vs 32.1% observed, home 45.9% vs 44.6%,
   away bands 0.447/0.482, 0.547/0.587 (`out/extras.txt`). Each is inside the 3-point tolerance, so it "passes", but the pass is fragile. DC c is balanced overall (home 44.2/44.6, away 31.9/32.1).
7. **ASA vs ESPN player data claim: confirmed, slightly understated.** On all 55 cached ESPN MLS games (all join to a unique ASA game), comparing per-player shot and SOT vectors (name-free) and goals:
   2014 and 2019: 56/56 team-games identical on shots, SOT and goals. 2024: goals identical 54/54; shots differ in 9/54 team-games and SOT in 9/54 (their sums-based count was 7/54 and 8/54, because offsetting
   player errors cancel in a sum). All mismatches are 2024, mostly 1-2 shots. Minutes: 1,045-1,188 per team-game (11 x 95-108). Limits: only two dates per season in three seasons, and ESPN and ASA may share an upstream provider, so agreement is not independent proof. EPL source claims (ESPN no minutes, FPL current season only, Understat down, FBref Opta ended 2026-01) I could not re-verify offline; the
   ESPN EPL shot-sum and football-data gaps are as logged in `out/data_check_players.txt`.
8. **Wording.** No "AI", odds or betting wording in the study text, except DATA_CHECK_PLAYERS.md quoting football-data's terms (fine in research notes, must not be copied onto a page).

## 5. What a public research page could honestly show (research/RULES.md)

Win/draw/loss %: **not allowed.** RULES.md section 1 forbids "model win %" and the owner has ruled it out; RESULTS.md's "home win 48%, draw 26%, away win 26%" example and
calibration-table idea should be dropped. Everything below uses ratings and goals only.

- **Team attack and defence ratings (EPL): yes, as descriptive ratings, after fixes.** Evidence they carry real information: the ratings improve the match-outcome log loss
  in all 10 EPL seasons (+0.096 [0.083, 0.109]; season-level interval +0.073 to +0.119). Conditions: (a) re-express against the current clubs' league mean (item 5);
  (b) state they are shrunk ratings from the last three years of results, with "data through" and sample size; (c) departed clubs excluded; (d) cite the RESULTS.md and this audit.
  By PREREG's own wording rule DC did not pass EPL, so presenting them as **projections** needs either the owner waiving that rule or the v2; as past-results ratings they are descriptive like the scouting reports.
- **Projected goals per team per match (EPL): conditional, not yet.** Team-score projections are reasonably calibrated in quintiles (EPL projected 0.79 / 1.07 / 1.30 / 1.59 / 2.19 vs actual 0.85 / 1.12 / 1.37 / 1.59 / 2.17; slope 0.92;
  MAE 0.923 vs 1.010 baseline; Poisson log-likelihood -1.472 vs -1.540), but low by about 0.06 goals a side, and the matching totals and "3+ goals" numbers fail calibration in every league. A page would have to show only per-team goals with its calibration table and the 0.06 bias, never totals or 3+ %.
  MLS, La Liga, Bundesliga, Serie A, Ligue 1: no (MLS away goals 0.13 low, quintile slope 0.80, gain 1/6 of Europe; others fail bands).
- **MLS ratings:** only with the plain statement that they move match outcomes little (gain 0.014, 1/6 of Europe) and rated as descriptive; no projected goals until the level is fixed.
- **"3+ goals %", draw %, win %: no.**
- **Blockers regardless:** football-data.co.uk terms limit its data to private non-commercial use (needs permission for European ratings on a commercial site); ASA has no published data licence (ask and credit).
  Show only after the study owner decides the v2 below.
- **v2 worth preregistering (cheap):** unpenalised league scoring level (or centred defence prior), a separate shrink for totals (slope 0.6 means the spread of projected totals should be roughly halved), recent-scoring level, re-expressed rating columns, outcome-specific calibration bands (H, D, A separately) instead of pooled, and keep the corrected DC as the single rating method (Elo vs DC cannot be separated in any league).

## Files

`a_data.py` (rebuild from raw), `a_models.py` (my Elo / Dixon-Coles / baseline), `a_run.py` (gradient check + test predictions), `a_metrics.py`, `a_leak.py`, `a_tune.py`, `a_diag.py`, `a_centre.py`, `a_extra.py`,
`a_ratings.py`, `a_players.py`; outputs in `out/`. Paths read the study's cache in the other worktree (`.../agent-ad35db155bc3411f7/research/rnd_soccer_team_model_20261209/cache/`); predictions are written to the session scratchpad, not committed.
