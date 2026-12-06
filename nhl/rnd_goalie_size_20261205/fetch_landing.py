#!/usr/bin/env python3
"""fetch_landing.py -- bio + league-season lines for every goalie in ~/sql_practice/nhl/nhl_goalies.csv (PREREG.md Data),
plus the stats-REST goalie bios per season 1990-91..2025-26 (Part A1 history).

    cd nhl/rnd_goalie_size_20261205
    ~/MLB2026_venv311/bin/python fetch_landing.py > out/fetch_landing.txt

Source: api-web.nhle.com/v1/player/{id}/landing and api.nhle.com/stats/rest/en/goalie/bios. Polite: one request every
0.25 s (<= 4/s), 3 retries with backoff, resumable. Raw JSON cached git-ignored in cache/. Writes (committed):
  inputs/goalie_bio.csv             player_id, name, height_in, weight_lb, birth_date, catches, position
  inputs/goalie_league_seasons.csv  every seasonTotals row (season, league, game type, GP, shots, GA, save %)
  inputs/bios_by_season.csv         season, player_id, height, weight, games_played (stats REST, regular season)
No save % is related to size here. Asserts coverage (every CSV goalie has a height and a weight).
"""
import gzip
import json
import os
import time
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
INP = os.path.join(HERE, 'inputs')
CSV = os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv')
UA = {'User-Agent': 'research-script/1.0'}


def get(url, path):
    if os.path.exists(path):
        with gzip.open(path, 'rt') as fh:
            return json.load(fh)
    for k in range(3):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read().decode()
            d = json.loads(raw)
            with gzip.open(path, 'wt') as fh:
                fh.write(raw)
            time.sleep(0.25)
            return d
        except Exception as e:  # noqa: BLE001
            print('retry', url, e, flush=True)
            time.sleep(2 * (k + 1))
    return None


def main():
    os.makedirs(os.path.join(CACHE, 'landing'), exist_ok=True)
    os.makedirs(os.path.join(CACHE, 'bios'), exist_ok=True)
    os.makedirs(INP, exist_ok=True)
    g = pd.read_csv(CSV)
    ids = sorted(set(g['player_id'].astype(int)))
    print(f'{len(ids)} goalie ids in the CSV (all seasons incl. 2026-27)', flush=True)
    bio, rows, failed = [], [], []
    for i, pid in enumerate(ids):
        d = get(f'https://api-web.nhle.com/v1/player/{pid}/landing', os.path.join(CACHE, 'landing', f'{pid}.json.gz'))
        if d is None:
            failed.append(pid)
            continue
        nm = f"{(d.get('firstName') or {}).get('default', '')} {(d.get('lastName') or {}).get('default', '')}".strip()
        bio.append({'player_id': pid, 'name': nm, 'height_in': d.get('heightInInches'),
                    'weight_lb': d.get('weightInPounds'), 'birth_date': d.get('birthDate'),
                    'catches': d.get('shootsCatches'), 'position': d.get('position')})
        for s in d.get('seasonTotals') or []:
            rows.append({'player_id': pid, 'season': s.get('season'), 'league': s.get('leagueAbbrev'),
                         'game_type': s.get('gameTypeId'), 'team': (s.get('teamName') or {}).get('default'),
                         'gp': s.get('gamesPlayed'), 'shots_against': s.get('shotsAgainst'),
                         'goals_against': s.get('goalsAgainst'), 'save_pct': s.get('savePctg'),
                         'toi': s.get('timeOnIce')})
        if i % 50 == 49:
            print(f'  {i + 1}/{len(ids)}', flush=True)
    b = pd.DataFrame(bio).sort_values('player_id')
    b.to_csv(os.path.join(INP, 'goalie_bio.csv'), index=False)
    pd.DataFrame(rows).to_csv(os.path.join(INP, 'goalie_league_seasons.csv'), index=False)
    miss_h = b.loc[b['height_in'].isna(), 'player_id'].tolist()
    miss_w = b.loc[b['weight_lb'].isna(), 'player_id'].tolist()
    print(f'landing fetched {len(b)}/{len(ids)}; failed {failed}; missing height {miss_h}; missing weight {miss_w}')
    print('positions:', b['position'].value_counts().to_dict())
    assert not failed and not miss_h and not miss_w, 'coverage'

    bios = []
    for y in range(1990, 2026):
        sid = f'{y}{y + 1}'
        url = (f'https://api.nhle.com/stats/rest/en/goalie/bios?limit=-1&cayenneExp=seasonId={sid}%20and%20'
               f'gameTypeId=2')
        d = get(url, os.path.join(CACHE, 'bios', f'{sid}.json.gz'))
        assert d is not None, sid
        for r in d['data']:
            bios.append({'season_start': y, 'player_id': r['playerId'], 'height': r.get('height'),
                         'weight': r.get('weight'), 'games_played': r.get('gamesPlayed')})
    bb = pd.DataFrame(bios)
    bb.to_csv(os.path.join(INP, 'bios_by_season.csv'), index=False)
    print(f'bios by season: {len(bb)} goalie-seasons, {bb.season_start.nunique()} seasons; missing height '
          f'{int(bb.height.isna().sum())}, weight {int(bb.weight.isna().sum())}')
    multi = bb.groupby('player_id')[['height', 'weight']].nunique()
    print(f'goalies whose bios height/weight differ across seasons: {int((multi.height > 1).sum())} / '
          f'{int((multi.weight > 1).sum())} of {len(multi)} (0 = one listing, no history)')


if __name__ == '__main__':
    main()
