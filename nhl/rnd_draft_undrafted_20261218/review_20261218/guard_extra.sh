#!/usr/bin/env bash
# Reviewer scratch: one extra read-once scenario. Throwaway repo, all loaders stubbed (checks/guard_harness.py), nothing read.
set -u
SRC=$(cd "$(dirname "$0")/.." && pwd)
S1=$SRC/../rnd_draft_20261217
TMP=$(mktemp -d); R=$TMP/repo; ST=$R/nhl/rnd_draft_undrafted_20261218; PY=~/MLB2026_venv311/bin/python
mkdir -p $ST/recon $ST/checks $R/nhl/rnd_draft_20261217/frozen
cp $SRC/{PREREG.md,undrafted.py,recon.py,fetch_recon.py,DATA_MANIFEST.txt} $ST/
cp $SRC/recon/RECON_raw.md $ST/recon/; cp $SRC/checks/{repro_check.md,guard_harness.py} $ST/checks/
cp $S1/{draft_lib.py,predictors.py,study.py,page_ratings_2005_2026.csv} $R/nhl/rnd_draft_20261217/
cp $S1/frozen/frozen_dev.json $R/nhl/rnd_draft_20261217/frozen/
cd $R && git init -q -b main && git config user.name proof && git config user.email proof@localhost && git add -A && git commit -qm copies && cd $ST
FREEZE="PREREG.md undrafted.py recon.py fetch_recon.py DATA_MANIFEST.txt recon/RECON_raw.md checks/repro_check.md ../rnd_draft_20261217/draft_lib.py ../rnd_draft_20261217/predictors.py ../rnd_draft_20261217/study.py ../rnd_draft_20261217/frozen/frozen_dev.json ../rnd_draft_20261217/page_ratings_2005_2026.csv"
sha256sum $FREEZE > PREREG.sha256; mkdir -p labels; echo x > labels/labels_raw.md; echo '{}' > label_map_undrafted.json
git add -A && git commit -qm "freeze + labels"
echo "== X1. run in a second worktree on branch b"
git worktree add -q $TMP/wt -b b
( cd $TMP/wt/nhl/rnd_draft_undrafted_20261218 && $PY checks/guard_harness.py . run )
echo "   branch b: $(git log -1 --format='%s' b)"
echo "== X2. remove that worktree and delete branch b, then run in the main worktree"
git worktree remove --force $TMP/wt; git branch -q -D b
$PY checks/guard_harness.py . run
rm -rf "$TMP"
