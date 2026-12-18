# RESULTS: NHL draft study (preregistered 2026-12-17)

PREREG.md (sha256 0a6782e6..., frozen at dc40b8c6). `study.py test` was run **once**, 2026-12-18 00:12 UTC, on durable data
copies (`PE_DRAFT_CACHE=~/nhl_draft_data/cache`, `PE_DRAFT_RANKINGS=.../central_scouting_raw_b`,
2026 Central Scouting lists fetched 12/17). No network calls. It finished without a crash, so no code fix was needed.
Raw output: `test_results_raw.md`. Secondary tables: `secondary_results.md` (made by `secondary.py` after the test).
Page data: `page_ratings_2005_2026.csv`.

## In plain English

- **Can public stats rebuild the draft order? Mostly, yes. PASS.** In the four test drafts (2023-2026), the stats rating's
  order matched the real draft order with a rank correlation of **0.67** (1.0 = same order, 0 = no relation). The bar to pass
  was 0.55. That is a little better than on the older drafts used to build it (0.64). A simple points-per-game rule gets
  only 0.39, so the extra work (league strength, age, size, tournaments) clearly helps.
- **What the stats can't explain is about half.** The rating explains about half of the spread in where players are
  picked. Central Scouting's final lists (made by scouts who watch the games) line up better with the draft (0.80). The other
  half is scouting (skating, hockey sense, video), team needs and opportunity. Box scores can't see those.
- **Do stats predict NHL careers better than draft slot alone? For forwards we can't tell yet. INCONCLUSIVE.** For the 2020
  and 2021 drafts (outcome: 100+ NHL games in the first 5 seasons), forwards' stats added between "nothing" and "more than the
  older data suggested". Two draft classes are too few to decide, and the plan said that was likely.
- **Defensemen (side result, not the main test):** stats did add something beyond draft slot, mostly in the 2021 class.
  That rests on only 15 defensemen reaching 100 games, so it is a side note, not a finding.
- **COVID seasons:** 26 players in the 2021 class had fewer than 10 draft-season games in rated leagues (17 of them OHL
  players whose 2020-21 season was cancelled) and were rated on their season before. 44 players in the 2022 class had fewer
  than 10 games in 2020-21 in rated leagues (26 of them OHL), so their draft season stands in for the missing season before.
  Only one skater in 2020-2026 could not be rated. (Wording corrected after the blind audit, AUDIT_TEST.md FAIL 1.)

## 1. Primary calls

### P1 / H1: draft order from stats alone: **PASS**

| Class | skaters | unrated | rating Spearman | N1 naive | N2 adj. production | round-1 overlap (K) | R^2 on log pick |
|---|---|---|---|---|---|---|---|
| 2023 | 197 | 0 | 0.676 | 0.393 | 0.381 | 0.62 (32) | 0.55 |
| 2024 | 201 | 0 | 0.677 | 0.377 | 0.395 | 0.62 (32) | 0.43 |
| 2025 | 200 | 0 | 0.692 | 0.368 | 0.364 | 0.77 (30) | 0.62 |
| 2026 | 191 | 0 | 0.643 | 0.402 | 0.464 | 0.66 (32) | 0.49 |

- Mean within-class Spearman (P1) **0.672** (pass line 0.55; dev forward-chained 0.638).
- Rating minus N1: **+0.287** (95% CI **+0.219 to +0.343**, 2,000 bootstrap resamples of players within class). The CI is
  above 0.
- Both PASS conditions are met. No test class has more than 10% of its skaters unrated (all four: 0 unrated).

### P2 / H2 forwards: careers beyond draft slot: **INCONCLUSIVE**

Outcome: 100+ NHL regular-season games in season start years Y..Y+4 (2020: 2020-21 to 2024-25; 2021: 2021-22 to 2025-26).
Frozen slot and lean models; test fit y ~ a + b x logit(p_slot) + g x (logit(p_lean) - logit(p_slot)).

| Pos | n | reached 100 GP | gamma (95% CI) | one-sided p (g > 0) | call | AUC gain | log-loss change |
|---|---|---|---|---|---|---|---|
| **F (primary)** | 256 | 42 | **0.68 (-0.53 to 1.89)** | 0.135 | **INCONCLUSIVE** | -0.001 | -0.0003 |
| D (secondary) | 142 | 15 | 1.97 (0.50 to 3.44) | 0.004 | PASS (secondary, no primary weight) | +0.009 | -0.0236 |

