# Rays + MLB skill vs luck (exploration 12/5, data to the 2026 season; audit status at the bottom)

Files here: `analysis.py` (all numbers), `analysis.sql` (DuckDB, same numbers, run and matched), `rays_table.py`, `rays_multi.py`,
`rays_status.py` (MLB Stats API roster facts), CSVs only, never the DuckDB file.
Historical stats only; no forecasts of future games.

## 1. Which hitter stats are skill and which are luck

Method. Same player, two consecutive seasons (t and t+1), both seasons at least N PA. Seasons 2015-2026 without 2020 (60 games), so
no pair crosses 2020. Traded players are one row per season (all teams combined). wOBA and xwOBA are the Statcast values from
`savant_expected.csv`. BABIP = (H - HR) / (AB - SO - HR + SF). Pairs per cutoff: 2,405 / 1,819 / 1,275 / 783.

| stat | 200 PA | 300 PA | 400 PA | 500 PA |
|---|---|---|---|---|
| K% | 0.82 | 0.83 | 0.84 | 0.84 |
| BB% | 0.70 | 0.71 | 0.73 | 0.75 |
| ISO | 0.57 | 0.60 | 0.63 | 0.63 |
| HR/PA | 0.58 | 0.61 | 0.64 | 0.63 |
| BABIP | 0.37 | 0.40 | 0.43 | 0.46 |
| wOBA | 0.45 | 0.49 | 0.50 | 0.51 |
| xwOBA | 0.64 | 0.67 | 0.68 | 0.67 |
| wOBA - xwOBA gap | 0.26 | 0.31 | 0.35 | 0.36 |

Reading it, in plain terms:
- Skill: K% (0.83) and BB% (0.71) repeat the most. Power (ISO, HR/PA, about 0.6) repeats well.
- Mostly noise, but not pure luck: BABIP repeats at 0.40. That is much lower than K%, yet far above zero. Some hitters (speed,
  hard contact) really do carry a higher BABIP. "BABIP is all luck" is wrong; "BABIP is mostly noise" is right.
- xwOBA (0.67) repeats far better than wOBA (0.49). Same hitter, same seasons: the expected number is the steadier one.
- The wOBA - xwOBA gap repeats a little (0.31, rising to 0.36 with more PA). So the gap is mostly luck, with a small skill part
  (fast runners and some contact styles beat their xwOBA year after year). Do not call every gap pure luck.
- Every correlation rises with the PA cutoff, as expected (less noise). The ranking of stats does not change.
- A correlation is not the share that is luck. It mixes true-talent spread with sample noise, and a stat can also move because of
  age or injury. It is an honest ranking of stickiness, not a split of "x% luck".

### Does xwOBA predict next year's wOBA better than wOBA? (target = next season's wOBA)

| both seasons at least | pairs | r wOBA | r xwOBA | RMSE wOBA (raw) | RMSE xwOBA (raw) | RMSE wOBA (fitted) | RMSE xwOBA (fitted) |
|---|---|---|---|---|---|---|---|
| 200 PA | 2,405 | 0.447 | 0.493 | .0386 | .0366 | .0331 | .0322 |
| 300 PA | 1,819 | 0.487 | 0.518 | .0351 | .0342 | .0306 | .0299 |
| 400 PA | 1,275 | 0.497 | 0.513 | .0334 | .0334 | .0293 | .0289 |

"Raw" uses the stat itself as the forecast. "Fitted" draws one straight line through the pairs first (in-sample, so slightly
optimistic for both). Out of sample (fit on pairs through 2022, test on 2023-26 pairs, 300 PA): RMSE wOBA .0295, xwOBA .0288.
Answer: xwOBA is slightly better in these data, by a small margin (r +0.03, RMSE about 0.001 wOBA points, closing at 400 PA). Its big win is
repeatability, not a huge forecasting gain. Caveat: the correlation gap is about 0.03 and I did not run a significance test.

Do lucky hitters fall next year? Quintiles of the gap (300 PA both years, 1,819 pairs):

