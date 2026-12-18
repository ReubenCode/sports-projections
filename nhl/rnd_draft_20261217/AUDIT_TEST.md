# AUDIT_TEST: blind audit of the preregistered NHL draft test (2026-12-17)

Auditor: fresh agent. Every number below was recomputed with the auditor's own code (feature builder, frozen-model application,
Spearman, bootstrap, CSS join, gamma test) from the primary data in `~/nhl_draft_data/`
(`cache/records_draft_2005..2026.json`, `cache/landing/*.json.gz`, `central_scouting_raw_b/rank_<Y>_<1|2>.json`). The only
builder artifacts imported were data tables: the league map / tournament / alias / total-label tables in `draft_lib.py` and the
frozen coefficients in `frozen/frozen_dev.json`. No network calls. Auditor scripts: session scratchpad (`audit/feat.py`, `run.py`,
`variants.py`, `css3.py`, `h2.py`, `lr.py`, `page.py`, `spot.py`, `covid.py`).

## Verdict: **SOUND WITH FIXES**

Both primary calls reproduce exactly and are stated correctly: **H1 PASS** (0.672, rating minus N1 CI above 0) and **H2 forwards
INCONCLUSIVE**. The frozen files match the prereg hashes. A guarded re-run of `study.py dev` (dev pages only) reproduces
`frozen_dev.json` byte for byte, so no test-class data went into fitting. The label mapping does not move the H1 call under any
variant tried (largest change 0.004). One wording FAIL in the plain-English COVID line. The WARNs are for disclosure and for the
page build.

## FAIL (fix before publishing)

1. **RESULTS.md, "In plain English", COVID bullet.** Text: "26 players in the 2021 class had no draft season (cancelled OHL
   season) and were rated on their season before." Wrong. The rule (`ds_carry`) is "fewer than 10 draft-season games in leagues
   with a factor", and only **17 of the 26** were OHL players (by D-1 league). The other 9 are 2 WHL, 2 Canadian junior A, 2 MHL,
   2 NA midget and 1 German junior. 7 of the 26 had some draft-season rows (2 WHL, Jr A, Finland U20, Germany junior, other
   Europe) but fewer than 10 counted games. Suggested text: "26 players in the 2021 class had fewer than 10 draft-season games in
   rated leagues (17 of them OHL players whose 2020-21 season was cancelled) and were rated on their season before." The same
   precision applies to "44 players in the 2022 class had no season before". Their draft-season leagues: OHL 26, Canadian junior
   A 4, Sweden J20 4, US HS 3, USHL 2, midget 2, WHL 1, Czech U20 1, Finland U20 1. So "had fewer than 10 games in 2020-21 in
   rated leagues (26 of them OHL)". Computed: auditor features, `ds_carry` / `d1_missing` flags, primary league by most games in
   the season.

## Recomputed claims (all match)

