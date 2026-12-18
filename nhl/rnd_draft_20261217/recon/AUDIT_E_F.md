# Blind audit: e_computed_tables.md, f_predictors.md, f_predictor_tables.md (2026-12-17)

## Verdict: SOUND WITH FIXES

The numbers hold. Every table I recomputed matches, mostly to the last digit. That includes the forward AUC gain (+0.013,
CI +0.002 to +0.025). No feature uses post-draft data, and the train/test split is respected. Three statements in
f_predictors.md are wrong or overstated and must be fixed before the owner relies on them (FAIL 1-3). The headline "real
gain" and "teams overrate size" lines need softer wording (WARN).

## How the audit was done
- I wrote my own loader, league map, NHLe network fit and models (scratch scripts `aud_data.py` and `aud1.py`-`aud5.py`;
  none of them import draft_lib/predictors/analyze_dataset).
- The only sources were `cache/records_draft_*.json` and `cache/landing/*.json.gz`. No network calls.
- I read the builder's scripts to look for bugs. I ran them once, in a scratch copy, to confirm that the committed tables
  regenerate. Both e_computed_tables.md and f_predictor_tables.md regenerate byte-identical.
- To find out why my first model results differed, I diffed per-player features between the builder's pipeline and mine.
  Every difference came from gaps in my own first league map: 37 D-1 seasons sat in unmapped midget/Norway/Belarus labels,
  and a regex of mine read "WCHA" as a tournament. Once I fixed my map, the results matched. I found no bug in the
  builder's code.

## Recomputed and confirmed
- **Sample and dedupe:** 3,192 players (F 1,790, D 1,070, G 332); 2 FORFEIT rows; 8 re-drafted players, with the later
  selection kept; 4,765 picks in 2005-26; 163 F/combo labels.
- **Duplicate NHL rows:** none. Traded players' NHL rows are per team, with no total row.
- **Hit rates by slot bucket and round (E 1a-1d):** n, 1+/100+/200+/400+ and average GP match in every cell, for all
  positions, F, D and G. Era split (E 1e) matches. 21 of 452 round-1 picks have 0 GP. 7 goalies reached 200 GP.
- **PPG cells (E 3), p10 / median / p90, all exact:**
  - OHL F R1: 0.91 / 1.21 / 1.75 (n 79)
  - OHL D R4-7: 0.13 / 0.34 / 0.65 (96)
  - WHL D R1: 0.42 / 0.68 / 0.96 (39)
  - QMJHL F R2: 0.79 / 0.99 / 1.26 (36)
  - USNTDP F R1: 0.66 / 1.13 / 1.64 (24)
  - USNTDP D R2: 0.22 / 0.44 / 0.58 (19)
  - Sweden J20 F R4-7: 0.46 / 0.89 / 1.29 (62)
  - SHL F R1: 0.18 / 0.32 / 0.57 (11)
  - USHL F R4-7: 0.48 / 0.79 / 1.24 (86)
  - US HS F R4-7: 1.12 / 1.86 / 2.64 (84). This one matches only when high-school games and Upper Midwest Elite League
    games are summed (see WARN).
- **E 4a floors:** Rinaldo 0.22, Edmundson 0.28, Terry 0.67 and Joseph 0.71 confirmed, with their medians and shares.
- **CHL forwards by PPG band (E 4b):** edges 0.06/0.65/0.86/1.10/2.71. Bands 208/202/203/204 at 7/12/27/44%. Every
  round cell is exact (3:33%, 57:12%, 148:5% ... 98:71%, 47:28%, 59:10%).
- **Birth quarter (E 5):**
  - Picks 1,596/1,297/914/730 (35.2/28.6/20.1/16.1%).
  - Skater O/E 0.83/1.02/1.16/1.13. First-time-eligible O/E 0.82/0.92/1.08/1.07. Mean ages 18.59/18.34/18.29/18.85.
- **Age thirds (E 6a):** n 753/761/758; O/E 1.05/0.78/1.00; R1 share 18/19/21%. Slot-only OR per year older is about
  0.81.
- **Overagers (E 6b):** every row matches (R4-7 1 yr: 290, 8% vs 5%, O/E 1.51 ... all first-time eligible 2,272, O/E
  0.95).
- **First-time-eligible share by round:**
  - 2008-25 (n 3,883): R1 99.3%, R2-3 91.2%, R4-7 69.3%. R4-7 overage 1/2/3+ years: 17.8/11.6/1.3%. This matches
    AUDIT_A_to_D and b_size_age_combine.md.
  - 2005-19 (n 3,200): 98.7 / 89.7 / 68.5%.
