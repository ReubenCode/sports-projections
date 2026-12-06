"""Data access for the scouting report: free NHL APIs, cached on disk, fetched politely (one request at a time).

Caches (all git-ignored):
  play-by-play  nhl/rnd_shots_goalies_st_20261119/cache_pbp/<season>/<gameId>.json.gz  (shared with the R&D; raw api-web)
  shift charts  nhl/cache_shiftcharts/<season>/<gameId>.json.gz                         (shared with fetch_shiftcharts.py)
  API json      nhl/scouting_reports/cache/<name>.json                                   (schedules, stats-API reports)
A worktree has no caches of its own, so each cache path falls back to the main checkout (set REPO_DATA_ROOT).
"""
import gzip
import json
import os
import re
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))


def _first_existing(rel):
    for base in (REPO, MAIN):
        p = os.path.join(base, rel)
        if os.path.isdir(p):
            return p
    return os.path.join(REPO, rel)


PBP_DIR_CANDIDATES = [_first_existing('nhl/rnd_shots_goalies_st_20261119/cache_pbp'),
                      _first_existing('nhl/rnd_season_improvements_20261205/cache_pbp')]
PBP_DIR = PBP_DIR_CANDIDATES[0]
SHIFT_DIR = _first_existing('nhl/cache_shiftcharts')
API_CACHE = os.path.join(HERE, 'cache')

TEAMS = ['ANA', 'BOS', 'BUF', 'CAR', 'CBJ', 'CGY', 'CHI', 'COL', 'DAL', 'DET', 'EDM', 'FLA', 'LAK', 'MIN', 'MTL', 'NJD',
         'NSH', 'NYI', 'NYR', 'OTT', 'PHI', 'PIT', 'SEA', 'SJS', 'STL', 'TBL', 'TOR', 'UTA', 'VAN', 'VGK', 'WPG', 'WSH']

_last = [0.0]


def get_json(url, tries=5):
    wait = 0.5 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                _last[0] = time.time()
                return json.load(r)
        except Exception:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def cached_json(name, url, refresh=False):
    """API json cached under cache/<name>.json. refresh=True re-downloads (schedules/reports change daily)."""
    os.makedirs(API_CACHE, exist_ok=True)
    p = os.path.join(API_CACHE, name + '.json')
    if os.path.exists(p) and not refresh:
        return json.load(open(p))
    d = get_json(url)
    tmp = p + '.tmp'
    json.dump(d, open(tmp, 'w'))
    os.replace(tmp, p)
    return d


def season_of(game_id):
    y = int(str(game_id)[:4])
    return f'{y}{y + 1}'


def schedule(team, season, refresh=True):
    return cached_json(f'sched_{team}_{season}', f'https://api-web.nhle.com/v1/club-schedule-season/{team}/{season}',
                       refresh)


def pbp(game_id):
    p = os.path.join(PBP_DIR, season_of(game_id), f'{game_id}.json.gz')
    if os.path.exists(p):
        with gzip.open(p) as f:
            d = json.loads(f.read().decode())
        if d.get('gameState') in ('OFF', 'FINAL'):
            return d
    d = get_json(f'https://api-web.nhle.com/v1/gamecenter/{game_id}/play-by-play')
    if d.get('gameState') == 'OFF':      # only finished games go in the shared cache
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with gzip.open(p + '.tmp', 'wt') as f:
            json.dump(d, f)
        os.replace(p + '.tmp', p)
    return d


SHIFT_SOURCE = {}     # game_id -> 'api' | 'html' | None (which source the last shifts() call used)


