"""inseason.py -- 2026-27 regular-season game logs from cached NHL play-by-play, for the /research/nhl pages.

Source: the api-web play-by-play JSON of every FINISHED regular-season game (gameState OFF/FINAL, gameType 2), read from the
shared cache via nhl/scouting_reports/nhl_data.py (worktrees fall back to the main checkout's cache). With fetch=True the
32 team schedules are refreshed (one request each, 0.5 s apart) and any finished game missing from the cache is downloaded
the same polite way, so the tally is complete through the cut-off date.

Per game:
  skaters  dressed = listed in rosterSpots (the game roster; scratches are not listed), position C/L/R/D
           shots on goal = 'shot-on-goal' + 'goal' events by the shooter/scorer, goals = 'goal' scorer,
           assists = assist1 + assist2; shootout attempts (periodType SO) are ignored, as in the official stats
  goalies  shots faced = 'shot-on-goal' + 'goal' events with him in net (details.goalieInNetId), goals against = 'goal'
           events with him in net (empty-net goals have no goalie, so they count for nobody), shootout ignored
"""
import datetime as dt
import glob
import gzip
import json
import os
import sys
from collections import defaultdict

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scouting_reports'))
import nhl_data as N  # noqa: E402

SEASON = '20262027'


def _load(path):
    with gzip.open(path) as f:
        return json.loads(f.read().decode())


def game_ids(through, fetch=False):
    """Regular-season game ids of SEASON played on or before `through` (YYYY-MM-DD).
    fetch=True: from the 32 refreshed team schedules (complete); else from the cached play-by-play files only."""
    if fetch:
        ids = set()
        for t in N.TEAMS:
            s = N.schedule(t, SEASON, refresh=True)
            for g in s.get('games', []):
                if g.get('gameType') == 2 and g.get('gameDate', '9999') <= through and \
                        g.get('gameState') in ('OFF', 'FINAL'):
                    ids.add(int(g['id']))
        return sorted(ids)
    ids = []
    for d in N.PBP_DIR_CANDIDATES:
        for f in glob.glob(os.path.join(d, SEASON, '*.json.gz')):
            gid = int(os.path.basename(f).split('.')[0])
            if str(gid)[4:6] == '02':
                ids.append(gid)
    return sorted(set(ids))


def game_logs(through, fetch=False):
    """Returns (skater_games, goalie_games, games) DataFrames for finished regular-season games on or before `through`."""
    sk, gk, gm = [], [], []
    for gid in game_ids(through, fetch):
        p = os.path.join(N.PBP_DIR, SEASON, f'{gid}.json.gz')
        if os.path.exists(p):
            d = _load(p)
        elif fetch:
            d = N.pbp(gid)
        else:
            continue
        if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL') or d.get('gameDate', '9999') > through:
            continue
        home, away = d['homeTeam'], d['awayTeam']
        abbr = {home['id']: home['abbrev'], away['id']: away['abbrev']}
        gm.append({'game_id': gid, 'date': d['gameDate'], 'home': home['abbrev'], 'away': away['abbrev']})
        st = defaultdict(lambda: {'sog': 0, 'goals': 0, 'assists': 0})
        gs = defaultdict(lambda: {'sa': 0, 'ga': 0})
        for pl in d['plays']:
            if (pl.get('periodDescriptor') or {}).get('periodType') == 'SO':
                continue
            typ = pl.get('typeDescKey')
            det = pl.get('details') or {}
            if typ == 'shot-on-goal':
                st[det.get('shootingPlayerId')]['sog'] += 1
                if det.get('goalieInNetId'):
                    gs[det['goalieInNetId']]['sa'] += 1
            elif typ == 'goal':
                st[det.get('scoringPlayerId')]['sog'] += 1
                st[det.get('scoringPlayerId')]['goals'] += 1
                for k in ('assist1PlayerId', 'assist2PlayerId'):
                    if det.get(k):
                        st[det[k]]['assists'] += 1
                if det.get('goalieInNetId'):
                    gs[det['goalieInNetId']]['sa'] += 1
                    gs[det['goalieInNetId']]['ga'] += 1
        for r in d.get('rosterSpots', []):
            pid, team = r['playerId'], abbr.get(r['teamId'])
            name = f"{r['firstName']['default']} {r['lastName']['default']}"
            if r.get('positionCode') == 'G':
                if gs[pid]['sa'] > 0:
                    gk.append({'game_id': gid, 'date': d['gameDate'], 'player_id': pid, 'name': name, 'team': team,
                               **gs[pid]})
                continue
            sk.append({'game_id': gid, 'date': d['gameDate'], 'player_id': pid, 'name': name, 'team': team,
                       'pos': r.get('positionCode'), **st[pid]})
    return pd.DataFrame(sk), pd.DataFrame(gk), pd.DataFrame(gm)


def yesterday_et():
    """Yesterday's date in US Eastern time (every game of that night is final by the next morning)."""
    now = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)
    return (now.date() - dt.timedelta(days=1)).isoformat()
