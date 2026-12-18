# Blind audit: EXPLORATORY ice time by draft round (NHL draft 2005-2019)

**Verdict: SOUND WITH FIXES.** No FAILs. Numbers reproduce; three wording fixes.

## Recomputed independently (own parsing of the landing pages, own code)
- Coverage: 10,787 NHL regular-season rows, 734 split seasons (games-weighted), all avgToi present. Match.
- Part A(i), any game in 3 / 7 seasons by round: 79/95, 34/69, 17/52, 15/42, 9/32, 7/29, 5/21. Match.
- Part A(ii): reached 1,407; complete three-season window 1,391 (16 dropped). By round n 416/288/196/170/126/111/84; games per season 41.3/29.5/23.0/23.6/22.4/23.8/24.8; TOI per game 15.2/13.6/12.6/12.6/12.4/12.1/12.5; minutes 2,036/1,339/991/979/958/964/1,053; P/GP and P/60 match (1.66/1.30/1.34/1.25/1.40/1.29/1.31).
- B1 (simple OLS, my own shrinkage and class dummies): round 1 vs 3 about +31 games and round 2 about +18, against the doc's +29.5 and +16.9. Consistent.
- Part C, 763 players with 100+ gp7: ordering by points/60 index, teams 0.232 and stats 0.282 (gap -0.049); on gp7 0.439 vs 0.408 (+0.031). Match.
- **Re-run check (4):** I re-ran the script in a scratch copy. The md and csv are byte-identical to the committed files, so the hand-edited plain-English text is already in the script's PLAIN block. No drift.

## Questions asked
1. **First three seasons.** Debut = the first season in Y..Y+6 with an NHL game; the window is the debut season plus the next two seasons, with a 0-game season counted as 0. This is implemented as the doc states. It does not favour any round mechanically, but it counts a cup-of-coffee debut followed by an AHL stint as low games per season. That is part of the opportunity measured. The 16 dropped windows are negligible.
2. **Selection direction.** Correct. Late picks who reached the NHL cleared a higher bar, so they are better than their points show; that shrinks the gap (pushes the measured effect DOWN).
3. **Controlling for production that depends on deployment.** The doc says it biases DOWN, and that is the likely direction: power-play and top-six time inflate P/60 and P/GP for high picks, so the controls absorb part of the head start. Unseen skills push the other way. The caveats say both. Fine.
4. See the re-run check above.
5. Wording: EXPLORATORY, "no causal certainty" and "coaches see defence/size/role" are all present.

## WARNs (fix before quoting)
1. **Committed reading rule vs headline.** The fixed rule applies to B1 and B2. B1 passes (round 1 vs 3 CI +20 to +38) and so does the matched view (+27, CI +20 to +36). The committed prospective model B2(a) controls debut-season games and gives +7.8 (CI -5.8 to +21.2), i.e. "no clear head start" by the rule. The headline says "clearly more games". Say that it holds in the same-window and matched views, and that the prospective model controlling the debut season shows no clear extra.
2. **The post-hoc B2(e) (+15, CI +2 to +29)** is labelled post-hoc and the call does not use it. But the sentence "so most of the head start is given early" is an interpretation of the pair of models. State it as a reading, not a finding.
3. **Part C signs.** Say that gap = teams minus stats; for the ordering (higher = rounds sort better), -0.05 means the stats order better. The shrink test is (teams minus stats on games) minus (teams minus stats on points/60) = +0.031 - (-0.049) = +0.081, so the gap shrinks. "It flips" is too strong: the CI is -0.096 to -0.005, borderline, and points/game is level. Say "stats sort at least as well".

The conclusion is right: the head-start estimate is a lower bound, and on production once established the stats ordering is not worse.

## Delta check (448cc349 vs ac3c6258): PASS
CSV not in the diff (unchanged). Script hunks only inside the PLAIN text. The 3 fixes and the "both biases push down" note are accurate (+7.8, -0.049, +0.031, +0.081 match the results tables; unseen skills noted as the opposite push).