| gap group | n | avg gap | avg change in wOBA next year |
|---|---|---|---|
| unluckiest | 376 | -.025 | +.012 |
| 2 | 379 | -.009 | +.001 |
| 3 | 354 | +.001 | -.003 |
| 4 | 367 | +.012 | -.010 |
| luckiest | 343 | +.030 | -.019 |

A straight-line fit gives next-year wOBA change = -0.57 x gap (it is league-wide average behaviour, not a forecast for one player).
(The SQL uses NTILE and gives n of 363-364 per group and nearly the same averages.)

### SQL
`analysis.sql` has each piece in DuckDB: a view with the rates, the self-join `ON b.player_id = a.player_id AND b.season = a.season + 1`
with `CORR(...)`, the cutoff table with `CROSS JOIN (VALUES (200),(300),(400),(500))`, the xwOBA vs wOBA test with `REGR_SLOPE` /
`REGR_INTERCEPT`, the quintiles with `NTILE(5)`, and the Rays table. I ran it in DuckDB 2.0.1 on the CSVs and it matches the Python.

## 2. Rays 2026 hitters (150+ PA)

Roster check. The CSV `team` column is "Tampa Bay Rays" only for players who stayed all year with one team; traded players are
"2TM". I fetched all 70 "2TM" players' 2026 team splits from the MLB Stats API (statsapi.mlb.com). Five of them had a Rays stint:
Feduccia (160 PA with the Rays, traded to the Dodgers 2026-08-03), Hicks (145 PA with the Rays after a 2026-08-03 trade from Miami,
554 PA in all), Jorge Mateo (84), Slater (25), Madrigal (11). So two traded players are in the table below, flagged with a star.
Their wOBA/xwOBA/BABIP cover the whole season on both teams, not just the Rays part. Hicks has only 145 Rays PA (under the 150 rule)
but is shown with his 554 total PA because the Rays now hold him; Feduccia shows 251 PA in all.

Sorted by the gap (wOBA minus xwOBA; positive = results better than the contact quality earned = lucky side).
League: among 267 hitters with 300+ PA in 2026 the gap has a standard deviation of .019, league BABIP .294. "pctile" is the gap's
rank among those 267 (100 = luckiest). BABIP vs career = 2026 BABIP minus the 2015-2025 career BABIP (no 2020). K% / BB% change is
2026 minus 2025 in percentage points (blank = under 100 PA in 2025).

| hitter | PA | wOBA | xwOBA | gap | pctile | BABIP | career BABIP (PA) | K% chg | BB% chg | read |
|---|---|---|---|---|---|---|---|---|---|---|
| Jonny DeLuca | 370 | .317 | .261 | +.056 | 100 | .314 | .289 (466) | n/a | n/a | luckiest of 267; about 3 sd above average |
| Chandler Simpson | 612 | .305 | .263 | +.042 | 97 | .331 | .327 (441) | -1.9 | -0.3 | lucky side, but fast: part may be skill |
| Liam Hicks * | 554 | .352 | .319 | +.033 | 94 | .286 | .278 (390) | -4.4 | -0.9 | lucky side; on 2 teams |
| Nick Fortes | 323 | .301 | .273 | +.028 | 92 | .286 | .249 (1,174) | -5.5 | -2.1 | lucky side; now with Boston (traded 11/18) |
| Taylor Walls | 433 | .278 | .251 | +.027 | 91 | .301 | .255 (1,560) | +2.2 | +2.2 | BABIP .046 over career |
| Victor Mesa Jr. | 262 | .355 | .329 | +.026 | 88 | .278 | .192 (38 PA) | n/a | n/a | tiny sample; career figure meaningless |
| Cedric Mullins | 502 | .281 | .264 | +.017 | 76 | .227 | .281 (3,064) | -4.8 | -1.5 | wOBA beat xwOBA yet BABIP .054 below career |
| Junior Caminero | 702 | .375 | .364 | +.011 | 65 | .286 | .267 (866) | -0.8 | +5.0 | earned: gap small |
| Richie Palacios | 399 | .316 | .306 | +.010 | 64 | .264 | .280 (589) | n/a | n/a | in line |
| Jonathan Aranda | 668 | .348 | .343 | +.005 | 55 | .340 | .350 (755) | -1.0 | +0.6 | in line |
| Yandy Diaz | 686 | .350 | .346 | +.004 | 52 | .316 | .321 (3,617) | +0.2 | -0.6 | in line |
| Ryan Vilade | 278 | .327 | .327 | .000 | 42 | .285 | .174 (71 PA) | n/a | n/a | in line; career figure meaningless |
| Ben Williamson | 286 | .280 | .286 | -.006 | 34 | .289 | .325 (295) | -2.8 | +2.6 | in line / mild unlucky |
| Hunter Feduccia * | 251 | .286 | .312 | -.026 | 4 | .290 | .239 (119 PA) | -3.7 | -3.1 | unluckiest Ray; only 251 PA, 2 teams |

