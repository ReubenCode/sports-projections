# PREREG (FROZEN 12/18/2026): undrafted NHL skaters through the frozen stats rating (study queue #2, "undrafted (a)"), 2026-12-18

**Status: FROZEN 12/18/2026 (record `PREREG.sha256`, section 6; the freeze commit is the commit that adds it). Up to the
freeze no rating, predicted pick, rank or percentile was computed for any undrafted player.** Step 1 (data recon, counts only) is done: `recon/RECON_raw.md` (made by `recon.py`). **The owner decided all nine
choices on 12/18; they are binding (section 11) and written into the text below.** Step (a) is done: `undrafted.py` is written,
its reproduction check passes on drafted players (`checks/repro_check.md`) and its guard proof is in
`checks/guard_proof_2026-12-18.txt`. The blind pre-freeze review (`PREREG_REVIEW_2026-12-18.md`, FREEZE AFTER FIXES) is
applied in full; the owner decided H1 (baseline membership) on 12/18 as option A (decision 11.10). Next: `labels`, the label map, `run` once (section 6).

Owner OK to start 12/18 (docs/projects/nhl_draft_study.md, study queue item 2). Free research section, analytics only: no
picks, odds or betting wording (research/RULES.md 1). The rating is a ridge regression on box-score scoring, league
equivalency factors, age and size ("stats rating"), never "AI".

**Question.** Take skaters who played in the NHL without ever being drafted (Artemi Panarin, Jonathan Marchessault and Torey
Krug are examples). Where would the first study's frozen stats rating have put each of them in his draft-eligible class, and
how does that compare with drafted players who had similar NHL careers?

**Survivors only (stated wherever any result is shown).** Every player in this study made the NHL. The many undrafted
players who never did are in no NHL source, so they are not counted and cannot be. This study therefore cannot measure how
often the rating places undrafted players early, how many players it would have rated highly who never reached the NHL, or
anything about teams' decisions. It describes where the rating would have placed the ones who made it, and nothing more.

## 0. What has been seen, and what has not

| Seen | Where | Rating-related? |
|---|---|---|
| Draft details, birth date, debut season, position, career NHL GP of all 7,951 NHL skaters (2,848 undrafted) | `recon/RECON_raw.md` s1-2 | no |
| Raw season rows of the undrafted players' pages (first eligible 2000+): which seasons exist, league labels, games played in leagues with / without a frozen factor | `recon/RECON_raw.md` s3 | no points, no feature, no rating |
| Central Scouting list membership + listed height/weight of undrafted players (counts) | `recon/RECON_raw.md` s4 | no |
| Drafted players' published ratings (first study, page CSV) by career GP bucket (counts) | `recon/RECON_raw.md` s7 | drafted only |

**Not seen (stays unread until this file is frozen):** any feature value (league-adjusted production, goal share, tournament
points), predicted log pick, class rank, projected round or percentile of any undrafted player; any summary of those.

Known in advance and disclosed: the undrafted players' NHL careers (that is how they are selected), and well-known stories of
some of them (Panarin signed from the KHL in 2015, Krug from college hockey). The rating is frozen and nothing in this
study is fit, so knowing the careers cannot tune anything; it could only bias wording, which section 8 fixes in advance.

## 1. Data (read-only snapshots, no network at run time)

- **New snapshot** `~/rnd_data_backup/nhl_undrafted_20261218/` (pulled 12/18 by `fetch_recon.py`; generic User-Agent, under 2
  requests a second, cached; made read-only after the pull): `bios/` = api.nhle.com/stats/rest `skater/bios` career aggregate
  (80 pages, 7,951 skaters); `records/` = records.nhl.com draft lists 1963-2004; `landing/` = api-web player landing pages of
  every undrafted skater first eligible 2000 or later (596 pages). Manifest: `DATA_MANIFEST.txt` (sha256 of the sorted
  per-file sha256 list, the same definition as study A): `6f42d72f5070ab329075e141e22bee988f938f3f3f9bb1ae09b1a00b19151733` (718 files). The same file also pins the 12/17 cache (`40fbdb55...`, 4,773 files, equal to study A's) and the 12/17 Central Scouting folder (`48c9b40f...`, 95 files).
- **12/17 snapshot** `~/rnd_data_backup/nhl_draft_20261217/` (read-only; study A's `DATA_MANIFEST.txt` `40fbdb55...` over
  `cache/`): records.nhl.com lists 2005-2026, the drafted players' landing pages (for classmates' ratings), Central Scouting
  final lists 2008-2026 (`central_scouting_raw_b/`).
