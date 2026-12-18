# PREREG (DRAFT, NOT FROZEN; owner choices settled 12/18): NHL draft study A: does scoring in the seasons after the draft predict an NHL career beyond draft slot? (2026-12-18)

**Status: DRAFT, not hashed, not frozen. The owner approved all seven design choices on 12/18; they are written into the
binding text below (section 11).** No D+1/D+2 number has been computed for any test class. Remaining steps before the test:
write `dplus.py`, commit the frozen files, hash (`PREREG.sha256`), commit, and only then run the test once (research/SOPS.md 1).
**[Pre-freeze addition, 12/18]** `dplus.py` is written (step a); the project-audit findings are folded in as section 13
(P1-P7). Next: blind review of this file + `dplus.py` (step b), fixes, then the freeze.

Owner OK 12/18 (study queue item 1, docs/projects/nhl_draft_study.md). Audience: fantasy dynasty/keeper players and people who
follow prospects. A later page could show a per-prospect "development tracker" (his scoring now vs what is typical for his
draft slot); that page is a separate step with its own owner call (section 8). Free research section, analytics only: no
picks, odds or betting wording (research/RULES.md 1). Models are logistic regression and league-equivalency (NHLe)
factors, never "AI".

**Question.** For a drafted skater, does his scoring in the first season after the draft (D+1), and secondarily the second
(D+2), predict whether he becomes an NHL regular, **beyond where he was picked and beyond everything known about him before the
draft** (the frozen stats rating, his draft-season and D-1 scoring, his age)?

Terms: draft year Y. Draft season (D0) = the regular season ending in June of Y (start year Y-1). **D+1** = the season starting
in the autumn after the draft (start year Y). **D+2** = start year Y+1. Example: 2015 draft, D+1 = 2015-16, D+2 = 2016-17.

## 0. What has been seen, and what has not

**Outcomes of classes 2005-2019 have been seen many times, but never against D+1/D+2 scoring.** Listed in full:

| Where | Classes | What was related to the career outcome | D+1/D+2 used? |
|---|---|---|---|
| docs/nhl_draft_research_2026-12-17/e_computed_tables.md, d_rules_outcomes.md | 2005-2019 | slot, draft-season league and PPG, age, height, weight, birth quarter, team; 200+ GP in 7 (gp7) and time to debut | no |
| f_predictors.md / f_predictor_tables.md (train 2005-12, test 2013-19) | 2005-2019 | pre-draft features beyond slot, gp7 | no ("nothing after the draft enters a feature") |
| first study, nhl/rnd_draft_20261217 (PREREG, dev_results, RESULTS, secondary_results) | 2005-2019 dev, 2020-2021 test | pre-draft rating and lean career model; 100+ GP in 5 (y5) and gp7 | no |
| exploratory/trickle_down.md, disagreement_scorecard.md | 2005-2019 (+ 2020-21 preliminary) | stats-projected round vs gp7 / y5 | no |
| exploratory/scouts_vs_stats_by_round.md | 2008-2026 | CS rank vs pick (no career) | no |
| exploratory/icetime_by_round.md | 2005-2019, players who reached the NHL | NHL games / ice time in the first 3 NHL seasons, with **"AHL points per game before the NHL debut"** as a control | **adjacent, see (b)** |
| frozen league factors of the first study (frozen_dev.json) | every season of all 2005-2019 draftees | NHLe network: scoring rates of players who moved between leagues | **adjacent, see (a)** |
| draft page v2 (12/17): career by season on every player page | all classes | each player's D+1/D+2 lines are shown next to his NHL games | **looked at player by player, see (c)** |

Adjacent exposures, stated plainly:
- **(a)** The first study's frozen NHLe factors were fit on every season of every 2005-2019 draftee, including their D+1 and D+2
  seasons and the "this season in league X, next season in the NHL" pairs. That is a per-game scoring-rate equivalence among
  players who moved; it never used games played or any career outcome. **This study does not use those factors.** It refits the
  same network on 2005-2013 draftees only (16,059 pairs), so no season of a 2014-2019 draftee enters any input
  **[pre-freeze addition P1: except through one input, the H1 stats rating in M0, which was built by the first study with
  those factors and with ridge fits that include the 2014-2019 classes' pre-draft data and picks; see section 13]**.
- **(b)** icetime_by_round (exploratory, 12/18) fit NHL games and ice time among players who already reached the NHL, with
  pre-debut AHL scoring as a nuisance control. Its AHL coefficient was not reported in any committed file. It overlaps D+1/D+2
  for some players, but it is conditional on reaching the NHL and its outcome is games after the debut, not becoming a regular.
- **(c)** Anyone browsing the draft page could see individual players' post-draft lines next to their careers (well-known
  late-round hits, for example). No one computed a relation from them. The gap audit of 12/17
  (docs/projects/nhl_draft_gap_audit_2026-12-17.md) lists this question as "never tested"; a search of every recon, dev and
  exploratory file for D+1/D+2 found nothing else.
- **Published work** (c_production_predictors.md, summaries, not verified here): pGPS (Davis) matches players season by season
  at each age, including post-draft seasons; Chatel's projection model weights three seasons of NHLe 60/25/15. So "post-draft
  scoring predicts NHL success" is the published expectation. The open questions here are how much it adds **beyond slot and the
  pre-draft picture**, on our own frozen pipeline, and in what plain units.

**Seen for this study (dev, used freely):** classes 2005-2013 only, in `dev/dev_results.md`, made by `dev_dplus.py` before this
draft was written. Its loader reads the 2014-2019 pick lists only to drop players re-drafted later (1 player; his page was never
opened) and raises on any landing page that is not a 2005-2013 draftee's.

**Not seen (stays unread until this file is frozen):** any D+1/D+2 feature, population count or relation of any 2014-2019
draftee; the same for classes 2022-2023 (forward check, section 5); any D+1/D+2 summary of classes 2014+ at all.