- **Height bins (E 7a):** F under 5'10" n 133, 17% vs 11%, O/E 1.53. D under 5'10" O/E 2.48. Every row matches.
- **Team persistence (E 8):**
  - rho -0.14. Team-total SDs 590 / 500.
  - My own permutation null (4,000 shuffles within class x round): mean 0.01, 95% range -0.36 to +0.37, one-sided p
    0.77.
  - 30 franchises. PHX->ARI and ATL->WPG are merged; UTA has no 2005-19 picks.
- **League factors (my own network fit, same leak-free rule):**
  - KHL 0.60, SHL 0.52, AHL 0.47, Liiga 0.40, Swiss 0.45, Allsvenskan 0.30, NCAA 0.25, OHL 0.17, WHL 0.16, QMJHL 0.13,
    USHL 0.14, USNTDP 0.14, MHL 0.15, J20 0.12, Fin U20 0.12, Jr A 0.08, US HS 0.05.
  - Development steps: x1.25 at 18, x1.15 at 19, x1.13 at 20.
  - All within 0.01-0.02 of the builder's table 1.
- **One feature at a time, after slot (per SD, all classes):**

  | Feature | F | D |
  |---|---|---|
  | Production | 1.49 (1.23-1.80) | 1.90 (1.47-2.45) |
  | D-1 production | 1.37 | 1.65 |
  | Raw PPG | 0.98 (p 0.84) | 1.29 |
  | Height | 0.77 (p <0.001) | 0.70 (p <0.001) |
  | Weight | 0.85 (p 0.04) | 0.86 |
  | Age within class | 0.88 (p 0.11) | 1.00 |
  | Years overage | 1.37 | 1.48 |

- **Held-out models (train 2005-12, test 2013-19, L2 penalty chosen by 5-fold CV on train):**
  - Forwards: n 940/835, 166 test regulars. Slot AUC 0.861; lean model 0.875. Gain **+0.013 (CI +0.002 to +0.026)**.
    Log-loss change -0.0096 (CI -0.018 to -0.001).
  - Defensemen: slot 0.889, lean 0.890. Gain +0.001 (CI -0.025 to +0.027). Confirms "D gain ~0".
- **Younger in class (F, all):** OR per year younger 1.92 (1.04-3.53), p 0.036. First-time eligibles only: 1.93, p
  0.06. D: 0.99, and 1.42 for first-time eligibles. Thirds O/E 1.15/0.88/0.98, with 9.5 vs 11.3 NHLe points per 82.
  All confirm.
- **Goals vs assists (with slot):** F ratio 0.81 (0.45-1.49), p 0.51. D 1.92 (0.52-7.12), p 0.33. Confirms "no
  difference".
- **Factor sets compared, all classes:** F AUC 0.734 ours vs 0.716 Vollman vs 0.679 raw, chi-square 9.4/5.7/2.2.
  D 0.760/0.748/0.724. Confirms 1b.

## Leakage check (item 2)
- **Features: clean.**
  - Draft season = the season starting in Y-1, and D-1 = Y-2, regular season only. Playoffs and the Memorial Cup are
    excluded.
  - Tournaments are taken from season Y-1: Hlinka in August, WJC in Dec-Jan, U18 worlds in April, men's worlds in May.
    All are before the June draft.
  - Height and weight are the draft listing. Age is measured on Sept 15 of the draft year. No feature uses NHL data or
    any later date.
- **Standardisation, imputation, tuning: clean.** Means and SDs come from the training classes, as do the D-1 and
  goal-share imputation medians. The L2 penalty is tuned by 5-fold CV on train only. The gradient-boosting
  hyperparameters are fixed, not tuned on test. The univariate and coefficient tables use all classes, and they are
  labelled as descriptive.
