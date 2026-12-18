# Blind audit: EXPLORATORY disagreement scorecard (NHL draft 2005-2019)

**Verdict: SOUND WITH FIXES.** No number changed; wording fixes only. No FAILs.

## Recomputed independently (own code, own kernel, 300 shuffles instead of 1,000, cluster bootstrap 500)
- 2,857 skaters, no duplicate pid; 2,002 primary disagreements; hits 939 = 46.9%. Earlier 979 (21.3%), later 1,023 (71.4%). Match.
- Shuffle null mean 42.0% (range 40.7-43.5; doc 42.1, 41-44). Match.
- Like-for-like (position x direction x round band, pooled null): +1.2; CI (-0.3, +2.7). Later +2.2, earlier +0.2; round 2 +6.0, rounds 5-7 -1.0 (doc -0.9). Match.
- Regular outcome: earlier 83 of 979 = 8.5%. Match.
- Central Scouting: common set 1,873 of 2,276 via the study's css_join/css_predict with the frozen map; stats 1,285 disagreements, +2.3; CS 1,154, +0.6. Match.
- gp7: rebuilt from the cached landing files for all 2,857 players (NHL regular season, start years Y..Y+6): 0 mismatches. The 2019 class window is 2019-20 through 2025-26, correct.
- Slot curve: E, P and M are leave-one-class-out in code (other 14 classes only). The section 1 table is pooled and labelled as reference. OK.

## Order and rule
Method commit 3d8fa156 precedes results b00331d2. The diff touches the script only in the plain-English text, the section 4 title and the note under the lists. METHOD, reading rule, seed and kernel are unchanged. The commit message and PLAIN disclose this. OK.

## Primary comparison
Matched excess is the correct primary comparison. The raw-vs-shuffle gap (+4.8) mostly reflects where the stats disagree, as the doc says. The headline follows the fixed rule: the rate is above the null range but the matched CI includes 0, so "not distinguishable from chance". CS minus stats: CI includes 0, so "no clear difference". OK.

## WARNs (fix before quoting)
1. Player note (4b): reword a note about one player to games-only facts (his last NHL games were 6 in 2014-15). [Redacted in this public copy: the original line named the player and the reason for removal; the 4b table itself is not in this copy.]
2. The 4a/4b heading says "outcome went the stats' way", but the lists use the 200+ outcome, so one listed player (beat his slot) contradicts it. Say "regular (200+ gp7) outcome".
3. The plain text calls Stone, Gallagher, Benn, Point and Palat "well-known late finds". Use "players such as ..." with no valuation. The 4b rows also describe picks, not players; keep that line.
4. The first line, "a little better than chance", is looser than the fixed reading rule ("not distinguishable from chance"). Lead with the rule's wording. The sentence "only on one side" rests on a descriptive direction cell, and multiple cells were examined (round 2 +6.0 is one of many).
5. The CS-ranked-subset sensitivity (+2.3, CI +0.6 to +4.0) passes the rule on that subset while the full set does not. It is disclosed, but say plainly that the call is fragile to the player set.
6. The CS-lower-at-gap>=32 result (-4.0) and the "teams already have the scouts' information" explanation are untested. The doc labels the explanation as untested, so keep that label, and do not quote the -4.0 without it.
7. The class bootstrap holds the slot curve fixed (it is not refit per resample), so the CIs are slightly narrow. The doc does not say so; add one line.

## Caveats and labels
The EXPLORATORY labels, the development-classes caveat and the "careers are not only talent" caveat are present. No causal claims and no bust/steal wording in the lists. Facts in both 15-name lists match my recompute (names, slots, rounds, picks, teams, E, gp7, career GP).

## Delta check (87470d89 vs b00331d2): PASS
CSV not in the diff (byte-identical). Script hunks sit only inside PLAIN, CAVEATS, the section 4 title and the list note; no logic or number changed. All 7 fixes applied accurately (Voynov: 6 games in 2014-15, correct; the five names are in the 83 projected-earlier regulars).
