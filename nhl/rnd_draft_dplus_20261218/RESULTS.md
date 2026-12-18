# RESULTS: NHL draft study A: does scoring in the first season after the draft predict an NHL career beyond draft day? (2026-12-18)

## What this means

For forwards drafted 2014-2019 who had played 9 or fewer NHL games in the season after their draft, adding their first
post-draft season's league-adjusted scoring to everything known on draft day raised the ranking accuracy (AUC: the chance
that a player who did reach 200 games is ranked above one who did not; 0.5 is a coin flip, 1.0 is perfect) from 0.855 to
0.875 (701 players, 123 reached 200 NHL games within seven seasons). The preregistered test was inconclusive: the 95%
interval for the gain (the range of gains that fit the data) runs from -0.018 to +0.047, so it neither confirms a gain nor
rules out one as large as in the 2005-2013 classes the models were built on (+0.041). The gain was positive in five of the
six draft classes; the 2018 class went the other way. Defensemen, a secondary question, were also inconclusive (+0.003,
-0.031 to +0.025). With the stats rating rebuilt from 2005-2013 draftees only, the gain is +0.022 (-0.017 to +0.048), the
same call. The careers of these classes were seen in other studies, but never against post-draft scoring; the stats rating
used as a baseline was built partly with these classes' pre-draft data. So the data neither show that post-draft scoring
adds to the draft-day picture nor show that it does not; six draft classes are too few to tell.

## Status and disclosures (read with every number below)

- **Frozen and read once.** PREREG.md was frozen at commit **42b31543** (`PREREG.sha256`, 15 files hashed: PREREG.md,
  dplus.py, dev code and outputs, frozen models, data manifest, first-study code and rating file). **Its header lines 1-7 are
  stale draft text** ("DRAFT, NOT FROZEN", "Next: blind review"); the file could not be edited after the hash (audit L1). The
  test ran once: `test/STARTED` fabeafa4 -> `test/RESULTS_COMPUTED` e4e1b7a4 -> outputs b27f8a4a, no re-run, no re-hash, no
  crash retry. Raw output: `test/test_results_raw.md`, `test/test_numbers.json`. Blind audit: `AUDIT_TEST_2026-12-18.md`
  (**RESULT STANDS**, every number recomputed from the raw player pages with independent code; 0 HIGH, 0 MED, 6 LOW).
- **Prior exposure (PREREG s0).** The careers of the 2014-2019 classes were seen in other studies, but never against
  post-draft scoring. PREREG s0 lists every place they were seen, including the adjacent and partial overlaps (s0 a, b, c).
- **Label order (PREREG s2, s10 step 4).** League labels the map did not cover were listed and decided before any metric was
  computed (section 1); none was mapped.
- **The stats rating in the baseline was built partly with these classes' pre-draft data (PREREG s13 P1).** M0's H1 stats
  rating comes from the first study's back-test, whose ridge fits included the 2014-2019 classes' pre-draft data and draft
  picks (PREREG s0 a, s13 P1). The first study's league factors behind that rating were fit on every season of 2005-2019
  draftees, including the 2014-2019 classes' D+1/D+2 seasons as league-mover pairs; in PREREG s13 P1's words, "its pre-draft
  production uses the first study's NHLe factors, which were fit on every season of 2005-2019 draftees, including the
  2014-2019 draftees' D+1/D+2 seasons as mover pairs. The fit target is the draft pick; no games played or career outcome
  entered it." So post-draft scoring rates of the test classes reached one input through those factors; no games played or
  career outcome did. The preregistered check with the rating rebuilt from 2005-2013 draftees only gives a forward gain of
  **+0.0218 (-0.0168 to +0.0484)**, the same call.
- Data: the read-only 12/17 snapshot of records.nhl.com draft lists and api-web.nhle.com player pages
  (`DATA_MANIFEST.txt`, 4,773 files). No fetch. Models: logistic regression on league-adjusted (NHLe) scoring; analytics only.

## 1. League labels (step 4, listed before any metric)

