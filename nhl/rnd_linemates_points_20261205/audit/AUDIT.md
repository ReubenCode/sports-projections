# Blind audit: linemates points study (2026-12-05)

Verdict: SOUND WITH FIXES. Numbers reproduce exactly and no information from the target season reaches a projection;
one attribution claim (the "linemate part") is overstated and a few sentences in RESULTS.md need correcting.

Code: `build_mine.py` (own shift/pbp parser), `compare_onice.py`, `audit_l2.py` (own L2/L3 wiring; `--retune`, env
`CORRUPT_FROM=Y`, `QMODE=team|shuffle|const`), `leak_compare.py`, `placebo_compare.py`, `stickiness_check.py`,
`grp_check.py`. Outputs in `out/`. Imported only the allowed helpers (season_lib, run_study, run_points).

## 1. Prereg integrity
- sha256 of PREREG.md = PREREG.sha256 (85fbd156...). Commits: c497436f 16:17:39 (prereg + build_onice), 05d9fb00 16:49:12
  (code + derive-only), 0876cb6f 16:51:52 (results). File mtimes: derive-only printout 16:49:01, commit 16:49:12, test
  read 16:49:27. The pre-test section of the test-run printout is byte-identical to the derive-only printout.
- Implemented grids/candidates/targets/test match the prereg (beta -0.5..1.5, rho 0..1.5, omega, K_g 0..20000/250, K_i, K_n,
  K_t, 2 passes, weights 3/1/0, 5/4/3, targets 2018-22, 2,351 test rows).
- Deviations (all harmless): build_onice.py gained the onice_player_team_season.csv output after the prereg commit;
  `--rho-wide` flag added after the test read (exploratory, disclosed); 2019-20 5v5 against-5-skater share 97.5% is under the
  prereg's ">98%" expectation (disclosed in caveats; RESULTS headline sentence "99.9%+" is wrong, see fix 2).

## 2. On-ice rebuild (own parser, all 11,052 games, not a sample)
- 8,331 of 8,331 study player-seasons found. 5v5 TOI: 100% exact. Individual 5v5 points: 100% exact. All-strength pbp points: 100%.
  On-ice 5v5 GF/GA: 8,321 of 8,331 exact; 10 players (all 2019-20, one goal each) differ by 1 (two goals where my interval test
  finds fewer than 5 skaters; the study clamps shift times to the period). No effect on any test projection.
  Pairs (shared 5v5 seconds): 120,445 of 120,445 rows identical. League numbers (goals per season, 5v5 minutes per season,
  html/api split 1255+57 in 2024-25) identical. Lightning check: Kucherov, Point, Guentzel, Hedman 2024-25 toi5/gf5/pts5 identical.
  (The 320 extra rows in mine are goalies with assists.)

## 3. Leakage
- Empirical test (`CORRUPT_FROM=Y`): scramble every season >= Y (season lines, shift/on-ice tables, pairs, xG), keep ids/gp/group/age:
  q_new, q_hist, M, R, C, L2_0, L2, L3 for the target rows of Y are bit-identical for Y = 2023, 2024, 2025 (act_points changes,
  so the scramble bit). So no target-season deployment, linemate, team, on-ice, league-rate, age-curve data enters a test projection.
- Code read: rel_j(T) uses pieces(d, T) (seasons < T); q_new uses T-1 pairs on the last T-1 team; age curves fit <= 2022; league
  rates and lgr from seasons < T; xG fit 2017-22 (no test season). F/D group of the target row: 0 of 2,351 test rows differ from the
  prior-season group. Changer split is grading-only.
- Leakage into tuning only (not into test): the xG model is fit on 2017-22, which overlaps the tuning targets; the age curve is
  fit through 2022 (same). Season-study toi_proj/base_points are inherited (audited earlier; not re-derived here).

## 4. Headline recomputed (own L2/L3 wiring, study params, own bootstrap 2,000, seed 7)
Identical to 1e-16 to the study's test rows. M 0.1440, R 0.1412, C 0.1408, L2_0 0.1399, L2 0.1390, L3 0.1386.
L2 vs M -3.52%, L3 -3.75%; L2 vs R -1.55% [-2.29, -0.78] (-2.1/-0.9/-1.6); L3 vs R -1.79% [-2.47, -1.11] (-2.1/-1.2/-2.0);
L2 vs L2_0 -0.65% [-1.07, -0.25]; F L2 vs R -1.88%, D -0.49% [-2.19, +1.41]; changers L3 vs R -1.25% [-2.47, -0.17].
Re-derived tuning on 2018-22 independently: identical parameters for L2, L2_0, L3 (rho = 1.5 both groups). Stickiness (own on-ice
tables): IPP F 0.270 / D 0.296, GF/60 F 0.474 / D 0.264, pts/60 F 0.524 / D 0.404: match.

## 5. Findings
1. (Medium) "Linemate part -0.65%" mixes information with a level shift. q_new has mean 0.958, so prior = league GF x q^rho with
   rho = 1.5 lowers the regression target by about 6% for everyone. Placebos with their own retuned rho (own code, test read):
   constant q (no player information): L2 vs L2_0 -0.21% [-0.32, -0.11] (F -0.25%); shuffled q: -0.33% [-0.61, -0.07];
   roster-level teammate quality: -0.13%. Real q vs constant-q L2: -0.44% [-0.82, -0.04] (F -0.61% [-1.07, -0.16], D +0.11%);
   L3 -0.56% [-0.93, -0.19]; real q vs roster-level q: -0.52% [-0.90, -0.16]. So genuine linemate information is about -0.4 to
   -0.6% (forwards -0.6%), not -0.65%; the rest is a mean-level shift. The L2/L3 vs R headline is unaffected. Fix: add the placebo
   rows to RESULTS and change "the linemate part is -0.65%" to "-0.65% with the prior's level shift; -0.44% [-0.82, -0.04] beyond
   a constant prior scale (F -0.61%)", and note a plain prior-scale parameter would be the fair L2_0.
2. (Low) Data-check sentence: "99.9%+ of 5v5 goals have 5 skaters per side" is wrong for 2019-20 (97.5% against), 2017-18 (99.76%),
   2018-19 (99.71%). Write "99.7%+ except 2019-20 (97.5%, shifts without times)".
3. (Low) "Both beat the points study's best ideas too": L2 vs A is -0.87% [-1.79, +0.09] (crosses zero); only L3 beats A. Fix wording.
4. (Low) Lightning bullet: "linemate prior nudges Guentzel up (0.88 -> 0.91)": most of it is the on-ice decomposition (L2_0 0.901);
   the prior adds 0.006. Reword. Table values all match out/lightning_2025_26.csv (checked all 7 rows, all columns).
5. (Low, informational) q_new is built from linemates' points, which include assists on the player's own goals, and correlates
   0.35 with his own rate; the placebo above bounds how much of the gain is not linemate-specific, but self-contamination is not
   separately tested. Changer split: for changers L2 vs L2_0 is -0.11% [-0.68, +0.44], so their gain over R (L3 -1.25%) is the
   on-ice decomposition, not linemates; RESULTS line "still does not hurt them" is fine, but do not credit linemates.
6. (Info) rho on the grid edge is real (my retune also lands on 1.5); with a constant q rho also goes to 1.5, which is further
   evidence that rho is acting as a level parameter in part.

## 6. RESULTS.md numbers checked
Headline table, by-season columns, bias, bias-removed, F/D, changer/stayer, attribution table, stickiness table, game count
11,052, commit times (UTC), Lightning table: all agree with the printouts and my recomputation except the wording points above.