- **Completeness of the population source (recon s1):** the bios report and the draft lists agree on every player: 0 undrafted
  skaters on any 1963-2026 list, 0 drafted skaters missing from the lists, 0 draft-year differences. Of the 785 list rows without a playerId, none matches an undrafted skater by last name + birth date. Every one of the 596 undrafted landing pages lacks a draftDetails block. The lists do not
  include the 1986-1994 supplemental draft, which only matters for first-eligible years before 2005 (outside the population).
  Not covered: goalies (excluded from the rating anyway) and players with playoff games only.
- **Frozen rating, used as is, never refit:** `nhl/rnd_draft_20261217/frozen/frozen_dev.json` (league factors, feature scaling
  and imputation values, the per-position ridge models `h1`), applied through the first study's `draft_lib.py` and
  `predictors.py` / `study.build_features` (main versions, which include the first study's 44-label test-time mapping).

## 2. Population

- **Undrafted NHL skater:** 1+ NHL regular-season game in the bios report, draftYear empty, and on no records.nhl.com list
  1963-2026.
- **In the study:** undrafted skaters whose **first draft-eligible year is 2005-2026** (the classes the rating covers), with a
  landing page. Recon: **459** skaters (first eligible 2005-2022; none later has reached the NHL yet); 312 forwards,
  147 defensemen. All 459 are 22 or older today (youngest born May 2004).
- **NHL-career groups (counted at the snapshot date):** all (1+ GP); 100+ GP; 200+ GP ("regulars", the first study's bar);
  400+ GP. Recon counts: 1-9 GP 138, 10-99 174, 100-199 52, 200-399 46, 400+ 49.
- **First eligible before 2005** (738 undrafted skaters first eligible 1969-2004, incl. Martin St. Louis, Dan Boyle,
  Mark Giordano; 1,651 more before the universal draft): not rated. Their classes are outside the rating's data (no class
  lists or drafted pages before 2005 in our snapshots, factors fit on 2005-2019 draftees). Pages were pulled for those first
  eligible 2000-2004 only: 104 of 137 (76%) have a rateable first-eligible season. Counted only. (Owner decision 11.1.)

## 3. Which season is rated

- **Draft-eligible year (first study's rule):** first eligible year Y0 = the first draft year by whose Sept 15 he is 18 (born
  Sept 16 of Y0-19 to Sept 15 of Y0-18). His **draft season** = the regular season ending in June of Y0 (the age-17/18
  season), **D-1** = the season before. These are exactly the seasons the rating reads for a first-time-eligible draftee.
- **Primary: class Y0 (first eligibility).** The player is scored as a first-time eligible member of class Y0
  (`overage_years` 0, `age_in_class` from his birth date), the way 81% of drafted skaters 2005-2026 were scored.
- **Secondary: classes Y0+1 and Y0+2.** He was passed over in those drafts too. Each is scored separately as an overager of
  that class (`overage_years` 1 / 2, draft season = the season ending in that June), the same way the rating scored the 18%
  of drafted skaters who went 1-2 years after first eligibility. Reported side by side; **never "best of the three"** (picking
  the best year after looking is a selection effect).
- **Everything else follows the first study unchanged:** goalies excluded; production = games-weighted NHL-equivalent points
  per game over domestic leagues with a frozen factor, 10+ games; the missing-season carry rule (draft season < 10 rated games
  -> D-1 carried, flag `ds_carry`; D-1 missing -> flag `d1_missing`; neither -> "not rated"); tournaments never a league; U18
  worlds / Hlinka and WJC / men's worlds features from the same season.

## 4. Leagues without a factor, unmapped labels, size listing

- **Leagues without a factor:** handled exactly as for drafted players (first study s2): games in a league with no factor are
  left out of production; if fewer than 10 games remain in the draft season, D-1 is carried; with neither, the player is
  "not rated" and shown as a **count, with the reasons grouped, in every table**; named only if he is also on the 200+ NHL
  games named list (owner decision 11.8). Reason groups (in this order): class outside 2005-2026; no player page; no
  regular-season row for the draft season or the season before; games only in leagues without a factor or with an unmapped
  label; under 10 games in leagues with a factor in both seasons. Recon s3: in the first-eligible draft
  season, 401 of 459 (87%) have 10+ games in leagues with a factor, 419 (91%) have that in the draft season or D-1; NCAA, USHL,
  Canadian junior A, US high school and the main European leagues all have frozen factors. **So 40 of 459 (9%) could not
  be rated in class Y0** under the first study's rule (17 have no row at all for the age-17/18 season on their page, others
  played under 10 games or only in unmapped / no-factor leagues). Far more than among drafted players (1 unrated skater in
  2020-2026). In later eligible years almost all can be rated: Y0+1 454 (99%), Y0+2 457. The not-rated count is shown in
  every Y0 table, never dropped silently; they appear in the Y0+1 / Y0+2 tables like everyone else. It is a survivor-of-a-survivor issue (players whose junior years are poorly
  recorded are missing from the Y0 numbers).