### Test set and why
- **Binding (owner 12/18): dev = classes 2005-2013 (9 classes); test = classes 2014-2019 (6 classes), outcome 200+ NHL GP in 7
  seasons** (2019 window = 2019-20 to 2025-26, complete). **Disclosure, required wherever the result is shown:** the careers of
  the 2014-2019 classes were seen in other studies (table above), but never against post-draft scoring.
- The test classes' gp7 outcome has been seen in other contexts (table above), so this is not a never-seen outcome. It is a
  held-out **relation**: no D+1/D+2 feature of a 2014-2019 draftee has been built, summarised or related to anything, and every
  input of this study (league factors, imputation, models, cut points) comes from 2005-2013 **[P1: except the H1 stats rating
  input, section 13]**. Earlier exposure to who became a
  regular cannot tune features that have never been computed. This is the largest clean sample for the question.
- Rejected: **2020-2021 with 100 in 5**: those outcomes were the first study's H2 test (already read), and D+1 of the 2020 class
  is the COVID 2020-21 season (OHL cancelled, short WHL/QMJHL seasons). Too few, and the feature itself is broken.
- **Binding: secondary forward check on classes 2022 and 2023, 100+ GP in 5** (section 5). Their outcome windows are not complete
  (2022: through 2026-27; 2023: through 2027-28), so this is a never-seen outcome, but it is small (about 125 forwards and
  about 20 forwards reaching 100 games per class), so it cannot carry the call.

## 1. Data (read-only, no network)

- Cache: `~/rnd_data_backup/nhl_draft_20261217/cache` (`$PE_DRAFT_CACHE`): records.nhl.com draft lists
  `records_draft_<Y>.json` and api-web.nhle.com player landing pages `landing/<pid>.json.gz` (every regular season, every
  league; pulled 12/17). No fetch is made by this study **[P3/P5: the read-only path is enforced by `dplus.py`; the forward
  check reads a later pull made by the production refresh, section 13]**.
- Code reused unchanged from the first study (`nhl/rnd_draft_20261217`): `draft_lib.py` (league map incl. the 44 test-time labels,
  season parsing, alias rules), `predictors.py` (NHLe network fit, `nhle()`, pre-draft features), `study.py` helpers
  (`fit_frozen_factors`, `build_features`, `fit_logit`, `logit_apply`). H1 stats rating = `dev/backtest_ratings_2005_2019.csv`
  (leave-one-class-out, pre-draft only, fit target = draft order, never a career).
- This folder: `dev_dplus.py` (dev only, written and run), `dplus.py` (test; written before the freeze, refuses to run unless
  PREREG.md matches PREREG.sha256 and both are committed **[P2: and every frozen code/data file matches too, section 13]**).
  Frozen at the freeze (sha256 table added then):
  `frozen/frozen_dplus.json` (factors, age steps, imputation fits, models S/M0/M1/M2 for F and D and both outcomes, thirds cut
  points), `dev/dev_results.md`, `dev_dplus.py`, `dplus.py`, and the reused files above.

## 2. Common rules

- **Players:** drafted skaters of the class, rated by the first study's rule (production, birth date, listed height and weight)
  and with an H1 rating. A player drafted twice counts once, in his later class. Goalies excluded (as before).
- **Outcome (primary):** 200+ NHL regular-season games in season start years Y..Y+6 (gp7). Secondary: 100+ in Y..Y+4 (y5).
- **Post-draft production (feature):** for season D+1 (and D+2), the games-weighted NHL-equivalent points per game over every
  **non-NHL** domestic league with a factor played that season (CHL, NCAA, USHL, European men's and junior leagues, **AHL, ECHL
  and other minor pro with their own factors**), needing 10+ games in total. NHL rows are never part of a feature. International
  tournaments (WJC etc.) are not counted (as before). Two leagues in one season (e.g. OHL then AHL, SHL loan to Allsvenskan) are
  games-weighted, each with its factor.
- **League factors:** the first study's network method unchanged (forwards, 20+ GP in both leagues, same or consecutive
  seasons, age steps, NHL = 1, small leagues pooled into their family), **refit on every season of 2005-2013 draftees only**.
  Dev values (frozen at the freeze): AHL 0.468, ECHL 0.215, KHL 0.580, SHL 0.503, Liiga 0.392, NCAA 0.243, OHL 0.169, WHL
  0.161, QMJHL 0.139, USHL 0.141.
