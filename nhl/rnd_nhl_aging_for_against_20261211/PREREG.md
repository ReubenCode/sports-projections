# NHL aging, part 2: chances FOR vs AGAINST by age, and does linemate quality explain the curve? (R&D 2026-12-11) — pre-registration

Research only, descriptive. No model, rule, page, cron or box change. Written and committed (with `PREREG.sha256`) before
`build.py` / `analyze.py` exist and before any number of this study is computed. Extends `research/rnd_nhl_aging_20261209/`
(the "aging study"; its PREREG, RESULTS and AUDIT were read; its code is reused where named). Origin: LinkedIn comments on the
aging post (`docs/rnd_ideas_2026-12-02.md`, "NHL captains" item 8).

**Prior knowledge, disclosed.** From the aging study (same data, 2017-18 .. 2025-26, 5v5 from shift charts): forwards' 5v5
points/60 (league-relative) peak about 23-24 and are 5% below peak by about 27-28 (survivors 24 / 28); forwards' 5v5 on-ice
xG share is flat (within 0.3 points of its best) from about 22 to 27 and then slides about 0.3-0.6 points a year (1 point
below best at 30 for survivors, 26 under the dropout correction). Its blind audit: the dropout correction ("IMP") is biased
early and can overstate decline, so survivors ("S") is the central line and IMP the band. From the 12/5 linemates study:
linemate quality is sticky for forwards (r 0.70) and carries a small real signal for forwards' points (-0.4 to -0.6% RMSE).
No split of the xG share into its for/against halves by age, and no linemate-adjusted age curve, has been computed for these
data. I do not know which way either answer goes.

## Questions
- **Q1 (defence as scoring falls).** For forwards, split the 5v5 on-ice share into its halves: on-ice chances FOR per 60 and
  chances AGAINST per 60 while he is on the ice. By age, does the against side hold, improve or get worse while his
  scoring slips?
- **Q2 (teammate quality).** Do the age curves of 5v5 points/60, on-ice chances for/60 and on-ice chances against/60 change
  when each season-to-season change is adjusted for the change in the quality of his 5v5 teammates (and, secondary, his
  opponents)? How much of the age curve survives the adjustment?

Forwards (F) are the primary population. Defencemen (D) are run the same way and reported as secondary.

## Data (read only)
- 5v5 from shift charts + play-by-play, regular season 2017-18 .. 2025-26 (9 seasons, 8 back-to-back season pairs), exactly
  the aging study's Tier A construction: shift charts `nhl/cache_shiftcharts/<season>/<gid>.json.gz` (typeCode 517; HTML
  fallback) and pbp caches via `nhl/rnd_linemates_points_20261205/build_onice.py` (imported: `pbp_path`, `shift_rows`,
  `attempts`, `secs`). 5v5 seconds = both sides exactly 5 skaters + 1 goalie by shift chart, periods 1-3; a 5v5 event needs
  official situationCode 1551 and the 5v5 mask at second T-1, and is credited to the skaters on ice at second T-1. Games with
  no shift chart are dropped and counted. 2026-27 is not used.
- Age = age on Feb 1 of the season and position from `~/sql_practice/nhl/nhl_skaters.csv` (join on player id + season;
  unmatched rows dropped and counted). F = everything except D.
- Exploratory only: the walk-forward xG in `research/rnd_nhl_b2b_how_20261209/cache/shots.pkl`, scaled per season as in the
  aging study (used to reproduce the aging study's xG share curve as a build check, and for a labelled exploratory xGF/xGA
  split). The research xG table is NOT used for any stated answer (it over-rates rebounds and rush shots and is not
  recalibrated).

