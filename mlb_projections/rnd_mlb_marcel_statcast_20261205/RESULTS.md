# MLB hitter Marcel, and five ways to beat it (R&D 2026-12-05)

Answer key for the author's MLB projections plan, phases 2-3 (`mlb_projections/PLAN.md`). He will rebuild this himself;
everything is shared openly. Research only; nothing ships.

**Short answer**
- **Tango's Marcel crushes the naive baselines.** On 2024-2026 its wOBA error is **29% lower than "last season"** and
  **21% lower than a plain 3-year average** (95% intervals well clear of zero, every season, every stat).
- **The preregistered combined model beats Marcel by 6.0% on wOBA** [95% CI 4.0-8.0%]. A second combined model, an
  amendment chosen on the tuning seasons before the test, got **7.3%** [5.3-9.2%]. Both sit inside the author's 3-8%
  ZiPS/Steamer yardstick (his figure; not checked here). With each method's overall bias removed (a hindsight diagnostic),
  the gains are 4.2% and 5.1%. About half the pooled gain comes from 2024, the year league offense dipped (greedy by
  season: -10.4 / -5.6 / -5.5%).
- **Most of that gain comes from part-time and fringe hitters.** Marcel regresses everyone toward the league average,
  but a hitter with little MLB history is usually worse than average (Marcel's bias for them: +.015 wOBA). Adding his
  translated minor-league line fixes most of it (-11.9% for hitters with under about one full season of MLB history).
  **For established regulars the gain is small:** -2.9% for the amendment model (interval [-5.9, -0.1]), -1.7% (not
  clear) for the preregistered one.
- **Three single ideas pass:** minor leagues (-5.2%), Statcast xwOBA (-2.6%), fitted aging (-2.5%). Statcast gives a
  modest, steady gain. Among hitters who ended up with 300+ PA it is -4.5%, but that subset is picked on the outcome; for
  regulars by prior playing time (4,500+ weighted PA, about 2.5 full seasons) it is -1.4%, not clear. Aging's gain
  is level only: with bias removed it is +0.2% (no ranking skill). **Two fail:** an era/league-level step (+0.5%,
  worse) and Steamer-style per-component regression (-0.2% on wOBA, no clear gain), although per-component regression
  clearly improves doubles (-5.5%) and triples (-2.6%).

Research only. **Blind-audited 12/5: SOUND WITH FIXES** (details at the end).

## How it was tested

- Rules written and hashed first: `PREREG.md` / `PREREG.sha256` (commit `8a597042`, 17:58 UTC), before any projection
  was computed. One amendment, also before the test read: `PREREG_AMENDMENT.md` (a Savant NaN bug found on tuning data, and
  the second combined model). The code and the tuning-only output were committed (`1c45f172`, `44d6d6f0`) before the single
  test run.
- **Marcel exactly per Tango** (`tangotiger.net/archives/stud0346.shtml` and its comments): 5/4/3, add **1,200 PA in
  5/4/3-weighted units** of the player's own league average (each season's non-pitcher rate, weighted by 5/4/3 x his PA
  that season; Tango's reliability column confirms the unit, e.g. Abreu .87 = 12 x 685 / (12 x 685 + 1,200)), age step
  **peak 29: +.006 a year under, -.003 a year over** (the original post had the sign backwards; Tango fixed it in the comments:
  "it should be 29 - age"), applied "to everything, except PA and AB" (so literal Marcel also *raises* a young hitter's
  K%), PA = 0.5 PA1 + 0.1 PA2 + 200. Nothing in Marcel is tuned.
- Per component, per PA: 1B, 2B, 3B, HR, unintentional BB, IBB, HBP, SO, SF, SH, catcher's interference. Then OBP, and
  wOBA with one fixed weight set (FanGraphs 2023), so wOBA is a pure function of the components.
- **Pitchers batting removed** (Tango did this): pre-2022 seasons hold about 5,000-5,400 pitcher PA a year. `positions.csv`
  (MLB Stats API primary position); pitcher = primary P and never 100+ PA in a season (keeps Gose, Brett Phillips and the
  other converted position players; Ohtani is a two-way player and stays in).
- **Graded:** non-pitchers with at least 1 PA in the target season and at least 1 MLB PA in the three seasons before.
  Errors weighted by target-season PA. Test: 2024 (from <=2023), 2025 (from <=2024), **2026 (from <=2025, the main test)**;
  1,649 player-seasons, 744 players, 504,597 PA.
- **Tuning seasons: 2018-2023 targets only.** Aging curves and minor-league translation factors use seasons <=2023 only.
- **Pass rule (wOBA):** pooled 2024-26 RMSE change with a player-bootstrap 95% CI entirely below zero (2,000 resamples, a
  player's three test seasons move together, seed 7) and no test season more than 1% worse.

## 1. Marcel vs naive baselines (test seasons)

| Stat | Marcel RMSE | Last season | 3-yr unweighted | Marcel vs last [95% CI] | Marcel vs 3-yr [95% CI] |
|---|---|---|---|---|---|
| wOBA | **.0370** | .0523 | .0468 | **-29.3%** [-33.6, -25.1] | **-21.0%** [-26.3, -16.2] |
| OBP | **.0345** | .0496 | .0440 | -30.5% [-35.8, -25.3] | -21.5% [-27.7, -15.8] |
| HR/PA | **.0120** | .0158 | .0139 | -24.4% [-27.4, -21.6] | -14.0% [-17.0, -11.1] |
| K/PA | **.0400** | .0539 | .0483 | -25.9% [-33.3, -17.4] | -17.2% [-24.4, -9.9] |
| BB/PA | **.0224** | .0293 | .0261 | -23.4% [-26.7, -20.0] | -14.1% [-17.8, -10.6] |

By season (wOBA RMSE, 2024 / 2025 / 2026): Marcel .0382 / .0363 / .0365; last season .0544 / .0474 / .0548; 3-yr
.0482 / .0437 / .0484. Marcel wins every season and every stat (1B, 2B, 3B, HBP too). Full table: `out/run_study.txt`.

These RMSEs are on per-PA rates, so they include a lot of luck: a .330 true-talent hitter's wOBA over 600 PA has a
standard deviation of about .020 from chance alone. No method can get close to zero.

Marcel's one weakness here is **level: it projects too high** (wOBA bias +.009 pooled; +.013 in 2024, when league offense
dipped). The bias is largest for hitters with little MLB history (+.015), who are worse than the league average Marcel
pulls them toward.

## 2. Each idea vs Marcel (test seasons pooled)

RMSE change vs Marcel, negative = better. "By season" = 2024 / 2025 / 2026. "No bias" = the change after removing each
method's own average error within each season (ranking skill without the level).

| Idea | Stat | Tuning (2018-23) | **Test change [95% CI]** | By season | No bias | Verdict |
|---|---|---|---|---|---|---|
| a. Statcast (xwOBA, xBA) | **wOBA** | -2.1% | **-2.6%** [-3.7, -1.6] | -3.6 / -1.7 / -2.4 | -3.7% | **PASS** |
| | OBP | -2.5% | -3.3% [-4.3, -2.3] | -4.7 / -2.7 / -2.5 | -2.4% | pass |
| b. Per-component regression | **wOBA** | +0.4% | -0.2% [-0.9, +0.5] | -0.2 / -0.4 / -0.1 | +0.1% | FAIL (no clear gain) |
| | K% | | -0.9% [-3.0, +1.2] | -0.9 / -0.1 / -1.9 | -1.3% | no clear gain |
| | 2B | -4.1% | -5.5% [-6.7, -4.2] | -6.1 / -5.5 / -5.0 | -5.4% | pass |
| | 3B | -2.4% | -2.6% [-4.8, -0.1] | -0.7 / -3.6 / -3.7 | -2.3% | pass |
| | BB% | | +0.4% [+0.0, +0.8] | +0.7 / +0.3 / +0.2 | +0.4% | worse |
| c. Era / league level | **wOBA** | +0.0% | +0.5% [+0.1, +0.9] | +2.5 / -1.3 / -0.1 | -0.3% | FAIL (worse) |
| | HR | | +0.4% [+0.2, +0.7] | +1.6 / -0.3 / +0.1 | -0.1% | worse |
| d. Fitted aging | **wOBA** | -2.8% | **-2.5%** [-3.8, -1.2] | -5.1 / -0.3 / -1.8 | +0.2% | **PASS (level only)** |
| | OBP | | -1.8% [-3.0, -0.6] | -5.1 / -0.7 / +0.6 | -0.1% | pass (level only) |
| | HR | | -0.4% [-1.2, +0.4] | -1.5 / +1.0 / -0.9 | +0.4% | no clear gain |
| | K% | | -0.8% [-1.7, +0.1] | -1.7 / -0.8 / +0.1 | -0.6% | no clear gain |
| e. Minor leagues | **wOBA** | -3.4% | **-5.2%** [-6.4, -4.1] | -5.5 / -5.7 / -4.5 | -3.8% | **PASS** |
| | OBP | | -4.4% [-5.5, -3.2] | -4.5 / -5.1 / -3.4 | -3.4% | pass |
| | HR | | -5.2% [-6.4, -4.0] | -6.5 / -4.8 / -4.3 | -4.6% | pass |
| | K% | | -4.4% [-6.8, -2.1] | -3.8 / -2.6 / -7.2 | -5.2% | pass |
| | BB% | | -2.9% [-4.1, -1.6] | -4.2 / -3.4 / -1.4 | -3.0% | pass |
| **Combined (prereg)** | **wOBA** | -2.7% | **-6.0%** [-8.0, -4.0] | -9.3 / -4.5 / -4.0 | -4.2% | **PASS** |
| | OBP | -1.9% | -3.7% [-5.8, -1.8] | -7.3 / -3.7 / -0.2 | -3.0% | pass |
| | HR | -3.9% | -5.1% [-6.6, -3.5] | -7.4 / -3.5 / -4.6 | -4.4% | pass |
| | K% | -7.3% | **-7.2%** [-9.6, -4.7] | -7.4 / -5.3 / -9.3 | -7.3% | pass |
| | BB% | | -2.7% [-4.1, -1.2] | -4.5 / -3.4 / -0.5 | -2.7% | pass |
| **Combined (amendment, greedy)** | **wOBA** | -5.0% | **-7.3%** [-9.2, -5.3] | -10.4 / -5.6 / -5.5 | -5.1% | **PASS** |
| | OBP | -4.3% | -4.7% [-6.7, -2.8] | -8.5 / -4.6 / -1.1 | -4.0% | pass |
| | HR | -3.9% | -5.1% [-6.6, -3.5] | same as prereg | -4.4% | pass |
| | K% | -7.0% | -6.9% [-9.0, -4.6] | -7.3 / -4.9 / -8.7 | -6.9% | pass |

Statcast touches only wOBA and OBP; per-component regression leaves 1B, HR and HBP unchanged (their tuned K was 1,200).
7 primary tests (5 ideas + 2 combined models) and ~30 secondary cells, with no correction for multiple tests. The passes are mostly far from the
line; the ones to read with care are per-component 3B (interval ends at -0.1%) and the greedy model for regulars (below).

### Full grades, wOBA (test pooled)

| Method | MAE | RMSE | Bias | Correlation | RMSE, no bias |
|---|---|---|---|---|---|
| Last season | .0370 | .0523 | +.0009 | .362 | .0520 |
| 3-yr unweighted | .0334 | .0468 | +.0025 | .363 | .0467 |
| **Marcel** | .0278 | .0370 | +.0086 | .467 | .0359 |
| a. Statcast | .0270 | .0360 | +.0099 | .516 | .0345 |
| b. Per-component K | .0277 | .0369 | +.0081 | .460 | .0359 |
| c. Era | .0280 | .0372 | +.0087 | .462 | .0358 |
| d. Fitted aging | .0271 | .0361 | -.0008 | .459 | .0359 |
| e. Minor leagues | .0264 | .0351 | +.0056 | .520 | .0345 |
| Combined (prereg) | .0262 | .0348 | -.0040 | .519 | .0344 |
| **Combined (greedy)** | **.0259** | **.0343** | -.0034 | **.535** | **.0340** |

Every other stat is in `out/run_study.txt`; machine-readable verdicts are in `out/test_verdicts.csv`.

### What the combined models are

- **Preregistered rule** (a candidate enters for a component if it lowered that component's tuning RMSE): era scaling on
  1B/2B/3B/IBB/HBP/K/SH; minor leagues at full weight (m = 1.0); fitted aging active on 1B, 2B, 3B, HR, uBB and K (IBB, SF, SH and CI get no aging; HBP keeps Tango's step);
  per-component K re-tuned in that structure (1B 1,200, 2B 7,200, 3B 1,800, HR 1,200, uBB 900, IBB 3,600, HBP 1,200, **K
  900**, SF 7,200); Statcast beta .2 (K_a 2,400), none on OBP. On tuning it was *weaker* than minor leagues alone
  (-2.7% vs -3.4%): era scaling and per-component K each help their own component but hurt wOBA once combined.
- **Amendment (greedy on tuning wOBA, decided before the test):** minor leagues, then fitted aging, then Statcast
  (beta .4, K_a 2,400; OBP beta .2). No era step, no per-component K. Best on tuning (-5.0%) and on test (-7.3%).
- **K% is where the prereg model wins** (-7.2% vs -6.9%): per-component regression lets K% keep more of the player's own
  record (K 900 vs 1,200) and the era step helps K a little.

## 3. Where the gain comes from (exploratory, `diagnostics.py`, not preregistered)

wOBA RMSE change vs Marcel by **prior** MLB playing time (5/4/3-weighted PA in the three seasons before; three full
600-PA seasons = 7,200). This splits on the past, not on the outcome.

| Prior MLB history | Rows / target PA | Marcel RMSE, bias | Statcast | Aging | Minor leagues | Combined (prereg) | Combined (greedy) |
|---|---|---|---|---|---|---|---|
| Light (<1,500, ~<1 season) | 518 / 83k | .0507, +.015 | -3.8% [-5.7, -2.0] | -3.9% | **-11.9%** [-14.7, -9.0] | -12.9% [-16.7, -9.1] | **-13.9%** [-17.9, -9.9] |
| Middle (1,500-4,500) | 582 / 164k | .0363, +.008 | -3.0% [-5.0, -1.4] | -2.5% | -4.8% [-6.9, -2.8] | -4.9% [-8.6, -1.2] | -6.4% [-9.9, -2.7] |
| Regulars (4,500+) | 549 / 258k | .0318, +.007 | -1.4% [-3.3, +0.5] | -1.3% [-4.1, +1.3] | -0.5% [-1.1, +0.1] | -1.7% [-4.9, +1.6] | **-2.9%** [-5.9, -0.1] |

(Per-component K for regulars: -1.2% [-2.2, -0.2]; era: +0.8% worse.)

- **The headline gain is mostly part-timers.** Marcel's regression target, the league average, is too high for them. The
  minor-league line gives a lower, player-specific target.
- **For regulars nothing is big.** The greedy model's -2.9% just clears zero; the preregistered one doesn't.
- **Hitters with 300+ PA in the target season** (conditions on the outcome, so it favours methods that rate eventual
  regulars highly; read it as a sanity check): Statcast **-4.5%** [-6.4, -2.6], minor leagues -4.1% [-6.0, -2.3], greedy
  -2.1% [-5.6, +1.3], prereg combined -0.4% [-4.0, +3.3], aging +1.6% [-0.9, +4.0]. For the hitters fans look at,
  Statcast's edge in this subset is larger than in the prior-history split.
- **Aging is level, not skill.** Per-season wOBA bias: Marcel +.013 / +.006 / +.007; fitted aging +.003 / -.003 / -.003.
  It fixed Marcel's 2024 over-projection (league offense dipped: graded hitters .311 in 2024 vs .314 in 2025-26) and with
  bias removed it adds nothing. Both combined models carry the fitted aging and now project slightly **low** in 2025-26
  (-.005 to -.007).

## 4. What helped, what didn't, why

**Minor leagues (e).** Translation factors from hitters who moved up (MiLB season >= 100 PA paired with the same or next
MLB season >= 50 PA, all <= 2023; 2,220 AAA pairs, 504 AA pairs), each relative to its league rate that season:

| MLB equivalent of a AAA / AA rate | 1B | 2B | 3B | HR | uBB | K | HBP |
|---|---|---|---|---|---|---|---|
| AAA | .94 | .84 | .92 | **.69** | .89 | **1.19** | 1.00 |
| AA | .93 | .81 | .93 | **.65** | .87 | **1.32** | 1.01 |

A AAA home run rate is worth about 69% of itself in MLB; a AAA strikeout rate rises 19%. Tuning chose full weight (m =
1.0, the top of the preregistered grid, so the best weight may be higher). Minor-league seasons count as much as MLB
seasons once translated. For **rookies** (no MLB PA in the prior three seasons; exploratory, 309 test rows): the translated
line beats the plain league average on wOBA by 3.2%, HR by 13% and K% by 24%. Rookies are not in the graded population
above.

**Statcast (a).** Tuning chose beta .6 with 600 weighted PA of shrinkage: move about 60% of the way from wOBA toward
xwOBA, after regressing the gap. xwOBA keeps the quality of contact and drops some of the luck in where the ball landed.
Its gain is larger in the 300+ PA subset (-4.5%), which is selected on the outcome; by prior history, for hitters with
4,500+ weighted PA (about 2.5 full seasons) behind them, it is -1.4% [-3.3, +0.5], not clear. For that group the only clear single gain is
per-component regression (-1.2% [-2.2, -0.2]).

**Fitted aging (d).** Delta-method curves (pairs <= 2023, both >= 100 PA) relative to age 21, log scale: HR flat to 27,
then -6% at 29, -26% at 33, -44% at 37; K% *falls* about 20% from 21 to 27, then climbs again after 31; walks rise to
about 29; triples fall steadily from 21. Tango's single step (+.6% / -.3% a year, every component) misses the shape: young
hitters' strikeouts drop, older hitters' power fades much faster than .3% a year. Tuning shrank the K and walk curves (lambda .25) and the HR and 2B curves (.75), and steepened the 1B and 3B curves (1.25). Survivor bias is not corrected. The test gain is all level (above).

**Per-component regression (b).** What the year-to-year reliability says (consecutive seasons, both >= 300 PA, <=2023,
n 1,219):

| | K% | uBB% | 1B | HBP | HR | 3B | 2B | SF | BABIP |
|---|---|---|---|---|---|---|---|---|---|
| Year-to-year r | **.83** | .71 | .66 | .65 | .61 | .45 | **.28** | .12 | **.43** |
| Implied regression (PA of average, one season) | 108 | 211 | 276 | 283 | 334 | 634 | 1,351 | 3,715 | |
| Tuned K (5/4/3-weighted PA; Marcel = 1,200) | **300** | 900 | 1,200 | 1,200 | 1,200 | 3,600 | **7,200** | 7,200 | |

That is the phase-1 lesson in numbers: **K% sticks, BABIP and doubles don't.** Per-component regression wins clearly
on 2B and 3B, but wOBA is a blend of components and the gains wash out (-0.2%, no clear gain). Tuning each K on its own
component is not the same as tuning for wOBA.

**Era step (c).** Rescaling old seasons to last season's league rate made wOBA worse (+0.5%, with 2024 +2.5%). The league's
2015-26 rates move year to year (2019's record 6,776 HR, then 5,215 in 2022) without a trend that carries forward,
so the latest season is a noisy target. It does nothing for 2026's 22.1% K rate because the K rate barely moved (22.2% in
2025).

**PA forecast (Marcel's 0.5 / 0.1 / +200).** Scored on every projected hitter (no target-season row = 0 PA): 39-43% of
them get no MLB PA the next year, so Marcel is +137 PA high on average (MAE 181 vs 91-97 for "same PA as last season").
For regulars (400+ PA last season, about 210 a year) Marcel and "same as last season" tie (MAE 136-145 vs 138-151), with
Marcel about +60 PA high. Playing time is the weakest part of Marcel; it was not a test candidate here.

## 5. Rays 2027 (illustration, from <=2026; `out/rays_2027.csv`, `out/rays_breakdown.txt`)

2026 Rays non-pitchers with 50+ PA. Marcel vs the greedy combined model (the prereg combined is within .003 wOBA of it except
Simpson .299, Mullins .283 and Palacios .300). Projected HR = rate x Marcel's PA.

| Player | Age 2027 | 2026: PA / HR / wOBA / K% | Marcel PA | wOBA Marcel / best | OBP Marcel / best | HR Marcel / best | K% Marcel / best |
|---|---|---|---|---|---|---|---|
| Junior Caminero | 23 | 702 / 42 / .371 / 18.4 | 616 | .365 / .343 | .345 / .328 | 36 / 33 | 20.1 / 19.4 |
| Yandy Díaz | 35 | 686 / 22 / .347 / 14.3 | 608 | .337 / .327 | .345 / .337 | 19 / 17 | 15.2 / 15.7 |
| Jonathan Aranda | 29 | 668 / 22 / .344 / 24.4 | 576 | .346 / .333 | .356 / .343 | 19 / 18 | 24.1 / 25.0 |
| Chandler Simpson | 26 | 612 / 0 / .302 / 7.8 | 550 | .308 / .290 | .334 / .321 | 3.4 / 2.9 | 11.5 / 10.8 |
| Cedric Mullins | 32 | 502 / 15 / .278 / 19.3 | 501 | .294 / .277 | .295 / .286 | 16 / 15 | 21.0 / 21.3 |
| Taylor Walls | 30 | 433 / 2 / .276 / 24.2 | 448 | .276 / .268 | .299 / .292 | 5 / 5 | 23.5 / 23.7 |
| Richie Palacios | 30 | 399 / 10 / .313 / 17.0 | 404 | .312 / .294 | .332 / .316 | 10 / 9 | 19.4 / 20.1 |
| Jonny DeLuca | 28 | 370 / 11 / .313 / 21.1 | 391 | .305 / .282 | .304 / .289 | 10 / 9 | 21.6 / 21.1 |
| Nick Fortes | 30 | 323 / 6 / .298 / 13.9 | 386 | .288 / .276 | .295 / .287 | 8 / 7 | 16.7 / 16.9 |
| Ben Williamson | 26 | 286 / 3 / .278 / 18.9 | 372 | .291 / .284 | .310 / .302 | 6 / 5 | 21.2 / 21.6 |
| Ryan Vilade | 28 | 278 / 11 / .323 / 23.4 | 340 | .310 / .294 | .313 / .297 | 12 / 10 | 23.3 / 24.2 |
| Victor Mesa Jr. | 25 | 262 / 14 / .351 / 20.2 | 335 | .338 / .303 | .329 / .299 | 14 / 12 | 21.2 / 21.9 |
| Jake Fraley | 32 | 97 / 2 / .287 / 29.9 | 270 | .307 / .285 | .317 / .300 | 6 / 6 | 22.0 / 22.3 |

(wOBA here uses fixed 2023 FanGraphs weights, so it reads a few points off FanGraphs' own season numbers.)

What each idea does to the three PLAN examples (`out/rays_breakdown.txt`):
- **Caminero (23):** Marcel .365 -> best .343. The biggest single cut is **fitted aging (-.014)**: Tango's step gives a
  23-year-old +3.6% on every rate; the fitted curve says HR and 1B barely grow after 21-23. Statcast cuts .006 (his xwOBA ran
  .011 under his wOBA) and his 236 PA of 2024 AAA cut .006. **Caveat:** for hitters 25 and under, the combined model
  projected .006 *too low* on the test seasons (Marcel .010 too high), so the truth for Caminero likely sits in between. Marcel
  also projects his K% *up* (18.4% -> 20.1%) because Tango's age step multiplies strikeouts too; the fitted curve has young
  hitters' K% falling.
- **Díaz (35):** Marcel .337 -> best .327, almost all from aging (Tango takes only .3% a year past 29; the fitted HR curve
  drops about 7% a year in the mid-30s before the lambda .75 shrink).
- **Simpson, the speed profile Marcel handles badly:** 0 HR in 1,053 MLB PA, yet Marcel projects 3.4 HR because it pulls
  his 0% HR rate toward the league's ~3% with 1,200 PA of average. Per-component regression can't fix that (HR's K stays
  1,200); a true 0-power hitter needs a model that knows *why* (launch angle, exit velocity). His K% (7.8%) is pulled toward
  the league's 22% (Marcel 11.5%); per-component K regression keeps more of it (9.5%). **Statcast hurts him most** (-.014):
  his xwOBA runs .026 under his wOBA, because xwOBA credits speed only on topped and weakly hit balls, and Simpson beats
  out grounders. Statcast's "he was lucky" reading is wrong for elite runners. A sprint-speed term would be the next test.
- **Mesa Jr. (25):** the clearest minor-league case. 627 AAA PA in 2024-26 vs 300 MLB PA; his translated AAA line is weaker
  than his 2026 MLB debut (.351), so the minor leagues cut .021.

## Caveats

- **Amendment:** the greedy combined model was added after seeing tuning results (never test results); the preregistered
  combined stays the headline. The Savant NaN fix was a bug found on tuning data (the Statcast grid silently returned beta 0).
- **Savant's xwOBA is today's formula,** fit on league-wide batted balls that may include later seasons. That is a league
  mapping, not player outcomes, but it is a small leak in favour of Statcast. 2015 Statcast missed some batted balls.
- **Aging curves and translation factors** were fit on seasons <= 2023, overlapping the tuning targets (as in the NHL study);
  the test seasons are untouched. Survivor bias in the delta method is not corrected (lambda absorbs some of it).
- **2020 (60 games)** is in the history and a tuning target as is; weighting by PA handles its size.
- **Fixed wOBA weights** (2023) for every season; Savant's wOBA uses each season's weights. The gap (xwOBA - wOBA) is
  taken on Savant's scale, so the mismatch is small.
- **The player bootstrap covers player-to-player noise,** not season-to-season swings (only 3 test seasons). 2024 carries
  the biggest gains (the league-level dip), which is why the bias-removed numbers matter.
- **Only hitters who also batted in the prior three seasons are graded.** Rookies are reported separately (exploratory).
- **Traded players** are one combined row (the data's design), so a team switch mid-season is invisible; the Rays list
  only shows players whose whole 2026 was with Tampa Bay.
- The minor-league weight hit the top of its grid (1.0), so the minor-league gain may be understated. The per-component K
  for 2B and SF also sits at the top of its grid (7,200).
- **Only 3 test seasons, one of them a level-shift year (2024).** About half the pooled gain comes from 2024.
- **Grading rule:** only hitters with at least 1 PA in the target season are graded, so the part-timer gain depends on
  who got called up. One 2025 row with an undefined wOBA (zero denominator) is dropped for every method.
- **Bias-removed numbers** subtract each method's own mean error in the target season: a hindsight diagnostic of
  ranking skill, not a usable method.
- **Pitcher flag** ("never 100+ PA in any season") looks at all seasons including 2024-26, and `positions.csv` is today's
  primary position. In practice it changes nothing (7 converted position players kept as hitters; 2-7 pitcher PA a year
  remain in 2024-26).
- **Forking paths:** the greedy rule was written after seeing that the preregistered combined model was weak on tuning
  (never on test). It is quoted second, as an amendment.

## Reproduce

```
cd mlb_projections/rnd_mlb_marcel_statcast_20261205
python fetch_positions.py                       # positions.csv (committed; MLB Stats API)
python -W ignore run_study.py --derive-only     # tuning only -> out/derive_only.txt
python -W ignore run_study.py > out/run_study.txt
python -W ignore diagnostics.py > out/diagnostics.txt
python -W ignore rays_breakdown.py > out/rays_breakdown.txt
```
Reads only the three CSVs in `~/sql_practice/mlb/` plus `positions.csv`. Runs in seconds. `out/test_rows.csv` (per-row
projections) is git-ignored and regenerated.

## Blind audit (12/5, fresh agent, own code from the CSVs)

**Verdict: SOUND WITH FIXES.** No leakage and no computational error found. Independent recompute: 1,649 graded rows /
504,597 PA (match); Marcel wOBA RMSE .036989 (claimed .03699), by season .038193 / .036252 / .036464 (match), bias +.008608,
last season .052301, Marcel vs last -29.28%; minor leagues -5.22% (claimed -5.24%), Statcast -2.631% (-2.63%), fitted aging
-2.56% (-2.49%), greedy combined -7.27% (-7.28%); translation factors match to three decimals. Small gaps come from the
auditor's own age fallback and tie-breaking. History uses only t-1..t-3 for MLB, MiLB and Savant; no duplicate rows; AA and
AAA rows of one season are kept apart; curves and translation factors use seasons <= 2023; tuning calls only 2018-2023.
Prereg hash OK; commit order prereg -> code + tuning output -> results holds, and file times put the single test run
after the code commit (provable from file times, not from git alone). The amendment file first appears in the code commit,
and its timestamp is that commit's time.
**Fixes applied:** the Statcast "best add for everyday players" claim softened (it came from the 300+ PA subset that is
picked on the outcome); "three full seasons" corrected to 4,500+ weighted PA (~2.5 seasons); lambda > 1 described as
steepening, not shrinking; the 3-8% yardstick attributed to the author; the 2B/SF grid edge, the 2024 share of the gain,
the grading-rule and pitcher-flag caveats added; 7 primary tests, not 6; pitcher PA 5,000-5,400 a year, not 5,600;
which components get fitted aging spelled out; bias-removed numbers labelled a hindsight diagnostic.
