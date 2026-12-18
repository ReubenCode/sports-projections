# About this public copy

This folder is a copy of the study as it was run in a private repository. Three kinds of edits were made for publication, after the
study was finished:

1. **Home-directory paths** were shortened to `~/` (for example `~/rnd_data_backup/nhl_draft_20261217/cache`). Because of
   this, five files listed in `PREREG.sha256` no longer match their frozen hashes here: `PREREG.md`, `dev_dplus.py`,
   `dev/dplus_dev_check.md`, `DATA_MANIFEST.txt`, and the first study's `study.py` (its cache paths were already rewritten for
   the first study's public copy). For the four study A files the only difference is the path; `study.py` also has its path defaults and the docstring lines describing them rewritten. Four audit scripts in `audit_test_20261218/` (not hashed) have the same path edit, wrapped in `os.path.expanduser` so they run. The other files listed in `PREREG.sha256` match.
2. **Username withheld** in one line of `PREREG_REVIEW_2026-12-18.md` (a folder-permissions listing).
3. **Names withheld:** in `AUDIT_TEST_2026-12-18.md`, the hand spot-check list keeps the names of players who became NHL
   regulars and replaces the others with class and position.

The freeze evidence (hashes committed before the test was opened, the read-once markers in `test/`, and their commit order)
lives in the private repository's history; `PREREG.sha256` and the `test/STARTED` and `test/RESULTS_COMPUTED` markers are copied
here unchanged. Numbers, code logic and wording are otherwise as frozen and as audited.