- **Age adjustment (binding, owner 12/18; both versions reported)** (a 19-year-old in the OHL and a 19-year-old in the SHL; an overager playing D+1 at 20): first the league
  factor converts each league to an NHL equivalent; then the line is expressed as an **"age-18 season"** by dividing by the
  network's own development steps from age 18 to his age (floor of age on Sept 15 of that season): 18 to 19 x1.220, 19 to 20
  x1.148, 20 to 21 x1.118, 21 to 22 x1.066. So two 19-year-olds in different leagues get the same age deflation, and a
  20-year-old is not credited for a year of growth. Within-year age (Sept vs August birthdays) stays in the model as age in
  class; years overage stays as well. Feature = log(1 + 82 x adjusted rate) (same scale as the first study's production).
  The call uses this version. RESULTS also reports the same metrics with no age step (D+1 line = log(1 + 82 x NHLe rate), age
  only through the M0 covariates), labelled secondary. Dev (LOCO, gp7, M1 vs M0): forwards AUC +0.041 with the step, +0.041
  without; defensemen +0.031 / +0.031. In dev the step changes almost nothing, because age in class and years overage already
  sit in M0.
- **No D+1 line** (fewer than 10 games in factored non-NHL leagues: injured, unsigned, unmapped league): the feature is set to
  its dev prediction from draft-season production, D-1 production, age in class and years overage (linear fit, frozen) and a
  flag is added. Dev: 1.2% of forwards, 1.6% of defensemen in the primary population. New league labels at test time: the
  first study's rule (map by name to an existing group or leave unmapped; list in RESULTS before any metric).
  **[Pre-freeze addition, review L2]** A missing **D+2** line is imputed the same way, from the same inputs plus the D+1 line
  (itself imputed if missing), with its own flag; the no-age-step D+1 line is imputed from the D+1 inputs (no flag of its
  own). All three linear fits are frozen in `frozen/frozen_dplus.json` (`impute`).

### Leakage rule (binding, owner 12/18): players already in the NHL in D+1 are set aside
- **Primary population = rated skaters with 9 or fewer NHL regular-season games in D+1.** Everyone else (10+ NHL games in D+1) is
  set aside as a separate group and described separately, never in the test (count and share who became regulars; dev: 31 F, 94%; 11 D, 91%).
- Why this rule:
  1. **D+1 overlaps the outcome window.** A player who spends D+1 in the NHL is already earning the outcome; his non-NHL line
     is missing or tiny, so "missing D+1 scoring" would itself encode the outcome. Leaving those players in would let the
     feature leak. Counting NHL games or NHL scoring as a feature would do the same.
  2. **10 games is a real line, not a tuned one:** it is where an 18-19-year-old's entry-level contract stops sliding, and a CHL
     player can play up to 9 NHL games before being returned. A player at 9 or fewer was, in practice, not kept in the NHL that season. (The slide counts playoff games too;
     this rule uses regular-season games only, the field the player pages carry for every league.)
  3. **The outcome stays the standard gp7**, the same as every slot curve and earlier study. At most 9 of the 200 games can come
     from the feature season.
  4. It matches the reader: a dynasty player looking at a prospect one year after the draft is asking about players who are not
     yet in the NHL.
- Rejected alternatives: counting the outcome from D+3 on (changes the outcome and drops the comparison with every other table);
  adding NHL games at factor 1 (leaks, point 1); conditioning on "not an NHL regular" with a higher bar such as 40 games (lets
  part-time NHL players with thin non-NHL lines into the feature).
- **D+1 is primary and D+2 is secondary (binding, owner 12/18).** No combined D+1 + D+2 model is a primary test.
- **D+2 (secondary):** population = 9 or fewer NHL games in D+1 **and** in D+2 (at most 18 of 200 outcome games overlap). This
  drops players who got 10+ NHL games at 19-20 (dev F: 64 of 1,038), most of whom became regulars, so the D+2 question is
  conditional: "for players still outside the NHL after two seasons".
- **League path is not a model input.** Where a player plays D+1 is partly the NHL team's decision (an AHL assignment is the
  team's view of him) and partly rules: drafted CHL players cannot be sent to the AHL until they are 20 by Dec 31 (one
  19-year-old per club from 2026-27, which no test class is affected by); Europeans and college players are not bound. The
  league factor handles level; the path itself is reported by family as a secondary table only.

## 3. Models (fit on dev 2005-2013, primary population, per position; frozen; never refit on test)

