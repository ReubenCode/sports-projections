# PREREG: NHL draft study: draft order from public stats, and pro careers beyond draft slot (2026-12-17)

Owner's question: take amateur (pre-NHL) players from public data, work out their draft order from their stats, then see how
they did as pros. It becomes free reference pages under /research (Draft / NHL). All 7 rounds are kept.

Three hypotheses, two tested now (H1, H2), one live forward test (H3, June 2027). Everything here is fixed before any
test-class number is read. Background study (exploratory, blind-audited): `docs/nhl_draft_research_2026-12-17/`
(f_predictors.md, e_computed_tables.md, AUDIT_E_F.md).

## 0. What has been seen, and what has not

**Seen (dev data, used freely):** draft classes 2005-2019: picks, pre-draft seasons and NHL careers (landing pages of
2005-2019 draftees). All of `docs/nhl_draft_research_2026-12-17/`. Central Scouting final lists 2008-2019. Everything in
`dev/dev_results.md` (this folder), produced by `study.py dev` on 2005-2019 only, before this file was hashed.

**Seen only in aggregate, pooled with older classes (disclosed, not a test input):** the earlier areas A and B tabulated the
draft lists through 2025 (some 2026): league of origin of picks by year (A), height, weight, birth quarter and overage share by
round for 2008-2025 picks (B, E section 5), and B joined Central Scouting lists 2008-2025 to picks for birth date and shot hand.
None of these computed scoring, a rating or a career for any 2020+ draftee, and none related a Central Scouting rank to the pick.

**Not seen (must stay unread until this file is hashed and committed):** draft-season and D-1 stats of the 2020-2026 classes,
their draft positions as model targets, their careers, and Central Scouting ranks of 2020-2026 against picks. The records.nhl.com
lists for 2020-2026 sit in the cache (fetched by build_dataset.py) but were not opened for this study. A background download is
writing the 2020-2025 draftees' landing pages into the cache; none were opened. `study.py dev` reads only
`records_draft_2005..2019` and raises on any landing page that is not a 2005-2019 draftee's.

## 1. Data and frozen files

- Draft lists: records.nhl.com (one file per class, playerId, birth date, draft-listing height/weight, position, shot).
- Player pages: api-web.nhle.com player landing (every regular season, every league). Cache: `$PE_DRAFT_CACHE`, default
  `.claude/worktrees/nhl-draft/docs/nhl_draft_research_2026-12-17/cache` (git-ignored; copy it somewhere durable before that
  worktree is pruned). Test time needs the 2020-2026 draftees' pages (2026 via `build_dataset.py --last-class 2026`).
- Central Scouting final lists (benchmark only): `$PE_DRAFT_RANKINGS`, default the nhl-draft-b worktree's `raw/rank_<Y>_<1|2>.json`
  (1 = North American skaters, 2 = International skaters), cached 2008-2025; 2026 is fetched at test time
  (`/v1/draft/rankings/2026/1` and `/2`). If 2026 cannot be fetched, the benchmark covers 2023-2025 only.