| Claim | Builder | Auditor |
|---|---|---|
| H1 per class 2023/24/25/26 | .676/.677/.692/.643 | 0.676/0.677/0.692/0.643 |
| P1 mean | 0.672 | 0.6719 |
| N1 per class / mean | .393/.377/.368/.402, 0.385 | same, 0.3848 |
| N2 per class | .381/.395/.364/.464 | same |
| Rating minus N1, 95% CI | +0.287 (+0.219 to +0.343) | +0.2870 (+0.226 to +0.346; own 2,000 within-class resamples, different seed) |
| Round-1 overlap (K), R^2 | .62(32) .62(32) .77(30) .66(32); .55 .43 .62 .49 | identical |
| CSS benchmark 2023-26 | .800/.831/.787/.772, mean 0.798, matched .92/.90/.88/.91 | identical (own join) |
| 2020-22 rating / N1 | .663/.338, .584/.347, .667/.442 | identical |
| COVID carries | 2021 ds_carry 26; 2022 d1_missing 44 | 26; 44 |
| Unrated skaters 2020-26 | 1 (2022 #215 Kaleb Lawrence) | 1, same player |
| H2 F | n 256, 42 events, g 0.68 (-0.53 to 1.89), p 0.135, INCONCLUSIVE | n 256, 42, 0.68 (-0.53 to 1.89), p 0.1351. LR check: p 0.133, profile CI -0.48 to 1.88. Same call |
| H2 D (secondary) | n 142, 15 events, g 1.97 (0.50 to 3.44), p 0.004 | identical. LR p 0.0009, profile CI 0.71 to 3.71 |
| H2 AUC / log-loss, bootstrap CIs | F -0.001 (-0.017, +0.019), -0.0003 (-0.0109, +0.0110); D +0.009 (-0.035, +0.046), -0.0236 (-0.0555, +0.0038) | F (-0.017, +0.017), (-0.0109, +0.0112); D (-0.036, +0.046), (-0.0567, +0.0037) |
| H2 per class, excl. ds_carry | F 0.71 / 0.51 / 0.62 (p 0.163); D 1.07 / 2.75 / 1.88 (p 0.006) | identical |
| Base rate vs slot model | F 16.4% vs 17.7%; D 10.6% vs 11.2% | identical |

The P1 PASS rule (mean >= 0.55 AND CI of rating minus N1 above 0) and the P2 rule (p >= 0.05 and upper bound >= 1 = INCONCLUSIVE)
were applied as written. No test class is over 10% unrated.

## 1. Protocol

- `PREREG.md` sha256 = `0a6782e6...0c8e` = PREREG.sha256. The file has not changed since dc40b8c6 (`git diff dc40b8c6 HEAD` touches
  no PREREG file).
- Hashes match PREREG s1: study.py, predictors.py, frozen/frozen_dev.json, dev/dev_results.md, dev/backtest_ratings_2005_2019.csv.
  draft_lib.py at dc40b8c6 = `c3fb618c...` (prereg value). Its only later change is the 20-line label-mapping block in 01a5cd83
  (now `3fa20d1a...`), which PREREG s9 allows.
- **Frozen models are dev-only:** the auditor ran `study.py dev` in a scratch copy with the dc40b8c6 draft_lib.py. Its loader guard
  raises on any landing page that is not a 2005-2019 draftee's, and it reads records 2005-2019 only. Output hashes are identical
  to the frozen ones (frozen_dev.json `6c2c70ce...`, dev_results.md `b0b138eb...`, backtest csv `b5b26404...`).
- Order: mapping commit 01a5cd83 at 19:12:21, `test_results_raw.md` written 19:12:30, `secondary.py`/page CSV 19:13:59-19:14:37,
  RESULTS commit a2881a6a 19:16:26. No other copy of the test outputs exists on disk (filesystem search) or in any branch's history.
  The full pipeline takes about 6 s in the auditor's run, so a 9 s gap is consistent with a single run.
- Calls are stated correctly: H1 PASS, H2 F INCONCLUSIVE. D is labelled secondary, with no primary weight.

## 2. Label mapping

- The auditor's own list of draft-season / D-1 labels unknown to the frozen map has 68 labels for classes 2020-2026, plus NBPEI
  (dev only) = 69, as reported. None of the 44 mapped labels appears in a 2005-2019 draftee's draft season or D-1, so dev is
  unchanged (in-sample dev mean identical with and without the mapping).
- Every mapping targets an existing group, and no new factor is added. The groups follow the label names: renamed Swedish
  J20/J18 levels, lower national divisions into the existing lower-tier groups, other-country U17/U18/U20 into the residual
  "Europe other" groups, and NA 16U/18U AAA and prep leagues into the midget/prep group. Debatable but within PREREG s2: Division 4
  (Swedish 6th tier) goes into "Sweden 3rd tier", which already holds Division 2, and Ukraine goes into "Europe other men".
- **Sensitivity (H1 mean, 2023-26):** as run 0.6719. With none of the 44 mapped: 0.6678. With the 11 sub-schedule labels also
  mapped (PHC as HS or midget): 0.6715. Also adding QCHL/JPL-Pro: 0.6717. With BEAST 16U/18U, U18 AAA and PPHL 18U unmapped:
  0.6683. N1 moves the same way, and every variant passes by a wide margin.

## 3. Page data (page_ratings_2005_2026.csv)

- 4,751 rows = 4,751 unique players (4,760 selections with a playerId, 9 repeat selections kept in the later class). Labels:
  back-test 2,857 (2005-2019 only), not used for fitting 602 (2020-2022), test (preregistered) 789 (2023-2026), not rated (goalie)
  499 (every goalie, no rank), not rated (no production / birth date / size) 4. No rated skater has the wrong label for its year.
- 2020-2026 `pred_log_pick` = the auditor's frozen-model prediction (max difference 3e-15). `rating_rank` = the auditor's rank
  within class among rated skaters for every row. 2005-2019 rows equal the frozen back-test file (pred and rank) for every row.
- round, overall, team, gp5, gp7 and gp_career match the auditor's values from the primary files for **all 4,751 rows**.
  gp_career also equals the landing page `careerTotals.regularSeason.gamesPlayed` for all 1,958 players who have it.
- 20-row random spot check (seed 1217: Engstrom, Lane, Matsumoto, Cohen, Fowler, Moses, Haula, Weise, Gawanke, Barkov, Pinho,
  De Leo, Durzi, Seymour, J. Clark, Kunin, Ty Taylor (G), Finkelstein, Svechkov, Pysyk): all fields match.
- No negative words (bust/miss/flop/reach/disappointment) in the CSV, RESULTS or secondary results. The gap lists use "drafted
  earlier/later than the stats rating".

## WARN

1. **Sub-schedule rule applied unevenly.** 11 labels were left unmapped because they sit beside the same team's row (to avoid
   double counting games). Some mapped labels have the same pattern, though: BEAST 16U/18U (e.g., Robertson-Palmer, 2025 draft
   season: BEAST 18U 9 GP beside the same team's 18U AAA 24 GP; Lachance, McLaughlin, Lipkin 2021 D-1), PPHL 18U (Fetterolf 2026,
   beside MPHL 12 and USHS-Prep 61) and U18 AAA (Gardner 2024). Dev summed similar pairs too (MPHL beside High-QU/CISAA, USPHL 18U
   beside 18U AAA). Effect is at most 0.004 on P1 (above), and the call does not change. Add one line to RESULTS s4 saying the
   same-team check was used only to decide on unmapped candidates, plus this sensitivity.
