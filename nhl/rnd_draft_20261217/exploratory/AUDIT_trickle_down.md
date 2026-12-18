# Blind audit: EXPLORATORY trickle-down table (NHL draft 2005-2019, prelim 2020-21)

**Verdict: SOUND WITH FIXES.** No FAILs; no number changes. Two wording fixes.

## Recomputed independently (own code; 500-1,000 bootstrap reps, 200 shuffles)
- 2,857 skaters. Round sizes are identical for teams and stats (437/420/390/411/402/393/404), so the equal-size claim holds. The projected round is the page method (k-th ranked player gets the k-th sorted pick of the class, then that pick's real round).
- Regular rate by round, teams: 62.5/23.6/9.2/9.0/5.0/4.8/3.0. Stats: 52.9/22.4/15.1/7.5/7.7/6.4/6.2. Match.
- Steepness: teams 14.7x (CI 10.6-21.2), stats 7.8x (6.1-10.8), random 1.00x (0.76-1.26). Concentration in rounds 1-2: 75% / 65.5% / 30%. Teams minus stats: +3.6 to +11.8x and +6 to +13 pts. Match within bootstrap noise.
- Forwards 7.1x/65% (teams 14.2x/75%); defensemen 9.3x/68% (teams 15.3x/74%). Match.
- CS subset, 1,873 players, same merge as the study: stats 8.69x/71.6%, CS 8.76x/76.3%, teams 17.2x/80.5%. CS minus stats is +0.07x (-2.1 to +3.2) and +4.7 pts (+0.7 to +8.5). Match.
- Preliminary 2020-21 (398 rated skaters, "not used for fitting", gp5 100+): round 1 teams 64%, stats 54%; rounds 1-2 share 93% / 74%. Match. Class 2022 correctly excluded.

## Order and the post-run change
Method commit f9f88633 precedes results commit 1748ef3f. The script diff after f9f88633 changes only the PLAIN text, the CI percentile helper (nearest percentile when a resample has an infinite ratio), the display helpers `fx`/`rmean`, and a note. The fix is legitimate. It can only matter where a ranking has 0 regulars in rounds 5-7 in a resample. That cannot happen in the 2005-19 all-skater set (about 1,200 players there, about 5% regulars), and my numbers on that set match. Only the first-run output was never committed, so the "two defensemen calls flipped" statement is unverifiable but is disclosed, and it sits in the preliminary section only.

## Reading rule
- Stats "trickles down" (CI lows 6.1x and 61% vs random highs 1.3x and 34%): correct.
- Teams vs stats: the CIs exclude 0, so "less steep": correct.
- CS vs stats: the rule says "less steep" if either CI is above 0. Concentration is +4.7 (CI above 0), so the rule's call is "stats less steep than CS" for all skaters and forwards, and "as steep" for defensemen.

## WARNs (fix before quoting)
1. The headline and bottom line say CS trickles down "about as steeply as ours" / "about as well as". That is looser than the fixed rule (stats less steep than CS on all skaters and forwards). The body discloses this. Lead with the rule's call and add that the steepness ratio alone is the same (+0.1x). Note the concentration lead is 4.7 points with a lower CI bound near 0.5 to 0.7.
2. The preliminary defensemen "unbounded" steepness and the flipped calls: keep the "too small to read" label wherever those rows are quoted.

## Wording and caveats
EXPLORATORY labels, the teams' head-start caveat, the dev-classes caveat, the drafted-only caveat and "bootstrap holds projections fixed" are all present. No causal claim beyond the head-start caveat, which is correctly framed as a limit. Random "17% flat" is correct (the overall rate).

## Delta check (3ae8fa68 vs 1748ef3f): PASS
CSV not in the diff (unchanged). Script hunks only inside the PLAIN text. Both WARNs applied accurately (CS headline now matches the rule; prelim defensemen "too small to read" kept).
