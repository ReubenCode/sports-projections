# Addendum to PREREG.md (2026-12-06, written after a derive-only debug run, BEFORE any test-season outcome is read)

The derive-only debug run (`N_PERM_DEBUG=3 run_study.py --derive-only`, seasons 2017-18..2022-23 only, no test row
built) showed one defect in the Part 1B method as written. It is fixed here before the single test read. No window,
class definition, candidate, grid or pass rule changes; Parts 1A, 1C, 2 and 3 are unchanged.

**A1. Part 1B split statistic and chance null (reflex shots are far more dangerous than the rest).** The handedness
method (split D = difference in goals saved above expected PER SHOT ON GOAL; chance = shuffling the label among a
goalie-season's own shots) assumed the two groups have similar shot danger, which held for glove/blocker and hand. Here
it does not: REFLEX shots go in about 19% of the time, REST about 7%; FAST vs other and LAT vs other differ similarly.
Two consequences, both visible in the derive run:
1. A goalie who is better on every shot by the same proportion saves more goals per shot on dangerous shots, so a
   per-shot split carries his **overall** skill; it would "repeat" year to year with no reflex-specific skill at all.
2. Shuffling labels hands the "reflex" group average-danger shots, so the shuffled split is less noisy than the real
   one (derive: chance sd .020 vs analytic luck .028 for S1), and the spread test is biased toward "real".

**Fix (primary, used for every Part 1B verdict):**
- Statistic on the ratio scale: for each class, **goals / scaled xG** of the goalie-season (1.00 = as expected).
  Split D_r = (G1 / X1) - (G0 / X0); level L_r = G1 / X1 (reflex goals per expected goal). A goalie who is uniformly
  better by a factor moves both ratios equally, so D_r has no overall-skill component.
- Chance null by **simulation**: 1,000 draws (seed 7) of every shot's goal as Bernoulli(min(xs_i x r_gs, 0.99)),
  r_gs = that goalie-season's overall goals / scaled xG over all his study shots. This keeps every shot's danger, his
  overall level and the class labels, and removes any class-specific skill. Spread, true variance (observed minus the
  simulated mean), year-to-year r, split-half r and the level statistics are all compared with this null; analytic
  luck = sum p(1-p) / X^2 per group with p = xs x r_gs; shots for signal = noise as written (N = SOG in the groups).
  Reference: the same for the overall goals / xG ratio.
- "Repeats beyond chance" = year-to-year p < .05 or split-half p < .05 under this null (as written).
- **The as-written version (per-SOG split, label shuffle) is still run and reported**, labelled "as written (biased:
  mixes overall skill; null too narrow)".

**A1b. The reflex LEVEL (L_r = reflex goals / xG) under that null.** A second debug run (20 draws, derive seasons only)
showed the simulated null is valid for the level's **year-to-year r** (it asks: does his reflex ratio repeat beyond what
his overall ratio in each of the two seasons gives?) but not for the level's spread or split half: the null is built on
the season's realised overall ratio, which already holds that season's luck, so it double-counts luck and inflates the
null split-half r (derive: chance mean +.23). So for the level only the year-to-year r is tested against the null; its
true sd and shots for signal = noise use the analytic luck (sum p(1-p) / X^2), and its split-half r is shown raw (no
p-value). The split D_r is unaffected (his overall ratio cancels in a difference of ratios).

**A2. Two added descriptive outputs (no verdict depends on them).** (i) Team/rink check for S1: the correlation of the
S1 split (goals/xG scale) between the two goalies of the same team-season (500+ SOG each for that team; team-season
bootstrap CI, 2,000, seed 7; partner shuffled within season, 1,000, seed 7). A real reflex skill belongs to the goalie;
a split shared by tandem partners points to the team or the rink's scorer. (ii) Shots for signal = noise is also shown
in SOG of the label-1 class (reflex / fast / lateral shots), not only in all SOG of the split.

Part 1C candidates R1/R2 stay as written (they are prediction tests; any information is allowed, the grading decides).

Also fixed (no effect on any graded number): in Part 3A the stayers' joint least squares had collinear columns (for a
stayer the new and old team are the same); for stayers it is fitted on (Marcel, team's other goalies) only.
