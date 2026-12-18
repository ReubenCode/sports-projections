# Blind audit: scouts vs stats by round (EXPLORATORY)

**Verdict: SOUND WITH FIXES.** Numbers reproduce; wording needs three corrections before any quote.

## Checked
- **Order:** cedb4157 (METHOD, reading rule, script) precedes f4e61f83 (results). The diff between them adds only the PLAIN-English block and swaps the placeholder; METHOD and the rule are unchanged. PASS.
- **Recompute (own code, study.py join logic re-implemented, projected slot = k-th smallest actual pick of the shared set):** every table cell reproduces. Median gap stats/CS: 4/3, 13/8, 25/17, 40/30, 40/32; same round 92/97, 51/70, 34/43, 21/27, 23/27. Random median 92/79/63/54/78 vs reported 91/79/63/54/77 (seed only).
- **Random baseline:** per player, mean |gap| over 200 permutations of the same class set, median taken across players within the band. Right comparison (same set, same actual-pick band). It rises 54 -> 77 from rounds 3-4 to 5-7 only because of where the band sits, so it is not a constant noise level.
- **Name-match misses:** 25 fixed by hand rules (birth date + fuzzy name; 16 in rounds 3-7, 9 in rounds 1-2, e.g. Stutzle top-10 2020, Despres). Re-run: rounds 5-7 CS gap 32 -> 33, everything else identical, same-round unchanged. Nothing moves. Caveat: "24 of 517" is roughly right (25 found), but the misses include two round-1/top-10 players, so round-1 coverage is 99-100% only after the fix.
- **In-sample interleave:** 2020-26 alone (out of sample for the css map) gives rounds 3-4 41/29 and 5-7 40/33. No in-sample inflation visible.

## FAIL
None.

## WARN (fix wording)
1. "CS's gap grows about fourfold ... the same as the stats'" is wrong: CS 8 -> 30-32 is about 4x, stats 13 -> 40 is about 3x.
2. "CS's relative edge shrinks late; biggest edge is late round 1 and round 2" holds for the ratio (0.62/0.68/0.75/0.80) and same-round points, but NOT for picks: median gap difference is -5, -8, -10, -8 and mean -15, -10, -8, -10 (rounds 1, 2, 3-4, 5-7). The ratio CIs overlap across adjacent bands. Say "CS is about 8-10 picks closer from round 2 on; its proportional edge narrows modestly".
3. "Late gaps stay well inside random" is correct, but CS gap/random is 0.56 (rounds 3-4) and 0.42 (5-7) versus about 0.1 in round 1: late rounds are far noisier for everyone. "Mixed, leaning noisy for everyone" is a fair reading of the pre-set rule (neither branch fully met); do not present it as a clean finding either way.
4. "Dropping unranked picks flatters CS" is not supported. Re-running on all rated skaters with unranked placed last (the study's constant): rounds 5-7 CS/stats 28/37 (CS edge larger), rounds 3-4 31/41. Direction is ambiguous; state it as a selection effect of unknown sign.

## Wording
EXPLORATORY labels are present. The anchoring caveat (teams may follow public CS lists) is present; keep it next to any scout-skill statement and make no claim that scouts "see" talent. Gaps are capped by draft length and measured on drafted players only.

## Delta check (bbdc7fb3): PASS
- CSV identical to f4e61f83 (empty diff). Script/md changes are the PLAIN text only; tables and METHOD unchanged, no number moved.
- WARN 1 fixed (CS ~4x, stats ~3x). WARN 2 fixed (picks -5/-8/-10/-8 median, mean -15/-10/-8/-10; ratio and same-round framed as modest narrowing, CIs overlap). WARN 3 fixed (0.56 / 0.42 vs ~0.1; "mixed, not clean"). WARN 4 fixed (direction unknown, with unranked placed last CS lead grows).
- Added figures match mine: 32 -> 33; 2020-26 41/29 and 40/33; all-rated 41/31 and 37/28; 25 misses (16 + 9), two round-1.