- **Unmapped labels:** before any rating, `undrafted.py labels` lists the league labels in the rated seasons that the frozen
  map does not know (recon: 20 labels on 37 rows of the first-eligible draft season, e.g. T1EHL U18 (8), Jr. B SM-sarja (6), Jr. B SM-sarja Q (4), MHL B (3); plus one mapped label with no factor, CzRep-3). Each may be mapped by its name to an **existing** group (no new group, no new
  factor), in `label_map_undrafted.json`, committed before the run; the first study's map is not edited. Labels of
  international events stay unmapped.
- **Height and weight (age trap):** the rating uses the **draft-day listing** (records.nhl.com); an undrafted player has none.
  Today's NHL listing is bigger than the draft-day one for drafted NHL skaters (median +1 in, +10 lb; recon s4), and taller /
  heavier players are rated earlier, so today's listing would flatter the undrafted. Rule (owner decision 11.3):
  1. Central Scouting final-list height/weight (CS lists exist for 2008-2026; match = last name + birth date; entries without
     a final rank, i.e. midterm only, are not used: 134 of 459 (29%) of the population appear on a final list, 130 of 373
     (35%) first eligible 2008+; review M1. RECON_raw s4's "144 / 140" counted midterm-only entries too), taken from the
     list of the class being
     rated if he is on it, otherwise from the list year nearest to that class among his first four eligible years (the
     earlier year on a tie);
  2. otherwise today's NHL listing (bios snapshot) minus the drafted-player median change (-1 in, -10 lb). `undrafted.py run`
     re-derives the two medians (drafted skaters 2005-2022, today's bios listing minus the draft-day listing) and refuses
     if they are not +1 / +10.
  Sensitivity (reported, no call): everyone at the frozen dev mean (height_z = weight_z = 0).

## 5. What is computed and reported

For each player and each rated class (Y0 primary; Y0+1, Y0+2 secondary):
- **Predicted log pick** from the frozen model (his position's ridge model, frozen scaling).
- **Class rank r:** 1 + the number of the class's rated drafted skaters whose frozen-model predicted log pick is lower
  (earlier). He is inserted **alone** (classmates are the real drafted skaters only, never other undrafted players). The
  classmates' values come from the **same frozen model** (for 2005-2019 these are in-sample fitted values, not the page's
  leave-one-class-out back-test numbers: one model for everyone keeps the scale the same; owner decision 11.4). Shown with
  a name as "r of n_class + 1".
- **Projected slot and round** by the page's rule: the overall pick at which the r-th rated skater of the class was actually
  taken, and its round; r beyond the last rated drafted skater = "after every drafted skater".
- **Class percentile** = (r - 1) / n_class = the share of the class's n_class rated drafted skaters rated ahead of him (0 =
  would be rated first, 1 = behind every drafted skater). For a drafted player (baseline, 5a) the same definition over his
  n_class - 1 rated classmates. **Group summaries only;** never printed next to a name.

**Group summary (RESULTS and any page):** for all / 100+ / 200+ / 400+ GP, F and D, and by first-eligible period (2005-2009,
2010-2014, 2015-2022): n, not-rated count, median and IQR of the class percentile (linear interpolation), share of **rated**
players with projected round 1-2 / 3-4 / 5-7 / after every drafted skater. Primary class Y0; Y0+1 and Y0+2 in a second table.

**Unrated players in every table (decision 11.8; review M2):** tables 1-3 (each class): count per row + a grouped-reasons
line; table 4 (5a comparison): a column "undrafted not rated (Y0)"; table 5 (size off): "Not rated: same players and reasons
as table 1 (size does not change who is rated)", asserted by the code; table 6 (same players in Y0..Y0+2): "left out (not
rated in at least one of Y0..Y0+2): N; by first unrated class and reason"; table 7 (by league family): a final row "(not
rated in Y0)" with the count and a grouped-reasons line; table 8 (named list): "not rated: <reason>" in the cell.

**Named list (adults only):** each undrafted skater with **200+ NHL GP** (owner decision 11.5), including those not rated in
a class (shown as "not rated: <reason>"): name, born, first eligible year,
draft-season league and line (GP-G-A-P), projected round and rank in class Y0 (and Y0+1, Y0+2), NHL GP to date. Rank and round
only: no percentage, no probability, no label. Age is re-checked at build time; anyone under 21 would get facts only
(none today).

### 5a. Comparison baseline: drafted players with similar NHL careers

- **Who:** drafted rated skaters of classes 2005-2022 whose first-eligible year is also 2005-2022. NHL games for both sides
  come from the same 12/18 bios snapshot (0 if not in it). Career bands 100-199, 200-399, 400+; position group F / D;
  first-eligible bands 2005-2009, 2010-2014, 2015-2022.
- **Their class percentile comes from the page's published ratings** (leave-one-class-out back-test for 2005-2019, the frozen
  model for 2020-2022): (published class rank - 1) / (rated skaters in the class - 1), so a drafted player's own pick never
  entered the number that ranks him. The frozen model's in-sample values for 2005-2019 may pull each drafted player toward
  his real pick (expected to be small: the pre-freeze review measured median differences of at most 0.007 on drafted
  groups, review L5); they are reported only as a sensitivity. Both groups
  are survivors (NHL careers), so the survivor filter is the same on both sides of this comparison; it is not the same as for
  the undrafted who never made it.