- Frozen code and artifacts (sha256; this file's hash covers these values):

| File | sha256 |
|---|---|
| study.py | c2e43179851b3c83776f561c53c67df4983956c34c3af8730b66b58be113e8a0 |
| draft_lib.py (verbatim copy, commit 99a8ca98) | c3fb618cfaa3931dad5570dc4d02b6fda7d0730cb4010cc469ec71b3d9944150 |
| predictors.py (verbatim copy, commit 99a8ca98) | b7c28a169ba0a253cbc65cf0a82bb45dcda7780d53b7298b86acf8096e91a7c3 |
| frozen/frozen_dev.json (league factors, feature scaling, all fitted models) | 6c2c70ce9f21ff65ec752388d4dc70a49be8de66bb99dd1b0a080eefd753f1d2 |
| dev/dev_results.md | b0b138eb87ff95511c60f1e81bd2712ede7fd2236c99d4982d36a7e3c4799360 |
| dev/backtest_ratings_2005_2019.csv (page back-test ratings) | b5b264043e218eae841d368e6bf84482f5109f7591e0b036722065a112b0555c |

`study.py dev` is deterministic (re-run gives the same three output hashes). `study.py labels` and `study.py test` refuse to run
unless PREREG.md matches PREREG.sha256 and both are committed.

## 2. Common rules (all hypotheses, all classes)

- **Players:** every drafted player; a player drafted twice counts once, in his later class. FORFEIT rows dropped.
- **Goalies are excluded** from the rating, from H1-H3 metrics and from H2. Reason: junior save numbers depend heavily on the
  team in front, and only 7 of 332 dev goalies reached 200 NHL games in 7 seasons. On the page goalies appear with their pick
  and career, marked "not rated".
- **Features (pre-draft only; all as in predictors.py):** draft season = the regular season ending in the draft year; D-1 = the
  one before. League-adjusted production = games-weighted NHL-equivalent points per game over every domestic league played that
  season that has a factor, needing 10+ games in total, as log(1 + points per 82). Its square. D-1 production. Goal share of
  points (5+ points). Raw points per game in the main league (10+ games). Age within class (0 = youngest, 1 = oldest, from
  age on Sept 15 of the draft year) and years older than first-time eligible (0-3). Draft-listing height and weight (z-scored
  with dev F / D means). Games played in the draft season. U18 worlds/Hlinka played and points per game there; WJC or men's
  worlds/Olympics played (all before the June draft). League family (CHL reference; USHL/USNTDP, NCAA, European men's,
  European junior, other North American). Centre (F) / right shot (D). Imputation medians and scaling are frozen from dev.
- **League factors are frozen:** one NHL-equivalency table fitted on every season of the 2005-2019 draftees (forwards, 20+
  games in both leagues, network fit as in predictors.py; 24,740 pairs). No 2020+ draftee's season enters it. It is used for
  every class, dev and test, and live in 2027. (For the back-test it includes the rated class's own seasons; the table never
  sees a draft position, so it cannot leak the target. Disclosed on the methods page.)
- **New league labels:** step 1 at test time (`study.py labels`) lists only the labels the frozen map does not know. Before any
  metric is computed, each may be mapped by its name to an existing league group or family (no new factor); the list goes in
  RESULTS.md. Nothing else in the map changes.
- **Missing seasons and COVID (one rule for everyone):** if the draft season has fewer than 10 games in leagues with a factor,
  the D-1 production is carried into the draft-season slot (flag `ds_carry`). If D-1 is missing, the draft-season production is
  carried into the D-1 slot (flag `d1_missing`, which is a model feature, as in dev). A player with neither season is "not
  rated": excluded from the metrics, counted and shown. This covers the cancelled 2020-21 OHL season: 2021 draftees who played
  no other league that season get their 2019-20 line; those who went on loan (Europe, other leagues) are measured on those
  games with the usual factors. It also covers 2022 draftees from the OHL, whose D-1 (2020-21) is missing. Counts of carried
  and unrated players are reported per class. WHL (about 24 games) and QMJHL 2020-21 seasons count as normal.
- **Rated** = has production after the rule above, a birth date, and a listed height and weight. A test class with more than 10%
  of its skaters unrated is flagged in RESULTS (still counted).

## 3. H1: draft order from stats alone

**Question:** how much of the draft order can public pre-draft stats reproduce, and what is left over (what the scouts add)?

**Rating (frozen):** per position (F, D), ridge regression of log(overall pick) on the features in section 2, fit on all rated
skaters of classes 2005-2019 (ridge penalty by built-in cross-validation, F alpha 1.00, D 1.78). The F and D models predict the
same quantity, so their predictions are merged into one class order; predicted rank 1 = earliest predicted pick.
- Why log pick: the gap between picks 1 and 20 matters far more than between 180 and 200, and log pick is stable across
  class sizes (210-230 picks). Why ridge, not boosting: chosen by a rule fixed before the dev run (boosting only if it beat
  ridge by 0.02 on forward-chained dev classes): boosting 0.620 vs ridge 0.638, so ridge.
- Central Scouting is **not an input**. It is a reference benchmark only (stats-only premise).

**Test classes (read once):** 2023, 2024, 2025, 2026. Classes 2020-2022 are rated too (frozen model, never used for fitting)
but are secondary, not part of the test.

**Primary metric (P1):** mean over the four test classes of the within-class Spearman correlation between the rating and the
actual overall pick, among rated drafted skaters.

**Benchmarks (frozen, same population):**
- N1 naive rule: per-position linear fit of log pick on log(1 + raw points per game in the main league) + league family.
- N2: adjusted production alone.
- Central Scouting (reference): log pick = a + b x log(final rank), separately for the North American and International skater
  lists, unranked drafted skaters = one constant, fit on dev 2008-2019 (NA 0.804 + 0.860 log rank; INTL 2.066 + 0.731 log rank;
  unranked 4.987). Join by birth date + name.

**Dev reference (forward-chained: class c rated by a model fit on classes before c; 2013-2019):** rating 0.638 (class SD 0.032,
range 0.568-0.660); N1 0.396; N2 0.414; rating minus N1 +0.243 (95% CI +0.203 to +0.281). Round-1 overlap 0.631. R-squared on log
pick 0.539. Central Scouting benchmark 0.763 (in-sample mapping). Leave-one-class-out 2005-2019: 0.620 (0.521-0.664).

**Call (P1):**
- **PASS:** mean Spearman >= 0.55 AND the 95% CI of (rating minus N1) is above 0.
- **WEAKER THAN DEV:** mean Spearman 0.45 to 0.55 AND the CI above 0.
- **FAIL:** mean Spearman < 0.45, OR the CI of (rating minus N1) includes or is below 0.
- CI: 2,000 bootstrap resamples of players within each class, difference of the four-class means.
- Why 0.55: about 0.09 below the dev level. Class-to-class noise alone (SD 0.032 per class, about 0.016 for a four-class mean)
  would almost never put it there; the margin is for real drift (league mix, the 2025 rule letting CHL players go to the NCAA,
  which changes the 2026 class's leagues). 0.45 sits between the naive rule's dev level (0.40) and the pass line.

**Also reported for H1 (secondary, no pass rule):**
- Per class: Spearman for the rating, N1, N2, Central Scouting; unrated counts.
- Round-1 overlap: K = skaters taken in round 1; share of the rating's top K who went in round 1 (dev 0.631).
- **What stats cannot explain (the scouts' part):** 1 minus R-squared of the rating on log pick, per class (dev 0.46 unexplained);
  the same for the Central Scouting benchmark; and whether the rating adds to Central Scouting in explaining the pick (partial
  correlation; exploratory). Opportunity and team-need effects are part of that remainder too; it is not all scouting.
- **What teams reward vs what predicts careers:** the frozen H1 coefficients (dev/dev_results.md: e.g. per SD, F years overage
  -0.43 and height +0.22 on the earlier-pick scale) side by side with a career model on the same features (L2 logistic of the
  H2 outcome, dev classes, with and without slot). Descriptive.
- Largest gaps between rating rank and actual pick (both directions), neutral wording only (section 7).
- Classes 2020-2022: the same metrics, labelled out-of-sample secondary, with carried/unrated counts.

## 4. H2: pro careers beyond draft slot

**Exploratory finding re-tested:** at the same draft slot, pre-draft stats add a small amount for forwards; nothing shown for
defensemen (f_predictors.md: 200+ GP in 7 seasons, AUC gain F +0.013, D +0.003).

**Outcome (shorter, fixed now):** 100+ NHL regular-season games in the first 5 seasons after the draft (season start years
Y..Y+4). Class 2020: 2020-21 to 2024-25. Class 2021: 2021-22 to 2025-26. Both windows are complete; 2026-27 games are never
counted (outside both windows). The 2020 window holds the 56-game 2020-21 season (as do dev classes 2016-2019); the test
recalibrates the base rate (below), so a lower overall rate does not count against the stats.

**Test classes:** 2020 and 2021 rated skaters. Expected n (dev shares x 441 picks): F about 247, D about 148; at dev rates
(F 17.7%, D 12.8%) about 44 and 19 players reaching 100 games.

**Frozen models (fit on all dev classes 2005-2019 with the same outcome; L2 logistic, penalty by 5-fold CV):**
slot = log pick + its square; lean = slot + production + D-1 production + `d1_missing` + age within class + years overage.

**Primary test (P2, forwards):** on the test players, fit y ~ a + b x logit(p_slot) + g x (logit(p_lean) - logit(p_slot)).
g = 0 means the stats add nothing beyond slot; g = 1 means they add as much as the dev model says. a and b absorb any shift in
base rate or slot calibration.
- **PASS:** one-sided p < 0.05 for g > 0. If the upper 95% bound is also below 1: "PASS, smaller than dev".
- **FAIL:** upper 95% bound of g below 1 and p >= 0.05 (the dev-sized gain is rejected and no gain is shown).
- **INCONCLUSIVE:** otherwise (the interval covers both 0 and 1).
- Defensemen: the same rule, **secondary**. Dev with this outcome and test (train 2005-12, held out 2013-19): F g 1.31 (0.75 to
  1.87), AUC gain +0.014, log loss -0.011; D g 0.99 (0.43 to 1.55), AUC gain +0.005, log loss -0.009. So on this outcome the dev
  data already show a D increment in probabilities, though not in ranking (AUC); stated here so it is not a surprise later.

**Power, stated honestly (dev/dev_results.md; 1,000 resamples of held-out dev players at the expected n):**

| Pos | if the dev-sized gain is real | if stats add nothing | resampling real dev outcomes |
|---|---|---|---|
| F | PASS 67%, FAIL 3%, inconclusive 31% | PASS 5%, FAIL 46%, inconclusive 49% | PASS 78%, FAIL 0%, inconclusive 22% |
| D | PASS 74%, FAIL 2%, inconclusive 24% | PASS 5%, FAIL 59%, inconclusive 36% | PASS 58%, FAIL 2%, inconclusive 40% |

So: two test classes can confirm a dev-sized forward gain about 2 times in 3, but even if the stats add nothing, half of the
time the answer will be "inconclusive", not "fail". An inconclusive result is reported as exactly that.

**Secondary (reported, no call):** AUC gain and log-loss change with paired bootstrap CIs; each class alone; excluding `ds_carry`
players (COVID sensitivity); the 200+ GP in 7 seasons outcome cannot be tested on 2020-2021 until after 2026-27 / 2027-28.

**Rolling career checks (secondary, later):** the same H2 rule on each later class when its 5-season window closes: 2022 after
the 2026-27 regular season, 2023 after 2027-28, and so on (frozen models, never refit).

## 5. H3: live forward test, 2027 draft

- **Pool:** skaters on the 2027 Central Scouting final lists (North American + International), matched to NHL player pages by
  name + birth date. Unmatched or unrated players are listed as "not rated". Central Scouting is used only to define who is
  in the pool; their rank is not an input.
- **Data pull:** after the final lists are released and the pool's regular seasons have ended (not before April 20, 2027).
- **Publish:** the frozen rating (same code, same frozen_dev.json) for every rated pool skater, on the page and committed to git
  (commit hash in RESULTS) at least 3 days before round 1. Labelled "live, published before the draft (<date>)". Never
  changed after publication.
- **Grade draft order (P3, within 7 days of the draft):** Spearman between the published rating and the actual pick among
  drafted skaters who were in the published list. Pass line 0.55 (single class, so noisier than P1). Also reported: rating vs
  N1 and the Central Scouting benchmark on the same players; round-1 overlap; share of the published top 64 drafted at all;
  drafted skaters outside the pool, rated afterwards by the same frozen code and flagged "rated after the draft".
- **Grade careers:** 100+ NHL games in 5 seasons (2027-28 to 2031-32) after the 2031-32 regular season (summer 2032), by the H2
  rule; 200+ in 7 seasons after 2033-34. Draft-order and career grades are both shown on the page with their dates.

## 6. Multiple comparisons

Primary tests: **P1** (H1 call), **P2** (H2 forwards call), and later **P3** (2027 draft order). Each answers a different
question with one test fixed here, so no correction is applied across them. Everything else is secondary or exploratory and
labelled so: H2 defensemen, every per-class number, the benchmarks, round-1 overlap, the coefficient tables, gap lists, classes
2020-2022, the rolling career checks, goalies, and anything chosen after the test read.

## 7. Late-round hits, early misses, and the minors rule

- **Late-round hit:** drafted in round 3 or later and reached the outcome in a complete window: 200+ NHL games in 7 seasons
  (classes 2005-2019) or 100+ in 5 seasons (classes 2020-2021). Ordered by games in the window. Also shown: the player's
  stats rating rank (did the stats see him coming?).
- **Early misses** (page title wording: "Top-10 picks with the fewest NHL games in their first 7 / 5 seasons", plus "Round-1
  picks with no NHL games in 5 seasons"): only classes whose window is complete (2005-2021 today), and only players aged 21+ on
  the page date. Deaths and career-ending injuries are noted where known (e.g. Luc Bourdon, Alexei Cherepanov).
- **Minors rule (owner):** these are 17-18-year-olds. No negative label on any player who is not yet a pro or is under 21:
  never "bust", "miss", "flop", "reach", "disappointment". Their rows show facts only (pick, rating rank, latest season line).
  "Bust" is not used for anyone, at any age. Rating-vs-pick gap lists describe the draft decision, not the player ("drafted
  earlier than the stats rating"), and carry no judgment for players under 21.

## 8. Reference page spec (owner, 2026-12-17)

Page **Draft / NHL** under /research (route `/research/nhl/draft`), free, inside the research layout and notice (RULES.md 1-3).
- **Layout:** one section per draft class (2005 to 2027; each class its own sub-page or section) plus a search box by player
  name across all classes.
- **Each player row:** (1) model's predicted draft order = rank within his class among rated skaters (goalies "not rated");
  (2) actual pick: round, overall, team; (3) where he is now: team and league of his latest season on his NHL player page (the
  NHL current-team field when it has one); (4) how he performed: skaters NHL regular-season GP-G-A-P, goalies GP, wins, save %,
  GAA; if no NHL games, his latest pre-NHL season line (league, GP-G-A-P or goalie line); (5) the row's label.
- **Honest predicted order for past classes (no class is ever shown with predictions from a model fit on that class):**
  - 2005-2019: **"back-test"**: each class rated by the same model refit on the other 14 dev classes (leave-one-class-out;
    frozen now in `dev/backtest_ratings_2005_2019.csv`, mean within-class Spearman 0.620).
  - 2020-2022: **"not used for fitting"**: the frozen model; out-of-sample, not part of the preregistered test.
  - 2023-2026: **"test (preregistered)"**: the frozen model.
  - 2027: **"live, published before the draft (<date>)"**.
  - Every row shows its label; the methods section explains each in one line and links RESULTS.md.
- **Minors rule** (section 7) applies on every row and table.
- **Data through <date>** on the page (RULES.md 4) = date of the latest player-page pull. Refresh: weekly (Monday morning UTC, on
  the box, off-peak) from October to June for players with a season in the current or previous season; a full refresh monthly
  and from July to September. A new class is added within 7 days after each draft. Ratings never change on refresh (frozen);
  any model change is a new prereg and version, with the old version kept. The staleness check alerts if data is older than 8
  days (October-June) or 35 days (July-September), per SOPS 4.
- **Ships only** after the H1 and H2 test read, RESULTS.md and a blind audit (fresh agent, recomputes from primary data), then
  SOPS 2 (demand check, leak_check, sitemap, layout scan in browser and iOS-app mode at all widths) and `deploy_when_quiet`.
  Nulls and fails are shown on the page as plainly as passes. No pick, odds or betting wording; the rating is called a "stats
  rating" or "projection", never "AI".

## 9. Order at test time, allowed changes

1. Commit this file + PREREG.sha256 + the frozen files. 2. Finish the 2020-2025 page download; fetch 2026 pages and the 2026
Central Scouting lists. 3. `study.py labels`; map unknown labels (section 2) and record them. 4. `study.py test` once. 5. Write
RESULTS.md (calls first, then secondary, then exploratory). 6. Blind audit. 7. Page.
- Allowed without an amendment: the label mapping in step 3; fixes for crashes in test-only code that do not change any number's
  definition (diff logged in RESULTS); Central Scouting on 2023-2025 only if 2026 cannot be fetched.
- Anything else before step 4 = a dated amendment below, re-hashed. Anything chosen after step 4 = exploratory.

## 10. Limits (stated now)

- Only drafted players are in H1/H2: the rating ranks players teams already chose. H3's pool adds ranked players who are not
  drafted, but only those on Central Scouting's lists.
- Box-score scoring, size, age and tournaments only: no skating, ice time, shots, xG or video. The scouts' part is large by design.
- Draft slot partly creates its own outcome (early picks get more NHL chances), so H2 asks "beyond slot", not "better than teams".
- League factors are fit on drafted forwards' moves (selection, regression to the mean); defensemen use the same factors.
- H2 is underpowered (two classes); "inconclusive" is a likely, honest outcome.
- Era drift: league mix changes over time, and since 2025-26 CHL players can play NCAA hockey (the 2026 class onward); the frozen model does not adapt.
