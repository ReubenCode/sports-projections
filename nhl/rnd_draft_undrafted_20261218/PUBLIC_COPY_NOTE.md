# About this public copy

This folder is a copy of the study as it was run in a private repository. Three kinds of edits were made for publication, after
the study was finished:

1. **One private file is left out:** `run/per_player.csv` (one row per player, with NHL player IDs). It was a private audit
   file from the start (PREREG section 6), so it is not published in any form. The public results are the group tables in
   `run/results_raw.md`, `run/numbers.json` and `RESULTS.md`, and the named list of undrafted skaters with 200+ NHL games.
   `undrafted.py` still writes the file when run, and the three scripts in `audit_run/` read it, so they need a fresh run of
   the study to work.
2. **Home-directory paths** were shortened to `~/` in three files: `DATA_MANIFEST.txt`, `checks/repro_check.md` and
   `checks/guard_proof_2026-12-18.txt`. Because of this, those three no longer match their frozen hashes in `PREREG.sha256`;
   the only difference is the path. The first study's `study.py` (`../rnd_draft_20261217/study.py`, also hashed here) does
   not match either, because its cache paths were already rewritten for the first study's public copy. The other files
   listed in `PREREG.sha256` match.
3. **One example reworded** in `AUDIT_RUN_2026-12-18.md` (not hashed): a quoted example of wording the audit bans, which put a
   percentage next to a player's name, now reads "[a named player] was in the top N% of his class".

The freeze evidence (hashes committed before the run, the read-once markers in `run/`, and their commit order) lives in the
private repository's history; `PREREG.sha256` and the `run/STARTED` and `run/RESULTS_COMPUTED` markers are copied here
unchanged. Numbers, code logic and wording are otherwise as frozen and as audited.