def shifts(game_id):
    """Shift rows for one game: the shiftcharts API first; when the NHL API has no chart for the game (it returns
    total=0 for whole blocks of 2026-27 games), the official HTML time-on-ice reports (TH = home, TV = visitor).
    Returns None when neither source has a complete chart."""
    p = os.path.join(SHIFT_DIR, season_of(game_id), f'{game_id}.json.gz')
    if os.path.exists(p):
        SHIFT_SOURCE[game_id] = 'api'
        with gzip.open(p) as f:
            return json.loads(f.read().decode())
    ph = os.path.join(API_CACHE, 'shifts_html', f'{game_id}.json.gz')
    if os.path.exists(ph):
        SHIFT_SOURCE[game_id] = 'html'
        with gzip.open(ph) as f:
            return json.loads(f.read().decode())
    d = get_json(f'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId={game_id}')
    rows = d.get('data') or []
    if rows and d.get('total') == len(rows):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with gzip.open(p + '.tmp', 'wt') as f:
            json.dump(rows, f)
        os.replace(p + '.tmp', p)
        SHIFT_SOURCE[game_id] = 'api'
        return rows
    rows = html_shifts(game_id)
    if not rows:
        SHIFT_SOURCE[game_id] = None
        return None
    os.makedirs(os.path.dirname(ph), exist_ok=True)
    with gzip.open(ph + '.tmp', 'wt') as f:
        json.dump(rows, f)
    os.replace(ph + '.tmp', ph)
    SHIFT_SOURCE[game_id] = 'html'
    return rows


def _html(url):
    wait = 0.5 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                _last[0] = time.time()
                return r.read().decode('latin-1')
        except Exception:  # noqa: BLE001
            if i == 3:
                return None
            time.sleep(3 * (i + 1))


def html_shifts(game_id):
    """Parse the NHL HTML TOI shift reports into shiftcharts-API-shaped rows (typeCode 517, playerId, teamId, period,
    startTime/endTime as elapsed mm:ss). Players are matched to ids by team + sweater number from the play-by-play."""
    d = pbp(game_id)
    by_num = {(r['teamId'], r['sweaterNumber']): r['playerId'] for r in d.get('rosterSpots', [])}
    season = season_of(game_id)
    rows = []
    for code, side in (('TH', 'homeTeam'), ('TV', 'awayTeam')):
        team_id = d[side]['id']
        s = _html(f'https://www.nhl.com/scores/htmlreports/{season}/{code}{str(game_id)[4:]}.HTM')
        if not s:
            return None
        parts = re.split(r'class="playerHeading[^"]*"[^>]*>', s)[1:]
        if not parts:
            return None
        for part in parts:
            m = re.match(r'\s*(\d+)\s+([^<]+)</td>', part)
            if not m:
                continue
            pid = by_num.get((team_id, int(m.group(1))))
            if pid is None:
                return None          # an unmatched sweater number = can't trust the game; skip it
            body = part.split('playerHeading')[0]
            for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', body, flags=re.S):
                tds = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S)]
                if len(tds) < 5 or not tds[0].isdigit() or '/' not in tds[2] or '/' not in tds[3]:
                    continue
                per = {'OT': 4}.get(tds[1], int(tds[1]) if tds[1].isdigit() else None)
                if per is None:
                    continue
                st, en = tds[2].split('/')[0].strip(), tds[3].split('/')[0].strip()
                rows.append({'typeCode': 517, 'playerId': pid, 'teamId': team_id, 'period': per,
                             'startTime': st, 'endTime': en, 'source': 'html'})
    return rows or None


def stats_rest(report, cayenne, name, refresh=True, kind='team'):
    """api.nhle.com/stats/rest per-game rows (isGame=true), all pages."""
    q = urllib.parse.quote(cayenne)
    out, start = [], 0
    while True:
        url = (f'https://api.nhle.com/stats/rest/en/{kind}/{report}?isAggregate=false&isGame=true&start={start}'
               f'&limit=100&sort=%5B%7B%22property%22:%22gameId%22,%22direction%22:%22ASC%22%7D%5D&cayenneExp={q}')
        d = cached_json(f'{name}_{start}', url, refresh)
        out += d['data']
        start += 100
        if start >= d['total']:
            break
    return out
