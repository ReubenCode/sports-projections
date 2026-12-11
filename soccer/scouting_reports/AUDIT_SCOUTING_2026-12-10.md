# Blind audit: Premier League scouting reports (branch soccer-scouting-reports-20261210, commit 4cc4c0b3)

Date 2026-12-10. Auditor: fresh agent; did not run or import the generator. Own code: `research/soccer/audit_scouting_20261210/`
(fetch, recompute, compare, pagecheck, drift, driftmin, p90, fdcheck, yellows, fixt). Primary data pulled fresh: API-Football
v3 `/status` + `/fixtures?league=39&season=2026` + 7 x `/fixtures?ids=` (140 finished matches) = **9 calls**; football-data.co.uk
`mmz4281/2627/E0.csv` (140 rows). Read: research/SOPS.md 3, research/RULES.md, soul.md, the scouting doctrine memory,
docs/soccer_scouting_research_2026-12-10.md.

## Verdict: SHIP AFTER FIXES

Every team and league number on the five audited reports is correct. Four things must change before launch: a per-90
number that is wrong for some clubs, the "stand out" wording, the usual-XI tie-break and the pitch labels. After the
generator is re-run, a short re-audit of those four items is enough.

### Required fixes (builder: re-run the generator, then re-audit these items)
1. **Per 90 is understated for players at the 13 clubs with format-drift matches** (`scouting_compute.py` ~l.421).
   Shots leave out the drift club-matches but the minutes include them, so `(shots + key passes) / minutes` mixes two
   samples. Hull: Mohamed Ali Cho shows 3.8 (should be 5.2 if shots use clean-match minutes), Belloumi 3.3 (3.7),
   Stroud 1.1 (1.4). Ipswich (4 drift matches): Enciso 3.2 (3.9), Emersonn 2.1 (2.7). Fix: `shots * 90 / minutes in clean
   club-matches + key * 90 / all minutes`, or compute both over the clean matches. Then the row order should use the same
   per-match basis. The page note ("left out of 3 of 14 matches") stays.
2. **"Three numbers that stand out" is not honest for weak keys.** Aston Villa's three are 6th, 7th and 6th of 20
   (|z| 0.72 / 0.68 / 0.56). Brentford, Fulham and Leeds each have one key under |z| 1.0. The ranking itself is correct:
   |z| uses the population SD over the 20 clubs, there is one key per area, and the joint ranks are right (recomputed, 0
   mismatches). Only the label overstates. Fix (pick one, then run the print check again):
   (a) heading "Three numbers furthest from the league average" everywhere (report h2, index FAQ, methods.md), or
   (b) keep "stand out" only when |z| >= 1.0; otherwise use the heading "Furthest from the league average" and the
   caption "none is far from the average".
3. **The usual XI's 11th place is decided by insertion order when starts are tied** (`usual_xi` uses `Counter.most_common`).
   Chelsea shows M. Lacroix (7 starts, 0 of the last 5) and drops P. Chavarria (7 starts, all of the last 5). Man City
   shows Semenyo (7, 1 of 5) over Doku (7, 4 of 5). Liverpool shows Gakpo (7, 1 of 5) over Munoz (7, 2 of 5). Fix: sort by
   (starts, starts of last 5, minutes) descending.
4. **Pitch labels run through the pitch lines.** In every report the goalkeeper's name (Tzolakis, Henderson, Martinez,
   Trafford, Donnarumma) is struck through by the goal and box lines. Labels near the halfway line and centre circle cross
   it too (Lavia, Tanaka, Kovacic). Fix: give the SVG labels a white halo (`paint-order: stroke; stroke:#fff;
   stroke-width:3px`). Owner rule "polish sells": this is not cosmetic.

### Applied in this audit (text only)
- `build_scouting_reports.py` methods.md "Next in the pool": it listed `pool[3:8]`, which repeated shown keys (Leeds
  "First substitution", Liverpool "Fouls committed") and skipped unshown ones. It now lists the pool minus the shown keys.
  This affects methods.md only; the committed samples change on the next run.
