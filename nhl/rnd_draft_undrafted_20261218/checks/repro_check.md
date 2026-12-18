# Reproduction check (undrafted.py repro; drafted players only, no undrafted page opened)

Run 2026-12-18T19:57:58+00:00; 12/17 cache ~/rnd_data_backup/nhl_draft_20261217/cache.

## 1. Frozen pipeline vs published predictions, classes 2020-2026

- Published page rows 2020-2026 (skaters): 1392; frozen-pipeline rows: 1392; rows in only one of them: 0; rated flag differs: 0.
- Rated skaters compared: 1391; max |pred_log_pick difference| = 8.882e-16 (tolerance 1e-09); class ranks that differ: 0.
- **PASS**: the frozen model reproduces the published 2020-2026 predictions.

## 2. The undrafted code path (pseudo draft records, inserted rank) on drafted skaters 2020-2026

- Pseudo-record path on drafted skaters 2020-2026: matched 1392 of 1392 page rows; rated flag differs 0; max |pred difference| 8.882e-16; inserted rank (classmates without himself) differs from the published class rank for 0 of 1391.
- **PASS**: the undrafted code path reproduces the frozen pipeline on drafted players.
