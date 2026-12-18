# Study A power re-scored under the owner's 12/18 rule order (dev classes 2005-2013 only; `power_order_check.py`)

Each cell: PASS / FAIL / INCONCLUSIVE share of 300 simulated 6-class tests. Column (a) must equal the 'A + guard' rows of dev/dev_results.md (same draws). (b) = binding rule after owner decision D1. (c) = (b) + review M1 option (a) (owner decision pending). Last column: tests whose CI lies wholly between 0 and +0.010 (the cases D1 moves).

| Pos | scenario | (a) PASS first, sim floor 25% of dev gain (published) | (b) FAIL first, floor +0.010 | (c) (b) + t-interval lower end > 0 | CI wholly in (0, +0.010) |
|---|---|---|---|---|---|
| F | real dev outcomes | 0.98 / 0.00 / 0.02 | 0.98 / 0.00 / 0.02 | 0.98 / 0.00 / 0.02 | 0 |
| F | effect true (y ~ M1) | 0.76 / 0.00 / 0.24 | 0.76 / 0.00 / 0.24 | 0.59 / 0.00 / 0.41 | 0 |
| F | no effect (y ~ M0) | 0.00 / 0.87 / 0.13 | 0.00 / 0.86 / 0.14 | 0.00 / 0.86 / 0.14 | 0 |
| D | real dev outcomes | 0.49 / 0.00 / 0.51 | 0.49 / 0.00 / 0.51 | 0.49 / 0.00 / 0.51 | 0 |
| D | effect true (y ~ M1) | 0.40 / 0.01 / 0.59 | 0.40 / 0.01 / 0.59 | 0.20 / 0.01 / 0.79 | 0 |
| D | no effect (y ~ M0) | 0.00 / 0.60 / 0.40 | 0.00 / 0.67 / 0.33 | 0.00 / 0.67 / 0.33 | 0 |

Sim floors in (a): F +0.0103, D +0.0077.

## Boundary scenario (forwards; truth logit 0.55 x M0 + 0.45 x M1; review M1)

True AUC gain about +0.0012 (mean over 200 full-dev draws). Class-cluster CI covers it in 0.84 of tests.
(b) FAIL first: 0.07 / 0.18 / 0.75; (c) with the t-interval condition: 0.04 / 0.18 / 0.79 (PASS / FAIL / INCONCLUSIVE).

