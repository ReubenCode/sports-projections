#!/usr/bin/env python3
"""Download NHL shift charts (who was on the ice, every shift) for every regular-season game we have play-by-play for.

Why (owner 12/5): the points R&D (nhl/rnd_points_role_20261205) could not test real linemates: play-by-play has no on-ice
skater lists. Shift charts do: one row per player shift (period, start/end time). Joined to play-by-play events by time,
they give the 5-on-5 linemates for every goal, shot and assist.

Source: free NHL stats API, one request per game:
  https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=<id>
Game list: the play-by-play caches (finished regular-season games, 2017-18 .. this season to date).
Output (git-ignored, ~a few hundred MB): nhl/cache_shiftcharts/<season>/<gameId>.json.gz
Resumable: games already saved are skipped. Polite: one request at a time, 0.4 s between requests, retries with backoff.
A game whose chart comes back empty or short (data['total'] != rows) is logged to _problems.txt, not saved, and retried
on the next run.

Usage: python nhl/scripts/fetch_shiftcharts.py [--seasons 20172018,20182019,...] [--limit N]
"""
import argparse
import glob
import gzip
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PBP_DIRS = [os.path.join(ROOT, 'nhl/rnd_season_improvements_20261205/cache_pbp'),
            os.path.join(ROOT, 'nhl/rnd_shots_goalies_st_20261119/cache_pbp')]
OUT = os.path.join(ROOT, 'nhl/cache_shiftcharts')
URL = 'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=%s'


def game_ids(seasons):
    ids = {}
    for d in PBP_DIRS:
        for sdir in sorted(glob.glob(os.path.join(d, '*'))):
            season = os.path.basename(sdir)
            if seasons and season not in seasons:
                continue
            for f in glob.glob(os.path.join(sdir, '*.json.gz')):
                gid = os.path.basename(f).split('.')[0]
                if gid[4:6] == '02':
                    ids[gid] = season
    return sorted(ids.items())


def fetch(gid):
    for i in range(5):
        try:
            req = urllib.request.Request(URL % gid, headers={'User-Agent': 'Mozilla/5.0'})
            return json.load(urllib.request.urlopen(req, timeout=30))
        except Exception as e:  # noqa: BLE001
            if i == 4:
                raise
            time.sleep(3 * (i + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seasons', default='')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    seasons = set(s for s in a.seasons.split(',') if s)
    todo = [(g, s) for g, s in game_ids(seasons)
            if not os.path.exists(os.path.join(OUT, s, g + '.json.gz'))]
    if a.limit:
        todo = todo[:a.limit]
    print('games to fetch:', len(todo), flush=True)
    os.makedirs(OUT, exist_ok=True)
    problems = open(os.path.join(OUT, '_problems.txt'), 'a')
    done = bad = 0
    t0 = time.time()
    for gid, season in todo:
        try:
            d = fetch(gid)
        except Exception as e:  # noqa: BLE001
            problems.write('%s fetch_error %s\n' % (gid, e)); problems.flush(); bad += 1
            continue
        rows = d.get('data') or []
        if not rows or d.get('total') != len(rows):
            problems.write('%s short total=%s rows=%d\n' % (gid, d.get('total'), len(rows))); problems.flush(); bad += 1
        else:
            os.makedirs(os.path.join(OUT, season), exist_ok=True)
            tmp = os.path.join(OUT, season, gid + '.json.gz.tmp')
            with gzip.open(tmp, 'wt') as f:
                json.dump(rows, f)
            os.replace(tmp, tmp[:-4])
            done += 1
        if (done + bad) % 200 == 0:
            rate = (done + bad) / max(1, time.time() - t0)
            print('%d saved, %d problems, %.1f games/s, ~%.0f min left' %
                  (done, bad, rate, (len(todo) - done - bad) / max(rate, 1e-9) / 60), flush=True)
        time.sleep(0.4)
    print('DONE: %d saved, %d problems (see %s/_problems.txt)' % (done, bad, OUT), flush=True)


if __name__ == '__main__':
    sys.exit(main())
