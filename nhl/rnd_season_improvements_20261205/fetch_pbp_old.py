#!/usr/bin/env python3
"""fetch_pbp_old.py -- polite, resumable cache of NHL public play-by-play for regular seasons 2017-18, 2018-19, 2019-20.

    python3 nhl/rnd_season_improvements_20261205/fetch_pbp_old.py > nhl/rnd_season_improvements_20261205/out/fetch_pbp_old.txt

Why: candidate 5 (shot quality, ixG) needs three prior seasons of shot locations for each TUNING target season
(2020-21, 2021-22, 2022-23). 2020-21..2025-26 are already cached in the main checkout's
nhl/rnd_shots_goalies_st_20261119/cache_pbp (read-only from here). Same source and pacing as that fetcher:
https://api-web.nhle.com/v1/gamecenter/{id}/play-by-play, one request at a time, SLEEP seconds apart, back-off retries,
raw response saved gzipped and unmodified to cache_pbp/<season>/<id>.json.gz. Re-running skips cached games.
"""
import gzip
import json
import os
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache_pbp')
UA = {'User-Agent': 'Mozilla/5.0 (research cache)'}
SLEEP = 0.4
URL = 'https://api-web.nhle.com/v1/gamecenter/{gid}/play-by-play'
N_GAMES = {20192020: 1082, 20182019: 1271, 20172018: 1271}   # 2019-20 stopped by COVID; 31 teams


def get(url):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f'failed: {url}')


def main():
    t0 = time.time()
    for season, n_games in N_GAMES.items():
        folder = os.path.join(CACHE, str(season))
        os.makedirs(folder, exist_ok=True)
        counts = {}
        for n in range(1, n_games + 1):
            g = int(f'{str(season)[:4]}02{n:04d}')
            path = os.path.join(folder, f'{g}.json.gz')
            if os.path.exists(path):
                counts['cached'] = counts.get('cached', 0) + 1
                continue
            raw = get(URL.format(gid=g))
            time.sleep(SLEEP)
            if raw is None:
                counts['missing'] = counts.get('missing', 0) + 1
                continue
            d = json.loads(raw.decode())
            if d.get('gameState') not in ('OFF', 'FINAL'):
                counts['notfinal'] = counts.get('notfinal', 0) + 1
                continue
            with gzip.open(path + '.tmp', 'wb') as f:
                f.write(raw)
            os.replace(path + '.tmp', path)
            counts['ok'] = counts.get('ok', 0) + 1
            if n % 200 == 0:
                print(f'  {season} {n}/{n_games} {counts} {time.time() - t0:.0f}s', flush=True)
        print(f'{season}: {counts} ({time.time() - t0:.0f}s)', flush=True)


if __name__ == '__main__':
    main()
