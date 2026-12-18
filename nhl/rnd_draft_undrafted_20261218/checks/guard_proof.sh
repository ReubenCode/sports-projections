#!/usr/bin/env bash
# Undrafted study freeze-guard + read-once proof (as study A's checks/guard_proof.sh; extended after the pre-freeze review:
# L1 label-map check before the marker, L3 fetch + push of the marker). Builds a THROWAWAY git repo (with a throwaway bare
# "origin") in a temp folder holding copies of the frozen files, freezes it there, and runs undrafted.py's labels/run through
# checks/guard_harness.py with every data loader stubbed (nothing is read). The real study folder is never frozen or modified.
#   bash checks/guard_proof.sh  (run from the study folder)
set -u
SRC=$(cd "$(dirname "$0")/.." && pwd); S1=$(cd "$SRC/../rnd_draft_20261217" && pwd)
TMP=$(mktemp -d); R=$TMP/repo; ST=$R/nhl/rnd_draft_undrafted_20261218; PY=~/MLB2026_venv311/bin/python
mkdir -p $ST/recon $ST/checks $R/nhl/rnd_draft_20261217/frozen
cp $SRC/{PREREG.md,undrafted.py,recon.py,fetch_recon.py,DATA_MANIFEST.txt} $ST/
cp $SRC/recon/RECON_raw.md $ST/recon/
cp $SRC/checks/{repro_check.md,guard_harness.py,guard_proof.sh,guard_proof_2026-12-18.txt} $ST/checks/
cp $S1/{draft_lib.py,predictors.py,study.py,page_ratings_2005_2026.csv} $R/nhl/rnd_draft_20261217/
cp $S1/frozen/frozen_dev.json $R/nhl/rnd_draft_20261217/frozen/
git init -q --bare $TMP/origin.git
cd $R && git init -q -b main && git config user.name proof && git config user.email proof@localhost && git add -A \
  && git commit -qm "copies" && git remote add origin $TMP/origin.git && git push -q origin main && cd $ST
H() { $PY checks/guard_harness.py . "$@"; }
FREEZE="PREREG.md undrafted.py recon.py fetch_recon.py DATA_MANIFEST.txt recon/RECON_raw.md checks/repro_check.md checks/guard_proof.sh checks/guard_harness.py checks/guard_proof_2026-12-18.txt ../rnd_draft_20261217/draft_lib.py ../rnd_draft_20261217/predictors.py ../rnd_draft_20261217/study.py ../rnd_draft_20261217/frozen/frozen_dev.json ../rnd_draft_20261217/page_ratings_2005_2026.csv"
LABELS="# labels\n\n## Unmapped labels (no group in draft_lib): label, rows, games\n\n- FOO League: 3 rows, 30 GP\n- WC-B: 1 rows, 5 GP  [international event: stays unmapped]\n\n## Mapped groups with no frozen factor (own or family): group, rows, games\n"
echo "== 1. not frozen: run and labels"; H run; H labels
echo "== 2. record listing a name twice, committed"
{ echo "0000000000000000000000000000000000000000000000000000000000000000  undrafted.py"; sha256sum $FREEZE; } > PREREG.sha256
git add PREREG.sha256 && git commit -qm dup; H run
echo "== 3. record missing one frozen file (page_ratings CSV), committed"
sha256sum ${FREEZE% *} > PREREG.sha256; git add PREREG.sha256 && git commit -qm missing; H labels
echo "== 4. correct record committed, no label map yet: labels passes, run refuses"
sha256sum $FREEZE > PREREG.sha256; git add PREREG.sha256 && git commit -qm freeze; H labels; H run
echo "== 5. frozen_dev.json edited after the freeze (uncommitted)"
cp ../rnd_draft_20261217/frozen/frozen_dev.json $TMP/fz; echo " " >> ../rnd_draft_20261217/frozen/frozen_dev.json; H labels
cp $TMP/fz ../rnd_draft_20261217/frozen/frozen_dev.json
echo "== 6. undrafted.py edited and the edit committed (record not updated)"
cp undrafted.py $TMP/u; echo "# edit" >> undrafted.py; git commit -qam "edit code"; H labels
cp $TMP/u undrafted.py; git commit -qam "revert code"
echo "== 7. snapshot manifest line altered, record re-hashed and committed, real data check (REAL_CHECK=1)"
cp DATA_MANIFEST.txt $TMP/m; sed -i '1s/^6/0/' DATA_MANIFEST.txt; sha256sum $FREEZE > PREREG.sha256; git commit -qam "bad manifest"
REAL_CHECK=1 H labels
cp $TMP/m DATA_MANIFEST.txt; sha256sum $FREEZE > PREREG.sha256; git commit -qam "manifest restored"
echo "== 8. real manifests, real data check (REAL_CHECK=1): labels"; REAL_CHECK=1 H labels
echo "== 9. label map entries that must be refused BEFORE any marker (review L1)"
mkdir -p labels; printf "$LABELS" > labels/labels_raw.md
for MAP in '{"BAR League": "Sweden J20"}' '{"FOO League": "No Such Group"}' '{"WC-B": "Sweden J20"}' '{"OHL": "WHL"}' '{"High-MN": "Sweden J20"}'; do
  echo "$MAP" > label_map_undrafted.json; git add -A && git commit -qm "map $MAP"; echo "   map $MAP"; H run