- Forwards: p >= 0.05, so not PASS. The upper bound is 1.89, which is not below 1, so not FAIL. The interval covers both 0
  ("stats add nothing") and 1 ("stats add what dev said"). PREREG s4 said this result would come up about half the time even
  if the stats add nothing.
- Defensemen: secondary by the prereg. The dev data already showed a D increment in probabilities but not in ranking. The
  same holds here: log loss improved, AUC barely moved (+0.009, CI -0.035 to +0.046). 15 events.

## 2. Secondary results (preregistered, no pass rule)

Full tables in `secondary_results.md`. Key numbers:

**H1 per class, rated skaters (Central Scouting = frozen dev mapping, reference only, never a model input):**

| Class | role | rating | N1 | N2 | Central Scouting | CSS list matched | round-1 overlap | unexplained (1-R^2), rating | unexplained, CSS |
|---|---|---|---|---|---|---|---|---|---|
| 2020 | not used for fitting | 0.663 | 0.338 | 0.341 | 0.776 | 0.87 | 0.67 | 0.43 | 0.30 |
| 2021 | not used for fitting | 0.584 | 0.347 | 0.421 | 0.742 | 0.90 | 0.55 | 0.57 | 0.26 |
| 2022 | not used for fitting | 0.667 | 0.442 | 0.421 | 0.768 | 0.84 | 0.75 | 0.46 | 0.29 |
| 2023 | test | 0.676 | 0.393 | 0.381 | 0.800 | 0.92 | 0.62 | 0.45 | 0.25 |
| 2024 | test | 0.677 | 0.377 | 0.395 | 0.831 | 0.90 | 0.62 | 0.57 | 0.20 |
| 2025 | test | 0.692 | 0.368 | 0.364 | 0.787 | 0.88 | 0.77 | 0.38 | 0.20 |
| 2026 | test | 0.643 | 0.402 | 0.464 | 0.772 | 0.91 | 0.66 | 0.51 | 0.23 |
| **mean 2023-26** | | **0.672** | 0.385 | 0.401 | **0.798** | | 0.668 (dev 0.631) | 0.48 (dev 0.46) | 0.22 |
| mean 2020-22 | | 0.638 | 0.376 | 0.394 | 0.762 | | 0.656 | 0.49 | 0.28 |

- **Central Scouting benchmark (test classes 2023-2026):** 0.800 / 0.831 / 0.787 / 0.772, mean 0.798 (dev, in-sample mapping:
  0.763). 2026 lists were available, so the benchmark covers all four test classes. Rating minus CSS benchmark: -0.126 (95% CI
  -0.165 to -0.090). Central Scouting's lists are made by scouts who watch the players. Stats-only is the premise here, so
  this gap is the expected "scouts' part", not a contest.
- **What stats cannot explain:** about 48% of the variance of log(pick) in the test classes (dev 46%). The CSS benchmark leaves
  about 22% unexplained. Opportunity and team need are inside both remainders too; not all of it is scouting.
- **Classes 2020-2022 (frozen model, out of sample, not part of the test):** mean 0.638; rating minus N1 +0.262 (95% CI +0.195
  to +0.327). 2021 is the lowest class (0.584). That is the COVID class, with 26 draft seasons carried from D-1.
- **What teams reward vs what predicts careers (dev classes, descriptive):** table in `secondary_results.md`. Examples, per SD:
  years older than first-time eligible: draft -0.43 (teams pick older players later); career log-odds -0.65 without slot,
  +0.05 with slot. Height: draft +0.22 (F) / +0.24 (D); career with slot -0.11 (F) / -0.21 (D). Descriptive only; no causal
  claim.
- **H2 secondary:** paired bootstrap, AUC gain F -0.001 (-0.017 to +0.019), D +0.009 (-0.035 to +0.046); log-loss change F
  -0.0003 (-0.0109 to +0.0110), D -0.0236 (-0.0555 to +0.0038). Base rate: F 16.4% observed vs 17.7% slot-model mean; D 10.6%
  vs 11.2%. Each class alone: F 2020 g 0.71 (-1.10 to 2.53), F 2021 g 0.51 (-1.17 to 2.19); D 2020 g 1.07 (-1.64 to 3.78), D
  2021 g 2.75 (0.46 to 5.04). **Excluding `ds_carry` players (COVID sensitivity):** F g 0.62 (-0.61 to 1.85), p 0.163; D g 1.88
  (0.41 to 3.35), p 0.006. Same picture as the main result.
