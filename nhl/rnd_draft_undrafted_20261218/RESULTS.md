# RESULTS: undrafted NHL skaters through the frozen stats rating (study queue #2, "undrafted (a)"), 2026-12-18

**Survivors only.** Everyone in this study reached the NHL without being drafted. Undrafted players who never reached the
NHL are in no NHL source and are not counted, so nothing here measures how the rating does on undrafted players in general.

Prereg: `PREREG.md`, frozen 12/18 (`c6df6014`, record `PREREG.sha256`, 15 files). Run once: `run/STARTED` `7515ac4f`
(committed and pushed before any data was read), outputs `8b59ac44`; no crash retry. Raw output: `run/results_raw.md`,
`run/numbers.json`. Blind audit of the run: `AUDIT_RUN_2026-12-18.md` (`235f0c18`), **RESULT STANDS WITH FIXES**: every
printed number recomputed with independent code, 0 differences; the fixes are to this write-up only (applied below).

## What this means

- **Who:** the 459 skaters who reached the NHL without being drafted and were first draft-eligible 2005-2022. Survivors
  only: players who went undrafted and never made the NHL are missing, so this says nothing about undrafted players in
  general, and it is not a test of whether the rating could pick anyone out.
- **What we did:** took each player's draft-year box score, age and size, ran them through the first draft study's frozen
  stats rating, and slotted him alone into his real draft class to see where the rating would have placed him among the
  skaters who were actually drafted.
- **Most landed late.** Of the 442 the rating could score, 349 fell in the round 5-7 range, 92 in the round 1-4 range and 1
  behind every drafted skater. 17 could not be scored, mostly because their NHL pages carry no junior stats for those years.
- **NHL regulars too.** For the 89 scoreable undrafted skaters with 200+ NHL games, the typical (median) spot was 0.81 of the
  way down the class (0 = top, 1 = last). Drafted players with similar NHL careers who were taken in rounds 3-7 of their
  first draft sat at 0.50. The gap of +0.32 stays between +0.26 and +0.33 under every check.
- **In plain terms:** on draft-year stats alone, most undrafted NHL regulars looked like late-round picks or later. That is
  consistent with development after the draft years (the median NHL debut age of all 459 is 23.6; recon/RECON_raw.md),
  but this study does not test why.
- **A few were rated earlier;** they are on the named list below (for example Artemi Panarin: ranked 12th of the 2010 class, projected
  round 1). Each one is a fact about one player, not evidence about the rating.

## Findings (audit wording)

1. Survivors only: of 459 skaters who reached the NHL without being drafted (first draft-eligible 2005-2022), the frozen stats
   rating could score 442 in their first draft-eligible class. It would have placed 92 of them in the range of rounds 1-4 of
   that class, 349 in rounds 5-7 and 1 after every drafted skater. 17 could not be scored (13 have no stats row for those
   seasons, 4 played under 10 games in rated leagues).
2. For the 89 scoreable undrafted skaters with 200+ NHL games, the median class position was 0.81 (0 = rated ahead of the
   whole class, 1 = behind every drafted skater). For drafted skaters with similar NHL careers taken in rounds 3-7 of their
   first-eligible draft, it was 0.50: a gap of +0.32 (95% interval +0.25 to +0.39). Under every check (in-sample or mixed
   classmates, size switched off, overage draftees (players drafted after their first eligible year) included, no league-label mapping) the gap stays between +0.26 and +0.33,
   with the interval above zero.
3. On draft-year box score, age and size alone, most undrafted NHL regulars looked like late-round picks or later. That is
   consistent with development after the draft years (the median NHL debut age of all 459 is 23.6; recon/RECON_raw.md), but this study does not test the
   cause.
4. Artemi Panarin: the stats rating would have ranked him 12th among the 2010 class's rated skaters (projected round 1); he
   has played 858 NHL games. (Survivors only; same form for every player on the named list.)
5. Compared with all first-eligible draftees with similar careers (mostly early picks), the gap is +0.56. The drafted
   players' positions follow their real draft slots by construction, because the rating was fit to draft order.

PREREG s7 fixed two readings in advance. The outcome matches the first one ("junior box scores looked like late picks or
less": the undrafted 200+ GP median is later than the drafted rounds 3-7 regulars, who were picked in their first-eligible class, and
the interval excludes 0). It is a reading, not a tested cause.

