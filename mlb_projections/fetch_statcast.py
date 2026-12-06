"""Bulk backfill of Statcast pitch-level data (every MLB pitch) for the owner's job-ready track (owner 12/5).

This is the RAW data only: one gzipped CSV per day, exactly as Baseball Savant serves it (~118 columns: pitch type, velocity,
spin, movement, release point, location, batted-ball exit velocity / launch angle, game state, ids). The owner's portfolio
project 1 (mlb_projections/PLAN.md "Job-ready track") builds the real pipeline on top of it himself: incremental daily load,
warehouse tables, dbt models and tests. This script just makes sure the history is on disk.

Source: https://baseballsavant.mlb.com/statcast_search/csv (public; one request per day; a day is ~4,500 pitches, well under
Savant's 25,000-row cap, which is checked). Regular season only (game type R).
Output: ~/sql_practice/statcast/<year>/<YYYY-MM-DD>.csv.gz ; days with no games get <date>.empty (so reruns skip them).
Resumable and polite: one request at a time, 2 s apart, retries with backoff. Newest season first.
Usage: python mlb_projections/fetch_statcast.py [first_year] [last_year]   (default 2021 2026)
"""
import datetime as dt
import gzip
import os
import sys
import time
import urllib.request

OUT = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'statcast')
URL = ("https://baseballsavant.mlb.com/statcast_search/csv?all=true&hfGT=R%%7C&hfSea=%d%%7C&player_type=pitcher"
       "&game_date_gt=%s&game_date_lt=%s&min_pitches=0&min_results=0&min_pas=0&group_by=name&sort_col=pitches"
       "&sort_order=desc&type=details")
CAP = 25000


def get(year, day):
    for i in range(5):
        try:
            req = urllib.request.Request(URL % (year, day, day), headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception:  # noqa: BLE001
            if i == 4:
                raise
            time.sleep(10 * (i + 1))


def main():
    y0, y1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2021, 2026)
    for year in range(y1, y0 - 1, -1):
        d = dt.date(year, 3, 15)
        end = dt.date(year, 10, 10)
        os.makedirs(os.path.join(OUT, str(year)), exist_ok=True)
        saved = 0
        while d <= end:
            day = d.isoformat()
            base = os.path.join(OUT, str(year), day)
            if not (os.path.exists(base + ".csv.gz") or os.path.exists(base + ".empty")):
                raw = get(year, day)
                rows = raw.count(b"\n") - 1     # approximate (a description can hold a newline); only used for the cap check
                if rows <= 0:
                    open(base + ".empty", "w").close()
                else:
                    if rows >= CAP:
                        print("WARNING %s hit the %d-row cap: split this day" % (day, CAP), flush=True)
                    with gzip.open(base + ".csv.gz.tmp", "wb") as f:
                        f.write(raw)
                    os.replace(base + ".csv.gz.tmp", base + ".csv.gz")
                    saved += 1
                time.sleep(2)
            d += dt.timedelta(days=1)
        print(year, "done,", saved, "new days saved", flush=True)


if __name__ == "__main__":
    main()