- **Gap lists** (largest rating-rank vs pick gaps, 5 each way per test class, neutral wording) are in `secondary_results.md`.
- 200+ GP in 7 seasons cannot be tested on 2020-2021 until after 2026-27 / 2027-28. Rolling checks: class 2022 after the
  2026-27 regular season (PREREG s4).

## 3. COVID carries and not-rated players

| Class | drafted | goalies (not rated) | skaters | unrated skaters | draft season carried from D-1 (`ds_carry`) | D-1 carried from draft season (`d1_missing`) |
|---|---|---|---|---|---|---|
| 2020 | 216 | 20 | 196 | 0 | 2 | 2 |
| 2021 | 223 | 21 | 202 | 0 | 26 | 2 |
| 2022 | 225 | 20 | 205 | 1 | 0 | 44 |
| 2023 | 223 | 26 | 197 | 0 | 0 | 1 |
| 2024 | 225 | 24 | 201 | 0 | 1 | 1 |
| 2025 | 224 | 24 | 200 | 0 | 1 | 1 |
| 2026 | 223 | 32 | 191 | 0 | 0 | 2 |

The one unrated skater: 2022 #215 Kaleb Lawrence (no production in either season with a factor). Every 2020-2026 draftee had a
cached player page (0 dropped). In H2, `ds_carry` players among rated skaters: F 13, D 15.

## 4. League label mapping (PREREG s2, s9 step 3)

`study.py labels` listed 69 labels the frozen map did not know (draft-season or D-1 rows, classes 2005-2026). Before any
metric was computed, each was mapped **by its name to an existing league group** (so it uses that group's frozen factor or
family fallback; no new group, no new factor) or left unmapped (its games are ignored, as the frozen code already did).
To understand each abbreviation I looked only at the label, the team names on those rows, the classes and games counts. I did
not look at points, picks, ratings or careers. The mapping was committed (01a5cd83) before `study.py test` ran.

**Mapped (44 labels):**

