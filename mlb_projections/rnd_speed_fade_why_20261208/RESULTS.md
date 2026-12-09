# Why the sprint speed / (wOBA - xwOBA) link faded (R&D 2026-12-08; audit status at the bottom)

Research only; nothing ships. Rules hashed first (`PREREG.md` / `PREREG.sha256`, commit `154611c5`); code committed (`74e7c2c1`; its message says
"kNN tuning output", but `out/` is git-ignored, so the tuning output was NOT in that commit, found by the audit), then the wOBA recode + smoke mode (permuted speeds, see Deviations), then one real run. Files: `extract.py` (raw day files ->
one row per PA, kept outside the repo in `~/sql_practice/statcast_events/`), `xstat.py` (speed-free expected wOBA + per player-season sums),
`analyze.py` (every statistic), `out/` (`results.txt` = full printout; `season_table.csv`, `fade_shares.csv`, `h1a_speed_credit.csv`,
`fifth_table.csv`, `player_seasons.csv`; force-added after the audit, since `out/` is git-ignored repo-wide). Gap here = **wOBA - xwOBA** (positive = beat the expected stat; fast runners positive).
Population: 300+ PA with a sprint speed (3,036 player-seasons 2015-26 excl. 2020; 2020 = 283 at 111+ PA, flagged, in no era).
Eras: early 2015-19, mid 2021-24, late 2025-26; era value = mean of season values; 95% intervals = 2,000 player bootstrap draws.

## Short answer
**The fade is real, not a Savant method change.** Savant's xwOBA, as served today, gives topped / weakly hit balls a sprint-speed credit in
**every** season 2015-2026 (so old seasons were recomputed), and that credit is about the same size throughout. Measured against my own
speed-free expected wOBA (launch speed + angle only), fast hitters' edge also halved: slope 6.9 -> 3.5 wOBA points (x1000) per ft/s,
r .46 -> .25. Savant's credit takes out a roughly fixed ~2.6-3.1 points per ft/s, so what is left over for the card's correlation fell from
3.9 to 0.9 (r .28 -> .06). About a quarter of the fade is a tracking artefact (balls the 2015-19 TrackMan system did not track); the rest is
spread over ground balls, line drives and fly balls, and this study cannot say why.

| | early 2015-19 | mid 2021-24 | late 2025-26 | fade late - early |
|---|---|---|---|---|
| r(speed, wOBA - Savant xwOBA) (the card) | +.279 [.216, .339] | +.153 | +.061 [-.037, .160] | -.218 [-.334, -.105] |
| slope, Savant gap (x1000 per ft/s) | +3.85 [2.95, 4.75] | +2.09 | +0.87 [-0.53, 2.22] | **-2.99 [-4.68, -1.41]** |
| r(speed, wOBA - **own speed-free** xwOBA) | +.463 [.408, .515] | +.336 | +.246 [.149, .334] | -.217 [-.324, -.115] |
| slope, own gap | +6.88 [6.00, 7.72] | +4.85 | +3.54 [2.14, 4.85] | **-3.34 [-4.99, -1.81]** |
| slope of Savant's credit (own x - Savant x) | -3.06 [-3.24, -2.88] | -2.71 | -2.57 [-2.79, -2.36] | +0.49 [+0.21, +0.77] |

Reproduction: the card's per-season r's are reproduced exactly (2015 .283, 2016 .329, 2017 .232, 2018 .254, 2019 .299, 2021 .177,
2022 .158, 2023 .125, 2024 .151, 2025 .065, 2026 .058). Accounting checks: G_sav = G_own + A + B + C to machine precision.

## H1 (a speed credit that changed over time): not supported
- **Documentation.** MLB.com glossary: xwOBA uses exit velocity, launch angle "and, on certain types of batted balls, Sprint Speed ... As
  of 2019, 'topped' or 'weakly hit' balls also incorporate a batter's seasonal Sprint Speed." A FanGraphs piece quotes the Statcast note
  ("As of January 2019, xBA now factors in a batter's seasonal Sprint Speed on 'topped' or 'weakly' hit balls") and said in 2019 that the
  per-pitch search data did not carry it. No public statement on recomputing old seasons was found, so it was tested.
- **H1-a: Savant now credits speed in every season, including 2015-18.** On topped/weak balls (`launch_speed_angle` 1-2), Savant's
  per-event expected wOBA minus my speed-free value rises by **+10.6 to +14.0 (x1000) per ft/s in every season** (2015 +12.6 [12.0, 13.2],
  2018 +12.5, 2021 +13.1, 2025 +11.5, 2026 +10.8); on all other batted balls it is about zero (-0.5 to +0.4). The per-event values now carry
  the credit (unlike what FanGraphs saw in 2019), and the leaderboard matches them: B (leaderboard minus per-event) has a slope of -0.04
  to +0.02 every season. So the leaderboard's 2015-18 xwOBA was recomputed with the speed-aware model.
