#!/usr/bin/env python3
"""Study queue #2, undrafted (a): where would the FROZEN stats rating of the first study (nhl/rnd_draft_20261217) have placed
undrafted NHL skaters in their draft-eligible classes? PREREG.md in this folder is binding. Survivors only: every player here
reached the NHL; nothing is said about undrafted players who did not.

    PY=~/MLB2026_venv311/bin/python
    $PY undrafted.py guard       # freeze-guard status only; reads no player data
    $PY undrafted.py repro       # pre-freeze allowed, DRAFTED players only: (1) the frozen pipeline reproduces the published
                                 #   2020-2026 predictions (page_ratings_2005_2026.csv) to 1e-9; (2) the undrafted code path
                                 #   (pseudo draft records -> build -> frozen model -> insert into class) run on DRAFTED
                                 #   skaters 2020-2026 reproduces their published predictions and class ranks.
                                 #   -> checks/repro_check.md. Opens no undrafted player's page.
    $PY undrafted.py dryrun      # pre-freeze allowed, DRAFTED players only: the whole run path on drafted stand-ins (rounds
                                 #   5-7, classes 2005-2022) as a code exercise; output to a temp file, not committed
    $PY undrafted.py labels      # PREREG s6 step 5 (after the freeze): league labels without a group / factor in the rated
                                 #   seasons of the undrafted population; no points, no feature, no rating
    $PY undrafted.py run         # PREREG s6 step 6: ONCE. Refuses if run/ holds any file or has any git history; writes +
                                 #   commits run/STARTED before reading data; commits run/RESULTS_COMPUTED, then its outputs
    --crash-retry                # run: a visible second attempt after a crash fix (only STARTED markers may exist)

Raw data, read-only, pinned by DATA_MANIFEST.txt (three roots): the 12/18 snapshot ~/rnd_data_backup/nhl_undrafted_20261218
(skater bios, records.nhl.com 1963-2004, undrafted landing pages), the 12/17 cache ~/rnd_data_backup/nhl_draft_20261217/cache
(records 2005-2026, drafted landing pages) and the 12/17 Central Scouting lists (central_scouting_raw_b). No network calls.

Freeze guard (labels / run): PREREG.sha256 (sha256sum format) must list every file in FREEZE_FILES exactly once with the
sha256 of the file on disk now; the modules actually imported (undrafted, draft_lib, predictors, study) must be those files;
the record + every frozen file (+ the label map and the labels output for run) must be committed with no local change; all
three roots must still match DATA_MANIFEST.txt. Until then these modes exit before any player page is opened.
Guard and read-once code: study A (nhl/rnd_draft_dplus_20261218/dplus.py, after its review fixes), adapted.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import subprocess
import sys
import unicodedata
import warnings
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
S1_REL = os.path.join("..", "rnd_draft_20261217")
S1_DIR = os.path.join(HERE, S1_REL)
BACKUP_ROOT = os.path.expanduser("~/rnd_data_backup")
NEW_SNAP = os.path.join(BACKUP_ROOT, "nhl_undrafted_20261218")
S1_CACHE = os.path.join(BACKUP_ROOT, "nhl_draft_20261217", "cache")
CS_DIR = os.path.join(BACKUP_ROOT, "nhl_draft_20261217", "central_scouting_raw_b")
MANIFEST_ROOTS = [NEW_SNAP, S1_CACHE, CS_DIR]
_env = os.environ.get("PE_DRAFT_CACHE")
if _env is not None and os.path.realpath(_env) != os.path.realpath(S1_CACHE):
    sys.exit(f"PE_DRAFT_CACHE={_env}: this study reads only {S1_CACHE} (read-only 12/17 snapshot); unset it")
os.environ["PE_DRAFT_CACHE"] = S1_CACHE
os.environ["PE_DRAFT_RANKINGS"] = CS_DIR
sys.path.insert(0, S1_DIR)
import draft_lib as L  # noqa: E402
import predictors as P  # noqa: E402
import study as S  # noqa: E402

assert os.path.realpath(S.CACHE) == os.path.realpath(S1_CACHE), S.CACHE
warnings.filterwarnings("ignore")

# ---- fixed by PREREG.md ---------------------------------------------------------------------------------------------------
FIRST_ELIG, LAST_ELIG = 2005, 2026          # population: first draft-eligible year (s2)
N_POP, N_POP_F, N_POP_D = 459, 312, 147     # recon counts (recon/RECON_raw.md s2a); the run asserts them
OFFSETS = (0, 1, 2)                         # class Y0 (primary), Y0+1, Y0+2 (secondary) (s3)
SIZE_ADJ_IN, SIZE_ADJ_LB = 1, 10            # today's NHL listing minus these (s4; recon s4 medians, re-asserted at run time)
NAMED_MIN_GP = 200                          # named list (owner 10.5)
BANDS = ((2005, 2009), (2010, 2014), (2015, 2022))   # first-eligible periods (s5, 5a)
CAREER = (("100-199", 100, 199), ("200-399", 200, 399), ("400+", 400, 10 ** 6))
GP_GROUPS = (("all (1+ GP)", 1), ("100+ GP", 100), ("200+ GP", 200), ("400+ GP", 400))
CMP_GROUPS = (("100-199 GP", ("100-199",)), ("200-399 GP", ("200-399",)), ("400+ GP", ("400+",)),
              ("200+ GP", ("200-399", "400+")), ("100+ GP", ("100-199", "200-399", "400+")))
BASE_CLASSES = (2005, 2022)                 # drafted baseline: classes and first-eligible years 2005-2022 (5a)
BASELINE_FIRST_TIME_ONLY = True             # review H1, owner decision 11.10 (12/18): primary baseline = drafted in his
                                            #   first-eligible class only; all drafted (incl. overage) is the sensitivity.
NBOOT, SEED = 2000, 20261218
REPRO_TOL = 1e-9

RECORD = "PREREG.sha256"
DATA_MANIFEST = "DATA_MANIFEST.txt"
LABEL_MAP = "label_map_undrafted.json"
LABELS_OUT = os.path.join("labels", "labels_raw.md")
RUN_DIR = "run"
PAGE_CSV = os.path.join(S1_DIR, "page_ratings_2005_2026.csv")
S1_FROZEN = os.path.join(S1_DIR, "frozen", "frozen_dev.json")
FREEZE_FILES = ["PREREG.md", "undrafted.py", "recon.py", "fetch_recon.py", DATA_MANIFEST, "recon/RECON_raw.md",
                "checks/repro_check.md", "checks/guard_proof.sh", "checks/guard_harness.py",
                "checks/guard_proof_2026-12-18.txt",
                f"{S1_REL}/draft_lib.py", f"{S1_REL}/predictors.py", f"{S1_REL}/study.py",
                f"{S1_REL}/frozen/frozen_dev.json", f"{S1_REL}/page_ratings_2005_2026.csv"]


# ==== freeze guard (study A dplus.py, adapted) ==============================================================================
def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _git(*args):
    return subprocess.run(["git", "-C", HERE] + list(args), capture_output=True, text=True)


def freeze_problems(extra=()):
    """Empty list = frozen. Checks: record exists, lists every FREEZE_FILES entry exactly once, every hash matches the file
    now, the imported modules are those files, and record + frozen files + `extra` are committed with no local change."""
    rec = os.path.join(HERE, RECORD)
    if not os.path.exists(rec):
        return [f"no freeze record {RECORD} in {HERE} (PREREG s6 step 4 not done)"]
    listed, out = {}, []
    for line in open(rec):
        if line.strip():
            h, name = line.split(None, 1)
            name = os.path.normpath(name.strip().lstrip("*"))
            if name in listed:
                out.append(f"{name}: listed twice in {RECORD}")
            listed[name] = h
    for f in FREEZE_FILES:
        p = os.path.join(HERE, f)
        if os.path.normpath(f) not in listed:
            out.append(f"{f}: not listed in {RECORD}")
        elif not os.path.exists(p):
            out.append(f"{f}: missing")
        elif _sha(p) != listed[os.path.normpath(f)]:
            out.append(f"{f}: sha256 differs from {RECORD}")
    for mod, f in ((sys.modules[__name__], "undrafted.py"), (L, f"{S1_REL}/draft_lib.py"),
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
    for f in paths:
        if os.path.exists(os.path.join(HERE, f)) and not _git("log", "-1", "--format=%H", "--", f).stdout.strip():
            out.append(f"{f}: never committed")
    return out


def require_frozen(extra=()):
    pr = freeze_problems(extra)
    if pr:
        sys.exit("REFUSING: the prereg is not frozen (no player page opened):\n  - " + "\n  - ".join(pr))


def data_manifest(root):
    """(aggregate sha256, file count): sha256 of the sorted lines '<sha256>  ./<path>\\n' (= fetch_recon.data_manifest =
    `cd <root> && find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum`). Reads bytes only; parses nothing."""
    lines = []
    for r, _, files in os.walk(root):
        for f in files:
            p = os.path.join(r, f)
            lines.append((("./" + os.path.relpath(p, root)).encode(), _sha(p)))
    lines.sort()
    body = b"".join(h.encode() + b"  " + rel + b"\n" for rel, h in lines)
    return hashlib.sha256(body).hexdigest(), len(lines)


def check_data():
    """Refuse unless all three read-only roots still match DATA_MANIFEST.txt."""
    want = {}
    for line in open(os.path.join(HERE, DATA_MANIFEST)):
        if line.strip() and not line.startswith("#"):
            parts = line.split()
            want[os.path.realpath(parts[-1].split("=", 1)[1])] = parts[0]
    for root in MANIFEST_ROOTS:
        w = want.get(os.path.realpath(root))
        got, n = data_manifest(root)
        if w is None or got != w:
            sys.exit(f"REFUSING: {root} does not match {DATA_MANIFEST} ({got[:12]}... vs {(w or 'missing')[:12]}..., {n} files)")


def _commit(paths, msg):
    a = _git("add", "-f", "--", *paths)
    c = _git("commit", "-q", "-m", msg, "--", *paths)
    if a.returncode or c.returncode:
        sys.exit(f"REFUSING: could not commit {paths}: {(a.stderr + c.stderr).strip()}")
    return _git("rev-parse", "--short", "HEAD").stdout.strip()


def _ever(spec):
    """Paths matching `spec` that appear in any commit or reflog entry."""
    return set(_git("log", "--all", "--reflog", "--name-only", "--format=", "--", spec).stdout.split())


def start_attempt(folder, tag, retry):
    """Read once. `git fetch origin` first (review L3: remote-tracking refs then count as history, so a run on a branch that
    was later deleted locally is still seen). Refuse if any file of this run is on disk in `folder` or was ever committed;
    with `retry` (crash fix) only STARTED markers may exist. Then write + COMMIT a STARTED marker and PUSH it (refuse if the
    push fails) before any data is read."""
    f = _git("fetch", "-q", "origin")
    if f.returncode != 0:
        sys.exit(f"REFUSING: git fetch origin failed (read-once needs the remote history): {f.stderr.strip()}")
    d = os.path.join(HERE, folder)
    disk = {os.path.join(folder, f) for f in (os.listdir(d) if os.path.isdir(d) else [])}
    rel_here = os.path.relpath(HERE, _git("rev-parse", "--show-toplevel").stdout.strip())
    hist = {os.path.relpath(x, rel_here) for x in _ever(f"{folder}/")}
    seen = disk | hist
    markers = {x for x in seen if os.path.basename(x).startswith(tag)}
    if seen and not retry:
        sys.exit(f"REFUSING: read once: {sorted(seen)} on disk or in git history. A crash fix re-runs only with --crash-retry.")
    if retry and (seen - markers or not markers):
        sys.exit(f"REFUSING --crash-retry: an output exists or existed ({sorted(seen - markers)}), or no earlier attempt.")
    name = os.path.join(folder, tag + (f"_{len(markers) + 1}" if markers else ""))
    head = _git("rev-parse", "HEAD").stdout.strip()
    hashlog = _git("log", "--format=%h %ad %s", "--date=iso", "--", RECORD).stdout.strip()
    os.makedirs(d, exist_ok=True)
    open(os.path.join(HERE, name), "w").write(
        f"started {datetime.now(timezone.utc).isoformat(timespec='seconds')}\nHEAD {head}\nargv {' '.join(sys.argv)}\n"
        f"{RECORD} history:\n{hashlog}\n")
    _commit([name], f"undrafted study: {name} (undrafted.py; written and committed before any data is read)")
    br = _git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    ps = _git("push", "-q", "origin", f"HEAD:refs/heads/{br}")
    if ps.returncode != 0:
        sys.exit(f"REFUSING: could not push {name} to origin ({ps.stderr.strip()}); no data read. The marker stays committed "
                 "locally: push it by hand, then --crash-retry.")
    return name, head, hashlog


def results_computed(folder, name):
    """Commit a marker once results exist in memory, before any output is written: --crash-retry is refused after this."""
    path = os.path.join(folder, name)
    open(os.path.join(HERE, path), "w").write(f"results computed {datetime.now(timezone.utc).isoformat(timespec='seconds')}\n")
    _commit([path], f"undrafted study: {path} (undrafted.py; results computed, outputs follow)")


# ==== small helpers =========================================================================================================
def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalpha())


def first_eligible_year(birth):
    """First draft year Y with 18 by Sept 15 of Y (draft_lib.first_time_eligible)."""
    y = birth.year + 18 if birth <= date(birth.year, 9, 15) else birth.year + 19
    assert L.first_time_eligible(birth, y), birth
    return y


def band_of(fe):
    return next((f"{lo}-{hi}" for lo, hi in BANDS if lo <= fe <= hi), None)


def career_of(gp):
    return next((lab for lab, lo, hi in CAREER if lo <= gp <= hi), None)


def intl_event(lab):
    lab = lab or ""
    return lab.endswith("-Q") or lab.startswith(("WC", "WJ", "Oly", "World", "Olympic")) or "Olympic" in lab


def wmedian(v, w=None):
    v = np.asarray(v, float)
    w = np.ones(len(v)) if w is None else np.asarray(w, float)
    if len(v) == 0 or w.sum() == 0:
        return np.nan
    o = np.argsort(v, kind="stable")
    c = np.cumsum(w[o])
    return float(v[o][np.searchsorted(c, 0.5 * c[-1])])


def load_records():
    """records.nhl.com rows 1963-2026 (1963-2004 from the 12/18 snapshot, 2005-2026 from the 12/17 cache)."""
    rows = []
    for d in (os.path.join(NEW_SNAP, "records"), S1_CACHE):
        for f in sorted(os.listdir(d)):
            if f.startswith("records_draft_"):
                rows += json.load(open(os.path.join(d, f)))["data"]
    return rows


def load_bios():
    rows = []
    for f in sorted(os.listdir(os.path.join(NEW_SNAP, "bios"))):
        rows += json.load(open(os.path.join(NEW_SNAP, "bios", f)))["data"]
    return rows


def load_cs():
    """{(norm last name, birth date): {list year: (height in, weight lb)}} from the Central Scouting FINAL skater lists:
    entries without a finalRank (midterm only) are skipped (PREREG s4, decision 11.3; review M1)."""
    cs = {}
    for f in sorted(os.listdir(CS_DIR)):
        if f.startswith("rank_") and f.endswith(("_1.json", "_2.json")):
            y = int(f.split("_")[1])
            for r in json.load(open(os.path.join(CS_DIR, f)))["rankings"]:
                if r.get("birthDate") and r.get("heightInInches") and r.get("weightInPounds") and r.get("finalRank"):
                    cs.setdefault((norm(r.get("lastName")), r["birthDate"][:10]), {})[y] = (r["heightInInches"],
                                                                                           r["weightInPounds"])
    return cs


def round_maps(records):
    out = {}
    for p in records:
        if p.get("overallPickNumber"):
            out.setdefault(p["draftYear"], {})[p["overallPickNumber"]] = p["roundNumber"]
    return out


# ==== drafted players through the frozen pipeline (the first study's own path) ==============================================
def load_drafted():
    """All drafted skaters 2005-2026 from the 12/17 cache, features with the FROZEN factors and scaling, frozen H1 prediction
    (in-sample for 2005-2019, out-of-sample 2020-2026). Same calls as study.py test / secondary.py."""
    fr = json.load(open(S1_FROZEN))
    L.CACHE = S.CACHE
    df, unmapped, rows = S.load(2026)
    F, _ = S.build_features(df, fr["factors"], fr["feature_stats"])
    F["pred"] = S.h1_predict(fr["h1"], F)
    return F, fr


def repro_check(F):
    """Frozen pipeline vs the published page CSV, classes 2020-2026: same players, same rated flag, |pred diff| <= 1e-9, same
    class rank. Returns (ok, lines)."""
    pg = pd.read_csv(PAGE_CSV)
    pg = pg[(pg.year >= 2020) & (pg.pos != "G")]
    m = pg.merge(F[F.year >= 2020][["year", "pid", "pred", "rated"]], on=["year", "pid"], how="outer", suffixes=("_pg", "_f"),
                 indicator=True)
    only = m[m._merge != "both"]
    b = m[m._merge == "both"]
    rated_diff = int((b.rated_pg.astype(bool) != b.rated_f.astype(bool)).sum())
    r = b[b.rated_pg.astype(bool)]
    diff = (r.pred_log_pick - r.pred).abs()
    fr_rank = F[(F.year >= 2020) & F.rated].assign(rk=lambda d: d.groupby("year").pred.rank(method="first"))
    rk = r.merge(fr_rank[["year", "pid", "rk"]], on=["year", "pid"])
    rank_diff = int((rk.rating_rank != rk.rk).sum())
    ok = len(only) == 0 and rated_diff == 0 and len(r) > 0 and float(diff.max()) <= REPRO_TOL and rank_diff == 0
    lines = [f"- Published page rows 2020-2026 (skaters): {len(pg)}; frozen-pipeline rows: {int((F.year >= 2020).sum())}; "
             f"rows in only one of them: {len(only)}; rated flag differs: {rated_diff}.",
             f"- Rated skaters compared: {len(r)}; max |pred_log_pick difference| = {float(diff.max()) if len(r) else float('nan'):.3e} "
             f"(tolerance {REPRO_TOL:g}); class ranks that differ: {rank_diff}.",
             f"- **{'PASS' if ok else 'FAIL'}**: the frozen model {'reproduces' if ok else 'does NOT reproduce'} the published "
             "2020-2026 predictions."]
    return ok, lines


# ==== the undrafted code path (used for undrafted players, and in `repro` on drafted players as a check) ===================
def label_entry_problem(lab, grp):
    """None if `lab -> grp` is an allowed step-5 map entry: the label is unknown to the frozen map (classify gives no group,
    which also catches the High-*/Minor-* prefix rules, review L1), is not an international event, and the target is an
    existing league group."""
    if grp == "TOURNAMENT" or not any(v[0] == grp for v in L.LEAGUE.values()):
        return "target is not an existing league group"
    if intl_event(lab) or lab in L.TOURNAMENT:
        return "international event labels stay unmapped"
    if L.classify(lab, "")[0] is not None:
        return "label already has a group in the frozen map"
    return None


def labels_listed():
    """Unmapped labels listed by `labels` in labels/labels_raw.md (the only labels a map entry may name)."""
    out, on = set(), False
    for line in open(os.path.join(HERE, LABELS_OUT)):
        if line.startswith("## "):
            on = line.startswith("## Unmapped labels")
        elif on and line.startswith("- ") and " rows, " in line:
            out.add(line[2:].rsplit(": ", 1)[0])
    return out


def validate_label_map():
    """Review L1: run before the STARTED marker, so a bad entry cannot burn the read-once run. Reads only the JSON, the
    labels output and the frozen map."""
    lm = json.load(open(os.path.join(HERE, LABEL_MAP)))
    listed = labels_listed()
    bad = [f"{k} -> {v}: {label_entry_problem(k, v) or 'not in the unmapped list of ' + LABELS_OUT}"
           for k, v in lm.items() if label_entry_problem(k, v) or k not in listed]
    if bad:
        sys.exit("REFUSING: label map (no marker written, no data read):\n  - " + "\n  - ".join(bad))
    return lm


def build_pseudo(specs, landing_dir, label_map=None):
    """Feature frame for players given as pseudo draft records (no pick): each spec = {pid, cls, name, birth (ISO), pos_raw,
    shoots, height, weight}. Pages from `landing_dir`. The label map (owner/step-5 mapping to EXISTING groups) is applied
    only while these pages are parsed, then removed, so drafted classmates are never affected."""
    fr = json.load(open(S1_FROZEN))
    recs = [{"draftYear": s["cls"], "playerId": s["pid"], "overallPickNumber": float("nan"), "roundNumber": float("nan"),
             "triCode": None, "playerName": s["name"], "position": s["pos_raw"], "birthDate": s["birth"],
             "height": s["height"], "weight": s["weight"], "countryCode": None, "shootsCatches": s["shoots"],
             "amateurLeague": None, "amateurClubName": None} for s in specs]
    assert len({r["playerId"] for r in recs}) == len(recs), "one record per player per build"
    allowed = {r["playerId"] for r in recs}
    orig_picks, orig_landing, orig_cache = L.load_picks, L.load_landing, L.CACHE

    def landing(pid):
        if pid not in allowed:
            raise RuntimeError(f"guard: landing page {pid} not in this build")
        f = os.path.join(landing_dir, f"{pid}.json.gz")
        return json.load(gzip.open(f)) if os.path.exists(f) else None
    added = []
    for lab, grp in (label_map or {}).items():
        problem = label_entry_problem(lab, grp)
        if problem:
            sys.exit(f"REFUSING label map entry {lab} -> {grp}: {problem}")
        L.LEAGUE[lab] = next(v for v in L.LEAGUE.values() if v[0] == grp)
        added.append(lab)
    L.load_picks, L.load_landing = (lambda *a, **k: list(recs)), landing
    try:
        df, unmapped, rows = L.build(last_class=max(s["cls"] for s in specs), keep_rows=True)
    finally:
        L.load_picks, L.load_landing, L.CACHE = orig_picks, orig_landing, orig_cache
        for lab in added:
            del L.LEAGUE[lab]
    df = df[df["loaded"] == True].copy()  # noqa: E712
    F, _ = S.build_features(df, fr["factors"], fr["feature_stats"])
    F["pred"] = S.h1_predict(fr["h1"], F)
    return F, rows, unmapped


def insert_rank(pred, cls, pid, D, rmap):
    """Class rank of one inserted player among the class's rated drafted skaters (himself excluded if drafted): r = 1 + number
    with a lower frozen prediction; projected slot/round by the page rule (r-th rated skater's real pick)."""
    c = D[(D.year == cls) & D.rated & (D.pid != pid)]
    n = len(c)
    r = 1 + int((c.pred.values < pred).sum())
    slots = np.sort(c.overall.values)
    if r <= n:
        slot = int(slots[r - 1])
        rnd = int(rmap[cls][slot])
    else:
        slot, rnd = None, None
    return {"rank": r, "n_class": n, "pct": (r - 1) / n, "slot": slot, "round": rnd}


def round_bucket(rnd):
    return "after every drafted skater" if rnd is None else "R1-2" if rnd <= 2 else "R3-4" if rnd <= 4 else "R5-7"


RB = ["R1-2", "R3-4", "R5-7", "after every drafted skater"]
OVERAGE_NOTE = ("Y0+1 / Y0+2 placements include the rating's overage step (about +0.66 F / +0.56 D log pick per year), so "
                "they are later than Y0 even with unchanged scoring. Table 6 is description only; no late-development reading "
                "is made from it.")
REASONS = ["class outside 2005-2026 (no drafted class to rank in)", "no player page",
           "no regular-season row for the draft season or the season before",
           "games only in leagues without a factor or with an unmapped label",
           "under 10 games in leagues with a factor in both seasons"]                 # PREREG s4 order (owner decision 11.8)


def repro_pseudo(D, records, rmap):
    """Undrafted code path on DRAFTED skaters 2020-2026 (their own draft listing, their own class, 12/17 pages): predictions
    and inserted ranks must equal the published ones."""
    pg = pd.read_csv(PAGE_CSV)
    pg = pg[(pg.year >= 2020) & (pg.pos != "G")]
    by = {}
    for p in records:
        if p.get("playerId") and 2020 <= p["draftYear"] <= 2026:
            if p["playerId"] not in by or p["draftYear"] > by[p["playerId"]]["draftYear"]:
                by[p["playerId"]] = p
    later = {p["playerId"] for p in records if p.get("playerId") and p["draftYear"] > 2026}
    specs = [{"pid": p["playerId"], "cls": p["draftYear"], "name": p["playerName"], "birth": p.get("birthDate"),
              "pos_raw": p.get("position") or "", "shoots": p.get("shootsCatches"), "height": p.get("height"),
              "weight": p.get("weight")} for p in by.values() if p.get("position") != "G" and p["playerId"] not in later]
    X, _, _ = build_pseudo(specs, os.path.join(S1_CACHE, "landing"))
    m = pg.merge(X[["year", "pid", "pred", "rated"]], on=["year", "pid"], how="inner")
    r = m[m.rated_x.astype(bool)]
    diff = (r.pred_log_pick - r.pred).abs()
    rank_bad = 0
    for row in r.itertuples():
        ins = insert_rank(row.pred, row.year, row.pid, D, rmap)
        rank_bad += int(ins["rank"] != int(row.rating_rank))
    ok = len(m) == len(pg) and int((m.rated_x.astype(bool) != m.rated_y.astype(bool)).sum()) == 0 and \
        float(diff.max()) <= REPRO_TOL and rank_bad == 0
    return ok, [f"- Pseudo-record path on drafted skaters 2020-2026: matched {len(m)} of {len(pg)} page rows; rated flag "
                f"differs {int((m.rated_x.astype(bool) != m.rated_y.astype(bool)).sum())}; max |pred difference| "
                f"{float(diff.max()):.3e}; inserted rank (classmates without himself) differs from the published class rank "
                f"for {rank_bad} of {len(r)}.",
                f"- **{'PASS' if ok else 'FAIL'}**: the undrafted code path {'reproduces' if ok else 'does NOT reproduce'} the "
                "frozen pipeline on drafted players."]


# ==== the undrafted population ==============================================================================================
def population(records, bios):
    drafted = {p["playerId"] for p in records if p.get("playerId")}
    pop = []
    for b in bios:
        if b["draftYear"] is not None or b["playerId"] in drafted or not b.get("birthDate"):
            continue
        fe = first_eligible_year(date.fromisoformat(b["birthDate"][:10]))
        if FIRST_ELIG <= fe <= LAST_ELIG and os.path.exists(os.path.join(NEW_SNAP, "landing", f"{b['playerId']}.json.gz")):
            pop.append(dict(b, fe=fe))
    nf = sum(b["positionCode"] != "D" for b in pop)
    assert (len(pop), nf, len(pop) - nf) == (N_POP, N_POP_F, N_POP_D), (len(pop), nf)
    return pop


def size_for(b, cls, cs, mode):
    """(height, weight, source). mode 'main' = PREREG s4 rule; 'mean' = frozen dev mean (size switched off)."""
    if mode == "mean":
        return None, None, "dev mean"
    lists = cs.get((norm(b["lastName"]), b["birthDate"][:10]), {})
    yrs = [y for y in lists if b["fe"] <= y <= b["fe"] + 3]
    if yrs:
        y = min(yrs, key=lambda y: (abs(y - cls), y))
        return lists[y][0], lists[y][1], f"CS {y}"
    return b["height"] - SIZE_ADJ_IN, b["weight"] - SIZE_ADJ_LB, "NHL listing adjusted"


def specs_for(pop, k, cs, mode):
    fr = json.load(open(S1_FROZEN))
    out = []
    for b in pop:
        cls = b["fe"] + k
        pos_raw = {"C": "C", "L": "LW", "R": "RW", "D": "D"}[b["positionCode"]]
        h, w, src = size_for(b, cls, cs, mode)
        if mode == "mean":
            g = "D" if pos_raw == "D" else "F"
            h, w = fr["feature_stats"]["height"][g][0], fr["feature_stats"]["weight"][g][0]
        out.append({"pid": b["playerId"], "cls": cls, "name": b["skaterFullName"], "birth": b["birthDate"][:10],
                    "pos_raw": pos_raw, "shoots": b.get("shootsCatches"), "height": h, "weight": w, "size_src": src})
    return out


def not_rated_reason(rows, cls):
    fr = json.load(open(S1_FROZEN))["factors"]
    seas = [r for r in rows if r["season"] in (cls - 1, cls - 2) and r["group"] != "TOURNAMENT"]
    if not seas:
        return "no regular-season row for the draft season or the season before"
    fac_gp = []
    for s in (cls - 1, cls - 2):
        agg = L.season_by_group(rows, s)
        fac_gp.append(sum(v[0] for g, v in agg.items() if P.factor_for(g, v[4], fr["fac"], fr["node"]) is not None))
    if max(fac_gp) == 0:
        return "games only in leagues without a factor or with an unmapped label"
    return "under 10 games in leagues with a factor in both seasons"


def rate_population(pop, D, rmap, cs, label_map, mode, landing_dir=None):
    """One row per (player, offset): rated flag, frozen prediction, inserted class rank, projected round, reasons."""
    out = []
    for k in OFFSETS:
        specs = specs_for(pop, k, cs, mode)
        X, rows, _ = build_pseudo(specs, landing_dir or os.path.join(NEW_SNAP, "landing"), label_map)
        X = X.set_index("pid")
        for s in specs:
            x = X.loc[s["pid"]] if s["pid"] in X.index else None
            rec = {"pid": s["pid"], "k": k, "cls": s["cls"], "size_src": s["size_src"], "rated": False, "reason": None}
            if not 2005 <= s["cls"] <= 2026:
                rec["reason"] = "class outside 2005-2026 (no drafted class to rank in)"
            elif x is None:
                rec["reason"] = "no player page"
            elif not bool(x.rated):
                rec["reason"] = not_rated_reason(rows[s["pid"]], s["cls"])
            else:
                rec.update(rated=True, pred=float(x.pred), ds_carry=int(x.ds_carry), d1_missing=int(x.d1_missing),
                           famgrp=x.famgrp, **insert_rank(float(x.pred), s["cls"], s["pid"], D, rmap))
            if k == 0 and x is not None:
                rec.update(ds_league=x.get("ds_league"), ds_gp=x.get("ds_gp"), ds_g=x.get("ds_g"), ds_a=x.get("ds_a"),
                           ds_pts=x.get("ds_pts"))
            out.append(rec)
    return pd.DataFrame(out)


# ==== drafted comparison baseline (PREREG 5a) ===============================================================================
def baseline(D, records, bios_gp):
    """Drafted rated skaters, classes 2005-2022 with first-eligible year 2005-2022: class percentile from the page's
    published ratings (back-test 2005-2019, frozen 2020-2022); sensitivities: frozen in-sample (pct_in) and "mixed"
    (pct_mix). `first_time` marks players drafted in their first-eligible class (review H1)."""
    pg = pd.read_csv(PAGE_CSV)
    pg = pg[(pg.pos != "G") & pg.rated.astype(bool) & pg.year.between(*BASE_CLASSES)].copy()
    n = pg.groupby("year").pid.transform("count")
    pg["pct_pub"] = (pg.rating_rank - 1) / (n - 1)
    Dr = D[D.rated & D.year.between(*BASE_CLASSES)].copy()
    Dr["rk"] = Dr.groupby("year").pred.rank(method="first")
    Dr["pct_in"] = (Dr.rk - 1) / (Dr.groupby("year").pid.transform("count") - 1)
    pg = pg.merge(Dr[["year", "pid", "pct_in"]], on=["year", "pid"], how="left")
    birth = {}
    for p in records:
        if p.get("playerId") and p.get("birthDate"):
            birth[p["playerId"]] = date.fromisoformat(p["birthDate"][:10])
    pg["fe"] = [first_eligible_year(birth[p]) for p in pg.pid]
    pg = pg[pg.fe.between(*BASE_CLASSES)]
    pg["gp"] = [bios_gp.get(p, 0) for p in pg.pid]
    pg["career"] = pg.gp.map(career_of)
    pg["band"] = pg.fe.map(band_of)
    pg["posg"] = np.where(pg.pos == "D", "D", "F")
    pg["first_time"] = pg.fe == pg.year                       # review H1: drafted in his first-eligible class
    # review L5 "mixed": his published (out-of-sample) prediction inserted alone among the frozen in-sample classmates, the
    # undrafted construction applied to drafted players
    mixed = []
    for r in pg.itertuples():
        c = Dr[(Dr.year == r.year) & (Dr.pid != r.pid)].pred.values
        mixed.append(int((c < r.pred_log_pick).sum()) / len(c))
    pg["pct_mix"] = mixed
    return pg


def compare(U, B, careers, col, rng):
    """Undrafted vs a drafted baseline, matched by stratum (position group x first-eligible band x career band): baseline
    players weighted so the strata mix equals the undrafted group's. Difference in (weighted) medians of the class
    percentile, stratified bootstrap 95% interval (players resampled within stratum)."""
    u = U[U.career.isin(careers)]
    b = B[B.career.isin(careers) & B[col].notna()]
    keys = ["posg", "band", "career"]
    us = {k: g.pct.values for k, g in u.groupby(keys)}
    bs = {k: g[col].values for k, g in b.groupby(keys)}
    common = [k for k in us if k in bs]
    dropped = sum(len(us[k]) for k in us if k not in bs)

    def stat(uu, bb):
        uv = np.concatenate([uu[k] for k in common])
        bv = np.concatenate([bb[k] for k in common])
        bw = np.concatenate([np.full(len(bb[k]), len(uu[k]) / len(bb[k])) for k in common])
        return wmedian(uv), wmedian(bv, bw), wmedian(uv) - wmedian(bv, bw)
    if not common:
        return None
    mu, mb, d = stat(us, bs)
    boots = []
    for _ in range(NBOOT):
        uu = {k: rng.choice(us[k], len(us[k])) for k in common}
        bb = {k: rng.choice(bs[k], len(bs[k])) for k in common}
        boots.append(stat(uu, bb)[2])
    lo, hi = np.quantile(boots, [0.025, 0.975])
    return {"n_u": int(sum(len(us[k]) for k in common)), "n_b": int(sum(len(bs[k]) for k in common)), "dropped_u": dropped,
            "med_u": mu, "med_b": mb, "diff": d, "lo": float(lo), "hi": float(hi)}


def overage_reference(D, records, rmap):
    """Review M3 reference rows (DRAFTED players only): rated skaters drafted in their first-eligible class (rounds 3-7,
    classes 2005-2022), scored through the same pseudo-record path in their own class (Y0) and as overagers in Y0+1 and
    Y0+2, with their draft-day listing and their own 12/17 pages; inserted among the class without themselves."""
    by = {}
    for p in records:
        if p.get("playerId") and BASE_CLASSES[0] <= p["draftYear"] <= 2026:
            if p["playerId"] not in by or p["draftYear"] > by[p["playerId"]]["draftYear"]:
                by[p["playerId"]] = p
    keep = []
    for p in by.values():
        if p.get("position") == "G" or not p.get("birthDate") or not (3 <= (p.get("roundNumber") or 0)):
            continue
        fe = first_eligible_year(date.fromisoformat(p["birthDate"][:10]))
        if fe == p["draftYear"] <= BASE_CLASSES[1]:
            keep.append(p)
    rated_ids = set(D[D.rated].pid)
    keep = [p for p in keep if p["playerId"] in rated_ids]
    rows = []
    for k in OFFSETS:
        specs = [{"pid": p["playerId"], "cls": p["draftYear"] + k, "name": p["playerName"], "birth": p["birthDate"][:10],
                  "pos_raw": p.get("position") or "", "shoots": p.get("shootsCatches"), "height": p.get("height"),
                  "weight": p.get("weight")} for p in keep]
        X, _, _ = build_pseudo(specs, os.path.join(S1_CACHE, "landing"))
        for x in X[X.rated].itertuples():
            rows.append({"pid": x.pid, "k": k, "pct": insert_rank(float(x.pred), int(x.year), x.pid, D, rmap)["pct"]})
    return pd.DataFrame(rows)


# ==== report ================================================================================================================
def fmt(x, d=2):
    return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def summary_rows(R, label):
    """n, not rated (+ reasons), median / IQR class percentile, projected-round shares. Group numbers only."""
    rated = R[R.rated]
    q = rated.pct.quantile([.25, .5, .75]).values if len(rated) else [np.nan] * 3
    sh = rated["round"].map(lambda r: round_bucket(None if pd.isna(r) else int(r))).value_counts()
    return [label, len(R), len(R) - len(rated), len(rated), fmt(q[1]), f"{fmt(q[0])}-{fmt(q[2])}" if len(rated) else "-"] + \
        [f"{int(sh.get(b, 0))} ({100 * sh.get(b, 0) / len(rated):.0f}%)" if len(rated) else "-" for b in RB]


SUM_HEAD = ["Group", "players", "not rated", "rated", "median class percentile", "IQR", "proj. R1-2", "R3-4", "R5-7",
            "after every drafted skater"]


def report(pop, res, res_mean, B, head_lines, rng, ref=None, bios_gp=None):
    info = pd.DataFrame([{"pid": b["playerId"], "name": b["skaterFullName"], "born": b["birthDate"][:10], "fe": b["fe"],
                          "gp": b["gamesPlayed"], "posg": "D" if b["positionCode"] == "D" else "F"} for b in pop])
    info["band"] = info.fe.map(band_of)
    info["career"] = info.gp.map(career_of)
    R = res.merge(info, on="pid")
    Rm = res_mean.merge(info, on="pid")
    out = ["# Undrafted study: run results (undrafted.py run, read once)", "",
           "**Survivors only.** Every player here reached the NHL without being drafted. The many undrafted players who never "
           "reached the NHL are in no NHL source and are not counted, so this study cannot measure how often the rating "
           "places undrafted players early. Class percentile = share of the class's rated drafted skaters the frozen stats rating "
           "places ahead of him (0 = first, 1 = behind every drafted skater). Group numbers only; no percentage next to "
           "any name. In tables 1-3, 5 and 7 the median and IQR use linear interpolation and the projected-round shares are "
           "out of rated players.", ""] + head_lines
    nums = {"summary": {}, "compare": {}, "sensitivity": {}}
    for k, title in ((0, "## 1. Class Y0 (first eligibility, PRIMARY)"), (1, "## 2. Class Y0+1 (secondary)"),
                     (2, "## 3. Class Y0+2 (secondary)")):
        Rk = R[R.k == k]
        rows = []
        for lab, lo in GP_GROUPS:
            g = Rk[Rk.gp >= lo]
            rows.append(summary_rows(g, lab))
            for pg in "FD":
                rows.append(summary_rows(g[g.posg == pg], f"  {lab}, {pg}"))
            for lo_, hi_ in BANDS:
                rows.append(summary_rows(g[g.band == f"{lo_}-{hi_}"], f"  {lab}, first eligible {lo_}-{hi_}"))
        nums["summary"][f"Y0+{k}"] = rows
        reasons = Rk[~Rk.rated].reason.value_counts()
        assert set(reasons.index) <= set(REASONS), set(reasons.index) - set(REASONS)
        out += [title, "", L.md(SUM_HEAD, rows), "",
                "Not rated (count only; reasons grouped): " + ("; ".join(f"{r}: {int(reasons[r])}" for r in REASONS
                                                                       if r in reasons) or "none") + ".",
                "Size source of rated players: " + "; ".join(
                    f"{s}: {n}" for s, n in Rk[Rk.rated].size_src.map(lambda x: "CS list" if x.startswith("CS") else x)
                    .value_counts().items()) + ".", ""]
    # 5a comparison (Y0, main size rule)
    U0 = R[(R.k == 0) & R.rated & R.career.notna()]
    Um = Rm[(Rm.k == 0) & Rm.rated & Rm.career.notna()]
    B_ft = B[B.first_time]
    B_pri, B_alt = (B_ft, B) if BASELINE_FIRST_TIME_ONLY else (B, B_ft)
    pri_txt = "drafted in their first-eligible class only" if BASELINE_FIRST_TIME_ONLY else "all drafted (incl. overage draftees)"
    alt_txt = "incl. overage draftees" if BASELINE_FIRST_TIME_ONLY else "first-eligible-class draftees only"
    rows, rows_s = [], []
    for lab, careers in CMP_GROUPS:
        n_unr = int(len(R[(R.k == 0) & ~R.rated & R.career.isin(careers)]))
        nm_all, nm_37 = (("first-eligible draftees, all rounds", "first-eligible draftees, rounds 3-7")
                         if BASELINE_FIRST_TIME_ONLY else ("all drafted", "drafted rounds 3-7"))
        for bname, bb, ba in ((nm_all, B_pri, B_alt), (nm_37, B_pri[B_pri["round"] >= 3], B_alt[B_alt["round"] >= 3])):
            c = compare(U0, bb, careers, "pct_pub", rng)
            sens = {"baseline_in_sample": compare(U0, bb, careers, "pct_in", rng),
                    "baseline_mixed": compare(U0, bb, careers, "pct_mix", rng),
                    "undrafted_size_off": compare(Um, bb, careers, "pct_pub", rng),
                    "other_baseline": compare(U0, ba, careers, "pct_pub", rng)}
            nums["compare"][f"{lab} vs {bname}"] = dict(c or {}, undrafted_not_rated_y0=n_unr)
            nums["sensitivity"][f"{lab} vs {bname}"] = sens
            if c:
                rows.append([lab, bname, c["n_u"], n_unr, c["n_b"], c["dropped_u"], fmt(c["med_u"]), fmt(c["med_b"]),
                             f"{c['diff']:+.2f} ({c['lo']:+.2f} to {c['hi']:+.2f})"])
            rows_s.append([lab, bname] + [f"{x['diff']:+.2f} ({x['lo']:+.2f} to {x['hi']:+.2f})" if x else "-"
                                          for x in sens.values()])
    out += ["## 4. Comparison with drafted skaters who had similar NHL careers (Y0, PREREG 5a; descriptive, no pass line)", "",
            f"Drafted baseline: {pri_txt}; rated skaters of classes 2005-2022 with first-eligible year 2005-2022; their class "
            "percentile from the published page ratings (back-test 2005-2019, frozen 2020-2022). Matched by position group x "
            "first-eligible band x NHL-games band; baseline weighted to the undrafted strata mix; undrafted players in a "
            "stratum with no drafted player are dropped (count shown); undrafted players not rated in Y0 are not in the "
            "comparison (count shown; reasons in table 1). Medians here = smallest value whose cumulative weight reaches "
            f"half. Difference = undrafted minus drafted (+ = undrafted placed later); stratified bootstrap 95% interval, "
            f"{NBOOT} resamples, seed {SEED}.", "",
            L.md(["NHL games", "baseline", "undrafted n", "undrafted not rated (Y0)", "drafted n", "undrafted dropped",
                  "undrafted median", "drafted median", "difference (95% interval)"], rows), "",
            "Sensitivities (difference, 95% interval): drafted percentile from the frozen model in-sample; drafted 'mixed' "
            "(his published prediction inserted among in-sample classmates, the undrafted construction); undrafted with "
            f"size switched off (dev mean height/weight); the other baseline ({alt_txt}).", "",
            L.md(["NHL games", "baseline", "baseline in-sample", "baseline mixed", "undrafted size off", alt_txt], rows_s), ""]
    # size sensitivity, summary
    rows = [summary_rows(Rm[(Rm.k == 0) & (Rm.gp >= lo)], lab) for lab, lo in GP_GROUPS]
    assert set(R[(R.k == 0) & ~R.rated].pid) == set(Rm[(Rm.k == 0) & ~Rm.rated].pid), "size rule changed who is rated"
    out += ["## 5. Size switched off (dev mean height/weight), class Y0", "", L.md(SUM_HEAD, rows), "",
            "Not rated: same players and reasons as table 1 (size does not change who is rated).", ""]
    # overage years, paired (description only; review M3)
    W = R[R.rated].pivot_table(index="pid", columns="k", values="pct").reindex(columns=list(OFFSETS)).dropna()
    left = R[~R.pid.isin(W.index)]
    first_unr = left[~left.rated].sort_values("k").groupby("pid").first()
    lo_c = first_unr.groupby(["k", "reason"]).size()
    rows = []
    for lab, lo in GP_GROUPS:
        ids = set(info[info.gp >= lo].pid)
        w = W[W.index.isin(ids)]
        if len(w):
            rows.append([f"undrafted, {lab}", len(w)] + [fmt(w[k].median()) for k in OFFSETS] +
                        [fmt((w[1] - w[0]).median()), fmt((w[2] - w[0]).median())])
        if ref is not None and len(ref):
            Wr = ref.pivot_table(index="pid", columns="k", values="pct").reindex(columns=list(OFFSETS)).dropna()
            wr = Wr[Wr.index.map(lambda p: (bios_gp or {}).get(p, 0) >= lo)]
            if len(wr):
                rows.append([f"drafted reference (first-eligible-class draftees, rounds 3-7), {lab}", len(wr)] +
                            [fmt(wr[k].median()) for k in OFFSETS] +
                            [fmt((wr[1] - wr[0]).median()), fmt((wr[2] - wr[0]).median())])
    out += ["## 6. The same players in Y0, Y0+1, Y0+2 (rated in all three; description only)", "",
            OVERAGE_NOTE, "",
            L.md(["Group", "players", "median Y0", "median Y0+1", "median Y0+2", "median change Y0 -> Y0+1",
                  "median change Y0 -> Y0+2"], rows), "",
            f"Left out (not rated in at least one of Y0..Y0+2): {left.pid.nunique()}; by first unrated class and reason: " +
            ("; ".join(f"Y0+{k}, {r}: {n}" for (k, r), n in lo_c.items()) or "none") + ".",
            "Drafted reference rows: the same pseudo-record path, draft-day listing, own pages, inserted among the class "
            "without himself; grouped by NHL games, not reweighted to the undrafted strata.", ""]
    # by path
    rows = []
    R0 = R[R.k == 0]
    for fam, g in R0[R0.rated].groupby("famgrp"):
        rows.append(summary_rows(g, fam))
    rows.append(summary_rows(R0[~R0.rated], "(not rated in Y0)"))
    r7 = R0[~R0.rated].reason.value_counts()
    out += ["## 7. Class Y0 by draft-season league family (description only)", "", L.md(SUM_HEAD, rows), "",
            "Not rated in Y0 (count only; reasons grouped): " + ("; ".join(f"{r}: {int(r7[r])}" for r in REASONS if r in r7)
                                                                 or "none") + ".", ""]
    # named list
    today = date.today()
    named = info[info.gp >= NAMED_MIN_GP].sort_values(["fe", "name"])
    rows = []
    for p in named.itertuples():
        age = (today - date.fromisoformat(p.born)).days / 365.25
        r = {k: R[(R.pid == p.pid) & (R.k == k)].iloc[0] for k in OFFSETS}
        line = "-" if pd.isna(r[0].get("ds_gp")) else \
            f"{r[0].ds_league} {int(r[0].ds_gp)}-{int(r[0].ds_g)}-{int(r[0].ds_a)}-{int(r[0].ds_pts)}"
        cells = []
        for k in OFFSETS:
            x = r[k]
            if age < 21:
                cells.append("facts only (under 21)")
            elif x.rated:
                cells.append(f"{int(x['rank'])} of {int(x.n_class) + 1}, " +
                             (f"round {int(x['round'])}" if not pd.isna(x["round"]) else "after every drafted skater"))
            else:
                cells.append(f"not rated: {x.reason}")
        rows.append([p.name, p.born, p.fe, line] + cells + [p.gp])
    out += [f"## 8. Named list: undrafted skaters with {NAMED_MIN_GP}+ NHL games (adults; rank and projected round only)", "",
            "Rank = his place among the class's rated drafted skaters plus himself (inserted alone). Projected round = the "
            "round in which the class's skater at that rank was actually taken. A fact about one player, not evidence.", "",
            L.md(["Player", "born", "first eligible", "draft-season line (league GP-G-A-P)", "class Y0", "class Y0+1",
                  "class Y0+2", "NHL GP"], rows), ""]
    return out, nums, R


# ==== modes =================================================================================================================
def repro():
    """Pre-freeze check on DRAFTED players only (no undrafted page is opened)."""
    records = load_records()
    D, _ = load_drafted()
    ok1, l1 = repro_check(D)
    ok2, l2 = repro_pseudo(D, records, round_maps(records))
    out = ["# Reproduction check (undrafted.py repro; drafted players only, no undrafted page opened)", "",
           f"Run {datetime.now(timezone.utc).isoformat(timespec='seconds')}; 12/17 cache {S1_CACHE}.", "",
           "## 1. Frozen pipeline vs published predictions, classes 2020-2026", ""] + l1 + \
          ["", "## 2. The undrafted code path (pseudo draft records, inserted rank) on drafted skaters 2020-2026", ""] + l2
    os.makedirs(os.path.join(HERE, "checks"), exist_ok=True)
    # review L2: after the freeze never rewrite the hashed checks/repro_check.md; write a dated copy instead
    name = "repro_check.md" if not os.path.exists(os.path.join(HERE, RECORD)) else \
        f"repro_check_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.md"
    open(os.path.join(HERE, "checks", name), "w").write("\n".join(out) + "\n")
    print("\n".join(out) + f"\n(written to checks/{name})")
    sys.exit(0 if ok1 and ok2 else 1)


def dryrun():
    """Code exercise before the freeze, DRAFTED players only: the whole run path (rating, baseline, comparison, report)
    with a stand-in population of drafted skaters (classes 2005-2022, rounds 5-7, 1+ NHL GP), their 12/17 pages and
    today's NHL listing, as if undrafted. Output goes to a temp file that is NOT committed (drafted names, ranks already
    public on the draft page); only the section headers and row counts are printed. No undrafted page is opened."""
    import tempfile
    records, bios = load_records(), load_bios()
    rmap = round_maps(records)
    D, _ = load_drafted()
    bios_by = {b["playerId"]: b for b in bios}
    pop = []
    for r in D[D.year.between(2005, 2022) & (D["round"] >= 5)].itertuples():
        b = bios_by.get(r.pid)
        if b and b.get("birthDate") and b.get("height") and b.get("weight"):
            pop.append(dict(b, fe=first_eligible_year(date.fromisoformat(b["birthDate"][:10]))))
    cs = load_cs()
    land = os.path.join(S1_CACHE, "landing")
    res = rate_population(pop, D, rmap, cs, {}, "main", land)
    res_mean = rate_population(pop, D, rmap, cs, {}, "mean", land)
    bios_gp = {b["playerId"]: b["gamesPlayed"] for b in bios}
    B = baseline(D, records, bios_gp)
    ref = overage_reference(D, records, rmap)
    out, nums, R = report(pop, res, res_mean, B, ["(dry run on drafted stand-ins)", ""], np.random.default_rng(SEED), ref,
                          bios_gp)
    tmp = tempfile.NamedTemporaryFile("w", suffix="_undrafted_dryrun.md", delete=False)
    tmp.write("\n".join(out) + "\n"); tmp.close()
    json.dumps(nums, default=str)
    print(f"dry run OK: stand-ins {len(pop)}; rows {len(res)} (rated {int(res.rated.sum())}); report lines {len(out)}; "
          f"sections: {[l for l in out if l.startswith('## ')]}")
    if os.environ.get("KEEP_DRYRUN"):
        print(f"kept (KEEP_DRYRUN set, not committed): {tmp.name}")
    else:
        os.unlink(tmp.name)                                                  # review L11


def label_scan(pop):
    """League labels in the rated seasons (draft season + D-1 of classes Y0..Y0+2 = season starts Y0-2..Y0+1), regular
    season, tournaments skipped: unmapped labels and mapped groups with no frozen factor. Labels and counts only."""
    fac = json.load(open(S1_FROZEN))["factors"]
    unm, nof = {}, {}
    for b in pop:
        f = os.path.join(NEW_SNAP, "landing", f"{b['playerId']}.json.gz")
        for s in L.season_rows(json.load(gzip.open(f))):
            if not (b["fe"] - 2 <= s["season"] <= b["fe"] + 1) or s["group"] == "TOURNAMENT":
                continue
            if s["group"] is None:
                v = unm.setdefault(s["abbrev"], [0, 0]); v[0] += 1; v[1] += s["gp"]
            elif P.factor_for(s["group"], s["family"], fac["fac"], fac["node"]) is None:
                v = nof.setdefault(s["group"], [0, 0]); v[0] += 1; v[1] += s["gp"]
    return ["## Unmapped labels (no group in draft_lib): label, rows, games", ""] + \
        [f"- {k}: {v[0]} rows, {v[1]} GP" + ("  [international event: stays unmapped]" if intl_event(k) else "")
         for k, v in sorted(unm.items(), key=lambda kv: -kv[1][1])] + \
        ["", "## Mapped groups with no frozen factor (own or family): group, rows, games", ""] + \
        [f"- {k}: {v[0]} rows, {v[1]} GP" for k, v in sorted(nof.items(), key=lambda kv: -kv[1][1])]


def labels():
    require_frozen()
    check_data()
    pop = population(load_records(), load_bios())
    out = ["# Step 5: league labels in the rated seasons of the undrafted population (labels only; no feature, no rating)",
           ""] + label_scan(pop) + \
        ["", f"Next: map each unmapped label by its name to an EXISTING group in {LABEL_MAP} (or leave it out = unmapped), "
         "commit, then `undrafted.py run`."]
    os.makedirs(os.path.join(HERE, "labels"), exist_ok=True)
    open(os.path.join(HERE, LABELS_OUT), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


def run(retry=False):
    require_frozen(extra=(LABEL_MAP, LABELS_OUT))
    check_data()
    label_map = validate_label_map()                                        # review L1: before the marker
    marker, head, hashlog = start_attempt(RUN_DIR, "STARTED", retry)        # committed + pushed before any data is read
    records, bios = load_records(), load_bios()
    rmap = round_maps(records)
    D, _ = load_drafted()
    ok, rl = repro_check(D)                                                 # before rating anyone
    if not ok:
        sys.exit("REFUSING: the frozen pipeline does not reproduce the published 2020-2026 predictions:\n" + "\n".join(rl))
    # size adjustment constants re-derived from the data (PREREG s4)
    bios_by = {b["playerId"]: b for b in bios}
    dh, dw = [], []
    last = {}
    for p in records:
        if p.get("playerId") and (p["playerId"] not in last or p["draftYear"] > last[p["playerId"]]["draftYear"]):
            last[p["playerId"]] = p
    for pid, p in last.items():
        b = bios_by.get(pid)
        if b and 2005 <= p["draftYear"] <= 2022 and p.get("height") and p.get("weight") and b.get("height") \
                and b.get("weight") and p.get("position") != "G":
            dh.append(b["height"] - p["height"]); dw.append(b["weight"] - p["weight"])
    med = (float(np.median(dh)), float(np.median(dw)))
    if med != (float(SIZE_ADJ_IN), float(SIZE_ADJ_LB)):
        sys.exit(f"REFUSING: size medians {med} differ from PREREG s4 ({SIZE_ADJ_IN}, {SIZE_ADJ_LB})")
    pop = population(records, bios)
    cs = load_cs()
    res = rate_population(pop, D, rmap, cs, label_map, "main")
    res_mean = rate_population(pop, D, rmap, cs, label_map, "mean")
    bios_gp = {b["playerId"]: b["gamesPlayed"] for b in bios}
    B = baseline(D, records, bios_gp)
    ref = overage_reference(D, records, rmap)                               # drafted players only (review M3)
    rng = np.random.default_rng(SEED)
    import sklearn
    import scipy
    lead = [f"Versions: python {sys.version.split()[0]}, numpy {np.__version__}, pandas {pd.__version__}, scikit-learn "
            f"{sklearn.__version__}, scipy {scipy.__version__}. Primary drafted baseline: "
            f"{'first-eligible-class draftees only' if BASELINE_FIRST_TIME_ONLY else 'all drafted'} "
            f"(BASELINE_FIRST_TIME_ONLY = {BASELINE_FIRST_TIME_ONLY}).", "",
            f"Population: {len(pop)} undrafted skaters first eligible {FIRST_ELIG}-{LAST_ELIG} ({N_POP_F} F, {N_POP_D} D). "
            f"Label map ({len(label_map)}): {', '.join(f'{k} -> {v}' for k, v in sorted(label_map.items())) or 'none'}.", ""] + \
        ["Reproduction check (before any undrafted player was rated):", ""] + rl + ["",
         f"Run record: marker {marker}; code at HEAD {head} (before the marker commit); {RECORD} history:", "", "```",
         hashlog, "```", ""]
    out, nums, R = report(pop, res, res_mean, B, lead, rng, ref, bios_gp)
    results_computed(RUN_DIR, "RESULTS_COMPUTED")       # committed before any output file exists: no retry after this
    txt = "\n".join(out) + "\n"
    paths = [os.path.join(RUN_DIR, "results_raw.md"), os.path.join(RUN_DIR, "numbers.json"),
             os.path.join(RUN_DIR, "per_player.csv")]
    open(os.path.join(HERE, paths[0]), "w").write(txt)
    open(os.path.join(HERE, paths[1]), "w").write(json.dumps(nums, indent=1, default=str))
    # audit file: per player and class, by playerId only (no names, no percentage column): rank, class size, round
    cols = ["pid", "k", "cls", "rated", "reason", "size_src", "pred", "rank", "n_class", "slot", "round", "ds_carry", "d1_missing"]
    res[[c for c in cols if c in res.columns]].to_csv(os.path.join(HERE, paths[2]), index=False, quoting=csv.QUOTE_MINIMAL)
    sha = _commit(paths, "undrafted study: run outputs (undrafted.py run; committed by the script)")
    print(txt + f"\ncommitted {sha}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["guard", "repro", "dryrun", "labels", "run"])
    ap.add_argument("--crash-retry", action="store_true", help="run: second attempt after a crash fix")
    a = ap.parse_args()
    if a.mode == "guard":
        base, full = freeze_problems(), freeze_problems(extra=(LABEL_MAP, LABELS_OUT))
        print("labels mode: " + ("would run (frozen)" if not base else "REFUSES:\n  - " + "\n  - ".join(base)))
        print("run mode:    " + ("would run (frozen, label map committed)" if not full else "REFUSES:\n  - " + "\n  - ".join(full)))
        sys.exit(1 if full else 0)
    elif a.mode == "repro":
        repro()
    elif a.mode == "dryrun":
        dryrun()
    elif a.mode == "labels":
        labels()
    else:
        run(a.crash_retry)