- `scoutingData.ts` `scoutGameForClub` docstring promised a fallback to the latest posted fixture that the code doesn't
  have. Corrected.

### Recommended (not blocking)
- The late-goal-share and scoring-first keys rest on single-digit counts: Bournemouth "1 of 20 goals", Arsenal "1 of 11",
  Forest "1 of 13", Ipswich "3 of 28". They are among the top two keys for 6 of 20 clubs. The counts are shown, so no
  fact is wrong. Consider a minimum count (for example 15 goals) or keeping them out of the key pool until the
  preregistered stickiness study passes them. The key text should also define "late" (the 76th minute on); page 1 does
  not.
- "First substitution: lowest of 20" (Man United, minute 46) would read better as "earliest".
- Position letters differ between feeds: Leeds' A. Stach is F in the XI list (lineups feed) and M in the players table
  (player feed). Use one source or say why they differ.
- `scripts/leak_check.mjs` checks signed-out PDF serving only for NHL links (`/research/nhl/scouting/.../[a-z]{3}.pdf`).
  Add the soccer equivalent for when the flag is on.
- The committed sample HTMLs embed absolute local `file://` font paths. Harmless
  (the site uses its own fragment + CSS), but untidy.
- research/SOPS.md has no soccer section (ratings or scouting). Add the scouting step to SOPS 3 and 4 at launch.

## 1. Recompute: Liverpool v Leeds (both), Man City v Chelsea (both), Hull v Tottenham (Hull)
- `compare.py`: every club's facts.json against my recompute. This covers season W-D-L, goals, points, possession,
  passes, pass accuracy (sum accurate / sum passes), shots, on target, inside-box share, xG and its n, the against side,
  corners, fouls committed and suffered, yellows (per match and total), reds, offsides, penalties won/scored and
  conceded/scored, first-sub median, subs per match and before 60', goals by period (for/against), scored first /
  conceded first W-D-L and points, goalless, formations and their counts, coach, distinct starters, distinct XIs, average
  changes, home/away splits, every rank (hi, lo, tie), every z, the table place, the last five, the usual XI, the latest
  XI with grids, and every player's apps, starts, minutes, goals, pens, assists, shots, on target, key passes and per 90.
  Result: **6,219 checks over all 20 clubs, 0 mismatches**. That is 1,890 checks for the five clubs asked for, plus the
  other 15. The league means and population SDs also match to 1e-3.
- `pagecheck.py`: 66 expected row strings per report built from my numbers, searched in each rendered page (both pages)
  for the five reports. Every row is present except these expected cases: away splits with 6 matches show "fewer than 7
  matches: not split" (correct); "0 goalless" is omitted by design; and the usual-XI ties in fix 3. The form row and the
  keys were checked by reading the pages; their values come from the same verified facts.
- Table (points, goal difference, goals scored): Liverpool 3rd, Leeds 5th, Man City 2nd, Chelsea 7th, Hull 9th,
  Tottenham 10th. All match.
- Fixture lines (kickoff, venue, round 15, "first league meeting this season") match the fixture list, and there is no
  earlier meeting in the data.
- The PDFs (builder data dir) are 20 of 20 files at 2 pages, US Letter. Text spot checks equal the HTML.

## 2. Keys ("how unusual")
The method is reproduced exactly: |z| = |value - mean| / population SD over the 20 clubs, sorted, at most one key per
area, with ties labelled "joint". The ranking is correct. The wording is not honest for |z| < 1 (fix 2). Also,
single-digit count measures rank high (recommended item).