## Headline tables (as printed in `run/results_raw.md`)

Class position = share of the class's rated drafted skaters the rating places ahead of him (0 = first, 1 = behind every
drafted skater). Projected-round shares are out of rated players.

**Table 1, class Y0 (first eligibility, primary), top-level rows:**

| Group | players | not rated | rated | median class position | IQR | proj. R1-2 | R3-4 | R5-7 | after every drafted skater |
|---|---|---|---|---|---|---|---|---|---|
| all (1+ GP) | 459 | 17 | 442 | 0.82 | 0.62-0.91 | 17 (4%) | 75 (17%) | 349 (79%) | 1 (0%) |
| 100+ GP | 147 | 6 | 141 | 0.80 | 0.61-0.89 | 7 (5%) | 24 (17%) | 109 (77%) | 1 (1%) |
| 200+ GP | 95 | 6 | 89 | 0.81 | 0.63-0.90 | 3 (3%) | 12 (13%) | 74 (83%) | 0 (0%) |
| 400+ GP | 49 | 4 | 45 | 0.85 | 0.74-0.90 | 2 (4%) | 6 (13%) | 37 (82%) | 0 (0%) |

Not rated (reasons grouped): no regular-season row for the draft season or the season before 13; under 10 games in leagues
with a factor in both seasons 4. F / D, first-eligible periods, Y0+1, Y0+2 and league families: `run/results_raw.md`
tables 1-3 and 7.

**Table 4, comparison with drafted skaters who had similar NHL careers (Y0; primary baseline = drafted in their
first-eligible class, owner decision 11.10).** Matched by position group x first-eligible band x NHL-games band, drafted
side weighted to the undrafted mix; drafted class positions from the published out-of-sample page ratings. Difference =
undrafted minus drafted (+ = undrafted placed later); stratified bootstrap 95% interval, 2000 resamples.

| NHL games | baseline | undrafted n | not rated (Y0) | drafted n | undrafted median | drafted median | difference (95% interval) |
|---|---|---|---|---|---|---|---|
| 100-199 GP | first-eligible draftees, all rounds | 52 | 0 | 180 | 0.74 | 0.33 | +0.41 (+0.31 to +0.51) |
| 100-199 GP | first-eligible draftees, rounds 3-7 | 52 | 0 | 74 | 0.74 | 0.45 | +0.29 (+0.18 to +0.40) |
| 200-399 GP | first-eligible draftees, all rounds | 44 | 2 | 229 | 0.77 | 0.28 | +0.49 (+0.38 to +0.58) |
| 200-399 GP | first-eligible draftees, rounds 3-7 | 44 | 2 | 74 | 0.77 | 0.49 | +0.28 (+0.19 to +0.40) |
| 400+ GP | first-eligible draftees, all rounds | 45 | 4 | 434 | 0.85 | 0.20 | +0.65 (+0.58 to +0.69) |
| 400+ GP | first-eligible draftees, rounds 3-7 | 45 | 4 | 106 | 0.85 | 0.51 | +0.34 (+0.25 to +0.41) |
| 200+ GP | first-eligible draftees, all rounds | 89 | 6 | 663 | 0.81 | 0.25 | +0.56 (+0.52 to +0.62) |
| 200+ GP | first-eligible draftees, rounds 3-7 | 89 | 6 | 180 | 0.81 | 0.50 | +0.32 (+0.25 to +0.39) |
| 100+ GP | first-eligible draftees, all rounds | 141 | 6 | 843 | 0.80 | 0.28 | +0.52 (+0.47 to +0.55) |
| 100+ GP | first-eligible draftees, rounds 3-7 | 141 | 6 | 254 | 0.80 | 0.49 | +0.31 (+0.27 to +0.37) |

No undrafted player was dropped for an empty stratum. Sensitivities for 200+ GP vs rounds 3-7: drafted in-sample +0.31
(+0.25 to +0.40); drafted "mixed" +0.31 (+0.25 to +0.39); undrafted size off +0.30 (+0.24 to +0.38); incl. overage
draftees +0.26 (+0.20 to +0.33); no label map (audit) +0.33 (+0.25 to +0.40). All other cells: `run/results_raw.md` table 4.
The size-off sensitivity switches size off on the undrafted side only; the drafted side keeps its draft-day listing (as the
PREREG says).

