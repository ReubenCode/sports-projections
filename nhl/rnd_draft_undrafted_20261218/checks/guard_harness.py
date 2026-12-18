"""Scratch harness (from study A's checks/guard_harness_m2.py): run an undrafted.py mode with every data loader stubbed, so
no player page, list or bios file is read. A mode that gets past the freeze guard and the read-once check raises WouldRun at
the point where it would start reading data. Used ONLY inside the throwaway repo built by guard_proof.sh.

    python guard_harness.py <study folder> run|labels [--crash-retry]
REAL_CHECK=1: do not stub check_data (the three snapshot manifests are really hashed; bytes only, nothing parsed).
"""
import os
import sys

study, mode, extra = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
sys.path.insert(0, study)
os.chdir(study)
sys.argv = ["undrafted.py", mode] + extra
import undrafted as U  # noqa: E402


class WouldRun(Exception):
    pass


def stop(*a, **k):
    raise WouldRun("PASSED GUARD + READ-ONCE CHECK -> would now read data (stubbed, nothing read)")


for fn in ("load_records", "load_bios", "load_drafted", "population", "build_pseudo", "label_scan", "load_cs"):
    setattr(U, fn, stop)
U.L.load_landing = stop
U.L.load_picks = stop
if not os.environ.get("REAL_CHECK"):
    U.check_data = lambda: None
try:
    if mode == "run":
        U.run("--crash-retry" in extra)
    elif mode == "labels":
        U.labels()
except WouldRun as e:
    print(f"  {mode}: {e}")
except SystemExit as e:
    print(f"  {mode}: EXIT {str(e)[:400]}")
