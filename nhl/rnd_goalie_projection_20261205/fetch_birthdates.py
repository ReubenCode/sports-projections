#!/usr/bin/env python3
"""fetch_birthdates.py -- birth dates for every goalie in ~/sql_practice/nhl/nhl_goalies.csv (the CSV has no age column).

    python nhl/rnd_goalie_projection_20261205/fetch_birthdates.py

Source: api-web.nhle.com/v1/player/{id}/landing (birthDate), one request every 0.4 s, resumable.
Writes inputs/goalie_birthdates.csv (player_id, name, birth_date, position). Birth dates only; no stats are read here.
"""
import json
import os
import time
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'inputs', 'goalie_birthdates.csv')
CSV = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'nhl', 'nhl_goalies.csv')


def main():
    g = pd.read_csv(CSV)[['player_id', 'name']].drop_duplicates('player_id')
    have = (pd.read_csv(OUT) if os.path.exists(OUT)
            else pd.DataFrame(columns=['player_id', 'name', 'birth_date', 'position']))
    rows = have.to_dict('records')
    done = set(have['player_id'])
    for pid, name in zip(g['player_id'], g['name']):
        if pid in done:
            continue
        url = f'https://api-web.nhle.com/v1/player/{pid}/landing'
        req = urllib.request.Request(url, headers={'User-Agent': 'research-script/1.0'})
        for _ in range(3):
            try:
                d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
                rows.append({'player_id': pid, 'name': name, 'birth_date': d.get('birthDate'),
                             'position': d.get('position')})
                break
            except Exception as e:  # noqa: BLE001
                print('retry', pid, e)
                time.sleep(3)
        time.sleep(0.4)
    pd.DataFrame(rows).sort_values('player_id').to_csv(OUT, index=False)
    out = pd.read_csv(OUT)
    print(len(out), 'goalies;', out['birth_date'].isna().sum(), 'without a birth date;',
          (out['position'] != 'G').sum(), 'not listed as G')


if __name__ == '__main__':
    main()
