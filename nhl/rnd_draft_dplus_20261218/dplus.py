#!/usr/bin/env python3
"""NHL draft study A (D+1 / D+2 scoring vs NHL careers): the TEST script. PREREG.md in this folder is binding.

    PY=~/MLB2026_venv311/bin/python
    $PY dplus.py dev [--rerun-dev]   # dev classes 2005-2013 ONLY: frozen/frozen_dplus.json + dev/dplus_dev_check.md
                                     #   (refuses once frozen_dplus.json is committed: not byte-reproducible, review L10)
    $PY dplus.py guard               # freeze-guard status only; reads no player data
    $PY dplus.py manifest            # pre-freeze: DATA_MANIFEST.txt = sha256 manifest of the 12/17 snapshot (bytes only)
    $PY dplus.py labels              # PREREG s10 step 4 (after the freeze): league labels without a factor in D+1/D+2 rows of
                                     #   2014-2019 draftees; no metric, no outcome
    $PY dplus.py test                # PREREG s10 step 5: ONCE. Refuses if test/ holds any file or has any git history;
                                     #   writes + commits test/STARTED before reading data; commits its outputs itself
    $PY dplus.py forward --cls 2022 --outcome-cache DIR   # PREREG s5 forward check; refuses before the window closes;
                                     #   same read-once markers (forward/STARTED_<cls>)
    --crash-retry                    # test/forward: a visible second attempt after a crash fix (only markers may exist)

Raw data: ONLY the read-only 12/17 snapshot ~/rnd_data_backup/nhl_draft_20261217/cache (records.nhl.com draft lists +
api-web.nhle.com player landing pages). Any other $PE_DRAFT_CACHE is refused. No network calls.

Freeze guard (labels / test / forward): PREREG.sha256 (sha256sum format) must list every file in FREEZE_FILES once, with the
sha256 of the file on disk now, the modules actually imported must be those files, and the record + every frozen file (+ the
label map for test/forward) must be committed with no local change; the snapshot must still match DATA_MANIFEST.txt. Until
then these modes exit before any player page is opened.

Dev mode reads exactly what dev_dplus.py reads (pick lists 2005-2019 for the re-draft rule; landing pages of 2005-2013
draftees only, any other playerId raises). It (1) rebuilds the dev frame through the frozen path used at test time
(load_classes + frame with frozen factors / stats / imputation from JSON) and asserts it equals dev_dplus.py's frame,
(2) recomputes the leave-one-class-out dev tables and checks each row verbatim against dev/dev_results.md, (3) runs the test
report function on dev LOCO predictions (code exercise; dev numbers), (4) MED 3 sensitivity on dev: the stats rating
rebuilt from 2005-2013 draftees only. --rerun-dev also re-runs dev_dplus.main() into a temp folder and byte-compares its
two output files with the committed ones (includes the power simulation; slow).
"""
import argparse
import filecmp
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import warnings
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd
from scipy.stats import t as tdist

HERE = os.path.dirname(os.path.abspath(__file__))
S1_REL = os.path.join("..", "rnd_draft_20261217")
BACKUP_ROOT = os.path.expanduser("~/rnd_data_backup")
BACKUP_CACHE = os.path.join(BACKUP_ROOT, "nhl_draft_20261217", "cache")
_env = os.environ.get("PE_DRAFT_CACHE")
if _env is not None and os.path.realpath(_env) != os.path.realpath(BACKUP_CACHE):
    sys.exit(f"PE_DRAFT_CACHE={_env}: this study reads only {BACKUP_CACHE} (read-only 12/17 snapshot); unset it")
os.environ["PE_DRAFT_CACHE"] = BACKUP_CACHE
sys.path.insert(0, HERE)
import dev_dplus as DD  # noqa: E402  (inserts ../rnd_draft_20261217 into sys.path; imports draft_lib, predictors, study)

L, P, S = DD.L, DD.P, DD.S
assert os.path.realpath(S.CACHE) == os.path.realpath(BACKUP_CACHE), S.CACHE
warnings.filterwarnings("ignore")

DEV_FIRST, DEV_LAST = DD.DEV_FIRST, DD.DEV_LAST            # 2005, 2013
TEST = tuple(range(2014, 2020))                            # primary test classes (PREREG s0)
REDRAFT_THROUGH = 2026                                     # a player drafted twice counts in his LATER class
FWD_CLOSE = {2022: date(2027, 5, 1), 2023: date(2028, 5, 1)}   # y5 window = seasons Y..Y+4; read after that regular season
NHL_D1_MAX, SEED = DD.NHL_D1_MAX, DD.SEED
FAIL_FLOOR = 0.010                                         # PREREG s4: FAIL if the AUC-gain CI upper end < +0.010
T_LOWER_CONDITION = True                                   # review M1, owner decision D4 (12/18): PASS also needs the
                                                           # t-interval over the per-class AUC gains to have its lower end > 0
MIN_POS = 5                                                # PREREG s4: AUC gain > 0 in >= 5 of the 6 test classes
NBOOT = 2000
M0, M1, M2, SLOT = DD.M0, DD.M1, DD.M2, DD.SLOT
M1N = M0 + ["dp1_noage_f", "dp1_missing"]                  # no-age-step version (secondary, PREREG s2)
M0RB = [c if c != "h1_rating" else "h1_rb" for c in M0]     # MED 3 sensitivity: rating rebuilt from 2005-2013 only
M1RB = M0RB + ["dp1_f", "dp1_missing"]
IMPUTE = [("dp1", "dp1_raw", ["prod", "prod_d1_f", "age_in_class", "overage_years"]),
          ("dp2", "dp2_raw", ["prod", "prod_d1_f", "age_in_class", "overage_years", "dp1_f"]),
          ("dp1_noage", "dp1_noage_raw", ["prod", "prod_d1_f", "age_in_class", "overage_years"])]

FROZEN_DIR = os.path.join(HERE, "frozen")
FROZEN_JSON = os.path.join(FROZEN_DIR, "frozen_dplus.json")
RECORD = "PREREG.sha256"
LABEL_MAP = "label_map_dplus.json"                         # PREREG s10 step 4 (written after `labels`, committed before test)
LABELS_OUT = os.path.join("labels", "labels_dplus_raw.md")
TEST_DIR, FWD_DIR = "test", "forward"
TEST_OUT = os.path.join(TEST_DIR, "test_results_raw.md")
DATA_MANIFEST = "DATA_MANIFEST.txt"                        # sha256 manifest of the 12/17 snapshot (review L4)
FREEZE_FILES = ["PREREG.md", "dplus.py", "dev_dplus.py", "frozen/frozen_dplus.json", "dev/dev_results.md",
                "dev/dev_frozen_candidates.json", "dev/dplus_dev_check.md", DATA_MANIFEST, "power_order_check.py",
                "dev/power_order_check.md",
                f"{S1_REL}/draft_lib.py", f"{S1_REL}/predictors.py", f"{S1_REL}/study.py",
                f"{S1_REL}/dev/backtest_ratings_2005_2019.csv", f"{S1_REL}/frozen/frozen_dev.json"]
BACKTEST_CSV = os.path.join(HERE, S1_REL, "dev", "backtest_ratings_2005_2019.csv")
S1_FROZEN = os.path.join(HERE, S1_REL, "frozen", "frozen_dev.json")


# ==== freeze guard ==========================================================================================================
def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _git(*args):
    return subprocess.run(["git", "-C", HERE] + list(args), capture_output=True, text=True)


def freeze_problems(extra=()):
    """Empty list = frozen. Checks: record exists, lists every FREEZE_FILES entry, every hash matches the file now, the
    imported modules are those files, and record + frozen files + `extra` are committed with no local change."""
    rec = os.path.join(HERE, RECORD)
    if not os.path.exists(rec):
        return [f"no freeze record {RECORD} in {HERE} (PREREG s10 step 3 not done)"]
    listed, out = {}, []
    for line in open(rec):
        if line.strip():
            h, name = line.split(None, 1)
            name = os.path.normpath(name.strip().lstrip("*"))
            if name in listed:
                out.append(f"{name}: listed twice in {RECORD} (review L7)")
            listed[name] = h
    for f in FREEZE_FILES:
        p = os.path.join(HERE, f)
        if os.path.normpath(f) not in listed:
            out.append(f"{f}: not listed in {RECORD}")
        elif not os.path.exists(p):
            out.append(f"{f}: missing")
        elif _sha(p) != listed[os.path.normpath(f)]:
            out.append(f"{f}: sha256 differs from {RECORD}")
    for mod, f in ((sys.modules[__name__], "dplus.py"), (DD, "dev_dplus.py"), (L, f"{S1_REL}/draft_lib.py"),
                   (P, f"{S1_REL}/predictors.py"), (S, f"{S1_REL}/study.py")):
        if os.path.realpath(mod.__file__) != os.path.realpath(os.path.join(HERE, f)):
            out.append(f"imported {mod.__name__} from {mod.__file__}, not the frozen {f}")
    paths = [RECORD] + FREEZE_FILES + list(extra)
    for f in [RECORD] + list(extra):
        if not os.path.exists(os.path.join(HERE, f)):
            out.append(f"{f}: missing")
    st = _git("status", "--porcelain", "--", *paths)
    if st.returncode != 0:
        out.append("git status failed: " + st.stderr.strip())
    elif st.stdout.strip():
        out.append("not committed / changed: " + "; ".join(st.stdout.strip().splitlines()))
    for f in [RECORD] + FREEZE_FILES + list(extra):
        if os.path.exists(os.path.join(HERE, f)) and not _git("log", "-1", "--format=%H", "--", f).stdout.strip():
            out.append(f"{f}: never committed")
    return out


