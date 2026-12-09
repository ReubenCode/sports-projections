# Blind audit: NHL aging curves R&D (2026-12-09)

Auditor: fresh agent, own code (`audit/a_*.py`), primary data only (shift charts, pbp, xG `shots.pkl`, NHL stats API re-fetched
2010-26 incl. birth dates). The study's `build.py` / `analyze.py` were read, not run. Printouts in `audit/out/`.

## VERDICT: SOUND WITH FIXES
The numbers reproduce exactly. The method and the pre-registration discipline are clean. The fixes are wording and framing:
the lead bullet and the card overstate what the pre-registered rules allow, the survivorship-corrected ("IMP") curve is biased
early in a way the synthetic check did not test, and the era "trend" is weaker than stated.

## 1. Recompute: study vs audit
Rebuilt from scratch: Tier A (own shift-chart + pbp + xG code): 10,995 games ok, 57 dropped (no shift chart), 8,321 player-seasons,
league xGF = xGA = 218,729.97, same xG scale per season. Tier B: API re-fetched, 14,509 player-seasons, 0 missing birth dates,
0 age / GP / points mismatches vs the study's csv, TOI/game max diff 0.005. Delta method, harmonic-mean weights, 3-age smoothing,
phantom pairs (R = 10th pct), range rule, peak / 5% / 10% rules all re-implemented independently.

| Metric (group) | Study S peak / 5% | Audit S | Study IMP peak / 5% | Audit IMP | Audit 95% CI (IMP peak; B=300) |
|---|---|---|---|---|---|
| 5v5 points/60 F | 24 / 28 | 24 / 28 | 23 / 27 | 23 / 27 | [19, 24] |
| 5v5 points/60 D | 25 / 29 | 25 / 29 | 22 / 26 | 22 / 26 | [20, 25] |
| 5v5 xG share F (1.0 pt) | 23 / 30 | 23 / 30 | 22 / 26 | 22 / 26 | [19, 23] |
| 5v5 xG share D | 23 / 30 | 23 / 30 | 23 / 27 | 23 / 27 | [20, 23] |
| TOI/game 5v5 tier F | 26 / 31 | 26 / 31 | 25 / 30 | 25 / 30 | [24, 26] |
| TOI/game 5v5 tier D | 27 / 33 | 27 / 33 | 25 / 32 | 25 / 32 | [23, 27] |
| points/60 all sit. 2010-26 F | 24 / 28 | 24 / 28 | 23 / 27 | 23 / 27 | [22, 24] |
| points/60 all sit. D | 23 / 28 | 23 / 28 | 22 / 25 | 22 / 25 | [20, 23] |
| TOI/game all sit. F | 26 / 31 | 26 / 31 | 25 / 29 | 25 / 29 | [24, 25] |
| TOI/game all sit. D | 27 / 32 | 27 / 32 | 26 / 31 | 26 / 31 | [24, 27] |

Also matched (point estimates, S and IMP, peak and 5%): 5v5 shots/60 and goals/60 (F, D), all-situations goals/60 and shots/60
(F, D). 72 of 72 peak / 5% values equal; the 10% ages I printed also equal. Bootstrap CIs agree within 0-2 ages (mine are slightly
tighter at the low end because I did not fill empty resampled transitions with 0). Not recomputed: RE (mixed model) and the
study's era / sensitivity blocks (I ran my own era check, section 3). Smoothed yearly changes, forwards all situations
(S / IMP): 29->30 -4.7 / -5.8%, 30->31 -4.3 / -5.5%, 32->33 -4.7 / -6.3%, 33->34 -7.2 / -8.8%: equal to RESULTS.

Spot checks: 25 random players' birth dates vs the NHL landing endpoint: 25 of 25 identical. Age on Feb 1 of season_start+1,
hand-checked on 6 rows (e.g. born 1983-02-14, season 2012-13: 29). The study's csv ages equal mine in all 14,509 rows.
Shift-chart all-strength TOI/GP vs API: TOI/game corr 0.9998, mean diff -0.0025 min; GP equal in 92% of rows (not "exactly").

## 2. Pre-registration
- `PREREG.sha256` matches `PREREG.md` (70cccba3...). The file is unchanged from 304ee518 to HEAD.
- Order: PREREG 304ee518 (16:42:29), code + synthetic check b10eeb0e (16:46:59), results fed9504d (16:50:03). `analyze.py` and
  `build.py` are byte-identical between the code and results commits (no edits after the real run).
