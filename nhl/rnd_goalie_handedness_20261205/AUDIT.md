# Blind audit: goalie handedness / shot side study (2026-12-05)

Auditor: fresh agent, own code in `audit/` (a_parse.py, a_prep.py, a_spot.py, a_partA.py, a_partB.py, a_marcel.py, a_leak.py;
none imports or calls the study's scripts). Audited commit af71a705.

## Verdict: PASS WITH FIXES

Every headline number recomputed. The conclusions hold. Wording fixes are required (the "does not carry to next season" claim
is stronger than the test supports; "at least 2.5 times noisier" uses the wrong bound; the off-wing mechanism is a hypothesis).
No number in RESULTS.md has to change.

## 1. Prereg integrity: OK
- `sha256sum` of PREREG.md and PREREG_ADDENDUM.md match both .sha256 files exactly.
- Git order: PREREG 5c02b18d (23:13 ET) -> code + derive-only output + reproduce b0d63ecd (23:37) -> test read + RESULTS +
  ADDENDUM af71a705 (23:43). The prereg predates all code. build_shots.py (in b0d63ecd) loads test-season shots but prints counts
  only; `--reproduce` reads test-season save % for the already-published Marcel, which PREREG explicitly allows. params.json
  (tuning) was committed before the test read and uses targets 2018-22 only.
- Limit of this check: git does not store file times, so the "run_study.txt at 23:40" claim rests on the author's log and the
  commit order (run_study.txt first appears in af71a705). Nothing contradicts it.
- ADDENDUM is implementation-only (0/0 case in the G2/G3 multiplier, E=0 case in R_g, a debug env var, handedness coverage,
  reproduce step). Both G2 and G3 tuned to K_S = infinity, so no graded number depends on item 1. K_R = 1,280, so item 2's
  K_R = 0 branch is unused. Confirmed in out/params.json.

## 2. Independent recomputation (own parser, own xG)
Shots: my parser (regular season, no shootout, not empty net / no goalie id, penalty-shot situation codes removed, blocked removed)
gives 946,769 unblocked attempts and 668,884 shots on goal, identical to the study, per season too (80,845 / 79,510 / 67,591 /
51,747 / 82,498 / 81,508 / 78,994 / 73,666 / 72,525 SOG). Games per season 1,271/1,271/1,082/868/1,312 x4 as expected. No
duplicate (game, eventId); each game id lives in one season. Side of ice: `homeTeamDefendingSide` is missing in 2017-18 and
2018-19 (100% of events); the study (and my fallback) use the median-x rule there; the two rules agree on 99.96% of events in
the seasons that have both.

| Check | Study | Audit |
|---|---|---|
| A: off-wing / strong SOG | 222,688 / 329,697 | 222,688 / 329,697 |
| A: off-wing / strong save % | .9044 / .9325 | .9044 / .9325 (diff -.0281, CI -.0295..-.0266) |
| A: off-wing - strong, goals/xG | +0.079 | +0.106 [+0.087,+0.123] with my simpler xG (distance, angle, shot type only; no rebound/rush). Direction and CI-excluding-zero replicate; size depends on the xG, so quote the study's richer-xG +0.079 |
| A: glove / blocker SOG | 275,914 / 276,471 | 275,914 / 276,471 |
| A: glove / blocker save % | .9205 / .9218 | .9205 / .9218 (diff -.0013 [-.0028,+.0003]) |
| A: glove - blocker goals/xG | 0.000 [-0.019,+0.020] | -0.001 [-0.023,+0.018] |
| right-catching goalies | 13 of 221, 4.5% of SOG | 13 of 221, 4.53% (30,279 SOG) |
| R vs L save % | .9024 vs .9058 | .9024 vs .9058; goals/xG diff +0.002 [-0.051,+0.062] (study -0.001) |
| same - opposite hand save % | -.0034 | -.0034 [-.0050,-.0019] |

Glove-side geometry: verified by reasoning and by data. After the 180-degree rotation the attacker faces +x, his left is +y; the
goalie faces -x, so the attacker's right is the goalie's left; a catch-L goalie's glove is on his left, so glove side = attacker's
right, and the mirror for catch-R. This is what the code does (glove = catch L & attacker-right, or catch R & attacker-left),
including right-catchers. Orientation derived from locations only: left-shot D take 72-74% of point shots at y>0 and right-shot D
19-24%, every season 2017-18..2025-26; Ovechkin 63% from y>3, 24% from y<-3. Right-catcher glove vs blocker g/xG (my xG) 0.974 vs
1.053: same pattern as the study's 0.982 vs 1.059.

Handedness: the study's cache was not in the audit worktree (git-ignored); I read it from the sibling worktree
(agent-a2b42384c2235c5f6) and checked 23 ids live against api-web (7 right-catching goalies, 4 left-catching goalies,
12 random skaters, <=3 requests/s): 0 mismatches. All 221 goalies and all shooters in the shot table have a hand. The cache
holds 2,187 players, as the addendum says.

Part B (own permutation null, 1,000 perms, seed 7, shuffling the label within each goalie-season; my xG, all unblocked attempts
for xGA, SOG in the denominator):

| Split | Seasons (goalies) | sd obs vs null (p) | Year-to-year r, null 95% (p), pairs | Study |
|---|---|---|---|---|
| Glove-blocker 1,000+ | 302 (95) | .0173 vs .0158 (.011) | +0.078 [-.150,+.150] (.15), 178 | .0174 vs .0159 (.015); r +0.059 (.19); 178 |
| Same-opp 1,000+ | 302 (95) | .0163 vs .0160 (.31) | +0.093 [-.160,+.142] (.093) | .0163 vs .0161 (.34); +0.095 (.10) |
| Glove-blocker 500+ | 555 (133) | .0194 vs .0191 (.31) | +0.036 [-.097,+.088] (.21), 395 | +0.030 (.27) |
| Same-opp 500+ | 555 (133) | .0194 vs .0193 (.45) | +0.124 [-.101,+.105] (.009), 395 | +0.129 (.008) |

Eligibility counts (302/555 goalie-seasons, 178/395 pairs) match exactly. The glove-blocker r differs by 0.02 (+0.078 vs +0.059),
an xG-model difference; same verdict.

Marcel baseline (own code, CSV, 5/4/3 x shots, K 22,400, graded on goalies with shots in Y and Y-1): 246 rows, 215,538 shots,
test RMSE .01308 (by season .01114 / .01383 / .01425), derive 2013-22 .01169 on 753 rows, my own K tuning on 2013-22 returns
22,400, 1,000+ shot rows 104 at .00991. All identical to the study. (The study's "bias +.0034" is projection minus actual; mine
printed -.0034 as actual minus projection. Same thing.)

## 3. Leakage hunt: none found
- xG fit on 2017-22 only (build_shots asserts equality with the 12/5 xg_fit.json, diff 0.0).
- Tuning (mu_R, K_D, K_R, K_S) uses targets 2018-22 only; shot-level inputs for tuning are filtered `season_start <= 2022`.
- Shot-level baseline uses the prior season's xG scale; G1 cells are expanding over seasons < Y. Same-season league scaling
  (goals/xG per season) is used in Parts A/B, which are descriptive, not predictions. Not leakage for the tests.
- Orientation pass/fail per season reads shot locations only (allowed by PREREG).
- Exploratory diagnostics fit their factors on 2017-22 (fixed), not expanding; labelled exploratory, chosen after the test.
- Empty-net (opposing goalie 0 or no goalieInNetId: 6,382 events, 59% goals), shootout events, and penalty-shot situation codes
  (357 events) are excluded identically in A, B, C; no kept shot has 2 or fewer skaters on either side. Blocked shots are excluded.
  Missed shots count in the xG denominators of group goals/xG but not in SOG or save %, consistent with PREREG.
- No duplicate events or games.

## 4. Do the conclusions follow? Required wording fixes
1. **"does not carry to next season / do not repeat reliably ... both inside what chance produces" is overstated.** The year-to-year
   test is low-powered: with 178 pairs the null band is about +-0.15, and the glove-blocker split is estimated to be about 17% true
   variance (sd .0174 vs null .0159), which implies an expected year-to-year r near +0.17; the observed +0.06 (+0.08 in my run)
   cannot be told apart from that. Required: "year-to-year r +0.06 and +0.10 are inside the chance band, but 178 pairs cannot
   separate zero from a weak real signal; the estimate is that about 1 part in 6 of a one-season side split is real."
   The 500+ hand split is NOT inside chance (r +0.13, p .008); the headline bullet restricts itself to 1,000+ seasons, so say
   "1,000+ shot seasons" and mention the exception there. "Mostly luck" is correct (about 83% noise in one season's side split)
   and can stay with that qualification.
2. **"a goalie's side split is at least 2.5 times noisier than the overall number"**: 5,391/2,057 = 2.6 is the point estimate; the
   "at least" bound (2,652) gives only 1.3. Required: "about 2.6 times noisier (at least 1.3 times on the conservative bound)".
3. **Off-wing mechanism.** "something the xG model misses (one-timers, cross-ice passes)" and "an xG calibration quirk" for center
   shots are untested explanations. Required: "likely something the xG model misses, for example one-timers or pre-shot movement
   (not tested here); it could also be shooter skill or shot selection". The data support only that off-wing shots beat
   location-and-type xG, for both catch hands.
4. G1 passing is correctly labelled "exploratory" for the diagnostics and "PASS (an xG fix)". Keep. "Goalie handedness adds nothing"
   is fair for the shooter-only comparison (-10.5e-5 vs G1 -9.5e-5). The catch x side row (no shooter data) gains nearly as much
   (-9.4e-5) because side of ice alone carries the off-wing signal, so describe that row as "side of ice", not "goalie information".
5. Public point 1: "From the strong side they go in about 1% less"; 0.986 is -1.4%. Say "about 1% to 2% less" or quote 0.986.
6. Part A table: the raw save % gaps by side (.9044 vs .9325) mostly reflect shot quality; headline off-wing via goals/xG only
   (the text already does this for same/opposite hand; add it for off-wing).
7. "Not yet blind-audited" in RESULTS.md becomes "Blind-audited 12/5: PASS WITH FIXES (AUDIT.md)" once the edits are made.
- No "AI" wording; no betting-model inputs, prices or profit claims. Right-catcher claims correctly carry the 13-goalie caveat.

## Reproduce this audit
Run in order from `nhl/rnd_goalie_handedness_20261205/audit` with `~/MLB2026_venv311/bin/python`: a_parse.py, a_prep.py, a_spot.py,
a_partA.py, a_partB.py, a_marcel.py, a_leak.py. Intermediate pickles go to the session scratchpad (not committed); a_spot.py and
a_partA.py expect the study's handedness.csv copied there as hand_study.csv.