2. **Run-once cannot be proven from files.** Every timestamp and git record is consistent with one run, and nothing contradicts
   it. The label_checks/ files were all written at 19:16:18 (at commit), so their timestamps do not show that the checks came
   before the mapping.
3. **COVID carries also change other features.** 19 of the 26 2021 `ds_carry` players have no draft-season rows at all. For them
   the frozen code sets family = "Other NA (HS/Jr A/midget)" (not CHL), games = 0, and raw PPG and goal share = imputed medians.
   The rule is the same one used in dev, and H2 does not use these features. Exploratory: coding their family from D-1 moves the
   2021 rho from 0.584 to 0.589. Say this on the methods page when 2021 is described as the low class.
4. **Coefficient table (secondary_results.md):** prod and prod_sq are near-collinear. The per-SD entries (F draft -0.796 / +1.317)
   cannot be read separately ("teams draft high scorers later" would be wrong). Before the page uses it, show the combined effect
   or drop that pair with a footnote. RESULTS quotes only overage and height, which is fine.
5. **D secondary wording:** RESULTS hedges adequately ("side note, not a finding", 15 events). The page should keep that hedge and
   add that the AUC and log-loss CIs both include 0 and that 2021 (8 events, 14 of the 15 D carries) drives it. 2020 alone:
   g 1.07, CI -1.64 to 3.78. The LR check makes the gamma result slightly stronger (p 0.0009), not weaker.
6. **Page build:** gp7 for classes 2020+ and gp5 for 2022+ include the 2026-27 season in progress (e.g., Svechkov 2021 gp7 152).
   Do not show them as complete windows. For "where he is now", the latest seasonTotals row can be a tournament (Gawanke: 2025-26
   OG), and currentTeamAbbrev can be an NHL organisation while the player is elsewhere (Ty Taylor: EDM, playing SPHL). Skip
   tournaments and always show the league.
7. **CSS join is fragile.** A last-name join mis-assigns twins and same-birthday players (Liam/Markus Ruck 2026, Ryan/Connor
   MacPherson 2023), which drops 2026 to 0.760. The builder's full-name-first join handles them correctly. Keep it.

## Could not check

- That `study.py test` was run exactly once (only file and git evidence; see WARN 2).
- What obscure labels mean (U19 Ylempi, EBJL, BEAST, PHC and others) against league sources: no network. Judged on names,
  team names and game counts only.
- The page itself (not built): current team/league, G-A-P lines and goalie lines are not in the CSV. H3 (2027) is not due.
- The 2026 Central Scouting lists' provenance beyond the file (fetched 19:08 on 12/17, after the prereg commit, as PREREG allows).

## Delta check (commit 2c58e379): **PASS**

- `git diff 27529949 2c58e379` changes only RESULTS.md, and only the COVID bullet in "In plain English" (4 lines in, 2 out).
  No other text or number changed.
- The new wording matches the auditor's numbers. 2021: 26 players with fewer than 10 draft-season games in rated leagues, 17 of
  them OHL. 2022: 44 `d1_missing`, 26 OHL. "Their draft season stands in for the missing season before" describes the rule
  correctly: draft-season production is carried into the D-1 slot, with the flag as a feature.
- **WARNs before merge:** only WARN 1 belongs in RESULTS.md (s4): one line saying the same-team check was applied only to
  unmapped candidates (BEAST/PPHL 18U/U18 AAA were mapped despite same-team rows), with the sensitivity (P1 0.668-0.672 across
  variants). Recommended, not blocking: the call does not change. WARN 3 (carried players' family/games coding) and WARN 4
  (prod/prod_sq coefficients) go on the methods page. WARN 5 (D hedge) and WARN 6 (2026-27 partial season in the 5/7-season
  windows, tournament rows as latest season, current-team field) are page-build items. WARN 2 and 7 need no action.
