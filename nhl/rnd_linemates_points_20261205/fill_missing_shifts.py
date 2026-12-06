#!/usr/bin/env python3
"""fill_missing_shifts.py -- shift charts for regular-season games 2017-18..2025-26 that the shiftcharts API lacks.

    python nhl/rnd_linemates_points_20261205/fill_missing_shifts.py > out/fill_missing.txt

Uses the merged fallback nhl/scouting_reports/nhl_data.shifts(): API once more, then the official HTML time-on-ice
reports (TH/TV), one request at a time (0.5 s apart). HTML rows are cached in nhl/scouting_reports/cache/shifts_html/.
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scouting_reports'))
import nhl_data as N  # noqa: E402

MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
PBP = [os.path.join(MAIN, 'nhl/rnd_season_improvements_20261205/cache_pbp'),
       os.path.join(MAIN, 'nhl/rnd_shots_goalies_st_20261119/cache_pbp')]
SEASONS = range(2017, 2026)


def main():
    todo = []
    for y in SEASONS:
        s = f'{y}{y + 1}'
        for d in PBP:
            for f in sorted(glob.glob(os.path.join(d, s, '*.json.gz'))):
                gid = os.path.basename(f).split('.')[0]
                if gid[4:6] != '02':
                    continue
                if os.path.exists(os.path.join(N.SHIFT_DIR, s, gid + '.json.gz')):
                    continue
                if os.path.exists(os.path.join(N.API_CACHE, 'shifts_html', gid + '.json.gz')):
                    continue
                todo.append(gid)
    print('games without a chart:', len(todo), flush=True)
    got = {}
    for gid in todo:
        rows = N.shifts(int(gid))
        got[gid] = N.SHIFT_SOURCE.get(int(gid))
        print(gid, got[gid], 0 if rows is None else len(rows), flush=True)
    print('DONE', {k: list(got.values()).count(k) for k in set(got.values())})


if __name__ == '__main__':
    main()