def require_frozen(extra=()):
    pr = freeze_problems(extra)
    if pr:
        sys.exit("REFUSING: the prereg is not frozen (no player page opened):\n  - " + "\n  - ".join(pr))


def data_manifest(cache=BACKUP_CACHE):
    """(aggregate sha256, file count) of the snapshot: sha256 of the sorted lines '<sha256>  ./<path>' + newline, i.e.
    `cd cache && find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum`. Reads bytes only; parses nothing."""
    lines = []
    for root, _, files in os.walk(cache):
        for f in files:
            pth = os.path.join(root, f)
            lines.append((("./" + os.path.relpath(pth, cache)).encode(), _sha(pth)))
    lines.sort()
    body = b"".join(h.encode() + b"  " + r + b"\n" for r, h in lines)
    return hashlib.sha256(body).hexdigest(), len(lines)


def check_data():
    """Refuse unless the 12/17 snapshot still matches the frozen manifest (review L4)."""
    want = open(os.path.join(HERE, DATA_MANIFEST)).read().split()[0]
    got, n = data_manifest()
    if got != want:
        sys.exit(f"REFUSING: {BACKUP_CACHE} no longer matches {DATA_MANIFEST} ({got[:12]}... vs {want[:12]}..., {n} files)")


def _commit(paths, msg):
    a = _git("add", "-f", "--", *paths)
    c = _git("commit", "-q", "-m", msg, "--", *paths)
    if a.returncode or c.returncode:
        sys.exit(f"REFUSING: could not commit {paths}: {(a.stderr + c.stderr).strip()}")
    return _git("rev-parse", "--short", "HEAD").stdout.strip()


def _ever(spec):
    """Paths matching `spec` that are on disk now or appear in any commit or reflog entry (review M2)."""
    hist = _git("log", "--all", "--reflog", "--name-only", "--format=", "--", spec).stdout.split()
    return set(hist)


def start_attempt(folder, tag, retry, match):
    """Read-once (review M2). Refuse if any file of this run is on disk in `folder` or was ever committed; with `retry`
    (crash fix, PREREG P2) only STARTED markers may exist. Then write + COMMIT a STARTED marker before any data is read."""
    d = os.path.join(HERE, folder)
    disk = {os.path.join(folder, f) for f in (os.listdir(d) if os.path.isdir(d) else []) if match(f)}
    rel_here = os.path.relpath(HERE, _git("rev-parse", "--show-toplevel").stdout.strip())
    hist = {os.path.relpath(x, rel_here) for x in _ever(f"{folder}/") if match(os.path.basename(x))}
    seen = disk | hist
    markers = {x for x in seen if os.path.basename(x).startswith(tag)}
    if seen and not retry:
        sys.exit(f"REFUSING: read once (review M2): {sorted(seen)} on disk or in git history. A crash fix re-runs only with "
                 "--crash-retry (PREREG P2).")
    if retry and (seen - markers or not markers):
        sys.exit(f"REFUSING --crash-retry: an output exists or existed ({sorted(seen - markers)}), or no earlier attempt.")
    name = os.path.join(folder, tag + (f"_{len(markers) + 1}" if markers else ""))
    head = _git("rev-parse", "HEAD").stdout.strip()
    hashlog = _git("log", "--format=%h %ad %s", "--date=iso", "--", RECORD).stdout.strip()
    os.makedirs(d, exist_ok=True)
    open(os.path.join(HERE, name), "w").write(
        f"started {datetime.now(timezone.utc).isoformat(timespec='seconds')}\nHEAD {head}\nargv {' '.join(sys.argv)}\n"
        f"{RECORD} history:\n{hashlog}\n")
    _commit([name], f"study A: {name} (dplus.py; written and committed before any data is read)")
    return name, head, hashlog


def results_computed(folder, name):
    """Commit a marker once results exist in memory, before any output is written: --crash-retry is refused after this."""
    path = os.path.join(folder, name)
    open(os.path.join(HERE, path), "w").write(f"results computed {datetime.now(timezone.utc).isoformat(timespec='seconds')}\n")
    _commit([path], f"study A: {path} (dplus.py; results computed, outputs follow)")


# ==== loading ===============================================================================================================
def load_classes(first, last, redraft_through=REDRAFT_THROUGH):
    """Drafted players of classes first..last (a player drafted again in a later class, up to `redraft_through`, belongs to
    that later class and is left out here). Only these players' landing pages can be opened; any other raises."""
    L.CACHE = S.CACHE
    picks = [p for p in L.load_picks(first, redraft_through) if p.get("playerId")]
    later = {p["playerId"] for p in picks if p["draftYear"] > last}
    keep = [p for p in picks if first <= p["draftYear"] <= last and p["playerId"] not in later]
    allowed = {p["playerId"] for p in keep}
    orig_picks, orig_landing = L.load_picks, L.load_landing

    def guarded(pid):
        if pid not in allowed:
            raise RuntimeError(f"guard: landing page {pid} is not a {first}-{last} draftee")
        return orig_landing(pid)
    L.load_picks = lambda *a, **k: list(keep)
    L.load_landing = guarded
    try:
        df, unmapped, rows = L.build(last_class=last, keep_rows=True)
    finally:
        L.load_picks, L.load_landing = orig_picks, orig_landing
    df = df[df["loaded"] == True].copy()  # noqa: E712
    assert df.year.between(first, last).all()
    return df, unmapped, rows, len({p["playerId"] for p in picks if first <= p["draftYear"] <= last} & later)


def add_outcomes(df, rows):
    """gp7 (from draft_lib.build) -> reg; NHL GP in Y..Y+4 -> y5 (same code as dev_dplus.load_dev)."""
    df["gp5"] = [sum(s["gp"] for s in rows[p.pid] if s["abbrev"] == "NHL" and p.year <= s["season"] <= p.year + 4)
                 for p in df.itertuples()]
    df["y5"] = (df.gp5 >= 100).astype(int)
    df["reg"] = (df.gp7 >= 200).astype(int)
    return df


def remap_post_rows(F, rows, label_map):
    """Apply the step-4 label map (label -> EXISTING group) to D+1/D+2 rows only (seasons Y and Y+1)."""
    if not label_map:
        return rows
    grp = {}
    for lab, g in label_map.items():
        if intl_event(lab):
            sys.exit(f"label map: {lab} is an international event and stays unmapped (review L3)")
        hit = [v for v in L.LEAGUE.values() if v[0] == g]
        if not hit:
            sys.exit(f"label map: {lab} -> {g}: no such existing group")
        grp[lab] = hit[0]
    out = dict(rows)
    for p in F.itertuples():
        rs = []
        for s in rows[p.pid]:
            if s["season"] in (p.year, p.year + 1) and s["group"] is None and s["abbrev"] in grp:
                s = dict(s, group=grp[s["abbrev"]][0], family=grp[s["abbrev"]][1])
            rs.append(s)
        out[p.pid] = rs
    return out


# ==== frozen feature path ===================================================================================================
def fit_impute(F):
    """Same arithmetic as dev_dplus.impute_dp (fit on every rated dev skater with a line), returning the coefficients."""
    fits = {}
    for k, raw, cols in IMPUTE:
        ok = F[raw].notna()
        A = np.column_stack([np.ones(ok.sum()), F.loc[ok, cols].astype(float).values])
        b, *_ = np.linalg.lstsq(A, F.loc[ok, raw].values, rcond=None)
        fits[k] = {"raw": raw, "cols": cols, "b": b.tolist()}
        F = apply_impute(F, {k: fits[k]})
    return F, fits


def apply_impute(F, fits):
    for k, raw, cols in IMPUTE:
        if k not in fits:
            continue
        b = np.array(fits[k]["b"])
        pred = np.column_stack([np.ones(len(F)), F[cols].astype(float).values]) @ b
        if k != "dp1_noage":
            F[f"{k}_missing"] = F[raw].isna().astype(int)
        F[f"{k}_f"] = F[raw].fillna(pd.Series(pred, index=F.index))
    return F