## Metrics (per player-season, 5v5)
| Metric | Definition | Better when | Role |
|---|---|---|---|
| **FF/60** | on-ice unblocked attempts FOR (goal, shot-on-goal, missed-shot) per 60 | higher | **Q1 primary (for)** |
| **FA/60** | on-ice unblocked attempts AGAINST per 60 | lower | **Q1 primary (against)** |
| **Pts/60** | individual 5v5 goals + primary + secondary assists per 60 (the aging study's primary scoring metric) | higher | scoring anchor; Q2 primary |
| CF/60, CA/60 | the same with blocked attempts included (Corsi) | higher / lower | sensitivity |
| FF% | FF/(FF+FA), points | higher | context (the share being split) |
| xGF/60, xGA/60, xG share | research xG | | **exploratory only**, labelled |

Ratio metrics are relative to the season's league rate for the position group: league rate = sum of the stat / sum of 5v5
minutes over ALL skaters of the group that season; rel = player rate / league rate. Qualifying season: >= 250 5v5 minutes.

## Delta method (as the aging study, reused code)
- Pair = same player qualifying in season y (age a) and y+1 (age a+1); weight h = harmonic mean of the two seasons' 5v5 minutes.
- Ratio metrics: delta(a -> a+1) = log( sum h*rel_{y+1} / sum h*rel_y ). FF%: weighted mean difference in points.
- 3-age smoothing weighted by each transition's total h; cumulative curve C(a), C(lo) = 0. Age range: transitions with >= 30
  survivor pairs, the longest contiguous run containing 24 -> 25 (per group and metric). Unsmoothed = sensitivity.
- **S (survivors) is the central line.** **IMP (band):** every qualified player-season in y <= 2024-25 with no qualified
  y+1 gets a phantom y+1 value = the worse of his own value and replacement level: for higher-is-better metrics min(own, R10),
  R10 = 10th percentile of qualified values (group, metric, pooled); for FA/60 and CA/60 (lower is better) max(own, R90),
  R90 = 90th percentile. Phantom weight = harmonic mean(own minutes, 250). The truth is read as lying between S and IMP,
  with S the plain central value (the aging study's audit found IMP biased toward too much decline).
- **RE check:** the aging study's random-intercept model (`re_run`, reused) on all qualified seasons; reported for the window
  changes below, point estimate + B = 200 bootstrap interval.

## Primary quantities
- **W1 = cumulative change from age 24 to age 30** (C(30) - C(24); ratio metrics reported as % change, 100*(exp - 1); FF% in
  points). 24 is about the forwards' scoring peak; 30 is past the aging study's 5% decline age in both methods.
- Secondary: W2 = change from 30 to 34 (if 34 is inside the range; else to the range end, stated), and the full curves.
- Intervals: player-cluster bootstrap (resample players with replacement; all a player's pairs and phantoms together),
  B = 1000 for main results, B = 500 for sensitivities, seed 1, percentile 95%.

## Q1 answer rule (fixed now)
For forwards, S, W1, FA/60 (sign: negative = fewer chances against = better defence):
- **"Improves"** if the 95% CI is entirely below 0.
- **"Gets worse"** if the 95% CI is entirely above 0.
- **"Holds"** if the CI includes 0 AND lies entirely inside [-3%, +3%].
- **"Unclear"** otherwise (CI includes 0 but extends past +/-3%).
The same rule labels FF/60 and Pts/60 (for those, CI below 0 = "falls"). **"Scoring slips"** is confirmed if Pts/60 W1 is
"falls". The stated answer to Q1 is the FA/60 label alongside the Pts/60 and FF/60 labels, with IMP and RE given next to S;
if IMP gives a different label from S, both are stated and the answer is called "depends on how players who leave are
treated". Corsi (CA/60) is a sensitivity: if its label differs from Fenwick's, that is reported as a caveat, not a new answer.
D: the same rule, secondary.

## Q2: teammate (and opponent) quality adjustment
**Teammate quality (built only from that season's data, excluding the player himself).** For player i in season y, every
5v5 teammate j (same team, shared 5v5 seconds s_ij > 0) gets a "without i" quality from j's season-y 5v5 results when i was
NOT on the ice:
- q_pts_j = j's individual 5v5 Pts/60 away from i, relative to the league rate of j's position group;
- q_FF_j = j's on-ice FF/60 away from i, relative to league; q_FA_j = j's on-ice FA/60 away from i, relative to league.
Each is shrunk toward 1.0: q = (r_away * m_away + 1.0 * K) / (m_away + K), m_away = j's 5v5 minutes without i, K = 250 min.
Linemate quality LQ_x(i, y) = sum_j s_ij * q_x_j / sum_j s_ij (all 5v5 teammates, F and D together), for x = pts, FF, FA.
Rationale: using teammates' results away from i removes the mechanical overlap (his own on-ice events and assists on his
goals); using the same season means the quality is that season's actual linemates, not a projection.

**Opponent quality (secondary).** Same construction over opponents k on the ice against i (shared 5v5 seconds), with the
opponents' results away from i: for i's FF/60 and Pts/60 the opponents' on-ice FA/60 (their defence), for i's FA/60 the
opponents' on-ice FF/60 (their offence). QoC_x(i, y) = time-weighted mean.

**Adjustment.** Outcome x in {Pts/60, FF/60, FA/60}, matched quality LQ_x. For each survivor pair:
dy = log(rel_{y+1} / rel_y), dq = log(LQ_x(y+1) / LQ_x(y)). beta_x is estimated per (group, metric) by weighted least
squares of dy on dq plus one dummy per age transition (so beta is not absorbing age), weights h, over the curve's age range
(pairs with a zero rate are left out of the beta fit only, and counted). Adjusted value: rel_{y+1}^adj = rel_{y+1} *
(LQ_x(y) / LQ_x(y+1))^beta_x, i.e. the next season put on the previous season's linemate quality. The adjusted curve is the
same delta method on (rel_y, rel_{y+1}^adj). beta is re-estimated inside every bootstrap draw. Secondary model: dq_LQ and
dq_QoC both as covariates (two betas), same procedure. IMP-adjusted = adjusted survivors + the unadjusted phantoms (a
phantom has no next-season linemates).

**Q2 quantities.** For F (primary) and D: beta_x with CI; W1 raw (S) and W1 adjusted (S) for Pts/60, FF/60, FA/60; their
difference (adjusted - raw) with CI; **survival share = W1 adjusted / W1 raw**, computed only when the raw W1 CI excludes 0.
Also the adjusted Pts/60 peak and 5%-decline age (aging study definitions) next to the raw ones.

**Q2 answer rule (fixed now), per metric, S:**
- survival share >= 0.75: **"the age curve survives (teammates explain little of it)"**;
- 0.25 to 0.75: **"teammates explain part of it"**;
- < 0.25 (including a reversed sign): **"teammates explain most of it"**.
Called **"sure"** if the share's 95% CI lies inside one category, otherwise **"leaning"** toward the point estimate's category.
When the raw W1 CI includes 0 (no curve to explain), the adjusted W1 is labelled with the Q1 rule instead.

**What the adjustment can and cannot mean (stated in RESULTS whatever the result).** If a player moves down the lineup
because his play declined, part of the linemate change is a consequence of aging, not a cause; adjusting for it then
removes a real aging channel. The adjusted curve answers "how did his results change compared with what his change in
teammates alone would suggest", not "how would he have aged with fixed linemates". Coach deployment (zone starts, score
state) is not controlled. Not causal.

## Sensitivities (all reported, none replaces the headline)
- Corsi (CF/60, CA/60) instead of Fenwick, with Corsi-based teammate quality.
- Unsmoothed deltas.
- Shrinkage K = 1000 instead of 250.
- Teammate quality from the teammates' PREVIOUS season (y-1 overall rel, shrunk with K = 250; a teammate with no y-1 5v5
  minutes gets 1.0): the 12/5 study's "known before the season" spirit, at the cost of including i in j's numbers.
- Same-team pairs only (team set identical in y and y+1).
- Minimum 500 5v5 minutes instead of 250.

## Synthetic check (before the one real run; `analyze.py --synth`)
Simulated forwards with known aging (log FF rel and log Pts rel fall 2% a year after 26; log FA rel flat), player talent,
Poisson noise by minutes, and a known teammate effect: observed rel = talent * age curve * LQ^beta_true, with LQ drawn so it
falls with age (older players get worse linemates on average) plus noise.
MUST checks: (a) beta_true = 0.6, LQ measured without error, no endogeneity: beta_hat within 0.1 of 0.6, and adjusted W1 for
Pts within 1.5 points of the true W1, while raw W1 is further from the truth than adjusted; (b) beta_true = 0: adjusted W1
within 1.0 point of raw W1; (c) flat truth for FA: the Q1 rule (B = 200 bootstrap) labels the FA W1 "holds". Reported, not required: an endogenous case (linemate demotion caused
by the player's own decline, beta_true = 0) to show how much the adjustment over-corrects.
If a MUST check fails, the code is fixed and the synth rerun before the real run; the failure is reported.
Build check (before reading any outcome): the build must reproduce the aging study's per-season 5v5 minutes, game counts and
the S curve of 5v5 points/60 and xG share for F (aging `out/curves.csv`) to 0.1; if not, the difference is explained first.

## Reporting
RESULTS.md: plain-English short answer for the owner; key table (W1/W2 for FF, FA, Pts, FF% with S [CI], IMP, RE; Q1 labels);
Q2 table (beta, raw vs adjusted W1, survival share, labels), opponents' secondary; sensitivities; limits (survivors; role and
deployment change with age; the demotion caveat above; zone starts and score state uncontrolled; Fenwick counts attempts,
not their quality; not causal; no multiplicity correction across 2 groups x ~6 metrics x 3 methods). No LinkedIn/X copy,
no "AI", no betting framing. Blind audit commissioned by the parent session after the branch is pushed.
