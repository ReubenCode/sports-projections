#!/usr/bin/env bash
# Study A freeze-guard + read-once proof (review M2, L7). Builds a THROWAWAY git repo in a temp folder holding copies of the
# frozen files, freezes it there, and runs dplus.py's labels/test/forward through checks/guard_harness_m2.py with every data
# loader stubbed (nothing is read). The real study folder is never frozen or modified.
#   bash checks/guard_proof.sh  (run from the study folder)
set -u
SRC=$(cd "$(dirname "$0")/.." && pwd); S1=$(cd "$SRC/../rnd_draft_20261217" && pwd)
TMP=$(mktemp -d); R=$TMP/repo; ST=$R/nhl/rnd_draft_dplus_20261218; PY=~/MLB2026_venv311/bin/python
mkdir -p $ST/dev $ST/frozen $ST/checks $R/nhl/rnd_draft_20261217/dev $R/nhl/rnd_draft_20261217/frozen
cp $SRC/{PREREG.md,dplus.py,dev_dplus.py,DATA_MANIFEST.txt,power_order_check.py} $ST/
cp $SRC/dev/{dev_results.md,dev_frozen_candidates.json,dplus_dev_check.md,power_order_check.md} $ST/dev/
cp $SRC/frozen/frozen_dplus.json $ST/frozen/; cp $SRC/checks/guard_harness_m2.py $ST/checks/
cp $S1/{draft_lib.py,predictors.py,study.py} $R/nhl/rnd_draft_20261217/
cp $S1/dev/backtest_ratings_2005_2019.csv $R/nhl/rnd_draft_20261217/dev/; cp $S1/frozen/frozen_dev.json $R/nhl/rnd_draft_20261217/frozen/
cd $R && git init -q && git config user.name proof && git config user.email proof@localhost && git add -A && git commit -qm "copies" && cd $ST
H() { $PY checks/guard_harness_m2.py . "$@"; }
FREEZE="PREREG.md dplus.py dev_dplus.py frozen/frozen_dplus.json dev/dev_results.md dev/dev_frozen_candidates.json dev/dplus_dev_check.md DATA_MANIFEST.txt power_order_check.py dev/power_order_check.md ../rnd_draft_20261217/draft_lib.py ../rnd_draft_20261217/predictors.py ../rnd_draft_20261217/study.py ../rnd_draft_20261217/dev/backtest_ratings_2005_2019.csv ../rnd_draft_20261217/frozen/frozen_dev.json"
echo "== 1. not frozen: test"; H test
echo "== 2. record listing a name twice (L7), committed"
{ echo "0000000000000000000000000000000000000000000000000000000000000000  dplus.py"; sha256sum $FREEZE; } > PREREG.sha256
git add PREREG.sha256 && git commit -qm dup; H test
echo "== 3. correct record + label map + labels output committed: test"
sha256sum $FREEZE > PREREG.sha256; mkdir -p labels; echo x > labels/labels_dplus_raw.md; echo '{}' > label_map_dplus.json
git add -A && git commit -qm freeze; H test; echo "   git log -1: $(git log -1 --format='%h %s')"; echo "   test/: $(ls test)"
echo "== 4. test again"; H test
echo "== 5. test/STARTED deleted from disk (uncommitted deletion)"; rm test/STARTED; H test
echo "== 6. deletion committed"; git commit -qam "delete marker"; H test
echo "== 7. --crash-retry when only STARTED markers ever existed (allowed: a visible second attempt)"; H test --crash-retry
echo "   git log -1: $(git log -1 --format='%h %s')"
echo "== 8. an output written but not committed (test_results_raw.md), then --crash-retry"
echo out > test/test_results_raw.md; H test --crash-retry
echo "== 9. that hand-made output deleted (reviewer case D2), then test and --crash-retry. The retry passes here only because no RESULTS_COMPUTED marker exists; the script never writes an output before committing that marker (case 10)"; rm test/test_results_raw.md; H test; H test --crash-retry
echo "== 10. RESULTS_COMPUTED marker committed (script commits it before writing outputs), outputs deleted, --crash-retry"
echo r > test/RESULTS_COMPUTED; git add test/RESULTS_COMPUTED; git commit -qm rc; git rm -q test/RESULTS_COMPUTED; git commit -qm del; H test --crash-retry
echo "== 11. forward 2022 (fake new full pull, close date moved to the past)"
mkdir -p $TMP/fake_backup/nhl_draft_20270503/cache/landing
echo '{"last_complete": "2027-05-03", "mode": "full"}' > $TMP/fake_backup/nhl_draft_20270503/cache/pull_state.json
export FAKE_ROOT=$TMP/fake_backup FAKE_OUT=$TMP/fake_backup/nhl_draft_20270503/cache
H forward; echo "   git log -1: $(git log -1 --format='%h %s')"
echo "== 12. forward 2022 again"; H forward
echo "== 13. forward/STARTED_2022 deleted and the deletion committed"; git rm -q forward/STARTED_2022; git commit -qm del; H forward
echo "== 14. forward with a weekly (not full) pull"; echo '{"last_complete": "2027-05-03", "mode": "weekly"}' > $FAKE_OUT/pull_state.json
rm -rf forward; H forward
echo "== 15. PREREG.sha256 history as the test lead prints it (review L8; a re-hash after the freeze is allowed by design and shows here)"
echo "   PREREG.sha256 history: $(git log --format='%h %s' -- PREREG.sha256 | tr '\n' ';')"
rm -rf "$TMP"