- **Baselines (owner decision 11.10, 12/18):** the primary drafted baseline is drafted rated skaters picked in their
  first-eligible class (draft year = first-eligible year), classes 2005-2022: all of them, and rounds 3-7 (the players teams
  took late who still made it: the closest drafted analogue). Players drafted as overagers are left out of the primary
  baseline. Their published percentile includes the rating's overage step (about +0.66 F / +0.56 D log pick per year), which
  the undrafted Y0 row never carries. The all-drafted baseline (incl. overage draftees) is reported as a sensitivity.
  Section 7's readings compare with "drafted rounds 3-7 regulars picked in their first-eligible class". In `undrafted.py`
  this is `BASELINE_FIRST_TIME_ONLY = True`.
- **Groups compared:** 100-199, 200-399, 400+, 200+ and 100+ NHL games. Undrafted side = class Y0, main size rule, rated players.
- **Matching:** strata = position group x first-eligible band x career band. Drafted players are weighted so the strata mix
  equals the undrafted group's (weight = undrafted n / drafted n in the stratum); an undrafted player in a stratum with no
  drafted player is dropped from the comparison and counted.
- **Reported:** undrafted median class percentile, weighted drafted median, the difference (undrafted minus drafted; + =
  undrafted placed later) with a stratified bootstrap 95% interval (players resampled within stratum, 2,000 resamples, seed
  20261218). Descriptive: no pass line. Medians in this comparison = the smallest value whose cumulative weight reaches
  half (unweighted for the undrafted side). Sensitivities: drafted percentile in-sample (frozen model); drafted "mixed" (his
  published out-of-sample prediction inserted alone among the frozen in-sample classmates, i.e. the undrafted construction
  applied to drafted players; review L5); undrafted with size switched off; the all-drafted baseline incl. overage draftees (H1, 11.10). The table also shows,
  per games group, how many undrafted players were not rated in Y0 (not in the comparison; reasons in table 1).
- **Why not "drafted vs undrafted" overall:** drafted players are ranked among their own class by a model fit to put them in
  order; their percentiles spread over 0-1 by construction. Only career-matched groups are comparable, and even they differ
  in opportunity (a high pick gets more NHL chances: icetime_by_round, exploratory).

### 5b. Hypotheses

**None proposed for a call.** This is a descriptive study: there is no denominator (non-NHL undrafted players), so any "hit
rate" test of the rating on undrafted players is impossible by design. Section 5a's difference is reported with an interval
but no pass rule, so no dev/test split is needed (nothing is tuned; the model is frozen). Owner decision 11.6: description
only (the optional call in 10.6 was not taken).

## 6. Freeze guard and read-once run (as study A after its review fixes)

- **`undrafted.py` modes:** `guard` (status only, reads no player data); `repro` and `dryrun` (allowed before the freeze,
  DRAFTED players only, see below); `labels` (after the freeze: league labels without a group or factor in the rated seasons
  of the undrafted population, labels and counts only); `run` (once).
- **Freeze record** `PREREG.sha256`, written by exactly this command in this folder and committed:
  `sha256sum PREREG.md undrafted.py recon.py fetch_recon.py DATA_MANIFEST.txt recon/RECON_raw.md checks/repro_check.md
  checks/guard_proof.sh checks/guard_harness.py checks/guard_proof_2026-12-18.txt ../rnd_draft_20261217/draft_lib.py ../rnd_draft_20261217/predictors.py ../rnd_draft_20261217/study.py
  ../rnd_draft_20261217/frozen/frozen_dev.json ../rnd_draft_20261217/page_ratings_2005_2026.csv > PREREG.sha256`
