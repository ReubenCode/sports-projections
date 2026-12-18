#!/usr/bin/env python3
"""Study queue #2 (undrafted (a)), step 1 data recon: raw pulls into a new read-only snapshot. No rating is computed here.

    PY=~/MLB2026_venv311/bin/python
    $PY fetch_recon.py bios                 # api.nhle.com/stats/rest skater/bios, career aggregate, every NHL regular-season
                                            #   skater (draftYear/Round/Overall, birth date, debut season, GP): ~80 pages
    $PY fetch_recon.py records              # records.nhl.com draft lists 1963-2004 (2005-2026 are read from the 12/17
                                            #   snapshot, never re-fetched) for the completeness check
    $PY fetch_recon.py landing --from 2000  # api-web player landing pages of UNDRAFTED skaters whose first draft-eligible
                                            #   year (first study's rule, draft_lib.first_time_eligible) is >= --from
    $PY fetch_recon.py manifest             # DATA_MANIFEST.txt: one line per read-only root read (new snapshot, 12/17 cache,
                                            #   12/17 CS lists); sha256 of the sorted per-file sha256 list, as study A
    $PY fetch_recon.py lock                 # chmod the snapshot read-only (after the manifest)

Same source and style as the first study (docs/nhl_draft_research_2026-12-17/build_dataset.py): one request at a time,
--pace seconds apart (default 0.6 s = under 2 requests a second), Retry-After / doubling backoff on 429/5xx, up to 6 tries,
the run stops after 10 straight failures; everything cached (a re-run fetches only what is missing). Generic User-Agent,
no names or emails.
"""
import argparse
import gzip
import hashlib
import json
import os
import stat
import sys
import time
import urllib.parse
from datetime import date

import requests

SNAP = os.path.expanduser(os.environ.get("PE_UNDRAFTED_SNAP", "~/rnd_data_backup/nhl_undrafted_20261218"))
S1_CACHE = os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217/cache")   # read-only 12/17 snapshot (records 2005-2026)
HERE = os.path.dirname(os.path.abspath(__file__))
BIOS_URL = "https://api.nhle.com/stats/rest/en/skater/bios"
DRAFT_URL = "https://records.nhl.com/site/api/draft?cayenneExp=draftYear={y}"
LANDING_URL = "https://api-web.nhle.com/v1/player/{pid}/landing"
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (research data)"
fails_in_a_row = 0


def get(url, pace):
    global fails_in_a_row
    wait = 60
    for attempt in range(6):
        time.sleep(pace)
        try:
            r = S.get(url, timeout=30)
        except requests.RequestException as e:
            print(f"  network error {e!r}; waiting {wait}s", flush=True)
            time.sleep(wait); wait *= 2
            continue
        if r.status_code == 200:
            fails_in_a_row = 0
            return r.json()
        if r.status_code == 404:
            fails_in_a_row = 0
            return None
        ra = r.headers.get("Retry-After")
        w = int(ra) if ra and ra.isdigit() else wait
        print(f"  HTTP {r.status_code} on {url}: {r.text[:200]!r}; waiting {w}s (attempt {attempt + 1}/6)", flush=True)
        time.sleep(w); wait *= 2
    fails_in_a_row += 1
    if fails_in_a_row >= 10:
        sys.exit("10 straight failed requests: stopping (cache kept; re-run later)")
    return None