def frame(df, rows, fr, rating, rb=None, label_map=None):
    """Rated skaters with every model input, built ONLY from frozen dev objects (factors, feature stats, imputation).
    rating: DataFrame pid, h1_rating. rb: DataFrame pid, h1_rb (dev LOCO values); None = apply the frozen rebuilt ridge."""
    F, _ = S.build_features(df, fr["factors"], fr["feature_stats"])
    if rb is None:
        F["h1_rb"] = S.h1_predict(fr["rebuilt_h1"], F)
    else:
        F = F.merge(rb, on="pid", how="left").set_index(F.index)
    F = F.merge(rating, on="pid", how="left").set_index(F.index)
    F = F[F.rated & F.h1_rating.notna()].copy()
    F = DD.post_draft(F, remap_post_rows(F, rows, label_map), fr["factors"])
    return apply_impute(F, fr["impute"])


def backtest_rating(years):
    bt = pd.read_csv(BACKTEST_CSV, usecols=["year", "pid", "pred_log_pick"])
    bt = bt[bt.year.isin(list(years))]
    return bt[["pid", "pred_log_pick"]].rename(columns={"pred_log_pick": "h1_rating"})


def pops(F, g):
    d = F[(F.pos == g) & (F.nhl_gp_dp1 <= NHL_D1_MAX)].copy()
    return d, d[d.nhl_gp_dp2 <= NHL_D1_MAX].copy()


PRIMARY_KEYS = {"slot": SLOT, "m0": M0, "m1": M1, "m1_noage": M1N, "m0_rb": M0RB, "m1_rb": M1RB}
D2_KEYS = {"m0_d2": M0, "m1_d2": M1, "m2": M2}


def fit_models(F):
    out = {}
    for g in "FD":
        d, d2 = pops(F, g)
        for y in ("reg", "y5"):
            m = {k: S.fit_logit(d, cols, y) for k, cols in PRIMARY_KEYS.items()}
            m.update({k: S.fit_logit(d2, cols, y) for k, cols in D2_KEYS.items()})
            out[f"{g}_{y}"] = m
    return out


def frozen_preds(F, models):
    pr = {}
    for g in "FD":
        d, d2 = pops(F, g)
        for y in ("reg", "y5"):
            for k in PRIMARY_KEYS:
                pr[(g, y, k)] = pd.Series(S.logit_apply(models[f"{g}_{y}"][k], d), index=d.index)
            for k in D2_KEYS:
                pr[(g, y, k)] = pd.Series(S.logit_apply(models[f"{g}_{y}"][k], d2), index=d2.index)
    return pr


def loco_preds(F, classes):
    """Leave-one-class-out predictions (dev only), same loops as dev_dplus.main()."""
    pr = {}
    for g in "FD":
        d, d2 = pops(F, g)
        for y in ("reg", "y5"):
            for k in list(PRIMARY_KEYS) + list(D2_KEYS):
                pr[(g, y, k)] = pd.Series(np.nan, index=(d2 if k in D2_KEYS else d).index)
            for c in classes:
                tr, te = d[d.year != c], d[d.year == c]
                for k, cols in PRIMARY_KEYS.items():
                    pr[(g, y, k)].loc[te.index] = S.logit_apply(S.fit_logit(tr, cols, y), te)
                tr2, te2 = d2[d2.year != c], d2[d2.year == c]
                for k, cols in D2_KEYS.items():
                    pr[(g, y, k)].loc[te2.index] = S.logit_apply(S.fit_logit(tr2, cols, y), te2)
    return pr


def thirds_fit(F):
    out = {}
    for g in "FD":
        d, _ = pops(F, g)
        dl = d[d.dp1_missing == 0]
        A = np.column_stack([np.ones(len(dl)), dl.log_pick, dl.log_pick2])
        b, *_ = np.linalg.lstsq(A, dl.dp1_raw.values, rcond=None)
        cuts = (dl.dp1_raw - A @ b).quantile([1 / 3, 2 / 3]).values
        out[g] = {"coef": b.tolist(), "cuts": cuts.tolist()}
    return out


# ==== metrics + report (identical code for dev LOCO predictions and the test) ==============================================
def player_boot(y, p0, p1, n=NBOOT, seed=SEED):
    rng = np.random.default_rng(seed)
    ga, gl = [], []
    for _ in range(n):
        s = rng.integers(0, len(y), len(y))
        a, b = DD.gains(y[s], p0[s], p1[s])
        ga.append(a); gl.append(b)
    q = lambda v: (float(np.nanquantile(v, .025)), float(np.nanquantile(v, .975)))  # noqa: E731
    return q(ga), q(gl)


def class_gains(d, p0, p1, y):
    return {c: DD.gains(d[y].values[(d.year == c).values], p0[(d.year == c).values], p1[(d.year == c).values])
            for c in sorted(d.year.unique())}


def t_interval(vals):
    v = np.array([x for x in vals if not np.isnan(x)])
    if len(v) < 2:
        return np.nan, (np.nan, np.nan), len(v)
    h = tdist.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    return float(v.mean()), (float(v.mean() - h), float(v.mean() + h)), len(v)


def rule_call(ci_auc, ll_pt, k_pos, min_pos, t_lo=np.nan):
    """PREREG s4 rule 'A + guard', order by owner decision 12/18 (PREREG s13 D1): FAIL is checked FIRST (CI upper end below
    +0.010; a CI wholly between 0 and +0.010 is 'FAIL (real but too small to use)'), then PASS, else INCONCLUSIVE.
    T_LOWER_CONDITION (review M1, owner decision D4 12/18: True) adds 't-interval lower end > 0' to PASS."""
    if ci_auc[1] < FAIL_FLOOR:
        return "FAIL (real but too small to use)" if ci_auc[0] > 0 else "FAIL"
    if ci_auc[0] > 0 and ll_pt > 0 and k_pos >= min_pos and (not T_LOWER_CONDITION or t_lo > 0):
        return "PASS"
    return "INCONCLUSIVE"


def recal_ll_gain(y, p0, p1):
    """Review L9 (secondary): log-loss gain after an intercept-only recalibration of each model on these players."""
    from scipy.optimize import minimize_scalar
    lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))  # noqa: E731
    best = [minimize_scalar(lambda c: DD.ll(y, 1 / (1 + np.exp(-(lg(p) + c)))), bounds=(-5, 5), method="bounded").fun
            for p in (p0, p1)]
    return best[0] - best[1]


def fmt_ci(pt, ci, nd=4):
    return f"{pt:+.{nd}f} ({ci[0]:+.{nd}f} to {ci[1]:+.{nd}f})"


FAM4 = {L.FAM_CHL: "CHL", L.FAM_NCAA: "NCAA", L.FAM_EUTOP: "European men's", L.FAM_EU2: "European men's",
        L.FAM_EULOW: "European men's"}