L2 logistic regression, penalty by 5-fold cross-validation, features standardized on dev (the first study's `fit_logit`).
- **S (slot):** log pick + its square.
- **M0 (everything before the draft; binding, owner 12/18: the strict baseline):** S + H1 stats rating (back-test predicted log pick) + draft-season production + D-1
  production + D-1-missing flag + age in class + years overage. This is "beyond where he was picked and beyond the frozen
  pre-draft rating". A weaker baseline (slot + rating only) is not used for any call.
- **M1 (primary):** M0 + D+1 production + no-D+1-line flag.
- **M2 (secondary, D+2 population):** M1 + D+2 production + no-D+2-line flag.

Dev (leave-one-class-out over 2005-2013, class-cluster bootstrap; `dev/dev_results.md`), forwards, gp7: AUC S 0.800, M0 0.811,
M1 0.852. **M1 minus M0: AUC +0.041 (95% CI +0.032 to +0.051), log-loss gain +0.0245 (+0.0078 to +0.0378).** Defensemen: AUC
+0.031 (-0.004 to +0.058), log-loss +0.018 (-0.000 to +0.029). With D+1 in the model the draft-season production coefficient
for forwards drops to about 0 (per SD: D+1 +1.10, draft season -0.00, D-1 +0.10): the newer season carries the information.

## 4. H1 (primary): forwards, D+1, 200+ games in 7 seasons, test classes 2014-2019

- **Metric:** on all test forwards in the primary population, with the frozen M0 and M1 (no refit, no recalibration):
  AUC gain = AUC(M1) - AUC(M0); log-loss gain = log loss(M0) - log loss(M1) (+ = D+1 helps).
- **CI:** class-cluster bootstrap: resample the 6 test classes with replacement, 2,000 times (seed 20261218), recompute both
  gains on the pooled resample; 2.5% and 97.5% quantiles.
- **Call (rule "A + guard": AUC-led, chosen over a log-loss-led rule on dev power; class guard added by the owner 12/18;
  section 6):**
  - **PASS:** all three: (1) the 95% class-cluster CI of the AUC gain is above 0; (2) the log-loss gain is above 0 (point
    estimate); (3) **the AUC gain is above 0 in at least 5 of the 6 test classes taken one at a time** (a class with no regular,
    where AUC is undefined, counts as not above 0).
  - **FAIL:** the upper end of the AUC-gain CI is below **+0.010** (a quarter of the dev gain, +0.041): a dev-sized gain is
    ruled out and at most a trivial one remains.
  - **INCONCLUSIVE:** otherwise (including a CI above 0 with fewer than 5 of 6 classes positive).
  - **[Owner decision D1, 12/18, section 13]** FAIL is checked first: a CI wholly between 0 and +0.010 is FAIL, labelled "real
    but too small to use".
  - **[Owner decision D4, 12/18, section 13]** PASS also needs **(4) the t-interval over the 6 per-class AUC gains (mean +/-
    t(0.975, 5) x SD / sqrt(6)) to have its lower end above 0**.
- **Plain-unit effect (reported with the call, no separate pass line):** "At the same draft slot, a forward in the top third of
  D+1 scoring became a regular X% of the time (slot alone expected A%); one in the bottom third Y% (expected B%)." Thirds =
  thirds of D+1 production **relative to slot** (residual from a dev line of D+1 production on log pick + its square; both the
  line and the two cut points frozen from dev); expected = mean of the frozen S model over the group. Players without a D+1 line
  are left out of the thirds (counted). Dev forwards: top third 22.5% vs 14.3% expected (1.58x); middle 19.0% vs 20.3%;
  bottom 9.6% vs 16.2% (0.60x). Also shown by round group (round 1, round 2, rounds 3-7) with counts.

## 5. Secondary (reported, no call)

- **Defensemen**, same metric and rule (A + guard) (secondary: points are a weaker signal for D and the factors are fit on forwards).
- **100+ GP in 5** for F and D (frozen y5 models from dev).
- M1 vs slot only (S); each test class alone; by D+1 league family (CHL, NCAA, European men's, other; families under 40 players
  pooled); without the age step (section 2, reported alongside the primary version); calibration (observed vs predicted by fifth).
- **D+2:** M2 vs M1 and M2 vs M0 on the D+2 population, same CI. Class 2019's D+2 is 2020-21 (OHL cancelled), so D+2 is also
  reported without class 2019. Class 2018's D+2 (2019-20) ended in March; it counts as normal (10+ games rule).
- **The 10+ NHL GP in D+1 group:** count and share who became regulars, per position.
- **Forward check, classes 2022 and 2023 (never-seen outcome), 100+ GP in 5:** frozen y5 models; read after the 2026-27
  regular season (2022) and after 2027-28 (2023), once each. Same metrics, per class and pooled, labelled "small, secondary".
  `dplus.py` refuses to compute a 2022/2023 outcome before its window closes (date check). Notes: their H1 rating is the
  first study's frozen model (2023 was a first-study H1 test class; pre-draft only); 2022's D-1 is 2020-21 (OHL cancelled), so
  `d1_missing` is common, as in the first study.

## 6. Power (DEV data only)

`dev_dplus.py`, dev classes 2005-2013 only. Expected test n = dev share of the primary population per pick x 1,283 picks in
2014-2019: **forwards about 697 (about 118 regulars at the dev rate of 16.9%), defensemen about 424.** Each simulated test =
6 classes drawn with replacement from the 9 dev classes, leave-one-class-out M0/M1 predictions, inner class-cluster
bootstrap 200, 300 simulated tests. Three scenarios: real dev outcomes resampled; outcomes drawn from M1 (D+1 effect as in
dev); outcomes drawn from M0 (D+1 adds nothing).

PASS / FAIL / inconclusive shares:

| Pos | scenario | **A + guard (binding)** | A (AUC CI, no guard) | L (log-loss CI) | 5+ of 6 classes positive (any call) |
|---|---|---|---|---|---|
| F | real dev outcomes | **0.98 / 0.00 / 0.02** | 0.98 / 0.00 / 0.02 | 0.60 / 0.00 / 0.40 | 1.00 |
| F | effect as in dev (y ~ M1) | **0.76 / 0.00 / 0.24** | 0.84 / 0.00 / 0.16 | 0.88 / 0.00 / 0.12 | 0.80 |
| F | no effect (y ~ M0) | **0.00 / 0.87 / 0.13** | 0.00 / 0.87 / 0.13 | 0.00 / 0.94 / 0.06 | 0.00 |
| D | real dev outcomes | 0.49 / 0.00 / 0.51 | 0.49 / 0.00 / 0.51 | 0.49 / 0.00 / 0.51 | 0.85 |
| D | effect as in dev | 0.40 / 0.01 / 0.59 | 0.53 / 0.01 / 0.46 | 0.57 / 0.00 / 0.43 | 0.47 |
| D | no effect | 0.00 / 0.60 / 0.40 | 0.00 / 0.60 / 0.40 | 0.00 / 0.73 / 0.27 | 0.00 |

The guard is applied in the same simulated tests (same draws and outcomes; the A and L columns are unchanged from the first
run): a PASS under rule A becomes inconclusive when fewer than 5 of the 6 drawn classes show a positive AUC gain.

- Why rule A: log loss also moves with each class's base rate (the 2005 dev class has a positive AUC gain, +0.040, but a
  negative log-loss gain, -0.033), so a log-loss-led CI is often inconclusive even when the ranking gain is real (F: 40%). The
  AUC gain was positive in **all 9 dev classes** for forwards (+0.020 to +0.060). Rule A keeps a log-loss condition (point
  estimate above 0) so a pass cannot come with worse probabilities.
- **What the guard costs and buys.** Resampling real dev outcomes: no cost (forwards 0.98 either way; every dev class had a
  positive gain). With outcomes simulated from M1 (more class-to-class noise than the real dev classes showed), the forward pass
  rate falls from 0.84 to 0.76; under no effect it changes nothing (0.00 passes either way). So the guard does not lower the
  false-pass rate in this simulation (already 0); it protects against a pass carried by one or two classes when the 6-cluster CI
  is too narrow, a risk this simulation cannot show.
- Read: for forwards, if D+1 helps about as much as in dev, the test passes in 76-98% of simulated tests; if it adds nothing, it
  fails about 9 times in 10 and never passes. Defensemen (secondary) are a coin flip between PASS and inconclusive even if the dev effect is
  real (fewer players and regulars; one dev class, 2011, went the other way: AUC -0.100).