- **H1-b: the speed link does not stay at the old strength with a speed-free x-stat.** Own-gap slope falls -3.34 [-4.99, -1.81] (CI
  excludes 0; larger than half the Savant fade), r .463 -> .246 (the audit's binned x-stat: .452 -> .225, so read late as about .23-.25). Exact partition of the Savant slope fade (-2.99): **real part (own gap)
  -3.34 = 112% [102, 136]; Savant's credit +0.49 = -17% [-44, -6]** (it shrank slightly, which works *against* the fade); leaderboard vs
  per-event 0%; alignment C +5% [-1, 13]. Pre-registered verdict: measurement **explains none** (its CI lies below zero, a case the
  PREREG rule did not name; I read it as "none, and slightly the other way"). Mid vs early is the same picture (real 115%, credit -20%).
- **Sensitivities agree:** k = 50 neighbours: own slope fade -3.33, r .459 -> .241; one model pooled over all seasons: -2.41
  [-4.07, -0.82], r .433 -> .254; Savant's per-event x on my wOBA recode: -2.85.

## Where the real part went (class split of the own-gap slope, late vs early; shares of the Savant fade)
| batted-ball class | early slope | late slope | Delta (x1000) | share of the -2.99 |
|---|---|---|---|---|
| untracked BIP (TrackMan 2015-19 only; 7-10% of BIP) | +0.74 | 0 | -0.74 [-0.88, -0.61] | 25% [15, 53] |
| ground balls (non-bunt, tracked) | +4.79 | +4.01 | -0.78 [-1.73, +0.17] | 26% [-8, 57] |
| line drives | +1.38 | +0.46 | -0.92 [-1.64, -0.24] | 31% [10, 59] |
| fly balls + pop-ups | -0.12 | -1.28 | -1.16 [-2.28, -0.07] | 39% [3, 69] |
| bunts | +0.09 | +0.35 | +0.26 [+0.10, +0.44] | -9% |

- **Untracked balls (a measurement piece, but tracking, not Savant's method):** 2015-19 had 7-10% of batted balls with no or default
  launch data (my rule: blank, or an (EV, LA) pair holding > 0.1% of the season); from 2020 (Hawk-Eye) 0%. Fast hitters beat the
  bb_type average on those, so this piece exists only in the early era. It is ~25% of the fade, with the caveat that my value for these
  balls (season bb_type mean) is not Savant's (Savant's per-event values for them carry their own imputed launch data plus the credit).
- The **2025-26 step** (Savant slope 2.09 mid -> 0.87 late) sits mostly in fly balls/pop-ups (-0.21 -> -1.28: fast hitters now do worse on
  fly balls than launch data predicts) and line drives (0.91 -> 0.46); ground balls did not fall further (3.87 -> 4.01). Not explained here.
- **The r fade is almost all slope:** Delta ln r = -1.51 = slope -1.49 + narrower speed spread -0.12 - narrower gap spread (-0.10). The
  population's speed sd went 1.43-1.48 (2015-19) -> 1.27-1.34 (2024-26), about 8% of the r fade, offset by a narrower gap spread.

## H2 Real game changes (descriptive; consistent-with, not causal)
Ground-ball residual (actual minus speed-free expected, per non-bunt GB), by speed fifth:

| | early 2015-19 | 2021-22 | 2023-24 | 2025-26 | change 23-24 minus 21-22 |
|---|---|---|---|---|---|
| fastest fifth | +.035 | +.029 | +.029 | +.030 | -.000 [-.009, +.009] |
| slowest fifth | -.035 | -.026 | -.016 | -.022 | +.010 [+.001, +.020] (lower bound borderline: the audit's recompute with a different x-stat gave +.009 [-.001, +.019]) |
| fast minus slow | +.071 | +.055 | +.045 | +.052 | -.010 [-.023, +.003] |

- Inside the Hawk-Eye era (2021-22 vs 2023-24, so tracking is constant) **the fast end did not fall; the slow end rose, borderline** (GB BABIP of the
  slowest fifth .224 -> .235, +.011 [-.001, +.023]). **Slow pull hitters** (slowest fifth and top third in pulled share of GB, ~22 a season)
  vs everyone else, difference-in-differences: pulled-GB BABIP **+.021 [+.005, +.041]**, GB residual **+.027 [+.014, +.040]**. Shift rate
  (infield shift/strategic at the PA-ending pitch) in the slowest fifth went .44-.49 (2021-22) -> .09-.13 (2023-26). Consistent with the 2023
  shift ban; the bigger bases and pitch clock arrived the same year and are not separated.
- **It is not where most of the late fade is:** in 2025-26 the slow end slipped back (-.022) and fast-minus-slow on ground balls is .052,
  near its 2021-22 level; the ground-ball class carries 26% [-8, 57] of the early -> late fade. The shift ban narrowed the gap from the slow
  side in 2023-24, mostly temporarily.
- Fastest-fifth infield-hit rate is flat (.088-.100 every season); fastest-fifth GB BABIP .269-.284 (2015-19) vs .262-.277 (2021-26).

## H3 Composition: no
- The 300+ PA population did not lose speed: share at 28.5+ ft/s .149-.176 (2015-19) -> .191-.218 (2023-26); mean 26.9-27.1 -> 27.3-27.4.
  The spread narrowed (sd ~1.47 -> ~1.30), worth ~8% of the r fade (above), nothing in the slope.
- Fastest fifth's ground balls per PA fell (.331 2015 -> .289-.300 2021-26) but so did the slowest fifth's (.314 -> .275-.285).
  Kitagawa split of the fast-minus-slow ground-ball contribution (D = .0195 -> .0150, Delta -.0045 [-.0085, -.0005]): **rate (composition)
  +.0008 [+.0001, +.0015], per-ball outcomes -.0053 [-.0093, -.0014]**; composition works slightly against the fade (share -17%).

## How much each explains (Savant-gap slope fade, 2015-19 -> 2025-26, -2.99 x1000 per ft/s)
- H1 Savant's speed credit: **none** (-17% [-44, -6]; the credit is in every season and steady).
- Tracking (TrackMan-era untracked balls): **~25% [15, 53]** (measurement in the data, not in Savant's model).
- Real outcomes on tracked balls vs a speed-free x-stat: **~85-90%**, spread over ground balls 26%, line drives 31%, fly balls 39%, minus
  bunts 9%. H2 (shift ban) is visible on the slow side of ground balls in 2023-24 but is not separable as a share of the end-to-end fade,
  and mostly faded by 2025-26; the line-drive and fly-ball parts have no tested cause (rule changes are not ruled out for them; not tested).
- H3 composition: **none** in the slope (Kitagawa -17%); narrower speed spread ~8% of the r fade.
- Shares overlap in their intervals and use the same 877 players across cells; read the class shares as rough.

## Deviations from PREREG (all before the real run unless stated)
1. **wOBA recode.** Savant's per-PA `woba_value` credits reaching on an error and fielder's choice (.9), catcher's interference and
   K + wild pitch (.7); the leaderboard wOBA does not. Found in the smoke run (speeds permuted within season, so no result seen); recoded
   to official events on Savant's per-PA weights (BB/HBP .7, 1B .9, 2B 1.25, 3B 1.6, HR 2.0, everything else 0; CI out of the denominator).
   Remaining scale difference to the leaderboard (season-specific weights) is in C: mean -.003, sd .003, slope fade -0.14 (5%).
2. **kNN tuning chose k = 400**, the grid's top edge, so the "k = 400 sensitivity" equals the primary; k = 50 is the only k check (agrees).
3. **H1-b verdict branch** for a CI below zero was not named in PREREG; reported as "explains none (works against the fade)".
4. Untracked BIP are valued at their season bb_type mean including the ball itself (not out-of-fold); 9-12k balls per early season, so
   a ball's own weight is < .01%.
5. GB residuals (H2, Kitagawa) use tracked non-bunt GB; BABIP / infield-hit rates use all non-bunt GB (PREREG said "non-bunt GB" for both).

## Caveats
- Era contrasts cross the 2020 TrackMan -> Hawk-Eye switch; the untracked-ball share is one visible piece of that, but tracking quality on
  tracked weak balls may also differ (not separable here). The Hawk-Eye-only contrast (mid -> late) still shows the fade (Savant slope
  2.09 -> 0.87).
- "Topped/weakly hit" = `launch_speed_angle` 1-2 is an assumption; the per-event credit lives there and nowhere else, which supports it.
- My x-stat has no spray angle; Savant's has none either (beyond speed), so the comparison is like for like.
- Fifths, slow-pull groups and their cut points are fixed on the full sample (not re-cut inside the bootstrap).

## Blind audit
Fresh Sonnet agent, 12/8: **SOUND WITH FIXES.** Recomputed from the raw day files with its own speed-free x-stat (2D bins 2 mph x 4 deg,
leave-one-out, shrunk to the EV-only bin; same untracked rule): card r's exact in all 11 seasons; Savant-gap slope 3.86 / 2.10 / 0.87
(study 3.85 / 2.09 / 0.87); own-gap slope 6.79 / 4.93 / 3.36 (study 6.88 / 4.85 / 3.54); own-gap r .452 / .327 / .225 (study .463 / .336 /
.246). H1-a credit on topped/weak balls +9.7 to +13.4 per ft/s in 2015, 2016, 2018, 2019, 2021, 2023, 2025, 2026; other balls +0.1 to +0.7:
Savant applies the credit to old seasons too, steady. H2 slowest-fifth GB residual change +.0091 [-.0008, +.0190] (study +.010 [+.001,
+.020]); pull-hitter diff-in-diff not checked. Hash matches; commit order PREREG -> code -> recode -> results; kNN sees only EV and LA,
out-of-fold, tuned on 2022 only; no undisclosed deviation. Fixes applied: (1) `out/` force-added (it was git-ignored, so the tuning output
was not in the pre-run commit; disclosed above); (2) slow-end H2 result marked borderline; (3) H1 heading reworded (the credit is present and
constant, not absent); (4) "consistent with the shift ban" wording, rule changes not ruled out for line drives / fly balls; (5) late own-gap
r quoted as about .23-.25. Note kept: the ~25% untracked-ball share depends on valuing those balls at the bb_type mean.