- **League factors:** the "leak-free" fit uses (a) the 2005-12 draftees' whole careers, including seasons after the
  2013-19 drafts (2013-26 AHL/NHL/Europe), and (b) the 2013-19 draftees' pre-draft seasons. It uses no test-class
  outcome, but it is not true that the test classes were "never used" (FAIL 2). Impact, measured:
  - **Rolling, deployment-faithful refit** (class Y's features use factors fitted only on seasons that began by Y-1):
    forward gain +0.013 (CI +0.002 to +0.026); D +0.001. **No measurable leak.**
  - Factors fitted only on seasons that began by autumn 2012: +0.009 (CI -0.006 to +0.023). These have far fewer pairs
    (6.9k vs 16k), so the drop reflects data volume, not leakage.
  - Factors from pre-draft seasons only, with no post-draft season of anyone: +0.008. Factors from all seasons: +0.010.
  - Factor-set comparison (1b) on the **test classes only**, where the factor fit cannot have used these players' own
    later careers. Ours still wins:

    | | ours | Vollman | raw PPG |
    |---|---|---|---|
    | F AUC, n 452 | 0.756 | 0.728 | 0.683 |
    | F chi-square | 9.5 | 3.1 | 0.5 |
    | D AUC, n 247 | 0.791 | 0.776 | 0.748 |
    | D chi-square | 4.4 | 3.7 | 2.6 |

## FAIL (must fix)

1. **f_predictors.md bottom line 6:** "1.37 times the odds per year older for forwards and 1.48 for defensemen".
   - These are odds ratios per SD of years-overage (SD 0.65 for F, 0.63 for D), not per year.
   - Correct per year, after slot: **F 1.62 (1.26-2.09), D 1.88 (1.31-2.68)**.
   - How computed: logistic of 200+ GP on log pick, its square, and years overage (0-3), all classes.
2. **f_predictors.md section 1:** "The test classes were never used to fit any model or league factor."
   - This is false. The factor fit includes the 2013-19 draftees' pre-draft seasons, which section 3 of the same file
     says.
   - Correct: "No test-class outcome was used. The factor fit includes the test classes' pre-draft seasons, and the
     2005-12 draftees' seasons through 2025-26. A rolling refit using only seasons that began before each draft gives
     the same result (+0.013)."
3. **f_predictors.md bottom line 6:** "Most of both effects disappears once scoring is in the model". **Section 4.3:**
   "Both fade once production is in the model."
   - Forwards, with slot + production over two seasons: overage stays **1.35 per year (1.03-1.78, p = 0.03)**, so about
     60% of the log-odds remains. Height becomes 0.87 per SD (0.74-1.03, p = 0.10), so about half remains.
   - Only D height largely disappears (0.70 -> 0.91). D overage halves (1.88 -> 1.36 per year).
   - "Most" disappears only in the 20-feature model, where weight and age within class soak up part of the effect.
   - Correct: "Both shrink by roughly half once scoring is in the model. For forwards the overage effect remains
     (p = 0.03)."

## WARN (wording and caveats; the owner could be misled)
- **"This is a real gain" (4.2; bottom line 3).** It reproduces exactly, and holds under rolling factors. But the lower
  CI bound is +0.002:
  - An unpenalised fit gives +0.012 (CI -0.001 to +0.025).
  - Small coverage changes, such as my first league map that missed 37 D-1 seasons, give +0.010 (-0.004 to +0.023).
  - The lean model is the best of four models scored on the same test set.

  Suggested wording: "a small gain of about +0.01 AUC, just clear of zero; treat as tentative".
- **Headline "Teams overrate size and underrate overagers".**
  - The data show that taller and older draftees did worse or better than their slot on one outcome: 200 GP in 7
    seasons.
  - "Overrate" is a causal reading. The report's own preferred explanation (selection: small and old draftees had to
    out-score to be picked) is not "overrating".
  - Suggested heading: "At the same slot, shorter and older draftees did better than expected".
- **Bottom line 1, "Scouts know things that the box score does not show".** Slot is partly self-fulfilling: early picks
  get more NHL chances. The report says this in Limits, but the headline should carry the caveat too.
- **Bottom line 4, younger in class.**
  - p = 0.04 is one of about 50 tests and would not survive any correction.
  - The thirds are not monotone.
  - The effect is absent at the same slot without production: OR 1.23 per year younger, p = 0.53.
  - "Weak" is right, but the rating-model advice ("adjust ... with age within the class") should say "small, unconfirmed".
- **Bottom line 8, teams.** The null 95% range is +/-0.37 with 30 franchises, so only strong persistence could have been
  detected.
  - Say "no evidence of persistence; the test cannot rule out a modest one".
  - Also prefer "drafting advantage" to "edge" (project wording).
- **Calibration, 4.2.** "A little too cautious" understates slopes of 1.38-1.65 on the D models. Say "noticeably too
  cautious for D".
- **Section 4.6.** "Pre-draft scoring says more about how much a player will score ... than about whether he makes it"
  compares an R-squared gain with an AUC gain, which are different scales. I did not recompute it. Drop the sentence or
  rephrase it as two separate facts.
- **Section 3, factor comparison.** The all-class numbers are partly in-sample for 2005-12. Quote the test-class figures
  above as well; the conclusion holds.
- **E 3 / E 4, US high school.** The US HS line sums high-school games and Upper Midwest Elite League (fall league) games
  in the same season. This is defensible, but say so, because it mixes two competitions in one PPG.
- **E 8.** Expected GP within +/-5 slots for 2005 picks 223-230 uses 2005 picks only, because no other class goes past
  pick 217. The effect is negligible.
