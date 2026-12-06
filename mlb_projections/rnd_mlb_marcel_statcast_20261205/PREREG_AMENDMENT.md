# Amendment to PREREG.md (2026-12-05 ~18:05 UTC, after tuning, before any test season is graded)

PREREG.md (sha256 b5bff68a..., commit 8a597042) is unchanged and its combined model stays the headline "combined".

**1. Bug fix found on tuning data (not a design change).** Savant leaves xBA/xwOBA blank for a few tiny-PA batter-seasons
(47 xwOBA, 544 xBA blanks, all <= 8 PA). The blank made the gap NaN, the NaN poisoned the tuning sums, and the Statcast
grid silently returned its first entry (beta 0). Fix: a season with a blank Savant value gets zero weight in the gap.

**2. A second combined model, `combined_greedy`, added before the test read.** On tuning seasons the preregistered
assembly rule (a candidate enters for a component if it lowered that component's tuning RMSE) gives a combined model that
is weaker on wOBA (-2.7% vs Marcel) than MiLB + aging alone (-4.5%): era scaling and per-component K each help their own
component but hurt wOBA once combined. Added rule, decided on tuning seasons only: greedy forward selection on tuning-season
wOBA RMSE over the five candidates (each with its own tuned settings; Statcast's beta/K_a re-tuned on the current structure
at each step and once more at the end), stopping when no candidate lowers tuning wOBA RMSE. Result on tuning: MiLB, then
fitted aging, then Statcast (beta .4, K_a 2400; OBP beta_ba .2), -4.98% wOBA. It is graded with the same pass rule and
reported next to the preregistered combined, labelled as an amendment. The pass rule, test seasons and everything else are unchanged.