The all-rounds rows (+0.41 to +0.65) compare against all first-eligible draftees, mostly early picks. Their positions follow
their real draft slots by construction, because the rating was fit to draft order; read the rounds 3-7 rows for the
like-for-like comparison.

**Table 5, size switched off (Y0) medians:** all 0.78, 100+ GP 0.78, 200+ GP 0.80, 400+ GP 0.79 (same 17 not rated).

**Table 6** (same players in Y0, Y0+1, Y0+2) is description only. Y0+1 / Y0+2 placements include the rating's overage step
(the rating adds a fixed penalty for each year past first eligibility), so no development reading is made from it. Undrafted all (n 440): 0.82 / 0.93 /
0.97; drafted reference (first-eligible rounds 3-7, n 570): 0.50 / 0.58 / 0.69.

## Deviations and notes

- **M1, not-rated count: PREREG 40, run 17.** PREREG s4 / s10.8 expected 40 / 5 / 2 not rated (recon, before the step-5
  label map). The map (43 labels mapped by name to existing groups, allowed by s4 and s6) made 23 of the 40 rateable in Y0.
  The run has 17 (13 with no row in either season, 4 under 10 games), 1 and 1. With no label map the 200+ GP comparison is
  +0.33 (+0.25 to +0.40) instead of +0.32. The audit's player-by-player reconciliation:

  | Recon reason (frozen map only) | n | After the step-5 map |
  |---|---|---|
  | no regular-season row in the draft season or D-1 | 13 | 13 still not rated |
  | games only in unmapped / no-factor leagues | 18 | 18 rated (each through a step-5 label) |
  | under 10 games with a factor in both seasons | 9 | 5 rated (mapped games took them to 10+); 4 still under 10 |
  | **total** | **40** | **17 not rated, 23 rated** |

  Recon's separate "17 have no row at all for the age-17/18 season" is a different set of 17 (any row, tournaments
  included, in the draft season only); it is a coincidence that it equals the run's 17. No PREREG amendment: the file is
  frozen and this is the outcome of an allowed step.
- **L1, table 7 "Other NA":** 7 of the 171 players in the "Other NA (HS/Jr A/midget)" row have no draft-season row; the
  rating carried D-1 forward and files them there by default (the frozen code does the same for drafted players). The
  ratings are unaffected; only that row's label is loose.
- **L2, D-1 carried in the named list:** three named players (Michal Kempny, Tomas Nosek, Drake Caggiula) were rated in Y0 by
  carrying D-1 forward; their Y0 cells below say "D-1 carried". Their draft-season lines in `run/results_raw.md` ("-",
  5 games, 4 games) are not the season the rating used. 21 rated players in all were carried in Y0.
- **L3, label-map note correction:** `labels/label_map_reasons.md` says Czech3 / Czechia4 -> Czech 3rd tier has the "same
  effect as unmapped". Not quite: mapped rows with no factor still count toward draft-season games and the choice of primary
  group. Measured effect: 2 predictions change (Y0+1 and Y0+2, none in Y0), 0 rank changes, no number in this file changes.
- **L4, size facts:** in Y0, 41 of the 134 Central Scouting listings come from a later list year than the class being rated
  (older, so bigger); 93 come from the class's own year. With size switched off, 283 of 442 move earlier and 149 later. The
  Y0 median is 0.66 for players with a CS listing and 0.87 for players with the adjusted NHL listing; that gap mostly reflects who
  makes a CS final list (scouts had already ranked them); it is not presented as a size effect.
- **Baseline row labels:** before the freeze the table 4 row labels were changed to follow the baseline switch (no
  definition changed; inside the frozen hash).
- **L6 (information):** the label map was written about 75 s after the labels output; no undrafted rating existed before the
  STARTED commit, and labels and team names carry no outcome.

## Label map: contested calls

43 labels mapped, 5 left unmapped (`labels/label_map_reasons.md`). The audit flipped each contestable call (Y0, main size
rule; 200+ GP vs first-eligible rounds 3-7):