`dplus.py labels` (run after the freeze) found six labels in the D+1/D+2 rows of 2014-2019 skater draftees with no group in
the league map. **None was mapped** (`label_map_dplus.json` = {}); reasons in `labels/label_decisions.md`:

| label | rows, GP | decision |
|---|---|---|
| FCHL | 3, 40 | unmapped: no existing group by name (only a partial string match to "CHL", a different league) |
| WCup | 5, 15 | unmapped: World Cup of Hockey, international event |
| OGQ | 2, 6 | unmapped: Olympic qualifying, international event (classed by hand, see below) |
| International-Jr | 1, 3 | unmapped: international junior event |
| U15-Top | 1, 2 | unmapped: no existing U15 group by name |
| DHL Cup | 1, 1 | unmapped: cup event |

One mapped group has no frozen factor (Czech 3rd tier, 1 row, 2 GP); the row gets no factor, as in dev. No draft-season or
D-1 label was unmapped. Audit notes: leaving FCHL unmapped removes one defenseman's D+1 line (2015 class, not a regular; he
is imputed and flagged); mapping it to the minor pro/senior factor would move the defense gain from +0.0030 to +0.0022, no
forward affected (L5). `dplus.py`'s international-event check would not have caught OGQ or WCup; with an empty map no number
is affected (L4).

## 2. Primary result (H1): forwards, D+1 scoring, 200+ NHL games in 7 seasons, classes 2014-2019

Population: rated forwards with 9 or fewer NHL games in D+1: **701 players, 123 regulars**. Set aside (10+ NHL games in D+1,
never in the test): 18 forwards, all 18 became regulars. Frozen models from 2005-2013, no refit.

| | value |
|---|---|
| AUC: slot / M0 (everything known on draft day) / M1 (M0 + D+1 scoring) | 0.842 / 0.855 / 0.875 |
| **AUC gain M1 vs M0 (95% class-cluster bootstrap, 2,000, 6 classes)** | **+0.0204 (-0.0178 to +0.0468)** |
| log-loss gain (+ = M1 better) | +0.0186 (-0.0093 to +0.0438) |
| classes with a positive AUC gain | 5 of 6 (needed 5) |
| t-interval over the 6 class gains (PASS condition 4) | mean +0.0101 (-0.0485 to +0.0688) |
| **Call (rule A + guard + t-interval; FAIL checked first)** | **INCONCLUSIVE** |

Why: the interval's upper end (+0.0468) is above the +0.010 FAIL floor, so not FAIL; its lower end (-0.0178) is below 0 and
the t-interval also includes 0, so not PASS. The class guard (5 of 6) and the log-loss condition were met. The audit checked
that every rule variant considered (with or without the guard or the t-interval, or log-loss-led) gives the same call.

Next to the call (secondary, specified before the run): per-player bootstrap AUC gain +0.0204 (-0.0016 to +0.0431), log-loss
+0.0186 (+0.0021 to +0.0340). These treat players as independent and ignore class-to-class differences; the call uses the
class-cluster interval (PREREG s4, P4). Also: log-loss gain after an intercept-only recalibration of both models on these classes +0.0200.

| class | n | regulars | AUC gain M1 vs M0 | log-loss gain |
|---|---|---|---|---|
| 2014 | 122 | 24 | +0.057 | +0.0526 |
| 2015 | 111 | 29 | +0.056 | +0.0598 |
| 2016 | 113 | 15 | +0.024 | +0.0177 |
| 2017 | 115 | 20 | +0.004 | +0.0035 |
| 2018 | 114 | 14 | -0.095 | -0.0445 |
| 2019 | 126 | 21 | +0.015 | +0.0211 |

In plain words: for forwards drafted 2014-2019 who were not yet NHL players the season after their draft (701 players, 123
reached 200 NHL games within seven seasons), adding their first post-draft season's league-adjusted scoring to everything
known on draft day raised the ranking accuracy (AUC) from 0.855 to 0.875. The preregistered test was inconclusive: the 95%
interval for the gain runs from -0.018 to +0.047. It neither confirms a gain nor rules out one as large as in the 2005-2013
development classes (+0.041). The gain was positive in five of the six draft classes; the 2018 class went the other way.

