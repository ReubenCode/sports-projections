#!/usr/bin/env python3
"""Fetch the data for the NHL "new coach bounce" study (R&D 2026-12-10). Research only; nothing here touches models or pages.

    python nhl/rnd_nhl_coach_change_20261210/fetch.py games      # team-game tables
    python nhl/rnd_nhl_coach_change_20261210/fetch.py coaches    # right-rail, every game
    python nhl/rnd_nhl_coach_change_20261210/fetch.py history    # pre-2005 coach history

Sources (all public NHL endpoints, cached raw to cache/ which is git-ignored; re-runs only fetch what is missing):
- api.nhle.com/stats/rest/en/team/summary?isGame=true        per team-game result: goals for/against (shootout goals NOT
  included), wins, OT losses, points. Seasons 1985-86 .. 2026-27 (older seasons only give the game list for history).
- api.nhle.com/stats/rest/en/team/summaryshooting?isGame=true per team-game 5-on-5 shot attempts (satFor / satAgainst);
  populated with game ids from 2010-11 (2009-10 rows have null game ids, 2008-09 and before are zeros).
- api-web.nhle.com/v1/gamecenter/{gameId}/right-rail            gameInfo.{homeTeam,awayTeam}.headCoach.default.
  Every regular-season game 2005-06 .. 2026-27 ("coaches"); for 1985-86 .. 2004-05 only enough games per team-season to
  find its coaches by bisection ("history", used only to tell first-time from experienced head coaches).
Polite: a global limit of 5 requests/second, 3 worker threads, retries with exponential backoff.
"""
import gzip
import json
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
STATS = 'https://api.nhle.com/stats/rest/en/team/{rep}?isAggregate=false&isGame=true&start={start}&limit=100&sort=gameId&cayenneExp=seasonId={sid}%20and%20gameTypeId=2'
RR = 'https://api-web.nhle.com/v1/gamecenter/{gid}/right-rail'
STUDY_SEASONS = list(range(2005, 2027))          # 2005-06 .. 2026-27 (start year)
HISTORY_SEASONS = [y for y in range(1985, 2005) if y != 2004]   # 2004-05 lockout: no season
MAX_RPS = 5.0

_lock = threading.Lock()
_last = [0.0]


def _throttle():
    with _lock:
        now = time.monotonic()
        wait = _last[0] + 1.0 / MAX_RPS - now
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()


def get_json(url):
    for attempt in range(6):
        _throttle()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (research script)'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 research fetcher: log and back off
            if getattr(e, 'code', None) == 404:
                return None
            wait = 2 ** attempt * 2
            print(f'  {url}: {type(e).__name__} {e}; retry in {wait}s', file=sys.stderr, flush=True)
            time.sleep(wait)
    raise RuntimeError(f'gave up: {url}')


def cached(path, url):
    if os.path.exists(path):
        with gzip.open(path, 'rt') as fh:
            return json.load(fh)
    d = get_json(url)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with gzip.open(tmp, 'wt') as fh:
        json.dump(d, fh)
    os.replace(tmp, path)
    return d


def season_id(y):
    return f'{y}{y + 1}'


def team_games(rep, y):
    """All team-game rows of a season for a stats report, paginated (the API caps a page at 100 rows)."""
    path = os.path.join(CACHE, 'stats', f'{rep}_{season_id(y)}.json.gz')
    if os.path.exists(path):
        with gzip.open(path, 'rt') as fh:
            return json.load(fh)
    rows, start, total = [], 0, None
    while total is None or start < total:
        d = get_json(STATS.format(rep=rep, start=start, sid=season_id(y)))
        total = d['total']
        rows.extend(d['data'])
        if not d['data']:
            break
        start += 100
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path + '.tmp', 'wt') as fh:
        json.dump(rows, fh)
    os.replace(path + '.tmp', path)
    return rows


def right_rail(gid):
    return cached(os.path.join(CACHE, 'rightrail', str(gid)[:4], f'{gid}.json.gz'), RR.format(gid=gid))


def coaches_of(gid):
    d = right_rail(gid)
    gi = (d or {}).get('gameInfo', {})
    out = {}
    for side in ('homeTeam', 'awayTeam'):
        hc = (gi.get(side) or {}).get('headCoach') or {}
        out[side] = hc.get('default')
    return out


def cmd_games():
    for y in STUDY_SEASONS:
        r = team_games('summary', y)
        s = team_games('summaryshooting', y) if y >= 2010 else []
        print(f'{season_id(y)}: summary {len(r)} rows, shooting {len(s)} rows', flush=True)
    for y in HISTORY_SEASONS:
        r = team_games('summary', y)
        print(f'{season_id(y)} (history): summary {len(r)} rows', flush=True)


def cmd_coaches():
    gids = []
    for y in STUDY_SEASONS:
        rows = team_games('summary', y)
        gids.extend(sorted({r['gameId'] for r in rows if r.get('gameId')}))
    todo = [g for g in gids if not os.path.exists(os.path.join(CACHE, 'rightrail', str(g)[:4], f'{g}.json.gz'))]
    print(f'{len(gids)} games, {len(todo)} to fetch', flush=True)
    done = [0]

    def one(g):
        right_rail(g)
        done[0] += 1
        if done[0] % 500 == 0:
            print(f'  {done[0]}/{len(todo)}', flush=True)

    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, todo))
    print('coaches done', flush=True)


def team_sequences(y):
    """{team_abbrev-ish key: [(date, gameId, side)]} for a season, from the summary report (teamId + homeRoad)."""
    rows = team_games('summary', y)
    seq = {}
    for r in rows:
        if not r.get('gameId'):
            continue
        seq.setdefault(r['teamId'], []).append((r['gameDate'], r['gameId'], 'homeTeam' if r['homeRoad'] == 'H' else 'awayTeam'))
    for k in seq:
        seq[k].sort()
    return seq


def cmd_history():
    """Per team-season, find every coach by bisection on the game sequence (first, last, and midpoints of any interval
    whose end coaches differ). A fill-in coach strictly inside an interval with the same coach at both ends can be missed;
    that only matters for the first-time/experienced label and is reported as a limit."""
    for y in HISTORY_SEASONS:
        seq = team_sequences(y)
        n_req = 0
        for tid, gs in seq.items():
            memo = {}

            def c(i):
                if i not in memo:
                    memo[i] = coaches_of(gs[i][1])[gs[i][2]]
                return memo[i]

            stack = [(0, len(gs) - 1)]
            while stack:
                a, b = stack.pop()
                if b - a <= 1 or c(a) == c(b):
                    continue
                m = (a + b) // 2
                c(m)
                stack.extend([(a, m), (m, b)])
            n_req += len(memo)
        print(f'{season_id(y)} (history): {len(seq)} teams, {n_req} team-game lookups', flush=True)


if __name__ == '__main__':
    {'games': cmd_games, 'coaches': cmd_coaches, 'history': cmd_history}[sys.argv[1]]()
