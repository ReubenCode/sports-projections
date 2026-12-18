"""Scratch harness (extends review_20261218/guard_harness.py): run a dplus.py mode with every data loader stubbed, so no
player page and no outcome is read. A mode that gets past the guard and the read-once check raises WouldRun at the point
where it would start reading data. Used ONLY inside the throwaway repo built by guard_proof.sh.

    python guard_harness_m2.py <study folder> test|labels|forward [--crash-retry]
FAKE_ROOT / FAKE_OUT (forward only): a fake ~/rnd_data_backup and a fake new pull inside it; FWD_CLOSE is moved to the past.
"""
import os
import sys
from datetime import date

study, mode, extra = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
sys.path.insert(0, study)
os.chdir(study)
sys.argv = ["dplus.py", mode] + extra
import dplus  # noqa: E402


class WouldRun(Exception):
    pass


def stop(*a, **k):
    raise WouldRun("PASSED GUARD + READ-ONCE CHECK -> would now read player data (stubbed, nothing read)")


dplus.load_classes = stop
dplus.label_scan = stop
dplus.forward_core = stop
dplus.L.load_landing = stop
dplus.L.load_picks = lambda *a, **k: []          # pick lists: nothing (forward's page-date check then lists no pages)
dplus.check_data = lambda: None                  # the snapshot is not hashed in the harness
if os.environ.get("FAKE_ROOT"):
    dplus.BACKUP_ROOT = os.environ["FAKE_ROOT"]
    dplus.FWD_CLOSE = {2022: date(2020, 5, 1), 2023: date(2021, 5, 1)}
try:
    if mode == "test":
        dplus.test("--crash-retry" in extra)
    elif mode == "labels":
        dplus.labels()
    elif mode == "forward":
        dplus.forward(2022, os.environ["FAKE_OUT"], "--crash-retry" in extra)
except WouldRun as e:
    print(f"  {mode}: {e}")
except SystemExit as e:
    print(f"  {mode}: EXIT {str(e)[:300]}")