- `labels` and `run` refuse before opening any file of player data unless: the record lists every one of those files exactly
  once; each file's sha256 now equals the record; the modules actually imported (undrafted, draft_lib, predictors, study) are
  those files; the record and every frozen file are committed with no local change; and all three read-only roots still match
  `DATA_MANIFEST.txt` (new snapshot `6f42d72f...`, 12/17 cache `40fbdb55...` = study A's, 12/17 Central Scouting lists
  `48c9b40f...`; bytes only, nothing parsed). `run` also needs `label_map_undrafted.json` and `labels/labels_raw.md` committed.
  The label map is applied only while the undrafted pages are parsed (drafted classmates are untouched). **Before the
  STARTED marker is written (review L1)**, `run` checks every entry and refuses if one fails: the label must appear in the
  unmapped list of `labels/labels_raw.md`, must have no group in the frozen map (`draft_lib.classify(label)` gives none, which
  also catches the `High-*` / `Minor-*` prefix rules), must not be an international event, and must map to an existing
  league group. A bad entry therefore cannot use up the read-once run.
- **Read once:** `run` first runs `git fetch origin` (refuses if it fails), so remote-tracking branches count as history
  (review L3: a run made on a branch that was later deleted locally is still seen). It refuses if `run/` holds a file or any
  path under `run/` appears in any commit or reflog entry (`git log --all --reflog`). It writes and **commits `run/STARTED`**
  (UTC time, HEAD, `git log` of `PREREG.sha256`) and **pushes it to origin** (refuses if the push fails) before reading any
  data, commits `run/RESULTS_COMPUTED` once the numbers exist in memory, then writes and commits `run/results_raw.md`,
  `run/numbers.json` and `run/per_player.csv`. Columns of `per_player.csv` (review L8): pid, k (0/1/2 = Y0/Y0+1/Y0+2), cls,
  rated, reason, size_src, pred (frozen predicted log pick), rank, n_class, slot, round, ds_carry, d1_missing; no names, no
  percentage column. Only deleting the remote branch as well would hide a run; that takes a deliberate act and the blind
  audit checks the commit order.
- **`run/per_player.csv` is a private audit file (owner decision 11.8; pre-freeze review).** Its playerIds resolve to names
  (public NHL ids, one request each), so it is handled as a named list of all 459: it stays in this private repo for the blind
  audit. It is never copied, in any form, to the public portfolio repo, a page, LinkedIn or X, and that includes anonymized
  copies (a known population of 459 with class, rank and unrated reason can be re-identified from public data). Public copies
  carry only the group tables and the 200+ NHL games named list. `nhl/rnd_draft_undrafted_20261218/run/per_player.csv` goes
  on the portfolio scrub list. `numbers.json` (group rows only) and `results_raw.md` (named list 200+ only) may be copied. Crash fix: commit the fix, then a separate commit updating only the `undrafted.py` line of
  `PREREG.sha256` (message naming the crash), then `run --crash-retry`, allowed only if every file that ever existed under
  `run/` is a STARTED marker. RESULTS lists every attempt. The run's output starts with HEAD and the record's history.
- **Before rating anyone, `run` re-checks** (refuses on failure; the STARTED marker stays as the record): the frozen pipeline
  reproduces the published 2020-2026 predictions, the population count is 459 (312 F, 147 D), and the size medians are
  exactly +1.0 in / +10.0 lb (no rounding, review L4). The run output starts with the python / numpy / pandas / scikit-learn
  / scipy versions, HEAD and the record's history.
- **`repro` after the freeze (review L2)** never rewrites the hashed `checks/repro_check.md`; it writes
  `checks/repro_check_<UTC time>.md` instead.