## 3. Plain-unit view (description of the primary result, compared with slot alone)

**Compared with slot alone, not with the full draft-day picture; the call above is INCONCLUSIVE.** Thirds of D+1 scoring
relative to draft slot (line and cut points frozen from dev); "expected" = the frozen slot-only model. Forwards without a
D+1 line left out: 4.

| round group | third | n | regulars | became regular | slot alone suggested |
|---|---|---|---|---|---|
| all | top | 247 | 65 | 26.3% | 17.4% |
| all | middle | 246 | 41 | 16.7% | 20.9% |
| all | bottom | 204 | 17 | 8.3% | 14.7% |
| round 1 | top / middle / bottom | 41 / 47 / 19 | 32 / 29 / 9 | 78.0% / 61.7% / 47.4% | 54.3% / 62.4% / 62.7% |
| round 2 | top / middle / bottom | 35 / 39 / 25 | 15 / 5 / 3 | 42.9% / 12.8% / 12.0% | 25.2% / 26.1% / 23.0% |
| rounds 3-7 | top / middle / bottom | 171 / 160 / 160 | 18 / 7 / 5 | 10.5% / 4.4% / 3.1% | 6.9% / 7.4% / 7.7% |

Described against draft slot alone (not against the full draft-day picture): forwards whose post-draft scoring was in the
top third for their slot became 200-game NHL players 26% of the time (65 of 247), where slot alone suggested 17%; the bottom
third 8% (17 of 204), where slot suggested 15%. Even M1 against slot alone is inconclusive under the class-cluster interval
(+0.0328, -0.0174 to +0.0741; audit L6). The cut points are the frozen dev ones, so the test thirds are not equal in size.

## 4. Secondary results (no call on the study; about 30 secondary comparisons, none corrected for multiplicity)

**Defensemen, D+1, 200+ in 7 (same rule, secondary):** n 422, 50 regulars (set aside: 5, 4 became regulars). AUC slot 0.875 /
M0 0.880 / M1 0.883. **Inconclusive (+0.003, -0.031 to +0.025)**, 4 of 6 classes positive; t-interval mean -0.0006 (-0.0479 to
+0.0466); per-player bootstrap +0.0030 (-0.0247 to +0.0289).

**Defensemen, 100+ games in 5 seasons** (one of about 30 secondary comparisons: about 12 rule-column rows, 16 D+2 rows
and the per-family table): Secondary, not corrected for the many comparisons: for defensemen, adding D+1 scoring improved the
ranking for reaching 100 NHL games within 5 seasons in all six classes (AUC +0.015, interval +0.006 to +0.025). Beside it:
the same comparison on the primary outcome (200+ in 7) is +0.003 (-0.031 to +0.025), 4 of 6 classes; the test gain is about
a third of the dev gain for this outcome (+0.0446); and the rebuilt-rating row (+0.0144, +0.0065 to +0.0240) is the same
finding, not a second one (same players, same outcome, ratings correlate at 0.979 (dev classes, within-class rank correlation)). The rule column in the raw output is
descriptive, not a call (PREREG s13 D4).

Other secondary rows (AUC gain, 95% class-cluster interval; the rule column in the raw output is descriptive):

| Pos | comparison | AUC gain | log-loss gain | classes + |
|---|---|---|---|---|
| F | 100+ in 5: M1 vs M0 | +0.0285 (+0.0010 to +0.0513) | +0.0231 (-0.0015 to +0.0499) | 5 of 6 |
| F | 200+ in 7: M1 vs slot alone | +0.0328 (-0.0174 to +0.0741) | +0.0271 (-0.0042 to +0.0598) | 4 of 6 |
| F | 200+ in 7: no age step | +0.0207 (-0.0173 to +0.0475) | +0.0188 (-0.0090 to +0.0441) | 5 of 6 |
| F | 200+ in 7: rebuilt rating (P1) | +0.0218 (-0.0168 to +0.0484) | +0.0190 (-0.0095 to +0.0449) | 5 of 6 |
| D | 200+ in 7: no age step | +0.0034 (-0.0309 to +0.0244) | +0.0118 (-0.0059 to +0.0246) | 4 of 6 |
| D | 200+ in 7: rebuilt rating (P1) | +0.0031 (-0.0327 to +0.0246) | +0.0114 (-0.0073 to +0.0251) | 4 of 6 |

