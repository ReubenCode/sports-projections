#!/usr/bin/env python3
"""NHL draft research dataset (2026-12-17): every pick 2005-2026 with playerId (records.nhl.com, one call per draft year)
and each 2005-2019 draftee's career page (api-web.nhle.com player landing: every season, junior/Europe/NCAA/NHL).

Polite by design (the 12/17 researcher run got HTTP 429 when it went fast): one request at a time, PACE seconds apart,
on 429/5xx wait Retry-After (or 60 s, doubling) and retry up to 6 times, stop the whole run after 10 straight failures.
Everything is cached under cache/ (gitignored), so a stopped run resumes where it left off.

    ~/MLB2026_venv311/bin/python build_dataset.py [--pace 1.0] [--last-class 2019]
"""
import argparse
import gzip
import json
import os
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
DRAFT_URL = "https://records.nhl.com/site/api/draft?cayenneExp=draftYear={y}"
LANDING_URL = "https://api-web.nhle.com/v1/player/{pid}/landing"
S = requests.Session()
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
        print(f"  HTTP {r.status_code} on {url}; waiting {w}s (attempt {attempt + 1}/6)", flush=True)
        time.sleep(w); wait *= 2
    fails_in_a_row += 1
    if fails_in_a_row >= 10:
        sys.exit("10 straight failed requests: stopping (cache kept; re-run later)")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pace", type=float, default=1.0)
    ap.add_argument("--first-class", type=int, default=2005)
    ap.add_argument("--last-class", type=int, default=2019, help="career pages fetched for classes up to this year")
    a = ap.parse_args()
    os.makedirs(os.path.join(CACHE, "landing"), exist_ok=True)

    picks = []
    for y in range(a.first_class, 2027):
        f = os.path.join(CACHE, f"records_draft_{y}.json")
        if not os.path.exists(f):
            d = get(DRAFT_URL.format(y=y), a.pace)
            if not d or not d.get("data"):
                sys.exit(f"draft {y}: no data")
            json.dump(d, open(f, "w"))
        rows = json.load(open(f))["data"]
        print(f"draft {y}: {len(rows)} picks", flush=True)
        picks += rows

    want = sorted({p["playerId"] for p in picks if p.get("playerId") and p["draftYear"] <= a.last_class})
    todo = [pid for pid in want if not os.path.exists(os.path.join(CACHE, "landing", f"{pid}.json.gz"))]
    print(f"career pages: {len(want)} wanted, {len(want) - len(todo)} cached, {len(todo)} to fetch "
          f"(~{len(todo) * (a.pace + 0.3) / 60:.0f} min)", flush=True)
    missing = 0
    for i, pid in enumerate(todo, 1):
        d = get(LANDING_URL.format(pid=pid), a.pace)
        if d is None:
            missing += 1
            continue
        with gzip.open(os.path.join(CACHE, "landing", f"{pid}.json.gz"), "wt") as fh:
            json.dump(d, fh)
        if i % 100 == 0:
            print(f"  {i}/{len(todo)} fetched ({missing} missing)", flush=True)
    no_id = sum(1 for p in picks if not p.get("playerId"))
    print(f"done: {len(want)} draftees {a.first_class}-{a.last_class}, {missing} pages missing, {no_id} picks without a playerId", flush=True)


if __name__ == "__main__":
    main()