- **Status lines.** "NOT yet blind-audited" (header and Limits) should point to this file once the fixes are in.
- **Wording check.** None found. "Edge" appears once, in the team-drafting sense.

## A-D "Corrections after audit (12/17)" notes
All match AUDIT_A_to_D.md, and the body text was changed to match. I checked:
- **A:** 210 top-10 picks with the full split; NCAA 34/39; 2005 within 7 rounds; Thayer added; US HS bins
  19.0/10.0/7.1/6.7%; shares 8.6% -> 23.3% and Sweden 8.5% -> 13.1%; 4,532 vs 4,541; KHL filed under Russia; RPI;
  Big Ten and NCHC marked unverifiable.
- **B:** overage table replaced with the audit's full-data values; Q4 interpretation reversed, with both tables; birth
  month, chi-square 370, R1 quarters, Sept 1-15 and Sept 16-30 figures; handedness figures; ranked-pool caveat; height-jump
  caveat; Gledhill, Burr 8.5% and the 7% figure; "cumulative points" removed.
- **C:** section A withdrawn. 0.22 and 30% are quoted as the audit's 2008-16 values. The new D floors (0.22-0.31) use
  E's 20+ GP rule, which is consistent. Attribution fixes applied. The note's "Turtoro spelling" is ambiguous, but the
  body correctly reads "Turturo".
- **D:** ELC maximums; 2027 class rule date; Dobber 28.5% marked derived; slide-rule citation; 2029 extension marked
  unverifiable. The computed sections 2, 3 and 5 match E: 100+ GP rates of R1 76.1%, R2 37.6%, all picks 24.8%; debut
  medians; team rho.

## Not checked
- Gradient boosting and "slot + all stats" test metrics.
- The calibration-by-fifths tables.
- The section 4 coefficient tables.
- 400+ GP and NHL PPG R-squared (4.6).
- The bootstrap intervals on the factors.
- E 2 (debut timing), E 4c (Spearman), E 9-10 (player lists).
- Published Vollman and Wilson values: taken as verified by AUDIT_A_to_D.
- Draft-time heights: taken as verified by AUDIT_A_to_D.

## Delta audit (commit d5a49d19, 12/17): PASS

I checked every FAIL and WARN above against the new f_predictors.md, f_predictor_tables.md, e_computed_tables.md and
predictors.py. I also reran the builder's scripts in a scratch copy: both table files regenerate byte-identical.

**FAILs: all fixed.**
1. Per-year overage figures: F 1.62 (1.26-2.09) and D 1.88 (1.31-2.68) appear in bottom line 6. The 4.1 row is now
   labelled per SD.
2. The test-class wording now says no test-class outcome was used, names the pre-draft and 2005-12-career seasons that
   were, and cites 3b.
3. "Most disappears" is now "shrink by roughly half". The text says F overage stays (p = 0.03) and that D height
   largely disappears.

**WARNs: all addressed.** Changes made:
- The gain is called "small, tentative", with the unpenalised CI and the best-of-four caveat.
- The heading is "shorter and older draftees did better", with a not-proof-of-misjudgement line.
- Opportunity bias is added to bottom line 1.
- Age within class is marked exploratory.
- The team test carries a power caveat and uses "advantage".
- The D calibration slopes are described as clearly under-confident.
- The R-squared-vs-AUC sentence is dropped.
- 1b has test-class rows.
- The US HS mixed-competition note and the E 8 pick 223-230 note are added.
- The status lines now point to this audit.

**New tables, recomputed with my own code:**

| Check | Builder | My code |
|---|---|---|
| 3c F overage per year, after slot + 2 seasons of scoring | 1.37 (1.04-1.81), p 0.028 | 1.36 (1.03-1.80), p 0.031 |
| 3c F height per SD, same model | 0.88, p 0.11 | 0.88 (0.74-1.04), p 0.12 |
| 3c D overage per year, same model | 1.36, p 0.13 | 1.34, p 0.15 |
| 3c D height per SD, same model | 0.91, p 0.47 | 0.92, p 0.48 |
| 3c slot-only rows | match exactly | match exactly |
| 3b F rolling gain | +0.013 (+0.001 to +0.025) | +0.013 (+0.002 to +0.026) |
| 3b D rolling gain | +0.003 | +0.001 |
| 1b test-class chi-square, F / D | 9.4 / 4.5 | 9.5 / 4.4 |

- 3c: **1.37 is confirmed.** My earlier 1.35 came from my first, less complete league map; the gap is also a small
  difference in how overage years are coded.
- 3b: **The builder's CI is confirmed.** The bounds differ by 0.001, which is within bootstrap noise and the builder's
  choice to keep leak-free factors for the training features.
- 1b test-class rows: within rounding.