- Honest limits of this check: the simulated tests reuse the same 9 dev classes, so class-to-class drift beyond what 2005-2013
  showed (the 2019-20/2020-21 short seasons inside the test windows) is not in it; and with only 6 clusters the percentile CI
  may be somewhat narrow. That is why the class guard is part of the rule. Per-player bootstrap intervals are reported next to
  the call (secondary).
- **[Pre-freeze addition, owner decision D4, 12/18] Boundary scenario and interval coverage** (`checks/boundary_sim_1000.py`,
  output `checks/boundary_sim_1000_output.md`; dev classes only; 1,000 simulated 6-class tests per row, inner bootstrap 200;
  FAIL checked first). The "no effect (y ~ M0)" rows above are not the boundary: with M0 as the truth the frozen M1 only adds
  noise, so its expected gain is clearly negative and "never passes" says little. At the boundary (truth = a mix of the M0 and
  M1 logits with an expected AUC gain of about 0) the rule passes more often. PASS share (standard error), before and after
  condition (4):

  | Pos | scenario | true AUC gain | PASS, A + guard | **PASS, A + guard + t-interval (binding)** | FAIL |
  |---|---|---|---|---|---|
  | F | boundary (false pass) | -0.0007 | 0.049 (0.007) | **0.027 (0.005)** | 0.259 |
  | F | effect as in dev (y ~ M1) | +0.0318 | 0.728 (0.014) | **0.554 (0.016)** | 0.000 |
  | F | real dev outcomes resampled | +0.0410 | 0.985 (0.004) | **0.985 (0.004)** | 0.000 |
  | D | boundary (false pass) | -0.0002 | 0.058 (0.007) | **0.026 (0.005)** | 0.191 |
  | D | effect as in dev (y ~ M1) | +0.0226 | 0.383 (0.015) | **0.208 (0.013)** | 0.010 |
  | D | real dev outcomes resampled | +0.0307 | 0.478 (0.016) | **0.478 (0.016)** | 0.001 |

  Coverage of the true gain: the 95% class-cluster interval covers it in only 78-87% of simulated tests; the t-interval over
  the class gains in 93-96%. So the binding forward rule has a false-pass rate of about 2.7% at zero gain (close to the
  one-sided 2.5%), and passes about 55% of the time if D+1 helps as in the simulated-from-M1 scenario, 99% when the real dev
  outcomes are resampled. The section 6 table above (PASS first, no condition 4) is kept as the record of the draft rule.

## 7. Multiple comparisons

One primary test: H1 (forwards, D+1, gp7, classes 2014-2019). No correction is needed for a single primary. Everything else
(defensemen, y5, D+2, per class, families, sensitivities, the forward check, anything chosen after the test read) is secondary
or exploratory and labelled so. The plain-unit table is a description of the primary result, not a second test.

## 8. Minors rule and the later tracker page

- **Minors rule (owner):** players drafted in 2022-2026 are 18-22 now; anyone under 21 or not yet a pro gets **facts only**: his
  D+1/D+2 league and line, and group numbers for his draft slot ("typical D+1 line for picks 30-60"). No probability or label
  next to a named player under 21. Never "bust", "miss", "flop", "reach", "disappointment" for anyone; "bust" not at all.
- RESULTS.md and any table name players only for completed windows (classes 2014-2019, all 25+ now), in neutral wording
  ("D+1 scoring in the top third for his slot").
- **Development tracker: binding rule (owner 12/18).** The tracker (later, not part of this test) shows **group numbers only**
  (for example "forwards in the top third of D+1 scoring for their slot became regulars X% of the time, n = ..."), with each
  prospect's facts beside them (league, D+1/D+2 line, his slot's typical line). **A probability or % is never shown next to a
  named player under 21**, on the tracker or anywhere else (page, RESULTS, posts). Showing any per-player chance for players 21+
  would need a new owner decision and an amendment. The page is built only after RESULTS + blind audit (if H1 does not pass,
  only as facts plus the reported group numbers, with the call stated). Every number from committed code; data-through date;
  research layout and notice; free.

## 9. Labels

- Everything in `dev/dev_results.md` is dev (2005-2013). The preregistered result is section 4 on classes 2014-2019, read once.
  Any choice made after that read (new splits, new features, other thresholds) is **EXPLORATORY** and labelled so in RESULTS.
- Wording: "projection", "regression", "league-adjusted scoring"; never "AI". No betting language.

## 10. Order at test time, allowed changes

1. (Done 12/18: owner choices written in.) 2. `dplus.py` written: dev mode reproduces `dev/dev_results.md` exactly and
writes `frozen/frozen_dplus.json`; test mode loads 2014-2019 (and nothing later except the forward-check date guard). 3. Commit
code + frozen files + this file; `sha256sum PREREG.md > PREREG.sha256` **[P2: the full command listing every frozen file is in
section 13]**; commit. 4. `dplus.py labels` (new league labels in D+1/D+2
rows of 2014-2019 draftees only, no metric) and the mapping committed **[review L3: labels of international events (World
Championship divisions, Olympic qualifiers, any `-Q` label) stay unmapped; `labels` marks them and `dplus.py` refuses a map
entry for them]**. 5. `dplus.py test` once. 6. RESULTS.md (call first, then
secondary, then exploratory). 7. Blind audit (fresh agent: recompute from the cache, hunt leakage, check hash/commit order).
- Allowed without an amendment: the label mapping in step 4; crash fixes in test-only code that change no definition (diff
  in RESULTS). Anything else before step 5 = dated amendment + re-hash. Anything after step 5 = exploratory.

## 11. Owner choices

Decided by the owner 12/18: all seven design choices of the review draft were approved and are binding in sections 0, 2, 3, 4,
6 and 8 (test set, leakage line, D+1 primary, strict M0, 5-of-6 class guard, tracker rule, age adjustment with both versions).