**D+2 (players still outside the NHL after two seasons):** forwards, 200+ in 7, M2 vs M1 +0.0347 (+0.0133 to +0.0515), 654
players, 80 regulars; without class 2019 +0.0352 (+0.0040 to +0.0562). This comes from a conditional population and a
6-cluster interval that under-covers (PREREG s6: 78-87% coverage), so it is not a finding on its own. Every defenseman D+2 AUC
interval includes 0. Full D+2, league-family, league-path and calibration tables: `test/test_results_raw.md`.

## 5. Exploratory (chosen after reading the result; not part of the call; not a headline)

One class drives the interval. In 2018 (14 regulars) M1's AUC was 0.714 against M0's 0.809. Without 2018 the pooled forward
gain is +0.034, against +0.020 with it. Dropping a class after seeing the result is not a test, and this note changes nothing
in the call. The per-class mean (+0.010) is lower than the pooled gain (+0.020) because the pooled AUC also ranks players
across classes. (Audit code `audit_test_20261218/explo.py`; saved output `audit_test_20261218/explo_out.txt`: 2018 AUC M0
0.809, M1 0.714; gain without 2018 +0.0338 on 587 forwards.)

## 6. Limits and audit notes

- Six test classes: the class-cluster interval is coarse and under-covers (PREREG s6 boundary simulation); the t-interval
  condition was added before the freeze for that reason (owner decision D4). In that simulation (dev classes only, 1,000
  draws) the binding rule passed 2.7% of forward tests at the boundary (true gain ~0), 55% when the truth was the M1 model
  (true gain +0.032) and 98.5% when resampling the real dev classes (true gain +0.041).
- The test windows hold the 2019-20 and 2020-21 short seasons; the frozen models were not recalibrated (the recalibrated
  log-loss gain, +0.0200, is close to the raw +0.0186).
- This is an association, not a cause: a strong D+1 season can also earn a contract and call-ups; where a player plays D+1 is partly the
  team's decision.
- Every 2014-2019 drafted skater with a player page was rated (1,146 of 1,146); the audit confirmed this from the raw data
  (its section 5).
- Audit L3: the shared rule that drops a same-label row with equal games on a different team (a renamed-team duplicate)
  also dropped at least one likely real row (a 2014 forward's two Swedish junior clubs in D+1). The rule is frozen and was the
  same in dev; the call is unchanged. Note for the next study's league code.
- Audit L4: `dplus.py`'s international-event check misses labels like OGQ/WCup; add the first study's event list in future.
- The audit found the call logic equal to PREREG s4 + D1 + D4 and the label decisions correct. OGQ was classed as an
  international event by hand under the written rule, not by the script's check (L4).

## 7. Wording

Use the sentences in "What this means", section 2 and section 3 (with the "compared with slot alone" label and the call), and
the defensemen sentence in section 4 with everything that goes beside it. With every showing, carry: "The careers of these
classes were seen in other studies, but never against post-draft scoring; the stats rating used as a baseline was built
partly with these classes' pre-draft data." The phrasings that are not allowed are listed in `AUDIT_TEST_2026-12-18.md`
("Honest sentences"). Group numbers only: no chance or label next to any named player under 21. The later tracker page
(PREREG s8), if built, shows facts plus these group numbers with the call stated.

## 8. Still to come

- Forward check (secondary, small): class 2022 after a full pull on or after 2027-05-01, class 2023 after 2028-05-01
  (PREREG s13 P3/D3), each read once with `dplus.py forward`.
- Files: `PREREG.md`, `PREREG.sha256`, `dplus.py`, `dev_dplus.py`, `frozen/`, `dev/`, `labels/`, `test/`, `checks/`,
  `PREREG_REVIEW_2026-12-18.md` + `review_20261218/`, `AUDIT_TEST_2026-12-18.md` + `audit_test_20261218/`.
