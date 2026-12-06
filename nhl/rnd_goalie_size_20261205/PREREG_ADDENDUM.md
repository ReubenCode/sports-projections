# Addendum to PREREG.md (2026-12-06, written after the derive-only run, BEFORE the single test read)

No rule, window, candidate, grid or pass rule changed. These are implementation details the plan left open, fixed in the
code committed with this file, before any test-season row is graded. Disclosed in RESULTS.md.

1. **AHL seasons actually usable.** The coverage check runs on AHL regular-season rows 2007-08..2024-25 as written (98.7%
   usable: 1,380 rows with shotsAgainst, 0 needed the back-out, 18 rows / 499 GP with neither, dropped). Because dev_A is
   measured against the same season's NHL league save % and the CSV starts in 2010-11, only AHL seasons 2010-11+ get a
   dev_A. Every target (2013-14+) looks back only to Y-3 >= 2010-11, so nothing the plan uses is lost.
2. **Part A low-history vs established split** counts prior NHL shots from api-web `seasonTotals` (NHL, regular season),
   so 2010-11..2012-13 goalie-seasons see their 2007-08..2009-10 shots. For 2010-11+ api-web equals the CSV for 100% of
   1,529 goalie-seasons, so Part B's CSV-based subgroup is the same definition.
3. **Part A3(iv) one row per goalie:** each goalie's shot-weighted mean dev over his seasons in the window; goalies with
   1,000+ total shots in the window only (smaller samples are mostly luck); unweighted least squares across goalies,
   goalie-bootstrap CI.
4. **Part A play-by-play filter:** unblocked attempts with coordinates and a goalie in net, `en == 0`, `pen_shot == 0`,
   season-scaled xG computed on those shots (the PREREG prose; stated explicitly in code).
5. **Rookie definition** also excludes anyone with CSV shots before Y (redundant with api-web NHL games; same set).
6. **Bootstrap of the rookie set** uses the 12/5 goalie bootstrap function; each rookie appears once, so it resamples
   rookies.
