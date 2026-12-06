#!/usr/bin/env python3
"""fetch_stats.py -- polite cache of NHL stats-API season reports for the points/role study (PREREG.md).

    python3 nhl/rnd_points_role_20261205/fetch_stats.py > nhl/rnd_points_role_20261205/out/fetch_stats.txt

Regular seasons 2010-11..2025-26 (2026-27 is never requested). One request at a time, SLEEP seconds apart, 100 rows a
page sorted by playerId (stable paging), raw JSON pages saved unmodified to cache_stats/<report>/<seasonId>_<start>.json.
Reports (api.nhle.com/stats/rest/en/...):
  skater/goalsForAgainst  on-ice goals for/against by strength (EV, PP, SH) + EV/PP/SH TOI per game
  skater/timeonice        EV / PP / SH / total TOI (seconds)
  skater/powerplay        PP TOI, PP TOI share of team PP time per game, PP goals/assists, PP primary/secondary assists
  skater/scoringpergame   total primary / secondary assists (all strengths)
  team/summary            team goals for / against / games per season
  team                    team id -> triCode (one request)
Re-running skips cached pages.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache_stats')
UA = {'User-Agent': 'Mozilla/5.0 (research cache)'}
SLEEP = 1.0
BASE = 'https://api.nhle.com/stats/rest/en/'
SEASONS = [int(f'{y}{y + 1}') for y in range(2010, 2026)]
SKATER = ['goalsForAgainst', 'timeonice', 'powerplay', 'scoringpergame']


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


def fetch(kind, report, season, sort_prop):
    folder = os.path.join(CACHE, f'{kind}_{report}')
    os.makedirs(folder, exist_ok=True)
    start, total = 0, None
    while total is None or start < total:
        path = os.path.join(folder, f'{season}_{start}.json')
        if os.path.exists(path):
            j = json.load(open(path))
        else:
            q = {'limit': 100, 'start': start, 'sort': json.dumps([{'property': sort_prop, 'direction': 'ASC'}]),
                 'cayenneExp': f'seasonId={season} and gameTypeId=2'}
            raw = get(BASE + f'{kind}/{report}?' + urllib.parse.urlencode(q))
            time.sleep(SLEEP)
            j = json.loads(raw.decode())
            with open(path + '.tmp', 'w') as f:
                json.dump(j, f)
            os.replace(path + '.tmp', path)
        total = j['total']
        start += 100
    return total


def main():
    t0 = time.time()
    os.makedirs(CACHE, exist_ok=True)
    tp = os.path.join(CACHE, 'team_list.json')
    if not os.path.exists(tp):
        raw = get(BASE + 'team')
        time.sleep(SLEEP)
        open(tp, 'wb').write(raw)
    for s in SEASONS:
        n = {r: fetch('skater', r, s, 'playerId') for r in SKATER}
        n['team_summary'] = fetch('team', 'summary', s, 'teamId')
        print(f'{s}: {n} ({time.time() - t0:.0f}s)', flush=True)


if __name__ == '__main__':
    main()