- Reading rules applied as written: F and D xG share IMP peak CIs [19,23] / [20,24] (span 4, not at edge) = readable; points/60
  [19,24] / [20,25] (span 5) = not readable; so only 5v5 xG share gets a stated answer. Not "can't tell" (S/IMP/RE spread
  >3 on both metrics is not met). Verdict follows the rules.
- Synthetic check: runs, and the three MUST checks pass. But it tests the bracketing claim only under the mechanism IMP itself
  assumes (a bad season ends the career). See issue 2.

## 3. Issues
1. **Lead bullet contradicts the registered verdict.** RESULTS "Short answer" opens with scoring peaks 23-24 F / 22-25 D and 5%
   declines at 27-28, although the study's own rule says only 5v5 xG share gets a stated answer (5v5 points/60 peak CIs span
   5 ages). Those scoring numbers come from the 2010-26 all-situations tier, which the PREREG calls secondary and not independent
   of the 12/5 season study. Fix: lead with the verdict, label the scoring numbers "secondary, all-situations, 16 seasons".
2. **IMP is biased early; the synthetic check cannot see it.** The study's check drops players only when a season is bad, which is
   the logic IMP assumes. I simulated performance-independent dropout (own simulator, `audit/a_synth.py`: 10% of seasons are
   short for injury or being sent down, career goes on; retirement hazard rises with age, unrelated to talent). Truth: plateau
   25-27, 5% below at 30, 94.2% of peak at 30, 65.7% at 36. Result: S recovers truth (peak 26, 5% at 30, 93.5% / 66.4%); IMP
   gives peak 25, 5% at 28, 85.8% at 30, 49.4% at 36, and inflates ages 20-24 (87.7% at 20 vs true 77.9%). So the real S-to-IMP
   gap (e.g. 5% decline 28 vs 27, 30 vs 26 for xG share) is partly this artefact, and the truth can sit at the S end. The
   study's own synthetic output also shows the truth outside the S-IMP bracket at 2 of 12 ages and IMP overshooting badly
   at old ages (-50.7% vs true -38.1%). Fix: call S-to-IMP a bracket, not "S floor / IMP ceiling" with IMP as the headline; prefer
   S as the plain central value for the card, with IMP as the lower edge of the band.
3. **"Peak" of xG share is not a peak.** Under S the F curve is within 0.3 points of its maximum from age 22 to 27 (0 / -0.1 / -0.1 /
   -0.2 / -0.3). A peak age of "22-23" is noise inside a flat top; the readable claim is "flat 22-27, then slides about 0.3-0.6
   points a year", and the 1-point mark at 26 (IMP) vs 30 (S).