done
echo "   run/ after these: $(ls run 2>/dev/null || echo '(none)')"
echo "== 10. valid map (listed label -> existing group) committed: run"
echo '{"FOO League": "Sweden J20"}' > label_map_undrafted.json; git add -A && git commit -qm "map ok"
H run; echo "   git log -1: $(git log -1 --format='%h %s')"; echo "   run/: $(ls run)"
echo "   origin main has the marker: $(git log -1 --format='%s' origin/main)"
echo "== 11. run again"; H run
echo "== 12. run/STARTED deleted from disk (uncommitted)"; rm run/STARTED; H run
echo "== 13. deletion committed"; git commit -qam "delete marker"; H run
echo "== 14. --crash-retry when only STARTED markers ever existed (allowed: a visible second attempt)"; H run --crash-retry
echo "   git log -1: $(git log -1 --format='%h %s')"
echo "== 15. an output written but not committed (run/results_raw.md), then --crash-retry"
echo out > run/results_raw.md; H run --crash-retry; rm run/results_raw.md
echo "== 16. RESULTS_COMPUTED committed then deleted (committed), --crash-retry"
echo r > run/RESULTS_COMPUTED; git add run/RESULTS_COMPUTED; git commit -qm rc; git rm -q run/RESULTS_COMPUTED; git commit -qm del
H run --crash-retry
echo "== 17. a fresh clone of origin (main carries the runs) on a new branch b2 that deletes run/: run there"
git clone -q $TMP/origin.git $TMP/c2 && cd $TMP/c2 && git config user.name proof && git config user.email proof@localhost
cd $TMP/c2/nhl/rnd_draft_undrafted_20261218
git checkout -q -b b2 && git rm -q -r run && git commit -qm "drop run/ on b2"; H run
cd $ST
OLD=$(git log --format=%H --grep="map ok" -1)
echo "== 18. review L3 (X1/X2): new origin and clone at the commit BEFORE any run; run in a second worktree on branch b"
echo "       (marker committed + pushed), remove that worktree and delete branch b locally, then run in the clone's main"
git init -q --bare $TMP/o2.git; git push -q $TMP/o2.git $OLD:refs/heads/main
git clone -q $TMP/o2.git $TMP/c3 && cd $TMP/c3 && git config user.name proof && git config user.email proof@localhost
git worktree add -q $TMP/wt -b b; ( cd $TMP/wt/nhl/rnd_draft_undrafted_20261218 && $PY checks/guard_harness.py . run )
echo "   origin branch b: $(git ls-remote $TMP/o2.git refs/heads/b | cut -c1-7)"
git worktree remove --force $TMP/wt; git branch -q -D b
cd $TMP/c3/nhl/rnd_draft_undrafted_20261218; $PY checks/guard_harness.py . run; cd $ST
echo "== 19. origin unreachable (remote renamed away): run refuses before the read-once check"
git worktree add -q $TMP/wt5 -b b5 $OLD; cd $TMP/wt5/nhl/rnd_draft_undrafted_20261218; git remote rename origin gone
$PY checks/guard_harness.py . run 2>&1 | head -2; git remote rename gone origin; cd $ST
echo "== 20. PREREG.sha256 history as the run lead prints it"
echo "   $(git log --format='%h %s' -- PREREG.sha256 | tr '\n' ';')"
rm -rf "$TMP"
