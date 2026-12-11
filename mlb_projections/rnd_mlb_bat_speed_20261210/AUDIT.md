# Blind audit: MLB bat speed (2026-12-10) - SOUND WITH FIXES

Method: own extraction from `~/sql_practice/statcast/<year>/*.csv.gz` (DuckDB, 1 thread, regular season, dedup on game_pk/at_bat/pitch; 720,684 / 711,899 / 712,528 / 716,792 pitches = study counts) and `mlb_hitting.csv`; own competitive-swing, Q1-Q3 code; study code not imported.

## Process checks
- PREREG sha256 a417942b...1efe8 matches the file and `PREREG.sha256`.
- Commit order: 7870be0d PREREG alone (only PREREG.md + .sha256) -> 735f45d8 code + coverage + smoke run -> d5ca4a7b RESULTS (one real run). Correct order. The pre-PREREG coverage-count run is disclosed in RESULTS Deviations.
- Definitions match PREREG: swing set, bunt exclusion, competitive swing (p10 or 60+ mph with EV 90+), PA >= 300 and n_comp >= 150, pairs 2024-25 + 2025-26 primary, 2023-24 separate.

## Recomputed vs claimed
| item | claimed | audit |
|---|---|---|
| Q1 r (393 pairs / 242 hitters): BS / EV / hard-hit / barrel / ISO | .928 / .830 / .812 / .772 / .627 | same to 3 dp; per-pair-year r identical |
| BS CI | [.908, .945] | [.907, .944] (500 draws) |
| BS minus EV | +.099 [+.068, +.136] | +.099 [+.071, +.131] |
| Q2 n | 199 train / 194 test | same |
| ISO RMSE EV / BS | .0395 / .0399 (+1.2%, [-5, +7]) | .03947 / .03994 (+1.2%, [-5.3, +7.5]) tie, FAIL confirmed |
| C vs A ISO / HR/PA / xwOBAcon | -2.4 / -3.6 / -5.3% | -2.4 / -3.6 / -5.3%; ISO CI [-.00198, +.00006] touches 0 |
| F vs E, I vs G | -1.2/-1.7/-3.4; -0.3/-0.9/+0.1 | identical |
| Q3 n | 553 / 337 | same |
| K_obs, K_noise, K_transient, phi, real share | .81, .98, .51, .66 [.47, .85], .94 | .814, .976, .506, .655 [.467, .853], .941 |
| adders (>= +1) | 91, +1.6, kept 85% [72, 98] | 91, +1.59, 85.1% [72, 98] |
| droppers | 86, kept 76% | 86, 76.2% |

## Leakage
None found. Features are season t only; targets season t+1; fit on 2024->25 only; test pair 2025->26 never in the primary fit (the pooled 2023-25 fit is a labelled secondary). Bootstrap holds fits fixed.

## Findings and fixes
1. **Wording (fixed):** the last commit message and RESULTS Q3 plain-English line said "mostly keep/kept". The PREREG rule gives "partly kept" (phi .66 < .67, CI lower bound .47 < .5). RESULTS now says "partly keep". The commit message stays (history).
2. **ISO C-vs-A "PASS" (fixed):** upper bound is -0.0000 and flips to a tie under another bootstrap seed and in the 2-season pooled fit. RESULTS now says borderline, and the "adds to exit velocity" bullet is labelled secondary/exploratory (12 comparisons, no correction), as PREREG states.
3. No betting/props claims, no "AI". Limits (2-3 season pairs, one test pair, half-season 2023 tracking, selection) are stated.

Not rechecked: the Q1 cutoff table and secondary stats (EV90, swing length, etc.), 2023-24 robustness, the age-group centring.