| Label | -> existing group | Reason (name) |
|---|---|---|
| U20 Nationell | Sweden J20 | renamed J20 Nationell (Swedish top U20, 2025-26) |
| U20 Div.1 | Sweden J20 | renamed J20 Div.1 |
| U18 Nationell, U18 Region, U18 Div.1 | Sweden J18 | renamed J18 Nationell / J18 Region / J18 Div.1 |
| Division 4 | Sweden 3rd tier | Swedish lower men's division (Division 1/2 already there) |
| II-divisioona | Finland 3rd+ tier | Finnish lower men's division |
| U19 Ylempi | Finland U20 | Finnish junior (U19/U20) division |
| Czechia U17 | Czech U18 | Czech youth (CzR-U17, Czech U16 already there) |
| Czechia U20 2, Czechia U20 3 | Czech U20 | lower Czech U20 divisions (as Sweden's J20 Div.1 -> J20) |
| Slovakia U20 2 | Slovak U20 | lower Slovak U20 division |
| Russia U17 2 | Russia U18 | Russian U17 (Russia U17 already there) |
| DNL U20 | Germany junior | German junior league DNL (DNL already there) |
| Germany4 | Germany 3rd tier | German lower men's tier (Germany3 already there) |
| Germany U17 | Europe other U18 | German U17; no German U18 group exists, residual U18 group |
| U21-Elit, U20-Top | Swiss U20 | Swiss junior top / 2nd level (U20-Elit already there) |
| Austria U20 | Europe other junior | Austrian junior (Austria Jr. already there) |
| Austria U18i, Austria U17, EBJL | Europe other U18 | Austrian U18/U17 youth; EBJL = Austrian junior league of U18 teams (ICEJL already there) |
| Norway U20, Norway U21 | Europe other junior | Norwegian junior (Norway-Jr. already there) |
| Norway U18, Latvia U17, Belarus U18 | Europe other U18 | other-country U18/U17 (Nor-U18, Latvia-U18 already there) |
| Belarus2 | Europe other men lower | = Belarus-2 (already there) |
| Ukraine | Europe other men | Ukrainian men's top league (other-country top leagues group) |
| Kazakhstan Jastar, Kazakhstan U20 | Europe other junior | Kazakh junior leagues |
| U18 AAA, PPHL 18U, BEAST 18U, BEAST 16U, HPHL 18U, NAPHL 16U, THF 18U, WSI U17, WYC U17, EHF 18U, ETAHL U18, GTHL U18, NBPEIMU18HL | NA midget/prep/junior B | North American AAA midget / prep leagues (18U AAA, HPHL, NAPHL 18U, EHF 18U Elite, GTHL, NBPEIMMHL already there) |

**Left unmapped (25 labels), with reason:**
- Events, cups, showcases, select camps, national teams (the frozen code never counts these as a league): Prospects
  Challenge, MNHP (Minnesota select-camp teams; MNHP-16/17 are already tournaments), Svenska Cupen U20, DHL Cup, Circle K
  Classic, US 18U Nationals, US 16U Nationals, Telus Cup, International, International-Jr, OGQ (Olympic qualifying).
- No existing group by name: JPL-Pro (off-season training league), QCHL (Quebec college hockey, 1 row).
- Sub-schedules: a conference or showcase schedule listed next to the same team's full-season row in the same season, with
  fewer games in 48 of 50 rows. The 2 exceptions are one player's Bishop's College School U16 prep team: 3-4 games under each
  of three labels, beside his 52-game varsity season (e.g. PHC 11-14 GP beside Shattuck's 37-58-GP USHS-Prep row or St. Andrew's 49-56-GP U18 AAA row).
  Mapping them would count the same games twice; the frozen code de-duplicates only its own listed total labels. PHC, CPSHA,
  TNPHL, NEPACK 18U, NEPACK 16U, NAPrepHL U16, PPHL 16U, U18 NCC, NAT1HL 18U, THF 16U, Norway U20 2 (same team "Frisk Asker
  U20", 12 GP beside 17).
- NBPEI (2 rows, classes 2007 and 2010 only): unmapped in dev, and dev is frozen, so it stays unmapped.

Disclosure: leaving the sub-schedule labels unmapped was a judgment made on a data-structure check (same team, fewer games),
not on the name alone. All of them are North American prep/AAA rows (factor ~0.04-0.05) plus one Norwegian junior row.
The same-team check was applied only to the labels left unmapped; BEAST, PPHL 18U and U18 AAA were mapped by name even though
some of their rows sit next to a same-team row (blind audit WARN 1). Sensitivity (auditor): H1 mean is 0.668 with no mapping at
all and stays between 0.668 and 0.672 under every variant tried, so the H1 call does not depend on these choices.

**Code diff (draft_lib.py, the only change to a frozen file; hash c3fb618c... -> 3fa20d1a...):**

```diff
@@ draft_lib.py after `for d in (...): LEAGUE.update(d)`
+# Test-time label mapping (PREREG sections 2 and 9 step 3, 2026-12-17): labels unknown to the frozen map, each mapped by its
+# name to an EXISTING group (no new group, no new factor). Reasons and the labels left unmapped are listed in RESULTS.md.
+for _lab, _grp in {
+    "U20 Nationell": "Sweden J20", "U20 Div.1": "Sweden J20", "U18 Nationell": "Sweden J18", "U18 Region": "Sweden J18",
+    ... (44 entries, as in the table above) ...
+    "NBPEIMU18HL": "NA midget/prep/junior B",
+}.items():
+    LEAGUE[_lab] = next(v for v in LEAGUE.values() if v[0] == _grp)
```

Full diff: `git show 01a5cd83`. None of the mapped labels appears in a 2005-2019 draftee's draft season or D-1, so dev
features, the frozen factors and the back-test ratings are unchanged. study.py, predictors.py, frozen/frozen_dev.json,
dev/* hashes are unchanged from PREREG s1.

## 5. Crash fixes

None. `study.py test` ran once and completed.

## 6. Notes on the test code (no number's definition changed)

- `study.py test` computes the Central Scouting benchmark on all skaters of a class, while PREREG s3 says "same population"
  (rated skaters). Every test class has 0 unrated skaters, so the two are identical. `secondary.py` uses rated skaters.
- `secondary.py` was written after the test to produce the prereg's listed secondary outputs and the page file. It first
  recomputes P1 from the frozen model and asserts it equals the test run (0.6719). It was run twice: the second run only fixed
  a table header and a sentence. The seeds are fixed, so the numbers were the same.

## 7. Page data (PREREG s8)

`page_ratings_2005_2026.csv`: 4,751 rows, one per drafted player 2005-2026. Columns: year, pid, name, pos, round, overall,
team, label, rating_rank (within class among rated skaters; 1 = earliest predicted pick), pred_log_pick, rated, ds_carry,
d1_missing, gp5, gp7, gp_career (cache date).

| Label | rows |
|---|---|
| back-test (2005-2019, leave-one-class-out, copied unchanged from dev/backtest_ratings_2005_2019.csv) | 2,857 |
| not used for fitting (2020-2022, frozen model) | 602 |
| test (preregistered) (2023-2026, frozen model) | 789 |
| not rated (goalie) | 499 |
| not rated (no production / birth date / size) | 4 |

The minors rule (PREREG s7) applies wherever these rows are shown.

## 8. EXPLORATORY (chosen or computed after the test read; not evidence for any call)

- **Does the rating add to Central Scouting?** (PREREG s3 lists this as exploratory.) Partial Spearman with the pick, holding
  the other fixed. The rating, holding CSS fixed: 2020 0.29, 2021 0.31, 2022 0.33, 2023 0.13, 2024 0.05, 2025 0.35, 2026 0.23.
  CSS, holding the rating fixed: 0.59-0.66 every class. Read: the stats carry some draft-order information that the scouts'
  final rank does not, in most classes, but much less than the other way round.
- The 2026 class (first class under the rule letting CHL players play NCAA) did not fall off: 0.643, inside the dev class
  range (0.568-0.660).

## 9. Page build notes (display only; no number above changes)

- /research/nhl/draft (PREREG s8) was built 12/17 and blind-audited (AUDIT_DRAFT_PAGE.md, SHIP WITH FIXES). Two disclosed
  deviations from the s8 page plan, both display/refresh only: (1) "where now" shows the league where the player had the most
  games in his latest season (s8 named the NHL current-team field first), with other clubs of that season listed with their
  games; (2) the refresh also runs weekly on the last Monday of September (s8: monthly July-September), so the data meets the
  8-day limit on October 1. "Data through" advances only on a complete pull. Ratings, ranks and labels are unchanged
  (page_ratings_2005_2026.csv, sha-checked by build_page_data.py).
- **v2 display additions (owner 12/17; display only, no model change, ratings unchanged):** (1) projected round: each rated
  skater's stats order k is placed on the real board at the pick where the k-th rated skater of his class was taken (goalie
  picks skipped); the projected round is that pick's round, shown next to the real round and pick with the difference in
  rounds. (2) NHL career rank in class: by NHL regular-season games (the H2 outcome measure), ties by points; goalies ranked
  separately (ties by wins); no rank without an NHL game; refreshed weekly. (3) Career by season after the draft on a page per
  player (regular season, events excluded, NHL rows marked). Descriptive closeness (build_page_data.py, from the frozen
  ratings, so refreshes do not change it): rated skaters drafted in their projected round / within one round / median gap
  between projected slot and real pick: 2005-2019 back-test 855 of 2,857 / 1,813 / 33 picks; 2020-2022 184 of 602 / 385 /
  33 picks; 2023-2026 test 255 of 789 / 518 / 30 picks (2023 59 of 197, 124, 34; 2024 62 of 201, 131, 34; 2025 71 of 200,
  140, 25.5; 2026 63 of 191, 123, 33). Not preregistered; the H1 Spearman (0.672) stays the measure.

## Files

- `nhl/rnd_draft_20261217/RESULTS.md` (this file)
- `nhl/rnd_draft_20261217/test_results_raw.md` (study.py test output, sha256 ca1132ae...)
- `nhl/rnd_draft_20261217/secondary.py`, `secondary_results.md`
- `nhl/rnd_draft_20261217/page_ratings_2005_2026.csv` (sha256 a527f47e...)
- `nhl/rnd_draft_20261217/draft_lib.py` (label mapping, commit 01a5cd83)
- `nhl/rnd_draft_20261217/label_checks/` (label lists before/after mapping; team-name and same-team/sub-schedule checks
  used to decide the mapping; candidate_map.txt = every label considered for mapping before the sub-schedule check)

Done after this file: blind audit (AUDIT_TEST.md, SOUND WITH FIXES, delta PASS) and the page (v1 + v2, 12/17). Next: H3 (PREREG s5).