| Label map | Y0 players changed | not rated | median all / 200+ | 200+ vs R3-7 | 200+ vs all rounds |
|---|---|---|---|---|---|
| as run (43) | - | 17 | 0.82 / 0.81 | +0.32 (+0.25 to +0.39) | +0.56 |
| CHL T1 unmapped | 0 | 17 | 0.82 / 0.81 | +0.32 | +0.56 |
| CSHL unmapped | 1 | 18 | 0.82 / 0.82 | +0.32 (+0.25 to +0.39) | +0.56 |
| GMHL + MDHL -> NA midget/jr B | 2 | 17 | 0.82 / 0.81 | +0.32 | +0.56 |
| Jugend-BL unmapped | 3 | 17 | 0.82 / 0.81 | +0.32 | +0.56 |
| German-5 unmapped | 1 | 17 | 0.82 / 0.81 | +0.32 | +0.56 |
| DHL Cup -> Czech U20 | 0 | 17 | 0.82 / 0.81 | +0.32 | +0.56 |
| all contested calls the other way | 7 (2 with 200+ GP) | 18 | 0.82 / 0.82 | +0.32 (+0.25 to +0.39) | +0.56 |
| no label map at all | 62 | 40 | 0.82 / 0.83 | +0.33 (+0.25 to +0.40) | +0.58 |

(Audit intervals: 500 resamples.) Of the contested calls above, only one named player's Y0 rating
changes: Brandon Bollig (CSHL -> US junior (other); he becomes not rated if CSHL is left unmapped).

## Limits

- **Survivors only.** The largest limit; it caps every conclusion. There is no count of undrafted players who never reached
  the NHL, so no rate of any kind can be formed.
- **The rating was fit to the draft order of drafted players.** For an undrafted player it says where his box score, age and
  size would have placed him among drafted players; it is no judgement on any draft decision. Drafted players' positions
  follow their real slots by construction.
- **No draft-day size listing** for the undrafted: a Central Scouting final-list listing (134) or today's NHL listing minus
  1 in / 10 lb (308) stands in; see L4. The size-off sensitivity moves the 200+ GP gap by 0.02.
- **Source coverage:** the 13 "no row" players have no junior seasons on their NHL pages; that is a limit of the source, not
  of the code. Lower leagues are mapped by name (above).
- **In-sample classmates 2005-2019:** the undrafted player is out of sample, his classmates are not; the in-sample and
  "mixed" sensitivities move the 200+ GP gap by 0.01.
- **Careers counted to 12/18/2026;** recent first-eligible years have short careers (200+ GP, first eligible 2015-2022: 11
  players).
- **Box score, size, age and tournaments only;** no skating, ice time or video.
- Bootstrap intervals use seed 20261218; the audit's own seed agreed within 0.019.

## Named list: undrafted skaters with 200+ NHL games (95; all adults)

Rank = his place among the class's rated drafted skaters plus himself (inserted alone). Projected round = the round in which
the class's skater at that rank was actually taken. Survivors only; each line is a fact about one player, not evidence.
"Not rated" = the rating could not score him in that class (reason given).