## 12. Limits (stated now)

- **Outcome needs opportunity.** Draft slot partly creates its own outcome (icetime_by_round: round-1 picks get about 10 more
  NHL games a season at the same scoring). D+1 scoring can also earn opportunity (a big junior season gets a contract and a
  call-up), so a D+1 effect is "predicts", not "causes".
- **Team information inside the feature.** Whether a player is in the AHL, back in junior or in Europe in D+1 is partly the
  team's decision; it is not a model input, but it shapes his league and minutes.
- **Box-score points only:** no ice time, power-play share, shots or xG in junior; defensemen's points say less.
- **Drafted players only;** undrafted free agents who made the NHL are not in any group.
- **Six test classes:** the class-cluster bootstrap has only 6 clusters, so its intervals are coarse; per-player bootstrap
  intervals are reported next to them (secondary).
- **Era:** the test windows hold the 2019-20 and 2020-21 short seasons (classes 2014-2019); dev windows hold the 2012-13 lockout
  season. Both models are hit alike; base-rate shifts show up in log loss more than AUC.
- **Factors** come from drafted forwards who moved between leagues (selection, regression to the mean); D use the same factors.
- Published systems (pGPS, Chatel, Bader) are not reproduced here; this tests our own pipeline only.

## 13. Pre-freeze additions (12/18, from the project audit)

Source: docs/projects/nhl_draft_project_audit_2026-12-18.md (MED 3 and the study A LOWs). These are disclosures and method
text written **before any test-class D+1/D+2 number or outcome was computed**. None changes the owner's seven choices
(section 11). Dev evidence for every number below: `dev/dplus_dev_check.md`, written by `dplus.py dev` (classes 2005-2013 only).

**P1 (audit MED 3): the H1 stats rating in M0 was built with data of the test classes. Disclosed; primary kept; rebuilt
version reported next to the call.**
- What: M0's "H1 stats rating" is the first study's back-test rating (`dev/backtest_ratings_2005_2019.csv`). Each class's
  value comes from a ridge fit on the other 14 classes of 2005-2019 (so the fit for a dev class includes the 2014-2019 classes'
  pre-draft features and draft picks), and its pre-draft production uses the first study's NHLe factors, which were fit on every
  season of 2005-2019 draftees, including the 2014-2019 draftees' D+1/D+2 seasons as mover pairs. The fit target is the draft
  pick; no games played or career outcome entered it. So this is not outcome leakage, but the two sentences in section 0 that
  said no 2014-2019 data enters any input were wrong as written; they now carry a pointer here.
- Decision: **the primary M0 keeps the back-test rating** (the owner's strict M0 names "the frozen stats rating"). Rebuilding
  it was tried in dev: the rating refit on 2005-2013 draftees only (same ridge features and code, the dev-refit factors of
  section 2, leave-one-class-out over the 9 dev classes) correlates 0.979 with the back-test rating (within-class Spearman,
  mean over the dev classes) and gives a forward gp7 AUC gain of +0.0406 (95% class-cluster CI +0.0314 to +0.0510) against
  +0.0410 (+0.0323 to +0.0513) for the back-test rating. That is close but not the same, so switching would change every dev
  number in this file and the power table. The audit's condition for a rebuild ("dev numbers unchanged") is not met.
- **Preregistered secondary (reported in the first paragraph of RESULTS, next to the call):** M0 and M1 with the rebuilt rating
  (`h1_rb`; for the test classes: one ridge fit on all 2005-2013 rated skaters, frozen in `frozen/frozen_dplus.json`
  as `rebuilt_h1`; models `m0_rb` / `m1_rb` fit on dev), same metrics (gains, class-cluster CIs, classes positive) and the
  rule's outcome shown as a descriptive column, for both positions and both outcomes. It does not change the call. If the primary call and the rebuilt-rating version disagree (one PASS, the other
  not), RESULTS says so in its first paragraph.
- The forward check (classes 2022-2023) uses the first study's frozen H1 model (fit on 2005-2019 dev only), applied to their
  pre-draft data: no 2022-2023 data entered it.

**P2 (audit LOW + review M2, L4, L7, L8, L10): the freeze guard hashes code and data, and the test is read once.**
- The freeze record `PREREG.sha256` is written in this folder by exactly this command (step 3), then committed:
  `sha256sum PREREG.md dplus.py dev_dplus.py frozen/frozen_dplus.json dev/dev_results.md dev/dev_frozen_candidates.json
  dev/dplus_dev_check.md DATA_MANIFEST.txt power_order_check.py dev/power_order_check.md ../rnd_draft_20261217/draft_lib.py
  ../rnd_draft_20261217/predictors.py ../rnd_draft_20261217/study.py ../rnd_draft_20261217/dev/backtest_ratings_2005_2019.csv
  ../rnd_draft_20261217/frozen/frozen_dev.json > PREREG.sha256`
- `dplus.py labels`, `test` and `forward` refuse to run (before any player page is opened) unless: the record exists and lists
  every one of those files **exactly once** (a name listed twice is refused, review L7); each file's sha256 now equals the
  record; the modules actually imported (dplus, dev_dplus, draft_lib, predictors, study) are those files; the record and every
  frozen file are committed with no local change; and the 12/17 snapshot still matches `DATA_MANIFEST.txt` (review L4: a
  sha256 over the sorted per-file sha256 list of all 4,773 files, `40fbdb55...`; it equals `cd cache && find . -type f |
  LC_ALL=C sort | xargs sha256sum | sha256sum`; bytes only, nothing parsed). The snapshot was made read-only
  (`chmod -R a-w`) on 12/18. `test` also needs `label_map_dplus.json` and `labels/labels_dplus_raw.md` committed (step 4).