Players shown in the CSV as Rays with fewer than 150 PA (Fraley 97, Williams 40, Piper 11, Dunn 12) are left out.
Mateo, Slater and Madrigal had less than 150 PA for the Rays.

Caveats, plainly:
- No Rays hitter reached a size where one season's gap is decisive. A 300 to 700 PA gap is mostly noise with a small skill part
  (repeat r 0.31). The honest wording is "his results beat his contact quality by X; players in that spot dropped about 0.57 of the gap
  next year on average".
- DeLuca is the one real outlier (+.056, top of 267). His K% change is blank because he had only 59 PA in 2025. Walls and Fortes had
  career BABIP gaps (.046, .037) that line up with their positive gaps; Mullins had the opposite BABIP story.
- Simpson is a speed player (K% 7.8%, 2026 BABIP .331 matches his .327 career). xwOBA counts batted-ball speed and angle, not
  running, so a speed hitter can beat it and some of his +.042 can be skill. Only one prior season (441 PA) to judge. Say "may".
- Mesa Jr., Vilade and Feduccia have under 130 career PA before 2026. Career BABIP there tells you nothing.
- Caminero: wOBA .375, xwOBA .364, 42 HR. The "earned" read is supported (gap in the middle of the pack), BB% up 5.0 points, K% flat.
- Mullins is a free agent who signed elsewhere; Fortes was traded: their table lines are history, not Rays news.

### 2027 status (MLB Stats API, read 2026-12-05; contracts and arbitration are NOT in the API, so unknown)
| player | verified fact | date |
|---|---|---|
| Cedric Mullins | elected free agency; Texas Rangers signed him | 2026-11-02 / 2026-11-30 |
| Nick Fortes | traded by the Rays to the Red Sox for RHP Angel Roa | 2026-11-18 |
| Nick Madrigal | elected free agency | 2026-11-02 |
| Jorge Mateo | elected free agency (Rays 2026 stint was 84 PA) | 2026-10-29 |
| Jake Fraley | released by the Rays (97 PA) | 2026-09-22 |
| Oliver Dunn | outrighted, elected free agency, signed with White Sox on a minor-league deal | 2026-09-08 / 10-29 / 11-30 |
| Hunter Feduccia | traded to the Dodgers for Jack Suwinski | 2026-08-03 |
| Liam Hicks | acquired from Miami (for Brayden Taylor, Adrian Santana, Jacob Kisting) | 2026-08-03 |
| Caminero, Simpson, Diaz, Aranda, DeLuca, Mesa Jr., Palacios, Williamson, Walls, Vilade, Hicks | listed with the Tampa Bay Rays by the API on 12/5 and no Rays transaction removing them. Contract status unknown. | 2026-12-05 |
Also: the Rays acquired SS Christian Koss from San Francisco (2026-11-20) and selected 1B Xavier Isaac to the 40-man (2026-11-17).
"Listed with the Rays" is not a contract. Nothing here says who the Rays will play in 2027.

## 3. (Removed in the public copy)

Section 3 of the original report was a search-demand check and content-ideas list for the author's website; it holds no study results and is not part of this repository.

## 4. Audit
Blind audit (fresh Sonnet agent, recomputed from raw CSVs, roster facts checked at statsapi.mlb.com): PASS. Every number in sections 1-2 matched; all dated roster facts verified; no other Rays hitter with 150+ PA missing; analysis.sql runs and matches. Wording fixes applied (pairs not seasons, 300+ PA qualifier, softened xwOBA claim). Not audited: GSC and autocomplete counts (section 3).