| Player | first eligible | class Y0 | class Y0+1 | class Y0+2 | NHL GP |
|---|---|---|---|---|---|
| Brandon Bollig | 2005 | 112 of 207, round 4 | 181 of 186, round 7 | 191 of 191, after every drafted skater | 241 |
| David Schlemko | 2005 | 95 of 207, round 4 | 104 of 186, round 4 | 121 of 191, round 5 | 415 |
| Derek Ryan | 2005 | 176 of 207, round 7 | 166 of 186, round 7 | 189 of 191, round 7 | 606 |
| Jordie Benn | 2005 | not rated: under 10 games in leagues with a factor in both seasons | 180 of 186, round 7 | 186 of 191, round 7 | 607 |
| Mats Zuccarello | 2005 | 205 of 207, round 7 | 169 of 186, round 7 | 168 of 191, round 7 | 986 |
| Nick Holden | 2005 | not rated: under 10 games in leagues with a factor in both seasons | 161 of 186, round 7 | 175 of 191, round 7 | 654 |
| Ryan Wilson | 2005 | 49 of 207, round 2 | 36 of 186, round 2 | 49 of 191, round 2 | 230 |
| Brad Hunt | 2006 | not rated: under 10 games in leagues with a factor in both seasons | 191 of 191, after every drafted skater | 185 of 188, round 7 | 288 |
| Brian Flynn | 2006 | 113 of 186, round 5 | 178 of 191, round 7 | 185 of 188, round 7 | 275 |
| Brian Gibbons | 2006 | 168 of 186, round 7 | 191 of 191, after every drafted skater | 181 of 188, round 7 | 204 |
| Kevan Miller | 2006 | 175 of 186, round 7 | 187 of 191, round 7 | 185 of 188, round 7 | 352 |
| Matt Irwin | 2006 | 175 of 186, round 7 | 177 of 191, round 7 | 175 of 188, round 7 | 461 |
| Carter Rowney | 2007 | 178 of 191, round 7 | 181 of 188, round 7 | 189 of 190, round 7 | 249 |
| Lucas Glendening | 2007 | not rated: no regular-season row for the draft season or the season before | 185 of 188, round 7 | 190 of 190, after every drafted skater | 948 |
| Michael Raffl | 2007 | 135 of 191, round 5 | 177 of 188, round 7 | 189 of 190, round 7 | 590 |
| Antoine Roussel | 2008 | 175 of 188, round 7 | 188 of 190, round 7 | 187 of 190, round 7 | 607 |
| Brandon Manning | 2008 | 157 of 188, round 6 | 169 of 190, round 7 | 146 of 190, round 6 | 255 |
| Chad Ruhwedel | 2008 | not rated: no regular-season row for the draft season or the season before | 190 of 190, after every drafted skater | 190 of 190, after every drafted skater | 369 |
| Chris Tanev | 2008 | 160 of 188, round 6 | 165 of 190, round 7 | 77 of 190, round 3 | 894 |
| Danny DeKeyser | 2008 | 168 of 188, round 7 | 183 of 190, round 7 | 186 of 190, round 7 | 547 |
| JT Brown | 2008 | 97 of 188, round 4 | 166 of 190, round 7 | 177 of 190, round 7 | 365 |
| Jan Rutta | 2008 | 139 of 188, round 6 | 174 of 190, round 7 | 183 of 190, round 7 | 417 |
| Jayson Megna | 2008 | 179 of 188, round 7 | 188 of 190, round 7 | 190 of 190, after every drafted skater | 204 |
| Josh Jooris | 2008 | 169 of 188, round 7 | 189 of 190, round 7 | 168 of 190, round 7 | 213 |
| Melker Karlsson | 2008 | 175 of 188, round 7 | 189 of 190, round 7 | 187 of 190, round 7 | 396 |
| Michal Kempny | 2008 | 175 of 188, round 7 (D-1 carried) | 189 of 190, round 7 | 190 of 190, after every drafted skater | 247 |
| Tyler Johnson | 2008 | 153 of 188, round 6 | 165 of 190, round 7 | 129 of 190, round 5 | 747 |
| Andrej Sustr | 2009 | 96 of 190, round 4 | 123 of 190, round 5 | 150 of 190, round 6 | 361 |
| Brenden Dillon | 2009 | 152 of 190, round 6 | 178 of 190, round 7 | 148 of 190, round 6 | 1078 |
| Christian Folin | 2009 | 144 of 190, round 6 | 152 of 190, round 6 | 187 of 190, round 7 | 244 |
| Joel Hanley | 2009 | 148 of 190, round 6 | 170 of 190, round 7 | 138 of 190, round 5 | 333 |
| Jonathan Marchessault | 2009 | 166 of 190, round 7 | 175 of 190, round 7 | 185 of 190, round 7 | 805 |
| Nate Schmidt | 2009 | 72 of 190, round 3 | 124 of 190, round 5 | 190 of 190, after every drafted skater | 845 |
| Ryan Carpenter | 2009 | 168 of 190, round 7 | 185 of 190, round 7 | 190 of 190, after every drafted skater | 392 |
| Tim Schaller | 2009 | 135 of 190, round 5 | 183 of 190, round 7 | 187 of 190, round 7 | 276 |
| Torey Krug | 2009 | 150 of 190, round 6 | 106 of 190, round 4 | 103 of 190, round 4 | 778 |
| Trevor van Riemsdyk | 2009 | 37 of 190, round 2 | 83 of 190, round 3 | 155 of 190, round 6 | 768 |
| Artemi Panarin | 2010 | 12 of 190, round 1 | 15 of 190, round 1 | 19 of 187, round 1 | 858 |
| Brandon Tanev | 2010 | not rated: no regular-season row for the draft season or the season before | 190 of 190, after every drafted skater | 187 of 187, after every drafted skater | 608 |
| Conor Sheary | 2010 | 161 of 190, round 6 | 190 of 190, after every drafted skater | 167 of 187, round 7 | 656 |
| Garnet Hathaway | 2010 | 155 of 190, round 6 | 180 of 190, round 7 | 187 of 187, after every drafted skater | 701 |
| Jordan Oesterle | 2010 | 178 of 190, round 7 | 190 of 190, after every drafted skater | 187 of 187, after every drafted skater | 409 |
| Nikita Zaitsev | 2010 | 172 of 190, round 7 | 187 of 190, round 7 | 185 of 187, round 7 | 482 |
| Noel Acciari | 2010 | 175 of 190, round 7 | 187 of 190, round 7 | 187 of 187, after every drafted skater | 619 |
| Tomas Nosek | 2010 | 112 of 190, round 5 (D-1 carried) | 144 of 190, round 6 | 160 of 187, round 6 | 514 |
| Yanni Gourde | 2010 | 181 of 190, round 7 | 183 of 190, round 7 | 114 of 187, round 5 | 701 |
| Austin Czarnik | 2011 | 128 of 190, round 5 | 30 of 187, round 2 | 134 of 191, round 5 | 205 |
| Barclay Goodrow | 2011 | 65 of 190, round 3 | 62 of 187, round 3 | 138 of 191, round 6 | 768 |
| Evan Rodrigues | 2011 | 106 of 190, round 4 | 185 of 187, round 7 | 149 of 191, round 6 | 649 |
| Freddy Gaudreau | 2011 | 186 of 190, round 7 | 187 of 187, after every drafted skater | 191 of 191, after every drafted skater | 511 |
| Kevin Rooney | 2011 | 175 of 190, round 7 | 184 of 187, round 7 | 191 of 191, after every drafted skater | 331 |
| Radim Simek | 2011 | 187 of 190, round 7 | 186 of 187, round 7 | 191 of 191, after every drafted skater | 209 |
| Alex Iafallo | 2012 | 160 of 187, round 6 | 170 of 191, round 7 | 174 of 189, round 7 | 696 |
| Alexander Barabanov | 2012 | 92 of 187, round 4 | 94 of 191, round 4 | 81 of 189, round 3 | 206 |
| Drake Caggiula | 2012 | 147 of 187, round 6 (D-1 carried) | 184 of 191, round 7 | 180 of 189, round 7 | 289 |
| Frank Vatrano | 2012 | 147 of 187, round 6 | 179 of 191, round 7 | 187 of 189, round 7 | 712 |
| Ilya Lyubushkin | 2012 | 170 of 187, round 7 | 185 of 191, round 7 | 172 of 189, round 7 | 487 |
| Kurtis MacDermid | 2012 | 117 of 187, round 5 | 181 of 191, round 7 | 187 of 189, round 7 | 307 |
| Liam O'Brien | 2012 | 145 of 187, round 6 | 181 of 191, round 7 | 186 of 189, round 7 | 282 |
| Ross Johnston | 2012 | 81 of 187, round 4 | 160 of 191, round 6 | 184 of 189, round 7 | 330 |
| Troy Stecher | 2012 | 160 of 187, round 6 | 179 of 191, round 7 | 186 of 189, round 7 | 660 |
| Zachary Aston-Reese | 2012 | 177 of 187, round 7 | 185 of 191, round 7 | 178 of 189, round 7 | 416 |
| David Kampf | 2013 | 121 of 191, round 5 | 139 of 189, round 6 | 161 of 188, round 6 | 576 |
| Eric Robinson | 2013 | 168 of 191, round 7 | 174 of 189, round 7 | 186 of 188, round 7 | 487 |
| Ilya Mikheyev | 2013 | 154 of 191, round 6 | 85 of 189, round 4 | 186 of 188, round 7 | 461 |
| Kiefer Sherwood | 2013 | 170 of 191, round 7 | 181 of 189, round 7 | 186 of 188, round 7 | 367 |
| Mason Marchment | 2013 | 90 of 191, round 4 | 146 of 189, round 6 | 186 of 188, round 7 | 406 |
| Neal Pionk | 2013 | 167 of 191, round 7 | 174 of 189, round 7 | 178 of 188, round 7 | 623 |
| Nico Sturm | 2013 | 172 of 191, round 7 | 181 of 189, round 7 | 185 of 188, round 7 | 402 |
| Ryan Lomberg | 2013 | 146 of 191, round 6 | 169 of 189, round 7 | 186 of 188, round 7 | 415 |
| Sean Walker | 2013 | 181 of 191, round 7 | 167 of 189, round 7 | 174 of 188, round 7 | 510 |
| Trevor Moore | 2013 | 92 of 191, round 4 | 106 of 189, round 5 | 96 of 188, round 4 | 515 |
| Andrei Kuzmenko | 2014 | 120 of 189, round 5 | 141 of 188, round 6 | 171 of 193, round 7 | 284 |
| Artem Zub | 2014 | 171 of 189, round 7 | 185 of 188, round 7 | 176 of 193, round 7 | 415 |
| Bobby McMann | 2014 | 141 of 189, round 6 | 185 of 188, round 7 | 184 of 193, round 7 | 247 |
| Cole Smith | 2014 | 120 of 189, round 5 | 186 of 188, round 7 | 192 of 193, round 7 | 326 |
| Darren Raddysh | 2014 | 169 of 189, round 7 | 96 of 188, round 4 | 163 of 193, round 7 | 285 |
| Dryden Hunt | 2014 | 107 of 189, round 5 | 90 of 188, round 4 | 72 of 193, round 3 | 238 |
| Jalen Chatfield | 2014 | 146 of 189, round 6 | 181 of 188, round 7 | 177 of 193, round 7 | 369 |
| Joel Kiviranta | 2014 | 136 of 189, round 6 | 179 of 188, round 7 | 192 of 193, round 7 | 374 |
| Logan O'Connor | 2014 | 174 of 189, round 7 | 186 of 188, round 7 | 193 of 193, after every drafted skater | 378 |
| Michael Carcone | 2014 | 180 of 189, round 7 | 186 of 188, round 7 | 182 of 193, round 7 | 251 |
| Pius Suter | 2014 | 150 of 189, round 6 | 29 of 188, round 1 | 37 of 193, round 2 | 464 |
| Zack MacEwen | 2014 | 86 of 189, round 4 | 167 of 188, round 7 | 188 of 193, round 7 | 263 |
| Mathieu Olivier | 2015 | 172 of 188, round 7 | 188 of 193, round 7 | 197 of 197, after every drafted skater | 333 |
| Philippe Myers | 2015 | 134 of 188, round 5 | 79 of 193, round 3 | 23 of 197, round 1 | 233 |
| Tanner Jeannot | 2015 | 148 of 188, round 6 | 185 of 193, round 7 | 193 of 197, round 7 | 404 |
| Zach Whitecloud | 2015 | 178 of 188, round 7 | 181 of 193, round 7 | 159 of 197, round 6 | 435 |
| Blake Lizotte | 2016 | 164 of 193, round 7 | 165 of 197, round 6 | 185 of 189, round 7 | 468 |
| Drew O'Connor | 2016 | 162 of 193, round 6 | 188 of 197, round 7 | 189 of 189, after every drafted skater | 360 |
| Sam Malinski | 2016 | 188 of 193, round 7 | 196 of 197, round 7 | 189 of 189, after every drafted skater | 214 |
| Parker Kelly | 2017 | 119 of 197, round 5 | 131 of 189, round 5 | 173 of 196, round 7 | 373 |
| Simon Benoit | 2017 | 161 of 197, round 6 | 149 of 189, round 6 | 106 of 196, round 4 | 372 |
| Arber Xhekaj | 2019 | 142 of 196, round 6 | 162 of 197, round 6 | 180 of 203, round 7 | 264 |
| Tye Kartye | 2019 | 170 of 196, round 7 | 150 of 197, round 6 | 195 of 203, round 7 | 239 |