def report(F, pr, fr, classes, min_pos, title, lead=()):
    """Every table of PREREG s4-s5 from predictions `pr` (frozen models at test time; LOCO in the dev check)."""
    out = [f"# {title}", ""] + list(lead)
    res = {}
    # populations
    tab = []
    for g in "FD":
        dg = F[F.pos == g]
        big = dg[dg.nhl_gp_dp1 > NHL_D1_MAX]
        d, d2 = pops(F, g)
        tab.append([g, len(dg), len(big), f"{big.reg.mean():.3f}" if len(big) else "-", int(big.reg.sum()), len(d),
                    int(d.reg.sum()), f"{d.reg.mean():.3f}", int(d.y5.sum()), f"{d.dp1_missing.mean():.3f}", len(d2),
                    int(d2.reg.sum()), f"{d2.dp2_missing.mean():.3f}"])
        res[f"{g}_set_aside"] = {"n": len(big), "regulars": int(big.reg.sum())}
    out += ["## Populations", "", L.md(["Pos", "rated", "10+ NHL GP in D+1 (set aside)", "their 200+ in 7 rate", "their regulars",
                                        "primary pop", "200+ in 7", "rate", "100+ in 5", "no D+1 line", "D+2 pop", "200+ in 7",
                                        "no D+2 line"], tab), ""]

    def block(g, y, k0, k1, pop="d"):
        d = pops(F, g)[0 if pop == "d" else 1]
        p0, p1 = pr[(g, y, k0)].loc[d.index].values, pr[(g, y, k1)].loc[d.index].values
        yv = d[y].values
        a, l_ = DD.gains(yv, p0, p1)
        ci_a, ci_l = DD.cluster_boot(d, p0, p1, y, n=NBOOT, seed=SEED)
        return dict(d=d, p0=p0, p1=p1, n=len(d), ev=int(yv.sum()), a=a, l=l_, ci_a=ci_a, ci_l=ci_l,
                    auc0=DD.auc(yv, p0), auc1=DD.auc(yv, p1))

    # H1 + the same rule for D (secondary)
    for g in "FD":
        b = block(g, "reg", "m0", "m1")
        cg = class_gains(b["d"], b["p0"], b["p1"], "reg")
        k_pos = sum(1 for v in cg.values() if v[0] > 0)
        tm, tci, tn = t_interval([v[0] for v in cg.values()])
        call = rule_call(b["ci_a"], b["l"], k_pos, min_pos, tci[0])
        pb_a, pb_l = player_boot(b["d"]["reg"].values, b["p0"], b["p1"])
        rl = recal_ll_gain(b["d"]["reg"].values, b["p0"], b["p1"])
        aus = DD.auc(b["d"].reg.values, pr[(g, "reg", "slot")].loc[b["d"].index].values)
        res[f"{g}_reg"] = {"n": b["n"], "events": b["ev"], "auc_slot": aus, "auc_m0": b["auc0"], "auc_m1": b["auc1"],
                           "auc_gain": b["a"], "auc_ci": b["ci_a"], "ll_gain": b["l"], "ll_ci": b["ci_l"],
                           "classes_positive": k_pos, "n_classes": len(cg), "call": call, "player_boot_auc": pb_a,
                           "player_boot_ll": pb_l, "t_interval_auc": [tm, list(tci), tn], "recal_ll_gain": rl,
                           "t_lower_condition": T_LOWER_CONDITION,
                           "class_gains": {int(c): [float(v[0]), float(v[1])] for c, v in cg.items()}}
        head = ("## H1 (PRIMARY): forwards, D+1, 200+ NHL GP in 7, M1 vs M0" if g == "F" else
                "## Defensemen, D+1, 200+ in 7, M1 vs M0 (SECONDARY, same rule, no call on the study)")
        out += [head, "",
                f"n {b['n']}, regulars {b['ev']}. AUC slot {aus:.3f} / M0 {b['auc0']:.3f} / M1 {b['auc1']:.3f}.",
                f"AUC gain {fmt_ci(b['a'], b['ci_a'])} (class-cluster bootstrap {NBOOT}, seed {SEED}).",
                f"Log-loss gain {fmt_ci(b['l'], b['ci_l'])} (+ = M1 better).",
                f"Classes with a positive AUC gain: {k_pos} of {len(cg)} (needed: {min_pos}). t-interval lower end > 0 "
                f"required for PASS: {'yes' if T_LOWER_CONDITION else 'no'} (review M1).",
                f"**Call (rule A + guard; FAIL checked first): {call}**", "",
                "Next to the call (secondary, specified before the run; they do not change the call): per-player bootstrap "
                f"AUC gain {fmt_ci(b['a'], pb_a)}, log-loss {fmt_ci(b['l'], pb_l)}; t-interval over the {tn} per-class AUC "
                f"gains: mean {tm:+.4f} (95% {tci[0]:+.4f} to {tci[1]:+.4f}). Log-loss gain after an intercept-only "
                f"recalibration of both models on these classes (review L9): {rl:+.4f}.", "",
                L.md(["class", "n", "regulars", "AUC gain M1 vs M0", "log-loss gain"],
                     [[c, int((b['d'].year == c).sum()), int(b['d'][b['d'].year == c].reg.sum()), f"{v[0]:+.3f}",
                       f"{v[1]:+.4f}"] for c, v in cg.items()]), ""]

    # plain-unit effect (thirds of D+1 production relative to slot; frozen line + cuts; expected = mean frozen-S... or the
    # slot prediction supplied in pr)
    for g in "FD":
        d, _ = pops(F, g)
        dl = d[d.dp1_missing == 0].copy()
        b = np.array(fr["thirds"][g]["coef"]); cuts = fr["thirds"][g]["cuts"]
        dl["resid"] = dl.dp1_raw - np.column_stack([np.ones(len(dl)), dl.log_pick, dl.log_pick2]) @ b
        dl["third"] = np.where(dl.resid >= cuts[1], "top", np.where(dl.resid < cuts[0], "bottom", "middle"))
        dl["rgrp"] = np.where(dl["round"] == 1, "round 1", np.where(dl["round"] == 2, "round 2", "rounds 3-7"))
        slot = pr[(g, "reg", "slot")]
        rows_ = []
        for grp in ("all", "round 1", "round 2", "rounds 3-7"):
            for t in ("top", "middle", "bottom"):
                s = dl[(dl.third == t) & ((dl.rgrp == grp) if grp != "all" else True)]
                e = slot.loc[s.index].mean() if len(s) else np.nan
                rows_.append([grp, t, len(s), int(s.reg.sum()), f"{s.reg.mean():.3f}" if len(s) else "-",
                              f"{e:.3f}" if len(s) else "-", f"{s.reg.mean() / e:.2f}" if len(s) and e > 0 else "-"])
        res[f"{g}_thirds_n_no_line"] = int((d.dp1_missing == 1).sum())
        out += [f"## Plain-unit view, {'forwards (with the call)' if g == 'F' else 'defensemen (secondary)'}: thirds of "
                "D+1 scoring relative to slot (frozen dev line and cut points), 200+ in 7", "",
                f"Players without a D+1 line left out: {int((d.dp1_missing == 1).sum())}.", "",
                L.md(["round group", "third", "n", "regulars", "became regular", "slot-only expected", "observed / expected"],
                     rows_), ""]

    # secondary: y5, M1 vs slot, no age step, MED 3 rebuilt rating
    sec = []
    for g in "FD":
        for y, k0, k1, lab in (("y5", "m0", "m1", "100+ in 5: M1 vs M0"), ("reg", "slot", "m1", "200+ in 7: M1 vs slot"),
                               ("y5", "slot", "m1", "100+ in 5: M1 vs slot"),
                               ("reg", "m0", "m1_noage", "200+ in 7: M1 without age step vs M0"),
                               ("reg", "m0_rb", "m1_rb", "200+ in 7: M1 vs M0, rating rebuilt from 2005-13 only (MED 3)"),
                               ("y5", "m0_rb", "m1_rb", "100+ in 5: M1 vs M0, rating rebuilt from 2005-13 only (MED 3)")):
            b = block(g, y, k0, k1)
            cg = class_gains(b["d"], b["p0"], b["p1"], y)
            kp = sum(1 for v in cg.values() if v[0] > 0)
            rc = rule_call(b["ci_a"], b["l"], kp, min_pos, t_interval([v[0] for v in cg.values()])[1][0])
            sec.append([g, lab, b["n"], b["ev"], f"{b['auc0']:.3f} / {b['auc1']:.3f}", fmt_ci(b["a"], b["ci_a"]),
                        fmt_ci(b["l"], b["ci_l"]), f"{kp} of {len(cg)}", rc])
            res[f"{g}_{y}_{k0}_{k1}"] = {"auc_gain": b["a"], "auc_ci": b["ci_a"], "ll_gain": b["l"], "ll_ci": b["ci_l"],
                                         "classes_positive": kp, "rule": rc}
    out += ["## Secondary comparisons (class-cluster bootstrap CIs; the rule column is descriptive, not a call on the study)",
            "", L.md(["Pos", "comparison", "n", "events", "AUC base / new", "AUC gain", "log-loss gain", "classes positive",
                      "rule A + guard"], sec), ""]

    # D+2 (secondary), with and without class 2019 (its D+2 is 2020-21)
    d2t = []
    for g in "FD":
        for y in ("reg", "y5"):
            for k0 in ("m1_d2", "m0_d2"):
                for drop in ((), (2019,)):
                    d2 = pops(F, g)[1]
                    if drop and not d2.year.isin(drop).any():
                        continue
                    d2 = d2[~d2.year.isin(drop)]
                    if d2.year.nunique() < 2:
                        continue
                    p0, p1 = pr[(g, y, k0)].loc[d2.index].values, pr[(g, y, "m2")].loc[d2.index].values
                    a, l_ = DD.gains(d2[y].values, p0, p1)
                    ci_a, ci_l = DD.cluster_boot(d2, p0, p1, y, n=NBOOT, seed=SEED)
                    d2t.append([g, {"reg": "200+ in 7", "y5": "100+ in 5"}[y], f"M2 vs {k0[:2].upper()}",
                                "without 2019" if drop else "all", len(d2), int(d2[y].sum()), fmt_ci(a, ci_a), fmt_ci(l_, ci_l)])
    out += ["## D+2 (secondary): <= 9 NHL GP in D+1 and in D+2", "",
            L.md(["Pos", "outcome", "comparison", "classes", "n", "events", "AUC gain", "log-loss gain"], d2t), ""]

    # by D+1 league family (CHL / NCAA / European men's / other; groups under 40 pooled into other) + league path table
    fam_rows, path_rows = [], []
    for g in "FD":
        d, _ = pops(F, g)
        fam = d.dp1_family.map(FAM4).fillna("other")
        small = [k for k, v in fam.value_counts().items() if v < 40 and k != "other"]
        fam = fam.replace({k: "other" for k in small})
        p0, p1 = pr[(g, "reg", "m0")].loc[d.index].values, pr[(g, "reg", "m1")].loc[d.index].values
        for k in ("CHL", "NCAA", "European men's", "other"):
            m = (fam == k).values
            if not m.any():
                continue
            a, l_ = DD.gains(d.reg.values[m], p0[m], p1[m])
            fam_rows.append([g, k + (" (incl. " + ", ".join(small) + ")" if k == "other" and small else ""), int(m.sum()),
                             int(d.reg.values[m].sum()), f"{a:+.3f}", f"{l_:+.4f}"])
        raw = d.dp1_family.fillna("(no D+1 line)")
        for k, n in raw.value_counts().items():
            m = (raw == k).values
            path_rows.append([g, k, n, int(d.reg.values[m].sum()), f"{d.reg.values[m].mean():.3f}", f"{p0[m].mean():.3f}",
                              f"{p1[m].mean():.3f}"])
    out += ["## By D+1 league family (secondary), 200+ in 7, M1 vs M0", "",
            L.md(["Pos", "family", "n", "regulars", "AUC gain", "log-loss gain"], fam_rows), "",
            "League path (secondary, descriptive; path is not a model input):", "",
            L.md(["Pos", "D+1 main family", "n", "regulars", "rate", "M0 mean prediction", "M1 mean prediction"], path_rows), ""]

    # calibration by fifth of the prediction
    cal = []
    for g in "FD":
        d, _ = pops(F, g)
        for k in ("m0", "m1"):
            p = pr[(g, "reg", k)].loc[d.index]
            q = pd.qcut(p.rank(method="first"), 5, labels=False)
            for i in range(5):
                m = (q == i).values
                cal.append([g, k.upper(), i + 1, int(m.sum()), f"{p.values[m].mean():.3f}", f"{d.reg.values[m].mean():.3f}"])
    out += ["## Calibration (secondary): observed vs predicted by fifth, 200+ in 7", "",
            L.md(["Pos", "model", "fifth", "n", "mean predicted", "observed"], cal), ""]
    return out, res


