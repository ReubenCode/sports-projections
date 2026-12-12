# Blind audit: NHL aging for/against + linemate adjustment (2026-12-11)
Verdict: **SOUND WITH FIXES** (numbers reproduce exactly; wording needs the fixes below before any content uses it).

## Process
- PREREG.sha256 matches (e4672184...). Prereg commit b29630b6 holds only PREREG.md + .sha256; code acc267da and results 6cb8e7eb came after. Between acc267da and 6cb8e7eb only RESULTS, outputs and the exploratory script changed (analyze.py/build.py untouched). Synthetic must-checks all OK and build check OK (max 0.005). No deviation from the prereg found.

## Independent recompute (own code, from shift charts + pbp, not the study's build/analyze; 4 workers, nice 10)
Own build used all shift-chart games (10,995; same count), own pbp parse, own delta/IMP/beta code. Same age file: 8,321 player-seasons, 3,925 F / 2,153 D qualified (match).
| F, age 24->30 | study | audit |
|---|---|---|
| Pts/60 S | -11.5% | -11.5% |
| FF/60 S | -2.4% | -2.4% |
| FA/60 S | +0.6% | +0.6% |
| FA/60 IMP | +5.0% | +5.0% |
| Pts/60 linemate-adjusted | -11.7% (beta 0.27) | -11.7% (beta 0.27) |
| FF adj / FA adj | -2.3 / +1.0 (beta .85/.89) | -2.3 / +1.0 (.85/.89) |
D S/IMP also match (Pts -6.6/-16.4, FF -0.8/-3.6, FA +3.3/+6.6). Point estimates only; bootstrap CIs, RE, Corsi, xG, opponent and sensitivity rows were not recomputed (checked for internal consistency and prereg labels only; labels follow the rule).

## Leakage
Linemate quality uses only same-season data on teammates away from the player (own events excluded); delta pairs y->y+1 correct; rates league-relative by group. Not a look-ahead leak, but same-season quality is contemporaneous and shares team/system/coach effects (see finding 3).

## Findings (wording fixes)
1. "Sure that chances FOR fall" (How sure) overstates. Fenwick-for 24-30: -2.4% [-4.2,-0.5], RE "holds", same-team -0.2%, 500-min -1.3% [-3.2,+0.7]. Replace with: "Scoring falls clearly. Chances for fall slightly among survivors, but that small decline is not robust; it is clear only after 30."
2. Short-answer bullet "chances FOR ... fall 2.4%" and "the slide comes from the offensive side": add "(small, not robust to same-team or 500-minute checks)". "Comes from" is a decomposition of a -0.8 pt share change whose CI nearly touches 0 ([-1.5,-0.1]).
3. Beta wording "when teammates are 10% better ... his own chances-for are 8% higher" reads causal. beta ~0.85-0.89 is mostly shared team/system/coach effect, not linemate influence. Say: "seasons with better-driving teammates go with higher own rates".
4. "Sure that chances AGAINST do not improve" / "Nothing points to improves": fine for S/IMP/RE, but say "no sign of improving in this sample". "Holds" must carry "among forwards who stay in the league"; the rule label is "depends on how leavers are treated" (S holds, IMP +5.0%), and two adjusted variants (same-team +2.2% [+0.3,+4.0]; Corsi-against +1.3% [+0.2,+2.3]) lean worse. "Truth is somewhere between" is an assumption: say "the true answer is probably between".
5. Q2 "No. Almost all survives" is supported for points/60 (share 1.02, sure) only. FF share is "leaning" (CI 0.67-1.76) and FA has no raw curve; state that. The "why" paragraph is exploratory, post-run: keep it labelled.
6. "Defencemen ... defensive side slips" is S-only: RE gives unclear (+1.5% [-0.4,+3.2]); add that.
7. Limits: zone starts, score state and deployment are uncontrolled (already stated); keep next to the "holds" headline, not only at the end. No multiplicity correction: keep.

## Safe to say publicly
- "Looking at NHL forwards who stayed in the league 2017-2026, 5v5 points per 60 fell about 11% from age 24 to 30."
- "Over those years, the shot attempts against them while on the ice stayed roughly flat; the shot attempts for them slipped a little."
- "That flat defensive number only describes forwards who kept their jobs; if players who left the league are counted as replacement level, it looks somewhat worse."
- "Adjusting for the quality of a player's linemates barely changed the age curve."
- "Descriptive, not causal; we did not control for zone starts or score."
