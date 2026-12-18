# F. What pre-draft facts predict an NHL career, beyond draft slot? (2026-12-17)

Scripts: `predictors.py` (+ `draft_lib.py`) on `build_dataset.py`'s cache. Every number below comes from
`f_predictor_tables.md` (generated, full tables) or `e_computed_tables.md` (descriptive tables). No network calls.
Status: blind-audited 12/17 (AUDIT_E_F.md: SOUND WITH FIXES); fixes applied.

## Bottom line (plain English)

1. **Draft slot is the best single predictor, and our public stats cannot beat it.** On classes held out of the fitting
   (2013-19), slot alone ranks who becomes a 200+ game NHL regular with an AUC of 0.861 for forwards and 0.889 for
   defensemen. All our stats without slot reach only 0.811 / 0.842. Part of that is what scouts see beyond the box score, and part
   is opportunity bias: early picks get more NHL chances, so slot partly creates its own outcome.
2. **League-adjusted scoring is the one stat that clearly adds to slot.** At the same draft slot, a forward whose
   draft-season scoring (converted to an NHL-equivalent rate) is one standard deviation higher has 1.48 times the odds of
   becoming a regular. For defensemen the figure is 1.92. Scoring in the season before the draft (D-1) adds a similar
   signal. Raw points per game in a player's own league add **nothing** for forwards (odds ratio 0.98). The league
   adjustment is what makes scoring useful.
3. **The gain is small and tentative for forwards and not shown for defensemen.** For forwards, a lean model (slot +
   scoring in two seasons + age) improves the held-out AUC by about +0.01: +0.013 (95% CI +0.002 to +0.025), with log
   loss -0.009 (CI -0.018 to -0.001). That is just clear of zero. Unpenalised, the CI is -0.001 to +0.025, and this was the
   best of four models scored on the same test classes. With league factors refitted per draft year, as live use would
   work, the gain is the same: +0.013 (+0.001 to +0.025). For defensemen the gain (+0.003) is inside the noise. Adding every other stat does not help
   further, and gradient boosting does worse than plain logistic regression.
4. **Younger in class: exploratory signal for forwards, nothing for defensemen.** At the same slot and the same adjusted
   scoring, a forward born a full year later within his draft cohort has 1.88 times the odds of becoming a regular (95% CI
   1.02-3.46, p = 0.04). That p is one of about 50 tests and would not survive a correction. The age thirds are not a
   clean staircase (youngest third O/E 1.14, middle 0.88, oldest 0.98), and without the scoring control there is no
   effect. Defensemen: no effect (odds ratio 1.00).
5. **Goals vs assists: no difference found.** At the same adjusted points, a forward's goal/assist split does not change
   his odds (goal-to-assist weight ratio 0.80, CI 0.44-1.46). Goal share adds nothing beyond slot (forwards p = 0.43,
   defensemen p = 0.60).
6. **At the same slot, shorter and older draftees did better than expected.** Taller players did worse: odds ratio 0.77
   per SD of height for forwards and 0.70 for defensemen (both p < 0.001). Forwards under 5'10" became regulars 1.53
   times as often as their slots predicted (17% vs 11%, n = 133). Players drafted after being passed over beat their slots
   too: odds ratio per year overage 1.62 (1.26-2.09) for forwards and 1.88 (1.31-2.68) for defensemen. Both effects shrink
   by roughly half once two seasons of scoring are in the model. Forwards: overage 1.37 per year (p = 0.03), height 0.88
   per SD (p = 0.11). Defensemen: overage 1.36 (p = 0.13), height 0.91 (p = 0.47); D height largely disappears. Part of
   the story is selection: small and older draftees had to out-score their peers to be picked at all. For older forwards,
   something beyond scoring remains. This shows how these players turned out on one outcome (200 GP in 7 seasons). It is
   not proof that teams misjudge them.
7. **These add little or nothing beyond slot:** games played, the D-1 to draft-season jump, centre vs wing, right-shot
   D, league of origin, birth quarter, and international tournaments. Birth quarter and tournaments show a few p < 0.05
   results that point in opposite directions by position, which is what noise looks like across about 50 tests.