- **Read once (review M2).** `test` refuses if `test/` holds any file or if any path under `test/` appears in any commit or
  reflog entry. It then writes `test/STARTED` (UTC time, HEAD, the `PREREG.sha256` history) and **commits it from the script
  before any data is read**. When the results exist in memory it commits `test/RESULTS_COMPUTED`, then writes
  `test/test_results_raw.md` + `test/test_numbers.json` and commits them from the script. So every attempt, including one that
  crashed, is in git history. `forward` does the same with `forward/STARTED_<cls>`, `RESULTS_COMPUTED_<cls>` and
  `forward_<cls>.md`.
- **Crash fix (section 10):** commit the fix, then a separate commit updating only the `dplus.py` line of `PREREG.sha256` (its
  message naming the crash), then `dplus.py test --crash-retry`. The retry is allowed only if every file that ever existed
  under `test/` is a STARTED marker (no RESULTS_COMPUTED, no output); it writes and commits `test/STARTED_2`. RESULTS lists
  every attempt and the diff. The PREREG.md line never changes.
- **Re-hash record (review L8):** the test output's first lines give the run's HEAD and `git log` of `PREREG.sha256`, so the
  blind audit sees every hash and re-hash next to the numbers.
- `dev` refuses once the record exists, and also once `frozen/frozen_dplus.json` is committed unless `--overwrite-frozen` is
  given. **Review L10:** the frozen JSON is not byte-reproducible (a re-run changes the last digits, largest 5e-13), so dev
  mode was **not** re-run after the review; the committed `frozen/frozen_dplus.json` and `dev/dplus_dev_check.md` (both from
  `dplus.py` at eb4a7859) are the frozen files. Changes to `dplus.py` after eb4a7859 touch only the guard, the read-once
  markers, the rule order, the report's extra secondary line (L9), the label-scan tag and label-map check (L3), `forward` and the new `manifest`
  mode; the dev frame, imputation, model fitting and prediction code are unchanged.
