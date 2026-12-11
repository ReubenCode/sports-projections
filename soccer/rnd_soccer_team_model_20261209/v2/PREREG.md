# Soccer team model v2: league scoring level + totals spread, Premier League + MLS (R&D 2026-12-09) — pre-registration

Research only, descriptive. Nothing ships: no page, cron, box or production change. Written and committed with
`PREREG.sha256` BEFORE any model in this folder is fitted to real data (the synthetic check, tuning and the one real run
all come after this commit).

**Purpose.** v1 (`research/rnd_soccer_team_model_20261209/`, blind audit `research/audit_soccer_team_model_20261209/AUDIT.md`)
found that Dixon-Coles team ratings beat "home side, league average" in all six leagues, but every model failed the
preregistered totals calibration (too few 3+ goal games predicted). The audit found two causes: (1) no unpenalized league
scoring level (the ridge prior pulls every rating, and so the scoring level, toward exp(0) = 1 goal; MLS away goals
projected 1.13 vs 1.27 actual) and (2) projected totals too spread out (actual-on-projected slope 0.56-0.77). v2 asks: with
these two fixes, are **projected goals per team per match** and the **3+ goals share** calibrated well enough for a free
research page, without making the ratings worse at separating strong and weak teams? Owner rules carried over: **no
win/draw/loss % on any public research page**; a page would show team attack and defence ratings **against the league mean**
and projected goals per team per match. Win/draw/loss log loss is computed here only as a guard.

## Prior knowledge, disclosed (this is a second look at the same test seasons)
- v1 test-season results are known to me: EPL Dixon-Coles 3+ goals 52.0% predicted vs 54.4% observed; MLS 53.9 vs 58.7;
  slopes 0.56-0.77 in every league; MLS away goals 1.13 vs 1.27. The audit's exploratory "centred defence prior" (the level
  fix alone, same tuned values) moved MLS 3+ bias from -0.048 to -0.023 and EPL from -0.024 to -0.017, and did not change
  the slopes. **The v2 fixes were designed after seeing the v1 test seasons fail.** The test seasons below are therefore
  not untouched, and a pass is weaker evidence than a first-time pass. To limit this: (i) the only new tuned value (kappa,
  below) is chosen on tuning seasons only; (ii) everything else (half-life, prior sd, window, newcomer rule) is frozen at
  v1's tuned values; (iii) the partial **2026-27 Premier League season (140 matches played through 2026-12-09, never used by
  v1 or the audit)** is scored as a fresh check, reported, not judged (too small). Any page copy must say the fix was made
  after a failed first test.
- Data probes on 2026-12-09 (API-Football, counts and field names only; no model fitted, no outcome rates computed):
  - `/leagues`: seasons 2010-2026 for EPL (39), La Liga (140), Bundesliga (78), Serie A (135), Ligue 1 (61); MLS (253)
    2012-2026. 2026-27 Europe in progress (EPL 140 of 380 played).
  - `/fixtures?league&season`: EPL 380 regular-season matches every season 2010-11..2025-26; MLS regular-season counts
    equal v1's ASA counts in every season 2013-2026 except 2017 (373 vs 374); MLS 2020 "Group Stage" (MLS is Back,
    neutral site) is a separate round and is left out like v1.
  - `/fixtures?ids=` (20 fixtures a call) returns per-team statistics including `expected_goals`. xG present: Europe from
    about January 2023 (EPL 2022-23: 193 of 380; La Liga 211; Bundesliga 171; Serie A 200; Ligue 1 190),
    every match from 2023-24; MLS from 2023 (492/493, 493, 510, 501/510). None before.
  - Result check vs the v1 sources (`validate.py`, `out/validate.txt`; summary in the section "Data").
- API-Football Pro plan (owner bought 2026-12-09, ends 2027-01-10). Study budget 1,500 calls; 618 used for all data
  (lists + xG batches), all cached git-ignored. No odds endpoint is called (the client refuses any path with "odds").

## Data (API-Football only; cached in `cache/`, git-ignored)
- `cache/matches.csv.gz` from `fetch.py`: league, season, date, fixture id, team ids and names, home/away goals, home/away
  xG (seasons 2022+ only). Regular-season rounds, status FT/AET/PEN. Match date = UTC date, minus one day when the UTC
  kickoff hour is before 08:00 (v1 rule). Teams are keyed by API team id.