## 3. Format drift and phantom goals
- Drift: my own rule (player feed starters != 11, or players' shots != team shots - blocked) finds the same **22
  club-matches** as methods V6. In 20 of them the feed lists 20 starters; in 2 (Everton and Ipswich, 2026-10-17) it lists
  11 starters but counts blocked shots. Minutes in all 280 club-matches agree with lineups + substitutions (0
  exceptions), so keeping minutes is right. The key-pass level is the same in drift and clean rows (0.77 v 0.75 per team
  shot). The handling is disclosed on the page ("left out of 3 of 14 matches ... 48 player rows"; I recomputed 48 for
  Hull, 31 for Villa and 16 for Palace) and in methods.md. The only error is the per-90 denominator (fix 1).
- Phantom goals: only 2 player-less Goal events exist in the season. They are 1557428 (Brentford 1-2 Liverpool, 41')
  and 1557377 (Aston Villa 0-1 Arsenal, 55'). Each sits at the same minute as a VAR "Penalty cancelled" for the same
  club. Dropping them makes events equal the final score, and football-data's FTHG/FTAG agree. **Correct.** It matters
  for scored first: Brentford, not Liverpool, scored first at 44'.
- Cross-check V5 reproduced exactly: 140 of 140 paired, 1666 of 1680 = 99.17%, with the same 14 disagreements; xG
  correlation 0.9981, means 1.49 v 1.483, 90.0% within 0.05. Extra check: the API yellow statistic equals the API card
  events in 275 of 280. The 2026-11-07 yellow disagreements are on the football-data side.

## 4. Wording
No odds, bets, picks, win %, probabilities, "AI", "tendency", projected or predicted text in the 20 report HTMLs. The
"bet" hits are CSS `space-between`; "predict" is the domain and "not predictions". The generator's BANNED regex guards
each run. "Facts ... not predictions" appears on both pages. The footer lists what isn't covered (pressing, build-up,
shot maps, set-piece routines and goals, in-game shape, injuries) and says carry-over is an open question. The credit
"Match data: API-Football" and the football-data cross-check are on both pages. Sample sizes appear in the keys, the
table footnote, scored first and the players. No predictions or projected goals; the team page's projected-goals
section is the existing dark ratings page, not part of these reports.

## 5. Visual
Read 6 full report PNGs (Liverpool, Leeds, Man City, Hull, Aston Villa, Crystal Palace; each is both pages) and two 2x
zoomed renders of the page-1 pitch (Hull, Chelsea). Nothing is clipped and every report fits two pages. Formation
drawings are plausible against the stated shape and players (Hull 5-4-1 with Giles top-left and Norton-Cuffy bottom;
Leeds 3-4-2-1; Liverpool and Chelsea 4-2-3-1; Palace 3-4-2-1; attack to the right, so the club's left is at the top).
Label overlap: fix 4. At phone width the site shows the 816 px sheet in a horizontally scrolling frame with "pinch to
zoom", plus the PDF. This is the same component and pattern as the NHL reports; it was not re-rendered on a live server.

## 6. Site
- Flag: `soccer/layout.tsx` gives notFound when off and noindex,nofollow when in preview. `researchMetadata` sets no
  robots field, so the layout's noindex holds. Index, fixture and /scouting pages call `requireSoccerOn()`. The PDF route
  handler checks `soccerResearchMode()` itself (404 when off) and sends X-Robots-Tag noindex.
- Free: `/research` is not in the middleware matcher, so there is no gate. leak_check probes the index, a made-up
  fixture page and its PDF for 404 while dark. When on, fixture pages come through the sitemap block (7-day window now
  includes soccer). Gap: the soccer PDF signed-out check (recommended).
- Sitemap: `researchSoccerUrls()` returns [] unless on, and then lists the index plus fixtures present on disk.
- Links: hub section "Scouting reports" leads to the index; the PL team page links the next posted fixture, else the
  index. No links to betting pages.
- `tsc --noEmit`: exit 0. No build was run (not needed: no route/config shape change beyond tsc's reach).

## 7. Daily refresh step
`research_soccer_daily.sh` step "scouting" runs after the ratings step. Calls per run = /status + fixture list +
ceil(new/re-read matches / 20), about 3-4 a normal day, with a hard cap of 40. An empty cache takes 9, matching my fetch.
The log prints "API-Football calls this run: N" and each call. Failures are loud: `Fail` exits 1, as does a failed
football-data cross-check threshold. A fixture failing validation, the print check, the 2-page check or the banned-word
check is not published and the run exits 1. The script then adds an ALERT, sends a hard notify and exits 1. Earlier
files stay up, and the alert says so.

## Re-audit of the fixes (commit 37fc6aaa, round 15 regenerated): SHIP AFTER FIXES (one rule)
- **Fix 1, per 90: passes.** My recompute uses shots over clean-match minutes plus key passes over all minutes, ordered
  by per 90 x minutes / 90. It gives Hull's Cho 5.16 (shown 5.2) and Ipswich's Enciso 3.89 (3.9), and matches all 20
  clubs: `compare.py` 6,219 checks, 0 mismatches. The page note explains the rule on drift clubs.
- **Fix 3, XI ties: passes.** Chelsea now lists Chavarria (7 starts, 5 of the last 5) and drops Lacroix (7, 0). Man City
  lists Doku (7, 4) over Semenyo (7, 1); Liverpool lists Munoz (7, 2) over Gakpo (7, 1). Newcastle (Burn 7/5 ahead of
  Elanga 7/3 and Botman 7/0) and Man United (Diallo 7/3 ahead of Shaw 7/2) follow starts, then last five, then minutes.
- **Fix 4, halo: passes.** I read 4 PNGs (Villa, Hull, Bournemouth, Chelsea) and two 2x renders (Hull, Chelsea): goalkeeper
  and halfway-line names are clean, nothing is cut off and all fit two pages.
- **Fix 2 heading and |z| >= 1.0 caption: pass.** Villa reads "none is far from the average (all under 1 SD)"; other
  clubs read "all three stand out (1+ SD)". The 15-goal minimum works: Arsenal (11 goals allowed) and Forest (13 scored)
  no longer get late-goal keys.
- **Still not honest: keys that are count shares.** Bournemouth's "1 of 20 goals" is a true fact, but
  `binomial_keys.py` shows that none of the 8 count-share keys shown is beyond chance. These are the late-goal shares
  and scoring first, with z_binom = (p - league rate) / sqrt(rate(1-rate)/n). Bournemouth 1/20 gives -1.87; Ipswich
  3/28 -1.44; Tottenham 6/16 +1.44; Newcastle 6/20 +0.87; Brentford 10/14 +1.85; Sunderland 3/14 -1.90; Arsenal 9/14
  +1.31; Villa 6/23 +0.48. Binomial noise alone, about 9 points at n = 20, is larger than the observed spread between
  clubs (SD 8.3 points). So a high |z| on these measures ranks luck, and the caption still says "stand out".
  **Rule (required):** a count-share measure (late goals scored/allowed share, scoring first %) enters the key pool only
  if |z_binom| >= 2 against the league rate. Today none passes, so these measures stay in the game-flow section and leave
  the keys until the stickiness study says otherwise. Then re-run with the print check. 7 clubs' keys change: Bournemouth,
  Ipswich, Tottenham, Newcastle, Brentford, Sunderland and Arsenal; Villa's late-goal key is weak already. The 15-goal
  minimum can stay as a floor.
- leak_check: the soccer fixture pages (last 4) have their PDF links fetched signed-out (200 + application/pdf), plus a
  404 probe for a club not in the fixture. This is correct. SOPS 3 and the new 4b describe the step, the switch, the call
  budget and the checks that fail a run. Both are accurate; the 11:35 UTC cron is still to be installed at launch.

## Re-audit 2 (commit 5fef5c01): SHIP
- The binomial gate is implemented as specified: `count_share` + `binom_z`, |z_binom| >= 2 against the mean of the 20 clubs, plus the 15-goal floor. methods.md and the index FAQ state the rule.
- `keys_check.py` rebuilds every club's three keys from my recompute: 20 of 20 identical. No late-goal or scoring-first key is left, and the captions match the |z| >= 1 counts (15 all three, 3 first two, 1 only the first, Villa none). `compare.py`: 6,219 checks, 0 mismatches.