4. **Player counts overstated.** "1,222 forwards and 672 defencemen, same player compared with himself year to year" counts
   phantom-only players. Players with an actual consecutive-season pair: Tier B 1,004 F and 553 D (1,232 / 680 incl. phantom-only;
   the study's 1,222 / 672 are inside the age range). Tier A: 651 F / 372 D with a pair vs "795 / 449" (also phantom-inclusive).
5. **Era claim ("forwards peak ~2 years later in 2017-26") is weaker than stated.** Reproduced: S peak 23 -> 25, 5% decline
   26 -> 29; IMP 22 -> 24, 25 -> 28. My bootstrap of the difference (B=300): peak +2, 95% CI [0, 3.5] (S) / [0, 3] (IMP); 5% decline
   +3, CI [1, 4] both. So decline start moved later; the peak shift touches 0. Finer splits (first seasons 2010-12, 13-15, 16-18,
   19-21, 22-24) are not a trend: IMP peaks 24, 23, 23, 25, 23; S 5% ages 27, 25, 30, 28, 29. Mean age of pairs is identical across
   the two eras (26.7), so age mix is not the cause. Not testable on 5v5 data (4 + 4 pairs). Cause unknown (usage, PP share,
   scoring environment, chance among 18 tests). Fix: do not publish as a trend.
6. **Intervals understate the real uncertainty.** Bootstrap resamples players only. It does not carry the S/IMP/RE spread
   (RE peaks 26-28 for 5v5 points, method-robust fails on both primary 5v5 metrics). "Same picture with tight intervals" should
   read "S and IMP agree on the sign and shape; the S-IMP gap is 1-3 years".
7. **IMP young-age artefact in the band.** For ages 20-23 the IMP curve sits above S (forwards points/60 age 20: S 89.0, IMP 93.0;
   TOI age 20: 85.2 vs 88.8), because phantoms for sent-down 20-22 year olds add decline at the first steps and shift the whole
   curve. The study notes this; a band that crosses over below age 24 would confuse readers. Fix: draw the band only from 24 on.
8. **Smaller items.** Shift-chart GP/TOI "match exactly" is 92% GP equality, corr 0.9998. Age is "on Feb 1" (about mid-season),
   state it. All-situations points/60 includes power-play time that changes with age and role. F vs D: "no reliable difference" is
   right; "look the same" is too strong (D points/60 5% decline IMP 25 vs F 27, CI [-3, 0]). No injury data, no "lost a step" wording:
   the study already avoids these.
9. **Qualifier selection.** 250 5v5 minutes keeps 73% of player-seasons and 96% of minutes; it keeps only 51% of age <=21 seasons vs
   82% at 27-30. With a 500-minute floor IMP peaks jump to the range edge (study's own sensitivity), so IMP young-age results depend
   on this threshold; S is stable (peak 24-27).
No leakage between ages, no off-by-one in ages found; xG scaling and alignment verified (0 mismatches).

## 4. LinkedIn line card: "When do NHL players peak?" (forwards, points/60 + TOI as % of peak by age)
Audit values, all situations 2010-26, forwards, % of own peak (S = survivors; IMP = leavers imputed; band lower edge):

| Age | Points/60 S | Points/60 IMP | TOI/game S | TOI/game IMP |
|---|---|---|---|---|
| 24 | 100.0 | 99.8 | 98.9 | 99.8 |
| 26 | 97.8 | 95.5 | 100.0 | 99.3 |
| 28 | 93.7 | 89.6 | 99.1 | 96.9 |
| 30 | 86.2 | 80.6 | 95.4 | 91.7 |
| 32 | 79.0 | 72.0 | 89.1 | 84.0 |
| 34 | 69.8 | 61.5 | 82.1 | 75.3 |
| 35 | 64.4 | 55.4 | 78.1 | 70.3 |

### SAFE to say publicly
- Data: NHL skaters, 2010-11 to 2025-26, regular season, forwards; the same player compared with himself in back-to-back
  seasons; age on Feb 1; pre-registered; about 1,000 forwards had at least one such pair (1,232 incl. players who left).
- Points per 60 (all situations, relative to the league) are highest at about 24 (survivors) and about 23 under the correction for
  players who leave; 5% below peak at 28 (survivors) and 27 (corrected). Say "about 23-24" and "27-28".
- Among forwards still playing, scoring rate falls about 4-5% a year from 29 to 33 (corrected: 5-6%), faster after 33.
- Ice time per game peaks at about 25-26 and is first 5% below peak at 29-31; it holds longer than scoring rate does
  (descriptive, from the same data; mark as exploratory since the gap was not a registered test).
- "Only players who stay in the league are measured; the band shows how much that matters" with the band from age 24 on.
- 5v5 on-ice expected-goal share is flat from about 22 to 27 and then slides slowly (about 1 point below its best by 26-30).
- Defencemen: "no reliable difference from forwards found".
### NOT SAFE
- Any single peak age as "the answer" without the range; the 5v5 scoring peak (not readable in the registered rules).
- "Forwards peak later now / the peak is shifting" or any era trend; "defencemen peak earlier / later"; any D-vs-F ranking.
- Band below age 24, or "players are x% of peak at 20-22" (IMP and S disagree by 4 points there).
- "1,222 forwards compared with themselves" (use about 1,000); "tight intervals" (the S-IMP gap, 1-3 years, is the real uncertainty).
- Causal words (tired, loses a step, decline in skill); coaches' decisions as a reason; named players; per-player projections.
- Anything on betting, edge, profit; the word "AI".

## 5. Files
`audit/a_build.py` (Tier A rebuild), `a_fetch.py` (API + birth dates), `a_analyze.py` (S / IMP curves, bootstrap), `a_checks.py`
(ages, counts, birth-date spot check), `a_extra.py` (card table, era splits), `a_synth.py` (performance-independent dropout),
`a_toi_check.py`. Outputs: `audit/out/*.txt`, `audit/out/a_curves.csv`. Intermediate pickles live in the session scratchpad
(not committed; rerun `a_build.py` then `a_fetch.py` first, about 2 minutes each).