# ==== dev mode ==============================================================================================================
def dev_rows_expected(F, pr):
    """Rows formatted exactly as dev_dplus.main() writes them, from `pr` (LOCO), to be found verbatim in dev_results.md."""
    rows = {"populations": [], "D+1": [], "D+2": [], "per class": [], "thirds": [], "no age step": []}
    for g in "FD":
        dg = F[F.pos == g]
        nhl1 = dg.nhl_gp_dp1 > NHL_D1_MAX
        d, d2 = pops(F, g)
        rows["populations"].append([g, len(dg), int(nhl1.sum()), f"{dg[nhl1].reg.mean():.2f}" if nhl1.any() else "-", len(d),
                                    int(d.reg.sum()), f"{d.reg.mean():.3f}", f"{d.dp1_missing.mean():.3f}", len(d2),
                                    int(d2.reg.sum()), f"{d2.dp2_missing.mean():.3f}"])
    for g in "FD":
        d, d2 = pops(F, g)
        for y in ("reg", "y5"):
            yv = d[y].values
            g_ = lambda k: pr[(g, y, k)].loc[d.index].values  # noqa: E731
            a1, l1 = DD.gains(yv, g_("m0"), g_("m1"))
            ci_a, ci_l = DD.cluster_boot(d, g_("m0"), g_("m1"), y)
            as1, ls1 = DD.gains(yv, g_("slot"), g_("m1"))
            ci_as, ci_ls = DD.cluster_boot(d, g_("slot"), g_("m1"), y)
            rows["D+1"].append([g, {"reg": "200+ GP in 7", "y5": "100+ GP in 5"}[y], len(d), int(yv.sum()),
                                f"{DD.auc(yv, g_('slot')):.3f} / {DD.auc(yv, g_('m0')):.3f} / {DD.auc(yv, g_('m1')):.3f}",
                                f"{a1:+.4f} ({ci_a[0]:+.4f} to {ci_a[1]:+.4f})", f"{l1:+.4f} ({ci_l[0]:+.4f} to {ci_l[1]:+.4f})",
                                f"{as1:+.4f} ({ci_as[0]:+.4f} to {ci_as[1]:+.4f})",
                                f"{ls1:+.4f} ({ci_ls[0]:+.4f} to {ci_ls[1]:+.4f})"])
            y2 = d2[y].values
            h = lambda k: pr[(g, y, k)].loc[d2.index].values  # noqa: E731
            a2, l2 = DD.gains(y2, h("m1_d2"), h("m2"))
            c2a, c2l = DD.cluster_boot(d2, h("m1_d2"), h("m2"), y)
            a20, l20 = DD.gains(y2, h("m0_d2"), h("m2"))
            c20a, c20l = DD.cluster_boot(d2, h("m0_d2"), h("m2"), y)
            rows["D+2"].append([g, {"reg": "200+ GP in 7", "y5": "100+ GP in 5"}[y], len(d2), int(y2.sum()),
                                f"{a2:+.4f} ({c2a[0]:+.4f} to {c2a[1]:+.4f})", f"{l2:+.4f} ({c2l[0]:+.4f} to {c2l[1]:+.4f})",
                                f"{a20:+.4f} ({c20a[0]:+.4f} to {c20a[1]:+.4f})", f"{l20:+.4f} ({c20l[0]:+.4f} to {c20l[1]:+.4f})"])
    for g in "FD":
        d, _ = pops(F, g)
        for c in range(DEV_FIRST, DEV_LAST + 1):
            m = (d.year == c).values
            a, l_ = DD.gains(d.reg.values[m], pr[(g, "reg", "m0")].loc[d.index].values[m],
                             pr[(g, "reg", "m1")].loc[d.index].values[m])
            rows["per class"].append([g, c, int(m.sum()), int(d.reg.values[m].sum()), f"{a:+.3f}", f"{l_:+.4f}"])
    for g in "FD":
        d, _ = pops(F, g)
        dl = d[d.dp1_missing == 0].copy()
        A = np.column_stack([np.ones(len(dl)), dl.log_pick, dl.log_pick2])
        b, *_ = np.linalg.lstsq(A, dl.dp1_raw.values, rcond=None)
        dl["resid"] = dl.dp1_raw - A @ b
        cuts = dl.resid.quantile([1 / 3, 2 / 3]).values
        dl["third"] = np.where(dl.resid >= cuts[1], "top", np.where(dl.resid < cuts[0], "bottom", "middle"))
        sl = pr[(g, "reg", "slot")]
        for t in ("top", "middle", "bottom"):
            s = dl[dl.third == t]
            rows["thirds"].append([g, t, len(s), f"{s.reg.mean():.3f}", f"{sl.loc[s.index].mean():.3f}",
                                   f"{s.reg.mean() / sl.loc[s.index].mean():.2f}"])
    for g in "FD":
        d, _ = pops(F, g)
        p0 = pr[(g, "reg", "m0")].loc[d.index].values
        pna = pr[(g, "reg", "m1_noage")].loc[d.index].values
        p1 = pr[(g, "reg", "m1")].loc[d.index].values
        a1, _ = DD.gains(d.reg.values, p0, p1)
        ci1, _ = DD.cluster_boot(d, p0, p1, "reg")
        l1 = DD.gains(d.reg.values, p0, p1)[1]
        a, l_ = DD.gains(d.reg.values, p0, pna)
        ci_a, ci_l = DD.cluster_boot(d, p0, pna, "reg")
        rows["no age step"].append([g, f"{a1:+.4f} ({ci1[0]:+.4f} to {ci1[1]:+.4f})", f"{a:+.4f} ({ci_a[0]:+.4f} to {ci_a[1]:+.4f})",
                                    f"{l1:+.4f}", f"{l_:+.4f} ({ci_l[0]:+.4f} to {ci_l[1]:+.4f})"])
    return rows