- **Checks already run (12/18, before any undrafted rating):**
  - `undrafted.py repro` (`checks/repro_check.md`): (1) the frozen pipeline on the 12/17 cache reproduces the published
    `pred_log_pick` of all 1,391 rated skaters of 2020-2026 (max difference 8.9e-16, tolerance 1e-9; same rated flag for all
    1,392; class ranks identical); (2) the undrafted code path (pseudo draft records without a pick -> `draft_lib.build` ->
    frozen features and model -> rank inserted among the class without himself) run on the same DRAFTED skaters with their own
    draft-day size gives the same predictions (8.9e-16) and the same class rank for 1,391 of 1,391. PASS.
  - `undrafted.py dryrun`: the whole run path (rating in Y0..Y0+2 with both size rules, baseline, comparison incl. all
    sensitivities, the drafted overage reference rows, report) on 399 drafted stand-ins (rounds 5-7, classes 2005-2022) runs
    without error; the script writes its output to a temp file and deletes it (review L11; `KEEP_DRYRUN=1` keeps it, never
    committed). Code exercise only; no number from it is used.
  - Guard proof: `checks/guard_proof.sh` (throwaway repo, every loader stubbed, `checks/guard_harness.py`), output
    `checks/guard_proof_2026-12-18.txt` (re-run after the review fixes, 20 cases): refuses when unfrozen, on a name listed
    twice, a missing file, an edited frozen file (uncommitted or committed), a changed snapshot (real manifest check), a
    missing label map, and five bad label-map entries (no marker written); passes once frozen; `run` is read-once (second
    run, deleted marker, committed deletion, a fresh clone on another branch, and the review's deleted-branch scenario all
    refused; `--crash-retry` allowed only while only STARTED markers ever existed); refuses when origin cannot be fetched.
- **Order:** (1) owner decisions (done 12/18, s11); (2) `undrafted.py` (done); (3) fresh-agent blind review of this file + the
  script (done 12/18: FREEZE AFTER FIXES, `PREREG_REVIEW_2026-12-18.md`; M1-M3, L1-L11 applied; H1 decided 12/18, 11.10); (4)
  owner call on H1, fixes, freeze (record + commit); (5) `labels`, map, commit; (6) `run` once; (7) RESULTS.md (group summary
  first, named list after); (8) blind audit (fresh agent, recompute from the snapshots); (9) owner report; a page only by a
  later owner call.
- Allowed without an amendment: the label map in step 5; crash fixes that change no definition. Anything else before step 6 =
  dated amendment + re-hash. Anything chosen after step 6 = exploratory, labelled so.

## 7. What counts as an interesting result (fixed now)

- **"Their junior box scores looked like late picks or less":** the undrafted 200+ GP group's median class percentile is
  later than the drafted rounds 3-7 regulars' (picked in their first-eligible class, 11.10) and its interval excludes 0. Reading: for most undrafted NHL regulars the
  draft-year scoring, age and size picture did not stand out, consistent with development after the draft years (recon:
  median NHL debut at 23.6). A reading, not a tested cause.
- **"The box scores looked like drafted players":** the undrafted 200+ GP median is not later than the drafted rounds 3-7
  regulars' (picked in their first-eligible class, 11.10; interval includes 0 or favours the undrafted). Reading: on public stats alone, many of them looked like players
  who were drafted; something the rating does not see (skating, hockey sense, how closely his league was scouted) or later
  development may explain why they went undrafted; this study cannot tell which. It says nothing about teams' decisions or about
  how the rating would do on undrafted players in general (survivors only).
- **Overage years (table 6, description only; review M3):** Y0+1 / Y0+2 placements include the rating's overage step (about
  +0.66 F / +0.56 D log pick per year), so they are later than Y0 even with unchanged scoring. Table 6 is description only;
  no late-development reading is made from it. The same sentence is printed above table 6. Reference rows beside the
  undrafted: drafted skaters picked in their first-eligible class (rounds 3-7, classes 2005-2022, rated), scored through the
  same pseudo-record path in their own class and as overagers in the next two classes (draft-day listing, own 12/17 pages,
  inserted among the class without themselves), grouped by NHL games, not reweighted.
- **By path:** the class-Y0 summary split by the first study's draft-season league-family groups (CHL, USHL/USNTDP, NCAA,
  Europe men's, Europe junior, other North American) is reported as description; with these n it is not a finding.
- Any single named player's placement (for example Panarin's) is a fact about one player, not evidence of anything.

## 8. What may and may not be said

- **May:** "Of N undrafted skaters who reached the NHL (survivors only), the stats rating would have placed M in the range of
  rounds 1-4 of their draft class." "Compared with drafted players who had similar NHL careers, ..." "Player X: the rating
  would have ranked him r-th among his class's rated skaters (projected round k); he played G NHL games." Every such line
  carries "survivors only" or links to the sentence that says it.
- **May not:** "the rating finds / would have found / spots undrafted players"; "teams missed / overlooked them"; "steal",
  "bust", "reach", "sleeper", "hidden gem"; any hit rate, precision or success rate of the rating on undrafted players; any
  statement about undrafted players who never reached the NHL; any class percentile, percentage or probability next to any
  named player, at any age (decision 11.5: rank and projected round only); under 21: facts only (none in the population
  today; re-checked at build time); betting words of any kind; "AI".
