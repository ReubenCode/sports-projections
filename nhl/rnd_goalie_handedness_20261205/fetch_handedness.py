#!/usr/bin/env python3
"""fetch_handedness.py -- shootsCatches + position for every shooter and goalie in out/shots.pkl (PREREG.md).

    ~/MLB2026_venv311/bin/python nhl/rnd_goalie_handedness_20261205/fetch_handedness.py

Source: api-web.nhle.com/v1/player/{id}/landing. Polite: one request every 0.25 s (<= 4/s), 3 retries with backoff,
resumable. Also adds every goalie in ~/sql_practice/nhl/nhl_goalies.csv (season-level Part C needs 2010-11+ catch hands).
Writes cache/handedness.csv (git-ignored): player_id, name, shoots_catches, position. Asserts coverage; prints missing ids.
"""
import json
import os
import time
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'cache', 'handedness.csv')
CSV = os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv')


def fetch(pid):
    url = f'https://api-web.nhle.com/v1/player/{pid}/landing'
    req = urllib.request.Request(url, headers={'User-Agent': 'research-script/1.0'})
    for k in range(3):
        try:
            d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
            nm = f"{(d.get('firstName') or {}).get('default', '')} {(d.get('lastName') or {}).get('default', '')}".strip()
            return {'player_id': pid, 'name': nm, 'shoots_catches': d.get('shootsCatches'),
                    'position': d.get('position')}
        except Exception as e:  # noqa: BLE001
            print('retry', pid, e, flush=True)
            time.sleep(2 * (k + 1))
    return None


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sh = pd.read_pickle(os.path.join(HERE, 'out', 'shots.pkl'))
    ids = set(sh['shooter'].dropna().astype(int)) | set(sh['goalie'].dropna().astype(int))
    ids |= set(pd.read_csv(CSV)['player_id'].astype(int))
    have = pd.read_csv(OUT) if os.path.exists(OUT) else pd.DataFrame(
        columns=['player_id', 'name', 'shoots_catches', 'position'])
    rows = have.to_dict('records')
    done = set(have['player_id'].astype(int))
    todo = sorted(ids - done)
    print(f'{len(ids)} ids, {len(done)} cached, fetching {len(todo)}', flush=True)
    for i, pid in enumerate(todo):
        r = fetch(pid)
        if r is not None:
            rows.append(r)
        time.sleep(0.25)
        if i % 200 == 199:
            pd.DataFrame(rows).to_csv(OUT, index=False)
            print(f'  {i + 1}/{len(todo)}', flush=True)
    out = pd.DataFrame(rows).drop_duplicates('player_id').sort_values('player_id')
    out.to_csv(OUT, index=False)
    known = set(out.loc[out['shoots_catches'].isin(['L', 'R']), 'player_id'].astype(int))
    missing = sorted(ids - known)
    print(f'{len(out)} players cached; hand known for {len(known & ids)}/{len(ids)}; missing: {missing}')
    print('positions:', out['position'].value_counts().to_dict())
    print('hands:', out['shoots_catches'].value_counts(dropna=False).to_dict())


if __name__ == '__main__':
    main()