8. **Teams:** no evidence that a team's drafting advantage persisted from 2005-11 to 2012-19. The rank correlation was
   -0.14, inside the luck-only range of -0.37 to +0.37 (e_computed_tables.md 8). With 30 franchises the test could only
   catch strong persistence (rho above about 0.37), so a modest one cannot be ruled out.

What this means for a future prospect rating model: start from a slot-like consensus rank (before the draft, Central
Scouting's final rank is the available proxy), then adjust with league-adjusted scoring over two seasons. Age within the class is a small, unconfirmed adjustment.
Expect only a modest gain over the consensus. Treat a model that "beats the draft" by a lot as a red flag.

## 1. Question, sample, outcome

- **Sample:** every player drafted 2005-2019 (3,192 players: 1,790 F, 1,070 D, 332 G). For a player drafted twice, only
  the later selection is kept (8 players). Two FORFEIT rows are dropped.
- **Outcome:** NHL regular-season games in the first 7 seasons after the draft (season start years Y..Y+6). "Regular" =
  200+. Secondary outcomes: 400+ GP, and NHL points per game among players with 100+ GP.
- **Models:** skaters only. 2,838 of the 2,860 skaters have an adjusted draft season (10+ games in leagues with a
  factor). Goalies are excluded from the models: only 7 of 332 reached 200 GP in 7 seasons, too few to model. Their hit
  rates by slot and by league are in e_computed_tables.md 1d and 2.
- **Train/test:** fit on classes 2005-12 (F 940 with 176 regulars; D 570 with 87). Test on classes 2013-19 (F 835
  with 166; D 493 with 64). No test-class outcome was used to fit any model or league factor. The league-factor fit does
  include the test classes' pre-draft seasons, and the 2005-12 draftees' seasons through 2025-26. A rolling refit that
  uses only seasons beginning before each test draft gives the same forward gain, +0.013 (f_predictor_tables.md 3b).

## 2. Features (pre-draft only)

All features come from regular-season stats of the draft season (the season ending in the draft year) and of the season
before (D-1), from the draft listing (height, weight, position, shot hand), from the birth date, and from international
tournaments played in the draft season (U18 worlds/Hlinka in April or August, WJC in December-January, men's worlds in
May). All of these happen before the June draft. Junior pages have no shots, ice time, plus-minus or xG, so none were used.

| Feature | Definition |
|---|---|
| draft slot | log(overall pick), plus its square in the slot models |
| adjusted production | log(1 + NHL-equivalent points per 82 games): each league's points x that league's factor (section 3), games-weighted across all domestic leagues played that season |
| raw PPG / goals / assists per game | in the player's main league (most games), unadjusted |
| goal share | goals / points (5+ points) |
| D-1 production, jump | the same adjusted production one season earlier; jump = draft season minus D-1 (2.4% have no D-1 line; flagged) |
| age on Sept 15 | of the draft year; split into **age within class** (0 = youngest possible, 1 = oldest) and **years overage** (0 = first-time eligible, 1, 2, 3+) |
| birth quarter | calendar quarter (Jan 1 youth-hockey cutoff) |
| height, weight | draft listing, standardized within F and D |
| games | games played in the draft season (all domestic leagues) |
| international | played U18 worlds/Hlinka (+ points per game there); played WJC or men's worlds/Olympics |
| league family | CHL (reference), USHL/USNTDP, NCAA, European men's league, European junior, US high school/Jr A/midget |
| position detail | centre (F); right shot (D) |

The draft-season league is the league with the most games that season. International events never count as a league;
they feed the international features instead. USNTDP rows (USHL schedule plus the U-18 schedule, or the USDP season total)
are merged into one line. Old and new labels for the same league in one season (for example 'Sweden-2' and
'HockeyAllsvenskan') are not double-counted. Full rules: draft_lib.py.

## 3. League equivalency factors (NHLe): our own, compared with Vollman

**Method.** We used every forward among the 2005-19 draftees who played 20+ games in two leagues, either in the same season
or in consecutive seasons. For each such pair, log(PPG in league B) - log(PPG in league A) = league B's level minus league
A's level, plus an age-specific development step for consecutive seasons. All leagues are solved together by weighted
least squares (a "network" NHLe), with the NHL fixed at 1. Factors are not tied to one path such as CHL -> NHL; they chain
through the AHL, NCAA, Europe and so on. Leagues with fewer than 40 pair-ends are pooled into their family. The model
features use a **leak-free** version: 2005-12 draftees' whole careers plus the later draftees' pre-draft seasons only.

| League | ours | Vollman 2017 | Wilson/Tulloch 2017 |
|---|---|---|---|
| KHL | 0.58 | 0.74 | 0.73 |
| SHL | 0.49 | 0.58 | 0.67 |
| AHL | 0.47 | 0.47 | - |
| Swiss NL | 0.44 | 0.43 | - |
| Liiga | 0.38 | 0.43 | 0.60 |
| Allsvenskan | 0.29 | - | 0.46 |
| NCAA (all) | 0.25 | 0.23-0.43 by conference | - |
| OHL / WHL / QMJHL | 0.17 / 0.16 / 0.14 | 0.30 / 0.29 / 0.25 | - |
| USHL / USNTDP | 0.14 / 0.14 | - | - |
| MHL / Finland U20 / Sweden J20 | 0.14 / 0.12 / 0.11 | - | 0.31 / 0.26 / 0.25 |
| Canadian Jr A / US high school | 0.08 / 0.05 | - | - |

(Factors from all 2005-19 careers; the leak-free values used in the models differ by at most 0.02. Full table with intervals:
f_predictor_tables.md 1.)

- The pro leagues line up with Vollman's: the AHL matches exactly, Swiss NL is close, NCAA sits at the low end of his
  conference range, and the SHL, Liiga and KHL come out 12-22% lower.
- Our junior factors are about 45% lower than the published ones (CHL 0.14-0.17 vs 0.25-0.30). Part of the reason is
  that our model separates out year-to-year development: forwards' PPG grows about x1.22 from age 18 to 19 and x1.17
  from 19 to 20. A plain "this season in junior vs next season in the NHL" ratio credits that growth to the league.
  Era and weighting differ too. Absolute NHLe values are therefore not comparable across methods, so do not mix factor sets.
- **Which set ranks prospects better?** Among draftees from the leagues Vollman covers (987 F, 559 D), our factors gave
  a slightly better AUC (F 0.734 vs 0.716; D 0.759 vs 0.747) and more information beyond slot (likelihood-ratio
  chi-square F 9.6 vs 5.7; D 14.9 vs 12.5). Raw PPG did worst (F 0.679, chi-square 2.2). These all-class figures are
  partly in-sample for 2005-12. On the test classes only (452 F, 247 D), ours still wins: F AUC 0.756 vs 0.728 vs 0.683
  raw, chi-square 9.4 vs 3.1 vs 0.5; D 0.791 vs 0.776 vs 0.748.
- Caveats: the factors come from drafted players only. A move up often follows a lucky season (regression to the mean),
  and defencemen's points were not used to fit them.

## 4. Results

### 4.1 One feature at a time (all classes 2005-19; full table f_predictor_tables.md 2a/2b)

"AUC alone" asks how well the feature ranks players on its own. "After slot" asks whether it still helps once draft slot
is known: an odds ratio per 1 standard deviation (SD), from a model that already holds the slot.

| Feature | F: AUC alone | F: odds ratio after slot (p) | D: AUC alone | D: odds ratio after slot (p) |
|---|---|---|---|---|
| adjusted production, draft season | 0.74 | **1.48** (<0.001) | 0.77 | **1.92** (<0.001) |
| adjusted production, D-1 | 0.69 | **1.39** (<0.001) | 0.73 | **1.64** (<0.001) |
| raw PPG, own league | 0.60 | 0.98 (0.81) | 0.66 | 1.31 (0.005) |
| jump D-1 -> draft season | 0.54 | 1.02 (0.81) | 0.54 | 1.02 (0.83) |
| goal share | 0.49 | 0.94 (0.43) | 0.53 | 1.06 (0.60) |
| age within class (older) | 0.52 | 0.88 (0.11) | 0.53 | 1.00 (0.99) |
| years overage (per SD; per year: F 1.62, D 1.88) | 0.45 | **1.37** (<0.001) | 0.47 | **1.48** (0.001) |
| height | 0.50 | **0.77** (<0.001) | 0.46 | **0.70** (<0.001) |
| weight | 0.53 | 0.85 (0.04) | 0.53 | 0.86 (0.16) |
| games played | 0.52 | 1.02 (0.79) | 0.53 | 1.04 (0.75) |
| played U18 worlds/Hlinka | 0.53 | 0.85 (0.02) | 0.59 | 1.13 (0.21) |
| PPG at U18 worlds/Hlinka | 0.54 | 0.92 (0.22) | 0.60 | 1.26 (0.008) |
| played WJC / men's worlds | 0.56 | 1.06 (0.44) | 0.57 | 1.19 (0.04) |
| from a European men's league | 0.54 | 1.18 (0.02) | 0.53 | 1.08 (0.44) |
| born Jul-Sep / Oct-Dec (vs Jan-Mar) | 0.52 / 0.53 | 1.26 (0.002) / 1.05 (0.52) | 0.49 / 0.55 | 0.97 (0.79) / 1.27 (0.01) |

Reading it: production is the only feature that is strong both alone and after slot, for both positions. Overage and
height carry information relative to slot: older and shorter draftees beat their slots (see bottom line 6). Birth-quarter and tournament results flip
between positions, so treat them as noise. About 50 tests were run here with no correction, so 2-3 results at p < 0.05
are expected by chance alone.

### 4.2 Models on the held-out classes 2013-19 (f_predictor_tables.md 3)

Each logistic regression was fitted on 2005-12, with an L2 penalty chosen by 5-fold cross-validation on those classes,
then scored once on 2013-19.

| Model | F: AUC | F: log loss | D: AUC | D: log loss |
|---|---|---|---|---|
| slot only | 0.861 | 0.331 | 0.889 | 0.262 |
| all stats, no slot | 0.811 | 0.400 | 0.842 | 0.306 |
| slot + production (2 seasons) + age | **0.875** | **0.321** | 0.892 | 0.258 |
| slot + all stats (20 features) | 0.871 | 0.326 | 0.899 | 0.266 |
| gradient boosting, slot + all stats | 0.848 | 0.352 | 0.841 | 0.290 |

Gain over slot only, with a paired bootstrap 95% CI:
- Forwards, lean model: AUC +0.013 (+0.002 to +0.025); log loss -0.009 (-0.018 to -0.001). This is a small, tentative
  gain: unpenalised the CI is -0.001 to +0.025, and the lean model is the best of four scored on the same test set. With
  rolling per-draft-year league factors it is +0.013 (+0.001 to +0.025), log loss -0.009 (-0.018 to +0.000).
- Forwards, all stats: AUC +0.010 (-0.004 to +0.025). Not distinguishable from zero.
- Defensemen, lean model: AUC +0.003 (-0.022 to +0.030). Defensemen, all stats: AUC +0.009 (-0.019 to +0.039), with log
  loss slightly worse. Neither is distinguishable from zero.
- Gradient boosting is worse than slot alone (F: AUC -0.014, CI -0.037 to +0.009; D: -0.048, CI -0.097 to -0.002), so
  nonlinearity does not help with this sample size.

**Calibration.** The average prediction matches reality for forwards (slot model 19.7% predicted vs 19.9% observed) and
runs a little high for defensemen (14.5-17.3% vs 13.0%; the test classes include the 56-game 2020-21 season). Calibration slopes for the logistic models are 1.1-1.25 for the forward models that include slot (1.51 without slot), which is slightly too cautious. For defensemen they
are 1.38-1.65, which is clearly under-confident: the predictions should be spread much wider.
Gradient boosting's slopes are 0.85-0.88, meaning it is overconfident. The fifths tables are in
f_predictor_tables.md.

### 4.3 What adds information beyond slot?

- **Yes:** league-adjusted production in the draft season and in D-1. These are two looks at the same skill: in the
  joint model neither stands out alone, but together they carry the gain.
- **Yes, relative to slot:** being older than first-time eligible (positive) and height (negative). Both shrink by
  roughly half once two seasons of production are in the model. Forward overage stays at 1.37 per year (p = 0.03), while
  D height largely disappears (f_predictor_tables.md 3c).
- **Exploratory only:** age within class for forwards, once production is held equal (section 4.4).
- **No:** goal share, the D-1 jump, games played, centre vs wing, right shot, league family, birth quarter, tournament
  appearances and tournament scoring.

### 4.4 At the same slot and production, do younger players do better? (f_predictor_tables.md 5)

| Group | n | odds ratio per year younger | 95% CI | p |
|---|---|---|---|---|
| Forwards, all | 1,775 | 1.88 | 1.02-3.46 | 0.04 |
| Forwards, first-time eligible | 1,388 | 1.88 | 0.95-3.73 | 0.07 |
| Defensemen, all | 1,063 | 1.00 | 0.43-2.32 | 0.99 |
| Defensemen, first-time eligible | 864 | 1.44 | 0.55-3.73 | 0.46 |

(Model: slot, adjusted production in two seasons, league family, and years overage for the 'all' rows.)

The age effect only shows up once production is held equal. Before that, the youngest third simply scores less and is
drafted a bit later (forwards: 9.6 vs 11.4 NHL-equivalent points per 82 for the youngest vs the oldest third).

By third (first-time-eligible forwards, observed vs expected from slot + production): youngest 23.1% vs 20.2% (1.14),
middle 17.5% vs 19.9% (0.88), oldest 23.9% vs 24.3% (0.98).

Verdict: exploratory. p = 0.04 is one of about 50 tests, the thirds are not monotone, and at the same slot without the
scoring control there is no effect. A modest benefit for young forwards is plausible but unconfirmed. In a rating model,
treat it as a small adjustment at most.

### 4.5 Goals vs assists at the same points (f_predictor_tables.md 6)

The model uses adjusted goals per 82 and adjusted assists per 82 together, with slot. Odds ratios are per 5 NHL-equivalent
goals or assists per 82:
- Forwards: goals 1.17, assists 1.46. Ratio 0.80 (0.44-1.46), p = 0.47.
- Defensemen: goals 3.48, assists 1.74. Ratio 1.99 (0.54-7.32), p = 0.30.

No detectable difference for either position. The intervals are wide, so a moderate difference cannot be ruled out.

### 4.6 Secondary outcomes (f_predictor_tables.md 7)

- **400+ GP:** stats do not add to slot (F test AUC 0.971 slot vs 0.962 with stats; D 0.969 vs 0.976, only 13 test events).
- **NHL points per game, among players who reached 100 GP:** slot explains little of it (test R² 0.18 for F, 0.12 for
  D). Adding production, goal share, age and league raises it to 0.24 and 0.17. (R² and AUC are different scales, so this is not compared with the 200+ GP gain.)

## 5. Limits

- **No skating, shots, ice time, xG or plus-minus for juniors.** Our "stats only" ceiling reflects box-score scoring,
  size and age only. Scouts see much more, and that is part of why slot wins.
- **Survivorship.** Only drafted players are in the data. Every "beyond slot" finding applies to players teams already
  chose. Undrafted free agents (and their hit rate) are outside it.
- **Opportunity bias.** Early picks get more chances, so some of slot's predictive power is self-fulfilling: games played
  is partly a team decision. The slot-adjusted comparisons partly control for this, but a late pick with the same talent
  may still get fewer games.
- **Outcome window.** We count 7 seasons and regular-season games only. Late bloomers after year 7 count as misses (see
  "200+ career to date" in e_computed_tables.md 1). So do Europeans who stay home (KHL, SHL), even if they become good
  players. The 2012-13 lockout (48 games) and the 2019-20/2020-21 COVID seasons (about 70 and 56 games) make 200 GP
  slightly harder for the affected classes.
- **League factors** are estimated from drafted players' moves, which are subject to regression to the mean and selection.
  Small leagues are pooled into families. Defencemen use the forward-based factors. Midget and high-school D-1 factors are
  rough.
- **Multiple testing:** about 50 univariate tests, with no correction. Trust what holds on the held-out classes and
  across both positions.
- **Audit:** blind-audited 12/17 (AUDIT_E_F.md, SOUND WITH FIXES). The fixes are applied here. The audit did not check
  the gradient-boosting and all-stats test metrics, the calibration fifths, the coefficient tables or section 4.6.

## 6. Not done

- Goalie model (too few regulars); goalie save% / GAA features are in the cache if wanted later.
- Central Scouting rank as a slot proxy for undrafted-year prospects: B's rankings cache exists (2008-25). This is the
  natural next step for a pre-draft rating model.
- Undrafted players (they would need a separate data pull).