def _leaves(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _leaves(v, f"{p}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _leaves(v, f"{p}/{i}")
    else:
        yield p, x


def dev(rerun, overwrite=False):
    if os.path.exists(os.path.join(HERE, RECORD)):
        sys.exit(f"{RECORD} exists: the study is frozen; dev mode would overwrite frozen files. Not running.")
    if not overwrite and _git("log", "-1", "--format=%H", "--", "frozen/frozen_dplus.json").stdout.strip():
        sys.exit("frozen/frozen_dplus.json is committed and is not byte-reproducible (review L10): dev mode would replace it. "
                 "Use --overwrite-frozen only to deliberately replace it, and then commit its output as the new frozen file.")
    os.makedirs(FROZEN_DIR, exist_ok=True)
    lines = ["# dplus.py dev check (classes 2005-2013 ONLY; no test-class page opened)", ""]

    # (0) optional: dev_dplus.py re-run, byte-compared with the committed outputs
    if rerun:
        tmp = tempfile.mkdtemp(prefix="dplus_rerun_")
        keep = DD.DEVDIR
        DD.DEVDIR = tmp
        try:
            DD.main()
        finally:
            DD.DEVDIR = keep
        same = {f: filecmp.cmp(os.path.join(tmp, f), os.path.join(keep, f), shallow=False)
                for f in ("dev_results.md", "dev_frozen_candidates.json")}
        la = dict(_leaves(json.load(open(os.path.join(tmp, "dev_frozen_candidates.json")))))
        lb = dict(_leaves(json.load(open(os.path.join(keep, "dev_frozen_candidates.json")))))
        nd = [abs(la[k] - lb[k]) for k in la if k in lb and isinstance(la[k], (int, float)) and la[k] != lb[k]]
        other = [k for k in set(la) ^ set(lb)] + [k for k in la if k in lb and not isinstance(la[k], (int, float))
                                                    and la[k] != lb[k]]
        shutil.rmtree(tmp)
        lines += ["## dev_dplus.py re-run from the backup cache (temp folder), byte comparison with the committed files", "",
                  "; ".join(f"{f}: {'IDENTICAL' if v else 'DIFFERENT'}" for f, v in same.items()) +
                  f". dev_frozen_candidates.json: {len(nd)} numbers differ, largest absolute difference "
                  f"{max(nd) if nd else 0:.1e}; non-numeric or structural differences: {len(other)}.", ""]

    # (1) the dev frame exactly as dev_dplus.py builds it
    df, rows, n_redraft = DD.load_dev()
    fz = S.fit_frozen_factors(df, rows)
    Fd, stats = S.build_features(df, fz)
    rb_ridge = S.h1_fit(Fd, "ridge", S.H1_COLS_FN)            # MED 3: rating rebuilt on 2005-2013 draftees only
    rb_loco = pd.Series(np.nan, index=Fd.index)
    for c in range(DEV_FIRST, DEV_LAST + 1):
        rb_loco.loc[Fd.index[Fd.year == c]] = S.h1_predict(S.h1_fit(Fd[Fd.year != c], "ridge", S.H1_COLS_FN), Fd[Fd.year == c])
    rbdf = pd.DataFrame({"pid": Fd.pid.values, "h1_rb": rb_loco.values})
    bt = backtest_rating(range(DEV_FIRST, DEV_LAST + 1))
    Fd = Fd.merge(bt, on="pid", how="left").set_index(Fd.index)
    Fd = Fd[Fd.rated & Fd.h1_rating.notna()].copy()
    Fd = DD.post_draft(Fd, rows, fz)
    ref = DD.impute_dp(Fd.copy(), pd.Series(True, index=Fd.index))
    Fd, imp = fit_impute(Fd)
    for c in ("dp1_f", "dp2_f", "dp1_noage_f", "dp1_missing", "dp2_missing"):
        assert np.array_equal(Fd[c].values, ref[c].values), c
    Fd["h1_rb"] = rb_loco.reindex(Fd.index)

    fr = {"note": "Study A frozen dev objects (classes 2005-2013 only). Written by dplus.py dev.",
          "factors": {"fac": fz["fac"], "node": fz["node"], "dev_step": fz["dev_step"], "n_pairs": fz["n_pairs"]},
          "feature_stats": stats, "impute": imp, "rebuilt_h1": rb_ridge, "constants": {
              "NHL_D1_MAX": NHL_D1_MAX, "MIN_GP": DD.MIN_GP, "REF_AGE": DD.REF_AGE, "FAIL_FLOOR": FAIL_FLOOR, "MIN_POS": MIN_POS,
              "NBOOT": NBOOT, "SEED": SEED, "TEST": list(TEST), "FWD_CLOSE": {str(k): str(v) for k, v in FWD_CLOSE.items()}}}
    fr = json.loads(json.dumps(fr, default=float))           # JSON round trip: test mode sees exactly these values

    # (2) the frozen path used at test time, run on the dev classes, must give the same frame
    df2, _, rows2, nred2 = load_classes(DEV_FIRST, DEV_LAST, redraft_through=2019)
    df2 = add_outcomes(df2, rows2)
    Ft = frame(df2, rows2, fr, bt, rb=rbdf)
    cols = M2 + ["h1_rb", "dp1_noage_f", "dp1_raw", "nhl_gp_dp1", "nhl_gp_dp2", "reg", "y5", "pid", "year", "pos"]
    eq = all(Ft[c].reset_index(drop=True).equals(Fd[c].reset_index(drop=True)) for c in cols) and len(Ft) == len(Fd)
    assert eq, "frozen test path does not reproduce the dev frame"
    df3, _, _, nred3 = load_classes(DEV_FIRST, DEV_LAST)    # re-draft rule through 2026 (as at test time)
    lines += ["## Frozen test path on the dev classes", "",
              f"load_classes(2005, 2013) + frame() from the JSON-round-tripped frozen objects reproduces dev_dplus.py's dev "
              f"frame exactly ({len(Ft)} rated skaters; columns {', '.join(cols)}; imputed D+1/D+2 values bit-identical to "
              f"dev_dplus.impute_dp). Re-drafted players left out: {nred2} with the re-draft rule through 2019 (dev_dplus: "
              f"{n_redraft}), {nred3} through 2026 (test-time rule; dev players drafted {len(df3)} vs {len(df2)}).", ""]

    # (3) frozen models (all dev) + thirds; LOCO predictions for the checks
    models = fit_models(Fd)
    cand = json.load(open(os.path.join(HERE, "dev", "dev_frozen_candidates.json")))
    same_models = all(np.allclose(models[f"{g}_{y}"][k]["coef"], cand["models"][f"{g}_{y}"][k2]["coef"], rtol=0, atol=1e-12)
                      and abs(models[f"{g}_{y}"][k]["intercept"] - cand["models"][f"{g}_{y}"][k2]["intercept"]) < 1e-12
                      for g in "FD" for y in ("reg", "y5") for k, k2 in (("slot", "slot"), ("m0", "m0"), ("m1", "m1"), ("m2", "m2")))
    fr["models"] = models
    fr["thirds"] = thirds_fit(Fd)
    same_thirds = all(np.allclose(fr["thirds"][g]["coef"], cand["models"][f"{g}_thirds"]["coef"], rtol=0, atol=1e-12) and
                      np.allclose(fr["thirds"][g]["cuts"], cand["models"][f"{g}_thirds"]["cuts"], rtol=0, atol=1e-12) for g in "FD")
    cf_ = json.loads(json.dumps(cand["factors"]))
    same_keys = all(set(fr["factors"][k]) == set(cf_[k]) for k in ("fac", "node", "dev_step")) and \
        fr["factors"]["node"] == cf_["node"] and fr["factors"]["n_pairs"] == cf_["n_pairs"]
    fac_diff = max(abs(fr["factors"][k][x] - cf_[k][x]) for k in ("fac", "dev_step") for x in fr["factors"][k])
    fr = json.loads(json.dumps(fr, default=float))
    json.dump(fr, open(FROZEN_JSON, "w"), indent=1)
    lines += [f"Frozen models (slot/M0/M1/M2, F and D, both outcomes) equal dev_frozen_candidates.json: {same_models}; "
              f"thirds line + cut points equal: {same_thirds}; same leagues, nodes and pair count: {same_keys}, largest factor / "
              f"age-step difference {fac_diff:.1e} (float summation order in the network fit; every dev row below is "
              "identical).", ""]

    pr = loco_preds(Fd, range(DEV_FIRST, DEV_LAST + 1))
    exp = dev_rows_expected(Fd, pr)
    txt = open(os.path.join(HERE, "dev", "dev_results.md")).read()
    allfound = True
    lines += ["## Dev tables recomputed by dplus.py (LOCO) and found verbatim in dev/dev_results.md", ""]
    for sec, rws in exp.items():
        found = [L.md(["x"] * len(r), [r]).splitlines()[-1] in txt for r in rws]
        allfound &= all(found)
        lines.append(f"- {sec}: {sum(found)} of {len(found)} rows identical")
    coef_rows = [[c] + [f"{models[f'{g}_reg']['m1']['coef'][M1.index(c)]:+.3f}" for g in "FD"] for c in M1]
    cf = [L.md(["x"] * 3, [r]).splitlines()[-1] in txt for r in coef_rows]
    allfound &= all(cf)
    lines += [f"- coefficients (frozen all-dev M1): {sum(cf)} of {len(cf)} rows identical", "",
              f"**All dev rows reproduced: {allfound}**", ""]

    # (4) the test report function on dev LOCO predictions (code exercise on dev; 9 classes, so the guard here is 8 of 9)
    rep, res = report(Fd, pr, fr, range(DEV_FIRST, DEV_LAST + 1), min_pos=8,
                      title="Test report function run on DEV LOCO predictions (2005-2013; code check, guard = 8 of 9 here)")
    lines += ["## MED 3 (dev): stats rating rebuilt from 2005-2013 draftees only vs the first study's back-test rating", "",
              L.md(["Pos", "outcome", "AUC gain M1 vs M0, back-test rating (primary)", "AUC gain, rebuilt rating",
                    "log-loss gain, back-test", "log-loss gain, rebuilt"],
                   [[g, y, fmt_ci(res[f"{g}_reg"]["auc_gain"], res[f"{g}_reg"]["auc_ci"]) if y == "reg" else
                     fmt_ci(res[f"{g}_y5_m0_m1"]["auc_gain"], res[f"{g}_y5_m0_m1"]["auc_ci"]),
                     fmt_ci(res[f"{g}_{y}_m0_rb_m1_rb"]["auc_gain"], res[f"{g}_{y}_m0_rb_m1_rb"]["auc_ci"]),
                     fmt_ci(res[f"{g}_reg"]["ll_gain"], res[f"{g}_reg"]["ll_ci"]) if y == "reg" else
                     fmt_ci(res[f"{g}_y5_m0_m1"]["ll_gain"], res[f"{g}_y5_m0_m1"]["ll_ci"]),
                     fmt_ci(res[f"{g}_{y}_m0_rb_m1_rb"]["ll_gain"], res[f"{g}_{y}_m0_rb_m1_rb"]["ll_ci"])]
                    for g in "FD" for y in ("reg", "y5")]),
              "", "Correlation of the two ratings among rated dev skaters (Spearman, within class, mean): " +
              f"{np.mean([L.spearman(Fd[Fd.year == c].h1_rating.values, Fd[Fd.year == c].h1_rb.values) for c in range(DEV_FIRST, DEV_LAST + 1)]):.3f}.",
              "", "## 6-cluster interval check (dev): class-cluster bootstrap vs t-interval over class gains vs per-player bootstrap",
              "", L.md(["Pos", "cluster bootstrap (9 dev classes)", "t-interval over 9 class gains", "per-player bootstrap"],
                       [[g, fmt_ci(res[f"{g}_reg"]["auc_gain"], res[f"{g}_reg"]["auc_ci"]),
                         fmt_ci(res[f"{g}_reg"]["t_interval_auc"][0], res[f"{g}_reg"]["t_interval_auc"][1]),
                         fmt_ci(res[f"{g}_reg"]["auc_gain"], res[f"{g}_reg"]["player_boot_auc"])] for g in "FD"]), ""]
    # (5) code checks of the label scan and the forward-check core on DEV classes (they otherwise first run after the freeze)
    ls = label_scan(DEV_FIRST, DEV_LAST, fr["factors"]["fac"], fr["factors"]["node"])
    n_unm = sum(1 for x in ls[2:ls.index("## Mapped groups with no frozen factor (own or family): group, rows, games")]
                if x.startswith("- "))
    fw = forward_core([2012, 2013], os.path.join(BACKUP_CACHE, "landing"), {},
                      "Forward-check core run on DEV classes 2012-2013 (code check only; outcome from the same 12/17 snapshot; "
                      "the first study's H1 model is in-sample for these classes)")
    lines += ["## Code checks on dev classes: label scan (step 4 code) and forward-check core", "",
              f"label_scan(2005, 2013): {n_unm} unmapped labels in D+1/D+2 rows of dev draftees (they get no factor, as in "
              "dev_dplus.py).", "", "#" + fw[0]] + fw[1:] + [""]
    lines += ["---", ""] + rep
    open(os.path.join(HERE, "dev", "dplus_dev_check.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


# ==== labels (step 4) =======================================================================================================
def intl_event(lab):
    """Review L3: labels of international events that draft_lib's tournament rule misses (e.g. WC-B, Oly-Q, Slovak-Q).
    They are never mapped to a league group."""
    lab = lab or ""
    return lab.endswith("-Q") or lab.startswith(("WC", "WJ", "Oly", "World", "Olympic")) or "Olympic" in lab


def label_scan(first, last, fac, node):
    """League labels in D+1/D+2 rows (seasons Y, Y+1; NHL and tournaments skipped) of skater draftees of classes
    first..last (re-draft rule as load_classes): unmapped labels and mapped groups with no frozen factor. No metric."""
    L.CACHE = S.CACHE
    picks = [p for p in L.load_picks(first, REDRAFT_THROUGH) if p.get("playerId")]
    later = {p["playerId"] for p in picks if p["draftYear"] > last}
    keep = {}
    for p in picks:
        if first <= p["draftYear"] <= last and p["playerId"] not in later:
            if p["playerId"] not in keep or p["draftYear"] > keep[p["playerId"]]["draftYear"]:
                keep[p["playerId"]] = p
    unm, nof = {}, {}
    for pid, p in keep.items():
        if p.get("position") == "G":
            continue
        d = L.load_landing(pid)
        if d is None:
            continue
        for s in L.season_rows(d):
            if s["season"] not in (p["draftYear"], p["draftYear"] + 1) or s["group"] == "TOURNAMENT" or s["abbrev"] == "NHL":
                continue
            if s["group"] is None:
                v = unm.setdefault(s["abbrev"], [0, 0]); v[0] += 1; v[1] += s["gp"]
            elif P.factor_for(s["group"], s["family"], fac, node) is None:
                v = nof.setdefault(s["group"], [0, 0]); v[0] += 1; v[1] += s["gp"]
    return ["## Unmapped labels (no group in draft_lib): label, rows, games", ""] + \
        [f"- {k}: {v[0]} rows, {v[1]} GP" + ("  [international event: stays unmapped]" if intl_event(k) else "")
         for k, v in sorted(unm.items(), key=lambda kv: -kv[1][1])] + \
        ["", "## Mapped groups with no frozen factor (own or family): group, rows, games", ""] + \
        [f"- {k}: {v[0]} rows, {v[1]} GP" for k, v in sorted(nof.items(), key=lambda kv: -kv[1][1])]


def labels():
    require_frozen()
    check_data()
    fr = json.load(open(FROZEN_JSON))
    out = ["# Step 4: league labels in D+1 / D+2 rows of 2014-2019 skater draftees (labels only; no feature, no metric)", ""] + \
        label_scan(TEST[0], TEST[-1], fr["factors"]["fac"], fr["factors"]["node"]) + \
        ["", f"Next: map each unmapped label by its name to an EXISTING group in {LABEL_MAP} (or leave it out = unmapped), "
         "commit, then `dplus.py test`."]
    os.makedirs(os.path.join(HERE, "labels"), exist_ok=True)
    open(os.path.join(HERE, LABELS_OUT), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


# ==== test (step 5, once) ===================================================================================================
def test(retry=False):
    require_frozen(extra=(LABEL_MAP, LABELS_OUT))
    check_data()
    marker, head, hashlog = start_attempt(TEST_DIR, "STARTED", retry, lambda f: True)     # committed before any data read
    fr = json.load(open(FROZEN_JSON))
    label_map = json.load(open(os.path.join(HERE, LABEL_MAP)))
    df, unmapped, rows, n_redraft = load_classes(TEST[0], TEST[-1])
    df = add_outcomes(df, rows)
    F = frame(df, rows, fr, backtest_rating(TEST), label_map=label_map)
    assert set(F.year) <= set(TEST)
    pr = frozen_preds(F, fr["models"])
    n_sk = int((df.pos != "G").sum())
    lead = [f"Classes {TEST[0]}-{TEST[-1]}; frozen models from frozen/frozen_dplus.json (no refit). Drafted skaters with a "
            f"player page {n_sk}; rated with an H1 rating {len(F)} (F {int((F.pos == 'F').sum())}, D {int((F.pos == 'D').sum())}). "
            f"Players re-drafted in a "
            f"later class (left out): {n_redraft}. Label map applied to D+1/D+2 rows: {len(label_map)} labels "
            f"({', '.join(f'{k} -> {v}' for k, v in sorted(label_map.items())) or 'none'}). Unmapped draft-season / D-1 labels "
            f"(row counts, before any metric): {sorted(unmapped.items(), key=lambda kv: -kv[1])[:40]}.", "",
            f"Run record (review L8): marker {marker}; code at HEAD {head} (before the marker commit); {RECORD} history "
            "(every hash/re-hash):", "", "```", hashlog, "```", ""]
    out, res = report(F, pr, fr, TEST, MIN_POS, "Study A test results (dplus.py test, read once)", lead)
    results_computed(TEST_DIR, "RESULTS_COMPUTED")        # committed before any output file exists: no retry after this
    nums = os.path.join(TEST_DIR, "test_numbers.json")
    txt = "\n".join(out) + "\n"
    js = json.dumps(res, indent=1, default=float)
    open(os.path.join(HERE, TEST_OUT), "w").write(txt)
    open(os.path.join(HERE, nums), "w").write(js)
    sha = _commit([TEST_OUT, nums], "study A: test outputs (dplus.py test; committed by the script)")
    print(txt + f"\ncommitted {sha}")


# ==== forward check (PREREG s5; 2022 after 2026-27, 2023 after 2027-28) =====================================================
def forward(cls, outcome_cache, retry=False):
    if cls not in FWD_CLOSE:
        sys.exit(f"forward check classes: {sorted(FWD_CLOSE)}")
    today = date.today()
    if today < FWD_CLOSE[cls]:
        sys.exit(f"REFUSING: class {cls}'s 100+ in 5 window is open until {FWD_CLOSE[cls]} (today {today}); no page opened")
    require_frozen(extra=(LABEL_MAP,))
    check_data()
    oc = os.path.realpath(os.path.expanduser(outcome_cache or ""))
    root = os.path.realpath(BACKUP_ROOT)
    old = os.path.realpath(os.path.dirname(BACKUP_CACHE))
    st, land = os.path.join(oc, "pull_state.json"), os.path.join(oc, "landing")      # refresh_pages.py cache layout
    if not oc.startswith(root + os.sep) or oc == old or oc.startswith(old + os.sep):
        sys.exit(f"REFUSING: outcome cache must be a NEW snapshot under {root}, outside {old} (PREREG P3, review L6)")
    ps = json.load(open(st)) if os.path.exists(st) else {}
    if ps.get("last_complete", "") < FWD_CLOSE[cls].isoformat() or ps.get("mode") != "full":
        sys.exit(f"REFUSING: {st}: needs a complete FULL pull dated on or after {FWD_CLOSE[cls]} (got {ps}) (review L6)")
    classes = [c for c in FWD_CLOSE if c <= cls]                  # 2023 run also reports 2022+2023 pooled
    L.CACHE = S.CACHE                                             # pick lists only (input side) to list the pages used
    picks = [p for p in L.load_picks(min(classes), REDRAFT_THROUGH) if p.get("playerId")]
    later = {p["playerId"] for p in picks if p["draftYear"] > max(classes)}
    pids = {p["playerId"] for p in picks if min(classes) <= p["draftYear"] <= max(classes) and p["playerId"] not in later
            and os.path.exists(os.path.join(BACKUP_CACHE, "landing", f"{p['playerId']}.json.gz"))}
    cut = datetime(FWD_CLOSE[cls].year, FWD_CLOSE[cls].month, FWD_CLOSE[cls].day).timestamp()
    stale = sorted(pid for pid in pids if not os.path.exists(os.path.join(land, f"{pid}.json.gz"))
                   or os.path.getmtime(os.path.join(land, f"{pid}.json.gz")) < cut)
    if stale:
        sys.exit(f"REFUSING: {len(stale)} player pages missing or older than {FWD_CLOSE[cls]} in {land} (review L6; copy the "
                 f"pull with cp -a / rsync -a so page times are kept): {stale[:20]}")
    marker, head, hashlog = start_attempt(FWD_DIR, f"STARTED_{cls}", retry, lambda f: f"_{cls}" in f)
    label_map = json.load(open(os.path.join(HERE, LABEL_MAP)))
    out = forward_core(classes, land, label_map, f"Study A forward check, classes {classes} (SMALL, SECONDARY; outcome 100+ "
                       f"NHL GP in 5 from {st})")
    results_computed(FWD_DIR, f"RESULTS_COMPUTED_{cls}")
    out += ["", f"Run record: marker {marker}; HEAD {head}; pull_state {ps}; {RECORD} history:", "", "```", hashlog, "```"]
    out_path = os.path.join(FWD_DIR, f"forward_{cls}.md")
    open(os.path.join(HERE, out_path), "w").write("\n".join(out) + "\n")
    sha = _commit([out_path], f"study A: forward check {cls} output (dplus.py forward; committed by the script)")
    print("\n".join(out) + f"\ncommitted {sha}")


def forward_core(classes, land, label_map, title):
    """Inputs from the 12/17 snapshot; 100+ NHL GP in Y..Y+4 read from the player pages in `land`; frozen y5 models."""
    fr = json.load(open(FROZEN_JSON))
    fr1 = json.load(open(S1_FROZEN))
    df, unmapped, rows, n_redraft = load_classes(min(classes), max(classes))
    df = df.drop(columns=["gp7", "pts7", "gp_career", "debut_after"]).assign(gp7=0)   # 12/17 career columns never used
    F1, _ = S.build_features(df, fr1["factors"], fr1["feature_stats"])
    rating = pd.DataFrame({"pid": F1.pid.values, "h1_rating": S.h1_predict(fr1["h1"], F1).values})  # first study's frozen H1
    F = frame(df, rows, fr, rating, label_map=label_map)
    gp5 = []
    for p in F.itertuples():
        d = json.load(gzip.open(os.path.join(land, f"{p.pid}.json.gz")))
        gp5.append(sum(s["gp"] for s in L.season_rows(d) if s["abbrev"] == "NHL" and p.year <= s["season"] <= p.year + 4))
    F["y5"] = (np.array(gp5) >= 100).astype(int)
    out = [f"# {title}", "",
           f"Inputs from the 12/17 snapshot; outcome from {land}. Re-drafted later (left out): {n_redraft}. Rated skaters "
           f"{len(F)}. Unmapped draft-season / D-1 labels: {sorted(unmapped.items(), key=lambda kv: -kv[1])[:20]}.", ""]
    rws = []
    for g in "FD":
        d, _ = pops(F, g)
        for c in list(classes) + (["pooled"] if len(classes) > 1 else []):
            s = d if c == "pooled" else d[d.year == c]
            p0 = S.logit_apply(fr["models"][f"{g}_y5"]["m0"], s)
            p1 = S.logit_apply(fr["models"][f"{g}_y5"]["m1"], s)
            a, l_ = DD.gains(s.y5.values, p0, p1)
            pa, pl = player_boot(s.y5.values, p0, p1)
            rws.append([g, c, len(s), int(s.y5.sum()), f"{DD.auc(s.y5.values, p0):.3f} / {DD.auc(s.y5.values, p1):.3f}",
                        fmt_ci(a, pa), fmt_ci(l_, pl)])
    return out + [L.md(["Pos", "class", "n", "100+ in 5", "AUC M0 / M1", "AUC gain (per-player bootstrap)", "log-loss gain"], rws)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["dev", "guard", "manifest", "labels", "test", "forward"])
    ap.add_argument("--crash-retry", action="store_true", help="test/forward: second attempt after a crash fix (PREREG P2)")
    ap.add_argument("--overwrite-frozen", action="store_true", help="dev: allow rewriting committed frozen files (pre-freeze)")
    ap.add_argument("--rerun-dev", action="store_true", help="dev: also re-run dev_dplus.main() and byte-compare (slow)")
    ap.add_argument("--cls", type=int)
    ap.add_argument("--outcome-cache")
    a = ap.parse_args()
    if a.mode == "dev":
        dev(a.rerun_dev, a.overwrite_frozen)
    elif a.mode == "manifest":
        if os.path.exists(os.path.join(HERE, RECORD)):
            sys.exit(f"{RECORD} exists: frozen; the manifest is not rewritten.")
        agg, n = data_manifest()
        open(os.path.join(HERE, DATA_MANIFEST), "w").write(
            f"{agg}  files={n}  cache={BACKUP_CACHE}\n# sha256 of the sorted per-file sha256 list (dplus.data_manifest; equals "
            "`cd cache && find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum`)\n")
        print(agg, n)
    elif a.mode == "guard":
        base, full = freeze_problems(), freeze_problems(extra=(LABEL_MAP, LABELS_OUT))
        print("labels mode: " + ("would run (frozen)" if not base else "REFUSES:\n  - " + "\n  - ".join(base)))
        print("test mode:   " + ("would run (frozen, label map committed)" if not full else "REFUSES:\n  - " + "\n  - ".join(full)))
        sys.exit(1 if full else 0)
    elif a.mode == "labels":
        labels()
    elif a.mode == "test":
        test(a.crash_retry)
    else:
        forward(a.cls, a.outcome_cache, a.crash_retry)
