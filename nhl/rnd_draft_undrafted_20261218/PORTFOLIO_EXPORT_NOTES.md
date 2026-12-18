# Portfolio export notes: undrafted study (nhl/rnd_draft_undrafted_20261218)

Audit L5 (2026-12-18). Read this before any export of this study to the public portfolio repo or any other public place.

- `run/per_player.csv` is a private audit file (PREREG s6, owner decision 11.8). Its playerIds resolve to names, so it is
  **never exported in any form**: not the file, not a subset, not an anonymized or re-keyed copy, not a chart or table built
  from its rows.
- The audit's private per-player comparison file (scratchpad only) is never exported either.
- **Public copy = the group tables plus the 200+ NHL games named list only** (RESULTS.md tables and named list; rank,
  projected round and NHL games per player, no percentage or percentile next to any name).
- Survivors-only line goes with every public copy.
- `run/per_player.csv` is tracked in the study branch. Copying the study folder, a git subtree or the branch to a public
  place is an export; publish only a hand-built copy of the group tables and the named list.
- The blind scrub before any push checks: no file under `run/` other than the group tables; no 7-digit NHL playerId anywhere
  in the export; no percentage next to a named player.