def save(path, obj, gz=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with (gzip.open(tmp, "wt") if gz else open(tmp, "w")) as fh:
        json.dump(obj, fh)
    os.replace(tmp, path)


def bios_url(start):
    """Career aggregate over every season, regular season only. Request shape as nhl_data.stats_url (12/17 API change):
    cayenneExp terms sorted by field, season as a range, sort ending on playerId."""
    sort = urllib.parse.quote(json.dumps([{"property": "playerId", "direction": "ASC"}], separators=(",", ":")))
    q = urllib.parse.quote("gameTypeId=2 and seasonId<=20262027 and seasonId>=19171918", safe="=<>")
    return f"{BIOS_URL}?isAggregate=true&isGame=false&sort={sort}&start={start}&limit=100&cayenneExp={q}"


def cmd_bios(pace):
    start, total = 0, None
    while total is None or start < total:
        f = os.path.join(SNAP, "bios", f"skater_bios_{start:05d}.json")
        if os.path.exists(f):
            d = json.load(open(f))
        else:
            d = get(bios_url(start), pace)
            if not d or "data" not in d:
                sys.exit(f"bios start={start}: no data")
            save(f, d)
        total = d["total"]
        start += 100
    print(f"bios: {total} skaters in {start // 100} pages", flush=True)


def load_bios():
    rows = []
    for f in sorted(os.listdir(os.path.join(SNAP, "bios"))):
        rows += json.load(open(os.path.join(SNAP, "bios", f)))["data"]
    return rows


def cmd_records(pace):
    for y in range(1963, 2005):
        f = os.path.join(SNAP, "records", f"records_draft_{y}.json")
        if not os.path.exists(f):
            d = get(DRAFT_URL.format(y=y), pace)
            if not d or not d.get("data"):
                sys.exit(f"draft {y}: no data")
            save(f, d)
    print("records 1963-2004 cached", flush=True)


def first_eligible_year(birth):
    """First draft year Y with 18 by Sept 15 of Y (draft_lib.first_time_eligible): born Sept 16, Y-19 .. Sept 15, Y-18."""
    return birth.year + 18 if birth <= date(birth.year, 9, 15) else birth.year + 19


def drafted_ids():
    ids = set()
    for d in (os.path.join(SNAP, "records"), S1_CACHE):
        for f in os.listdir(d):
            if f.startswith("records_draft_"):
                ids |= {p["playerId"] for p in json.load(open(os.path.join(d, f)))["data"] if p.get("playerId")}
    return ids


def cmd_landing(pace, first_from):
    drafted = drafted_ids()
    want = []
    for b in load_bios():
        if b.get("draftYear") is not None or b["playerId"] in drafted or not b.get("birthDate"):
            continue
        if first_eligible_year(date.fromisoformat(b["birthDate"][:10])) >= first_from:
            want.append(b["playerId"])
    todo = [p for p in want if not os.path.exists(os.path.join(SNAP, "landing", f"{p}.json.gz"))]
    print(f"landing: {len(want)} undrafted skaters with first eligible year >= {first_from}; {len(todo)} to fetch", flush=True)
    miss = 0
    for i, pid in enumerate(todo, 1):
        d = get(LANDING_URL.format(pid=pid), pace)
        if d is None:
            miss += 1
            continue
        save(os.path.join(SNAP, "landing", f"{pid}.json.gz"), d, gz=True)
        if i % 100 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
    print(f"landing done, {miss} missing", flush=True)


def data_manifest(root):
    """Same definition as study A (dplus.data_manifest): sha256 of the sorted lines '<sha256>  ./<path>\\n', i.e.
    `cd <root> && find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum`."""
    lines = []
    for r, _, files in os.walk(root):
        for f in files:
            p = os.path.join(r, f)
            lines.append((("./" + os.path.relpath(p, root)).encode(), hashlib.sha256(open(p, "rb").read()).hexdigest()))
    lines.sort()
    body = b"".join(h.encode() + b"  " + rel + b"\n" for rel, h in lines)
    return hashlib.sha256(body).hexdigest(), len(lines)


MANIFEST_ROOTS = [SNAP, S1_CACHE, os.path.join(os.path.dirname(S1_CACHE), "central_scouting_raw_b")]


def cmd_manifest():
    """One line per read-only root this study reads: the new snapshot, the 12/17 cache (must equal study A's 40fbdb55...)
    and the 12/17 Central Scouting lists."""
    lines = []
    for root in MANIFEST_ROOTS:
        agg, n = data_manifest(root)
        lines.append(f"{agg}  files={n}  root={root}")
        print(agg, n, root)
    open(os.path.join(HERE, "DATA_MANIFEST.txt"), "w").write(
        "\n".join(lines) + "\n# each: sha256 of the sorted per-file sha256 list (fetch_recon.data_manifest; equals "
        "`cd <root> && find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum`)\n")


def cmd_lock():
    for r, dirs, files in os.walk(SNAP):
        for f in files:
            p = os.path.join(r, f)
            os.chmod(p, os.stat(p).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    for r, dirs, _ in os.walk(SNAP, topdown=False):
        for d in dirs:
            p = os.path.join(r, d)
            os.chmod(p, os.stat(p).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    os.chmod(SNAP, os.stat(SNAP).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    print("snapshot read-only:", SNAP)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["bios", "records", "landing", "manifest", "lock"])
    ap.add_argument("--pace", type=float, default=0.6)
    ap.add_argument("--from", dest="first_from", type=int, default=2000)
    a = ap.parse_args()
    if a.pace < 0.5:
        sys.exit("--pace below 0.5 s (over 2 requests a second) is not allowed")
    {"bios": lambda: cmd_bios(a.pace), "records": lambda: cmd_records(a.pace),
     "landing": lambda: cmd_landing(a.pace, a.first_from), "manifest": cmd_manifest, "lock": cmd_lock}[a.cmd]()


if __name__ == "__main__":
    main()