- `dplus.py guard` prints the status and reads no player data. Proof in a throwaway repo with every loader stubbed:
  `checks/guard_proof.sh` + `checks/guard_harness_m2.py` (based on the reviewer's `review_20261218/guard_harness.py`), output
  `checks/guard_proof_2026-12-18.txt`.
- `draft_lib.py` is the version with the first study's 44-label test-time mapping (commit 01a5cd83), the one `dev_dplus.py`
  ran with; the hash pins it. The step-4 label map of this study goes in `label_map_dplus.json` (label -> an existing group),
  applied by `dplus.py` to D+1/D+2 rows only, so `draft_lib.py` is never edited and no pre-draft feature changes.

**P3 (audit LOW): where the forward check's outcomes come from, and when.**
- "No fetch is made by this study" holds for everything on 2005-2019. The 2022-2023 forward check (section 5) needs NHL
  games played after the 12/17 snapshot. Source: the same api-web.nhle.com player pages, pulled by the existing weekly
  draft-page refresh (`nhl/rnd_draft_20261217/refresh_pages.py` via `scripts/research_nhl_draft_refresh.sh`, box, Mondays;
  only a complete pull writes `pull_state.json`). This study makes no request of its own.
- When: class 2022 (100+ GP in seasons 2022-23 to 2026-27) with the first complete pull dated on or after **2027-05-01**;
  class 2023 (to 2027-28) on or after **2028-05-01**. If that regular season has not ended by then, wait for its end. That
  pull is copied read-only to `~/rnd_data_backup/nhl_draft_<YYYYMMDD>/cache` (PC) with `cp -a` or `rsync -a` (page times
  kept) and the sha256 of its .tgz is written in the forward-check commit. **Review L6:** the pull must be a FULL pull
  (`pull_state.json` mode "full"; a weekly pull re-pulls only recently active players), and every 2022/2023 draftee's page used
  must be in it with a file time on or after the close date; otherwise `forward` refuses and lists the pages.
- `dplus.py forward --cls Y --outcome-cache <that folder>` refuses before the date, refuses a folder outside
  `~/rnd_data_backup` or anywhere inside `nhl_draft_20261217`, refuses without a complete full pull dated on or after the
  date, and uses the read-once markers of P2 (each class read once). Inputs (pre-draft lines, D+1, D+2, and the 9-or-fewer NHL games in D+1 rule)
  come from the 12/17 snapshot (those seasons were complete then); only the 100+ in 5 outcome comes from the new pull. The
  2023 run also reports 2022+2023 pooled (2022's window is closed by then). With one or two classes there is no class-cluster
  bootstrap: intervals are per-player bootstrap (2,000, seed 20261218). Small, secondary, no call.

**P4 (audit LOW): the 6-cluster interval is likely too narrow. Specified now, reported next to the call.** **[Owner decision
D4 below: the t-interval in (a) is now also PASS condition (4); the per-player interval stays next to the call only.]**
- Resampling 6 classes with replacement gives only 462 distinct class multisets, and a percentile bootstrap with this few
  clusters tends to under-cover. The 5-of-6 class guard is the main protection (section 6). In addition, RESULTS reports next
  to the call: (a) a t-interval over the 6 per-class AUC gains (mean +/- t(0.975, 5) x SD / sqrt(6)); (b) the per-player
  bootstrap (2,000, seed 20261218; already secondary in section 12); (c) the number of positive classes (the guard).
- Dev reference (forwards, gp7, 9 classes, LOCO): class-cluster bootstrap +0.0323 to +0.0513; t-interval over the 9 class
  gains +0.0287 to +0.0530; per-player bootstrap +0.0226 to +0.0605. The cluster interval is the narrowest.
- Wording rule: if the call is PASS but the t-interval or the per-player interval includes 0, RESULTS says in its first
  paragraph that the pass rests on the 6-cluster interval and gives the wider intervals beside it.

**P5 (audit LOW): no worktree-only cache path.** `dplus.py` sets `PE_DRAFT_CACHE` to
`~/rnd_data_backup/nhl_draft_20261217/cache` (read-only 12/17 snapshot) before `study.py` is imported, and exits if the
variable is set to anything else, so `study.py`'s worktree defaults are never used. The same snapshot is on the box
(`~/rnd_data_backup/nhl_draft_20261217/cache_20261217`, .tgz sha256 42982c32..., copied 12/18) as a backup only: **`labels`,
`test` and `forward` run on the PC only** (review L5; `dplus.py` accepts only the PC path). Central Scouting lists are not
used by this study.

**P6 (superseded by owner decision D1 below).** The draft text checked PASS first and labelled a CI wholly between 0 and
+0.010 "PASS (gain below the FAIL floor)". The owner replaced that on 12/18 (D1). **Review L1** is settled by D1: when the
whole CI lies between 0 and +0.010 the call is FAIL whatever the guard and the log-loss gain show. The FAIL floor is +0.010
as written in section 4 (the dev simulation used 25% of the dev gain: F +0.0103, D +0.0077).

**P7 (implementation details a reviewer should know).**
- Test loader: pick lists 2014-2026 are read (input side only) to apply "a player drafted twice counts in his later class": a
  2014-2019 draftee drafted again in 2020-2026 is left out (count reported); a player drafted before 2014 and again in
  2014-2019 counts in his test class. Only the kept test draftees' player pages can be opened; any other raises.
- Everything at test time comes from `frozen/frozen_dplus.json` (factors, age steps, feature stats, imputation coefficients,
  models, thirds line + cut points, rebuilt rating); nothing is refit. Dev check: building the dev classes through this exact
  path (JSON round trip included) reproduces `dev_dplus.py`'s dev frame exactly, every dev table row in `dev/dev_results.md`
  is reproduced verbatim, and a re-run of `dev_dplus.py` from the backup gives a byte-identical `dev_results.md` (its
  candidates JSON differs only in the last float digits, largest difference 7e-15, from summation order in the network fit).
- Models for the D+2 comparisons: M0 and M1 refit on the D+2 population (as in dev), M2 on the same population.
- Thirds: "expected" = mean of the frozen S model over the group (dev used leave-one-class-out S).
- By family: CHL / NCAA / European men's (top, 2nd and lower tiers) / other; a group under 40 players is pooled into other;
  players with no D+1 line are in other. A full table by D+1 family (n, regulars, mean M0 and M1 prediction) is the "league
  path" table (descriptive).
- Calibration: fifths of the predicted probability (M0 and M1), observed vs mean predicted.
- **Review L9 (secondary, next to the call):** the log-loss gain after an intercept-only recalibration of M0 and of M1 on
  the test classes (each model gets its own best constant shift on the logit scale). The test windows hold the 2019-20 and
  2020-21 short seasons and the frozen models are not recalibrated, so a base-rate shift can push the raw log-loss gain below
  0 while the ranking gain is real (dev class 2005 did). This costs power only; it does not change the call.

**Owner decisions, 12/18 (binding; after the blind pre-freeze review `PREREG_REVIEW_2026-12-18.md`).**
- **D1. Rule order.** A gain interval wholly between 0 and +0.010 is **FAIL, labelled "real but too small to use"**. FAIL
  is checked before PASS: FAIL if the CI upper end is below +0.010; otherwise PASS if all section 4 conditions hold; otherwise
  INCONCLUSIVE. This changes the order used by the code behind the section 6 power table (`dev_dplus.call_auc` checked PASS
  first). Effect on the stated power, recomputed on the same 300 draws (`power_order_check.py`, `dev/power_order_check.md`):
  the PASS-first column reproduces the section 6 table exactly, and **no simulated test had a CI wholly between 0 and +0.010**,
  so the new order changes no PASS share in any scenario (F 0.98 / 0.76 / 0.00, D 0.49 / 0.40 / 0.00 for real dev outcomes /
  effect as in dev / no effect). Using the written floor +0.010 for both positions (the simulation used 25% of each dev gain)
  moves only FAIL vs INCONCLUSIVE under no effect: F 0.87 -> 0.86 FAIL, D 0.60 -> 0.67 FAIL.
- **D2. Rating.** The first study's back-test rating stays the primary M0 input; the rating rebuilt from 2005-2013 draftees
  only stays the preregistered secondary, as in P1.
- **D3. Forward check data.** The forward check reads the production weekly-refresh pull on or after 2027-05-01 (class 2022)
  and on or after 2028-05-01 (class 2023), under the conditions of P3. The study itself makes no fetch.
- **D4. t-interval condition (review M1, owner 12/18 ~1:20 PM ET: option a).** PASS also needs the t-interval over the 6
  per-class AUC gains to have its lower end above 0 (`T_LOWER_CONDITION = True` in `dplus.py`). The full rule: FAIL if the
  class-cluster CI upper end is below +0.010 ("real but too small to use" if its lower end is above 0); otherwise PASS if (1)
  the class-cluster CI lower end is above 0, (2) the log-loss gain is above 0, (3) at least 5 of 6 classes have a positive AUC
  gain, and (4) the t-interval lower end is above 0; otherwise INCONCLUSIVE. Why: the 6-class cluster interval under-covers
  (78-87%); with (4) the false-pass rate at zero gain is 0.027 (F) / 0.026 (D) instead of 0.049 / 0.058, at a cost in power
  under y ~ M1 (F 0.73 -> 0.55, D 0.38 -> 0.21); none under resampled real dev outcomes (F 0.985, D 0.478). Numbers: section 6,
  boundary table. The same rule is computed for D (secondary) and shown as the descriptive rule column of the secondary
  table. The P4 wording rule still applies to the per-player interval.
