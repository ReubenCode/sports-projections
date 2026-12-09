#!/usr/bin/env python3
"""fetch_edge.py -- NHL EDGE shot-speed season summaries for every qualifying player-season (PREREG.md).

    python3 nhl/rnd_nhl_shot_speed_20261209/fetch_edge.py          # fetch (resumable)
    python3 nhl/rnd_nhl_shot_speed_20261209/fetch_edge.py --table  # cache -> out/edge_speed.csv

Population: out/player_seasons.csv rows with >= 50 unblocked attempts (build.py). One request per player-season to
https://api-web.nhle.com/v1/edge/skater-shot-speed-detail/{pid}/{season}/2 , about 1 per second, one process,
retries with backoff, cached raw JSON under cache/edge/<season>/<pid>.json (git-ignored); 404/400 cached as missing.
--table reads only the cache and writes out/edge_speed.csv (speed fields only; no outcomes are read).
"""
import json
import os
import sys
import time

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache', 'edge')
MIN_UNB = 50
UA = {'User-Agent': 'research-script/1.0'}


def pairs():
    ps = pd.read_csv(os.path.join(HERE, 'out', 'player_seasons.csv'), usecols=['season', 'shooter', 'n_unb'])
    q = ps[ps.n_unb >= MIN_UNB]
    return sorted((int(s), int(p)) for s, p in zip(q.season, q.shooter))


def path(season, pid):
    return os.path.join(CACHE, f'{season}{season + 1}', f'{pid}.json')


def fetch():
    todo = [(s, p) for s, p in pairs() if not os.path.exists(path(s, p))]
    print(f'pairs to fetch: {len(todo)}', flush=True)
    sess = requests.Session()
    sess.headers.update(UA)
    t0 = time.time()
    for i, (s, p) in enumerate(todo, 1):
        f = path(s, p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        ts = time.time()
        url = f'https://api-web.nhle.com/v1/edge/skater-shot-speed-detail/{p}/{s}{s + 1}/2'
        for attempt in range(6):
            try:
                r = sess.get(url, timeout=30, allow_redirects=True)
                if r.status_code == 200:
                    open(f, 'w').write(r.text)
                    break
                if r.status_code in (400, 404):
                    open(f, 'w').write(json.dumps({'_status': r.status_code}))
                    break
                time.sleep(5 * (attempt + 1))
            except requests.RequestException:
                time.sleep(5 * (attempt + 1))
        else:
            print('FAILED', s, p, flush=True)
        if i % 200 == 0:
            print(i, round(time.time() - t0), flush=True)
        time.sleep(max(0.0, 1.0 - (time.time() - ts)))
    print('DONE', flush=True)


def table():
    rows, miss = [], 0
    for s, p in pairs():
        f = path(s, p)
        if not os.path.exists(f):
            miss += 1
            continue
        d = json.load(open(f))
        sd = d.get('shotSpeedDetails') or {}

        def g(k, sub='imperial'):
            v = sd.get(k)
            if not isinstance(v, dict):
                return None
            return v.get(sub) if sub in v else v.get('value')
        rows.append({'season': s, 'shooter': p, 'status': d.get('_status', 200),
                     'top_mph': g('topShotSpeed'), 'avg_mph': g('avgShotSpeed'),
                     'b70_80': g('shotAttempts70To80', 'value'), 'b80_90': g('shotAttempts80To90', 'value'),
                     'b90_100': g('shotAttempts90To100', 'value'), 'b100p': g('shotAttemptsOver100', 'value')})
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(HERE, 'out', 'edge_speed.csv'), index=False)
    ok = t.top_mph.notna() & t.avg_mph.notna()
    print(f'pairs {len(pairs())}, not cached {miss}, cached {len(t)}, status counts {t.status.value_counts().to_dict()}, '
          f'with top+avg speed {int(ok.sum())}')
    print('with speed by season:', t[ok].groupby('season').size().to_dict())


if __name__ == '__main__':
    table() if '--table' in sys.argv else fetch()