- This list is the only place in this file, the code and the outputs where those words appear (review L10), so a banned-word
  scan of everything else comes back clean.
- Wording for a player rated early who went undrafted: "the stats rating would have placed him in round k"; never "should have
  been drafted".

## 9. Limits (stated now)

- **Survivors only** (top of this file). The single largest limit; it caps every conclusion.
- **No draft-day size listing** for the undrafted; CS listing or an adjusted NHL listing stands in (section 4).
- **The model was fit to draft order of drafted players.** For a player outside that population the rating says where his box
  score, age and size would have placed him among drafted players, not whether he "should" have been drafted.
- **In-sample classmates for 2005-2019:** the frozen model saw those classes' picks, so classmates' predicted values sit a little
  closer to their real picks than out-of-sample values would. The undrafted players were never in any fit. The drafted
  baseline (5a) therefore uses the out-of-sample back-test numbers, so the two sides are measured slightly differently
  (undrafted: one out-of-sample player against in-sample classmates; drafted: out-of-sample within his own class). The
  pre-freeze review measured the gap on drafted players at most 0.007 in group medians; the in-sample and "mixed"
  sensitivities in 5a show it for this run.
- **Size stand-ins are close to draft day, not equal to it (review L6).** For drafted skaters on the CS list of their draft
  year (n 1,268), the CS weight runs above the draft-day listing by a median +4 lb (2008-2012), +3 lb (2013-2017), 0
  (2018-2022), height 0 in (+1 in for 2013-2017), and only 26-61% of weights match exactly. Listings from other list years
  are used unadjusted (in Y0 some players get a listing from 1-2 years later, i.e. older and bigger; in Y0+2 many get one from
  1-2 years earlier). The NHL-listing fallback subtracts the same 1 in / 10 lb in Y0, Y0+1 and Y0+2. The size-off sensitivity
  bounds the effect (frozen F height step about -0.1 log pick per inch).
- **Careers are counted to the snapshot date;** recent first-eligible years (2015-2022) have short careers, so 200+ GP is rarer
  there for drafted and undrafted alike (matched by period in 5a).
- **Box-score scoring, size, age and tournaments only;** no skating, ice time or video, exactly as in the first study.
- Coverage limits of the page data (some lower leagues missing, relegation rounds folded into league rows) are those of the
  first study's 40-player source check.

## 10. Owner choices (as put to the owner 12/18; decided in section 11)

Each: recommendation first, then the alternatives, in plain words.

**10.1 Which undrafted players.**
- *Recommended:* first draft-eligible year 2005-2026 (459 skaters, first eligible 2005-2022). These are the classes the
  rating was built and checked on.
- *Alternative A:* also rate the 93 undrafted skaters first eligible 2002-2004, but only as 1-3-year overagers in the
  2005-2007 classes (secondary table). Adds names like Mark Giordano, but their first-eligible season is not rated at all.
- *Alternative B:* rate older players too (St. Louis, Boyle, Oates). Not recommended: no class lists, drafted pages or league
  factors exist for those years in our data, and the model was never checked there.

**10.2 Which season counts as "draft-eligible".**
- *Recommended:* first eligibility (class Y0) as the main number; the two later drafts he was passed over in (Y0+1, Y0+2)
  as a second table, each scored as an overager of that class. Never "his best of the three" (choosing the best after looking
  makes everyone look better).
- *Alternative:* only Y0 (simplest; misses late developers), or only his last eligible year (closest to when he was signed,
  but the rating marks overagers down, and the last eligible year differs by league and era).

**10.3 Height and weight (they have no draft-day listing).**
- *Recommended:* Central Scouting list height/weight when he was on a final list (as presented: 144 of 459; corrected after the pre-freeze review to final lists only: 134 of 459, 29%; 35% of those first eligible 2008+); otherwise
  today's NHL listing minus the typical change for drafted NHL players (-1 in, -10 lb), flagged. Sensitivity: everyone at the
  average size (size switched off), reported next to it.
- *Alternative A:* average size for everyone as the main number (neutral, but size is part of why some players are passed over).
- *Alternative B:* today's NHL listing as is. Not recommended: grown men are bigger than 18-year-olds (+10 lb median), and the
  rating rewards size, so it would flatter the undrafted.

**10.4 Whom he is ranked against.**
- *Recommended:* the real drafted skaters of his class, scored with the same frozen model he is scored with, and he is
  inserted alone. For the drafted comparison group (5a), their own out-of-sample back-test percentile from the page (so
  nobody is ranked by a model that saw his own pick); the in-sample version as a sensitivity.
