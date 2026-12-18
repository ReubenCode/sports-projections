"""Scratch harness: run dplus.py modes with every data loader replaced by a stub that raises, so no player page is read."""
import sys, os, runpy
mode = sys.argv[1]
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nhl", "rnd_draft_dplus_20261218")
sys.path.insert(0, here)
os.chdir(here)
import dplus
class WouldRun(Exception): pass
def stop(*a, **k): raise WouldRun("PASSED GUARD -> would now read player data (stubbed, nothing read)")
dplus.load_classes = stop
dplus.label_scan = stop
dplus.L.load_landing = stop
dplus.L.load_picks = stop
try:
    {"labels": dplus.labels, "test": dplus.test}[mode]()
except WouldRun as e:
    print(mode, ":", e)
except SystemExit as e:
    print(mode, ": EXIT", str(e)[:400])