- **Results check vs v1's sources (done before this commit; scores only, no model):** EPL 2018-19 and 2024-25 vs
  football-data.co.uk E0: 380/380 joined each, 0 score mismatches. MLS 2019 and 2025 vs ASA: 2025 510/510, 0 mismatches;
  2019 407/408 joined, 0 score mismatches, 1 wrong home team in the API (fixture 128190, 2019-03-10: API "LA Galaxy v
  Portland 4-1", ASA "LAFC v Portland 4-1"; without a fix LAFC would have 16 home / 18 away games). **Corrected in
  `fetch.py` (CORRECTIONS)**; after the fix 408/408. Other known differences from v1's data: MLS 2017 has 373
  regular-season games in the API vs 374 in ASA; two Ligue 1 matches with status AWD (awarded, "technical loss":
  2013-08-10 Nantes v Bastia, 2026-05-17 Nantes v Toulouse) are left out (no result played); Ligue 1 2019-20 has 279
  matches (season stopped), as in v1.
- MLS uses seasons 2013-2026 (as v1; 2012 is fetched but not used). Europe uses 2010-11 onward (v1 had 2005-06 onward; the
  API has nothing earlier). Because the fit window is 1,095 days, test-season fits see exactly the same seasons as v1's.

## Seasons (fixed now)
| | Burn-in (fit only) | Tuning (kappa chosen here) | **Test (judged)** | Fresh, reported only |
|---|---|---|---|---|
| Europe (5 leagues) | 2010-11, 2011-12 | 2012-13 .. 2015-16 (v1: 2007-08 .. 2015-16) | **2016-17 .. 2025-26** (as v1) | EPL 2026-27 to date |
| MLS | 2013, 2014 | 2015 .. 2018 (as v1) | **2019 .. 2026** (as v1) | none (2026 is complete and in test) |
| xG model (d) | xG from 2022-23 (Europe) / 2023 (MLS) | none (uses (c)'s kappa) | **2024-25, 2025-26** (Europe); **2024, 2025, 2026** (MLS) | EPL 2026-27 |

Tuning runs read only rows dated before 2016-07-01 (Europe) and 2019-01-01 (MLS); the loader asserts it.

## Walk-forward protocol (all models; identical to v1)
Weekly refits: for every (league, ISO week with scored matches) each model is fitted on that league's matches dated
strictly before the Monday of that week (asserted on every refit) and in the 1,095 days before it, then predicts every
match of the week. Time-decay weight 0.5^(days/half-life). One league at a time. Newcomers (no match in this league last
season) get a prior = mean rating of the clubs that left after last season (MLS, none left: the 3 lowest by att - def),
from a preliminary fit at the season's first refit, separately per model.

## Models (half-life and prior sd frozen at v1's tuned values: Europe 730 days / 0.4; MLS 365 days / 0.2)
- **(base)** home-field league average: window shares / means (reported only, as the "no ratings" reference).
- **(a) v1 Dixon-Coles, unchanged (the reference).** home goals ~ Poisson(exp(att_h + def_a + gamma)), away goals ~
  Poisson(exp(att_a + def_h)), Dixon-Coles low-score correction tau(rho); ridge prior att, def ~ N(prior mean, s^2);
  sum-to-zero penalty on att. Must reproduce v1's own code to 1e-4 (synthetic check 4).
- **(b) (a) + an unpenalized league scoring level.** home goals ~ Poisson(exp(alpha_h + att_h + def_a)), away goals ~
  Poisson(exp(alpha_a + att_a + def_h)); alpha_h and alpha_a have no prior (estimated in every weekly refit with the same
  time-decay weights, i.e. walk-forward); sum-to-zero penalty on att AND def, so att and def are deviations from the league
  mean; same ridge prior as (a) otherwise.
- **(c) (b) + ONE fix for the totals spread (chosen now): a separate, stronger prior on each team's "total" direction.**
  With u = att - prior_a and v = def - prior_d, the prior penalty is (1/(2 s^2)) x [ (u - v)^2/2 + kappa (u + v)^2/2 ].
  kappa = 1 is exactly (b)'s ridge. u - v is how much a team outscores opponents (what separates strong and weak teams,
  left as in v1); u + v is how much a team's games have more goals at both ends, which the audit's slope says is fitted
  mostly from noise. kappa > 1 shrinks only that direction. Not chosen: a negative-binomial term (it widens each match's
  goal distribution but leaves the over-spread projected means, and so the per-team slope, unchanged).
  - **Tuning:** kappa in {1, 2, 4, 8, 16, 32, 64}; criterion = mean total-goals log loss, -log P(total = observed total),
    from the Dixon-Coles score grid, over the tuning seasons, pooled over the five European leagues (one value for Europe)
    and separately for MLS. Ties within 0.0005: the smaller kappa. A pick at the grid edge (64) is reported as such and
    kept. The whole tuning table is reported (also 1X2 log loss, 3+ goals rate and slope per kappa, for information).
- **(d) (c) fitted to xG.** Same prior and kappa as (c), each team's xG replacing its goals in the Poisson
  quasi-likelihood, no tau term, only matches with xG for both teams. Prediction: the xG att/def ratings with alpha_h,
  alpha_a and rho from the same week's (c) goals fit (xG ratings for the teams, the goals-based league level). Needs >= 50
  xG matches in the window.

All predictions (1X2, P(total >= 3), expected goals per team) come from the 0..10 x 0..10 score grid (renormalized).

## Metrics (judged on the test seasons pooled, per league; per season reported)
Goals calibration (the questions a page depends on):
1. **3+ goals share:** P(total >= 3) band calibration in bands [0, .1), [.1, .2), ..., [.8, .9), [.9, 1]: a band with n >= 100
   passes if |observed - mean predicted| <= max(0.03, 2 sqrt(p(1-p)/n)); and the mean rule |mean predicted - observed| <= 0.02.
2. **Totals spread:** slope of actual total goals on projected total (OLS): pass if 0.80 <= slope <= 1.20. 95% CI by
   cluster bootstrap over match-weeks (B 2000, seed 1) reported.
3. **Per-team projected goals by band:** every team-score (two per match), projected = expected goals from the grid,
   bands [0, .8), [.8, 1.0), [1.0, 1.2), [1.2, 1.4), [1.4, 1.6), [1.6, 1.9), [1.9, 2.3), [2.3, up): a band with n >= 100 passes
   if |mean actual - mean projected| <= max(0.10, 2 sd/sqrt(n)).
4. **Per-team mean bias:** |mean projected - mean actual| <= 0.05 goals, home side and away side separately (CIs reported).
5. **Per-team slope:** slope of actual team goals on projected team goals: pass if 0.85 <= slope <= 1.15 (CI reported).
Guard (not shown publicly):
6. **Win/draw/loss log loss no worse than v1:** non-inferiority, the 95% cluster-bootstrap CI of LL(model) - LL(a) must
   have its upper end <= +0.003 (3% of v1's EPL gain over the baseline).
Reported, not judged: total-goals log loss gain vs (a) with CI; 1X2 gain vs (base) with CI (do the ratings still carry
information); mean absolute error per team-score; draw share; per-season projected vs actual totals.

## Pass rule (fixed now)
- **A model passes in a league** if items 1-6 all pass on that league's judged test seasons.
- **Premier League decides the page.** An EPL page may show projected goals per team per match only from a model that
  passes in EPL. Order of preference if several pass: (b) (simpler) before (c); (d) is judged on its own xG test seasons
  (EPL 2024-25 and 2025-26, 760 matches) and is page-eligible only if it passes there; if (c) and (d) both pass, (c) (longer
  test). Team attack/defence ratings vs the league mean may be shown from the passing model.
- **MLS judged separately**, same items, with three outcomes: PASS; **CAN'T TELL** = it fails, but every failed item is
  one whose 95% interval still reaches the passing range (slope CIs overlap the band, bias CIs overlap +-0.05,
  non-inferiority CI lower end <= 0.003); band items and the 3+ mean rule already include sampling margin and count as
  plain fails; FAIL otherwise. An MLS page may show projected goals only on PASS.
- **La Liga, Bundesliga, Serie A, Ligue 1:** extra test data, reported with the same items, not used for any page decision.
- **xG vs goals:** per league on the xG seasons, CI of LL(c) - LL(d) for 1X2 and for total goals: above 0 = xG ratings
  better, below 0 = goals better, else "can't tell".

## Synthetic check (before the one real run; `run.py --synth` -> `out/synth.txt`)
Planted league: 20 teams, double round-robin, 8 seasons, home level exp(alpha_h) = 1.70, away 1.25, att and def ~
N(0, 0.25^2) independent with a weekly random walk (sd 0.01), rho -0.08, 3 weakest replaced each season by weaker
newcomers, xG = true rate x Gamma(8, mean 1). MUST:
1. Static fit of (b), 10 seasons pooled, no drift, prior sd 10: corr(att), corr(def) >= 0.95 and both alphas within 0.03 of
   the truth (truth re-expressed against the teams' mean rating).
2. Walk-forward seasons 3-8 at the MLS settings (365 days, prior sd 0.2), kappa 4: (b)'s mean projected home and away goals
   within 0.04 of the true means; (b) 1X2 log loss below (base) and (b), (c) within 0.02 of the true probabilities'.
   Reported: (a)'s level (expected too low), slopes.
3. Leak check: redraw every result and xG from mid-season 5; every prediction (base, a, b, c, d) for weeks up to the cut is
   bit-identical and later predictions differ.
4. Model (a) here vs v1's own `models.py` (`dc_walk` variant "c") on the same synthetic league: max abs difference in
   1X2 and expected goals <= 1e-4.
5. Tuning-mode loader drops all test rows; train < predict asserted on every refit.
If a MUST check fails, the code is fixed and the check rerun before tuning; the failure is reported.

## Order of work and reporting
PREREG (+sha256) commit -> code + synthetic check + tuning commit -> ONE `run.py --test` -> RESULTS.md commit -> push.
RESULTS.md: short answer; per league table (items 1-6, verdict); EPL page decision (ratings vs the league mean,
projected goals if passed); MLS separately; xG vs goals; v1 reproduction on API data (model (a) vs v1's published numbers);
fresh 2026-27 EPL check; limits; a note for the owner's terms check (which API-Football data each page number derives
from). No "AI", no betting, odds or win/draw/loss wording for any page. The blind audit is run by the main session after
this branch is pushed.