- *Alternative A:* rank him against the page's back-test numbers for 2005-2019 (what a reader of the draft page sees), but
  those come from 15 different leave-one-class-out models while he is scored by the frozen one, so the scales differ slightly.
- *Alternative B:* insert all undrafted players of a class together (each one's rank then also depends on the others; harder
  to read).

**10.5 Who is named in the list.**
- *Recommended:* undrafted skaters with 200+ NHL games (95 players; all adults): rank and projected round only, no %.
- *Alternative:* 100+ games (147 players), 400+ (49), or all 459 (most played under 100 games; long list). Group numbers
  cover everyone whichever is chosen.

**10.6 A preregistered call, or description only.**
- *Recommended:* description only (section 5b). There is no denominator of undrafted players who never made it, so no hit
  rate can be tested, and the comparison in 5a gets an interval but no pass line.
- *Alternative:* one call: "undrafted 200+ GP skaters are placed later than drafted rounds 3-7 skaters with 200+ GP" (one-sided,
  difference in median class percentile, 95% interval above 0 = YES, below 0 = NO, otherwise UNCLEAR). Because the rating is
  frozen and nothing is tuned, a dev/test split adds little and would halve about 95 players; if the owner wants one anyway:
  dev = first eligible 2005-2011 (wording and table checks only, call not read), test = 2012-2022, read once.

**10.7 What "similar NHL career" means.**
- *Recommended:* the same NHL-games band (100-199, 200-399, 400+), same position group, same five-year first-eligible band.
- *Alternative:* for each undrafted player, the 5 drafted players nearest to him in NHL games and class year (finer match,
  more moving parts).

**10.8 Players the rating cannot score** (no season with 10+ games in leagues with a factor).
- Recon: 40 of 459 (9%) cannot be scored in class Y0 (17 have no age-17/18 season on their page at all); only 5 cannot be
  scored in Y0+1.
- *Recommended:* keep Y0 as the main number with "not rated: 40" in every Y0 table; these players appear in the Y0+1 / Y0+2
  table like everyone else; named with the reason (adults only, facts: league, games).
- *Alternative A:* for those 40 only, use Y0+1 in the main table (flagged). Mixes two definitions in one number.
- *Alternative B:* counted only, no names.

**10.9 Where it goes.**
- *Recommended:* RESULTS.md + an owner report only. A page section ("Undrafted players who made the NHL") is a separate owner
  call after the blind audit, with the survivors-only line on it.
- *Alternative:* plan the page section now, to ship with the audit.

## 11. Owner decisions (binding, 12/18/2026 ~2:10 PM ET)

The owner accepted the recommendation on choices 10.1-10.7 and 10.9, and changed 10.8. Binding:

1. **Population (10.1):** undrafted skaters first eligible 2005-2026 (459). Nobody first eligible before 2005 is rated.
2. **Season (10.2):** class Y0 (first eligibility) is the main number; Y0+1 and Y0+2 are a second table, each scored as an
   overager of that class. Never "best of the three".
3. **Size (10.3):** Central Scouting listing when on a final list (rule in s4); otherwise today's NHL listing minus 1 in and
   10 lb. Sensitivity: size switched off (dev mean).
4. **Ranked against (10.4):** the class's real drafted skaters scored with the same frozen model, the player inserted alone.
   Drafted comparison group: their published out-of-sample percentile; in-sample as a sensitivity.
5. **Named list (10.5):** undrafted skaters with 200+ NHL games (95; all adults): rank and projected round only, no %.
6. **No call (10.6):** description only; no hypothesis, no pass line, no dev/test split.
7. **Similar career (10.7):** same NHL-games band, same position group, same first-eligible band (s5a).
8. **Unratable players (10.8), CHANGED by the owner:** players the rating cannot score in a class are shown as a **count with
   the reasons grouped** in every table. They are **named only if they are also on the 200+ NHL games named list** (there
   with "not rated: <reason>"). Everyone else stays unnamed. (Not the recommendation, which was to name all of them.)
9. **Where it goes (10.9):** RESULTS.md + an owner report; a page section only by a later owner call after the blind audit.
10. **Baseline membership (review H1), decided 12/18/2026 ~2:50 PM ET, option A:** the primary drafted baseline in 5a is
   drafted rated skaters picked in their first-eligible class (classes 2005-2022), all and rounds 3-7; overage draftees are
   left out of it because their published percentile includes the overage step the undrafted Y0 row never carries. The
   all-drafted baseline (incl. overage draftees) is a sensitivity. `BASELINE_FIRST_TIME_ONLY = True`.

