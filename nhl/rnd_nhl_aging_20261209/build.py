#!/usr/bin/env python3
"""build.py -- Tier A player-season table for the NHL aging-curve study (R&D 2026-12-09). Pre-registration: PREREG.md.

    python3 nhl/rnd_nhl_aging_20261209/build.py [--limit N] > nhl/rnd_nhl_aging_20261209/out/build.txt

Reads (read only): shift charts + pbp caches via nhl/rnd_linemates_points_20261205/build_onice.py (imported: pbp_path,
shift_rows, attempts, secs), the walk-forward xG in data/nhl_shots_xg.pkl (rows must line up 1:1
with build_onice.attempts(); xG scaled per season so goals = xG on unblocked non-empty-net attempts), and the season file
~/sql_practice/nhl/nhl_skaters.csv (age on Feb 1, position).  Regular season 2017-18 .. 2025-26.
Writes cache/player_games.pkl and cache/tierA.pkl (git-ignored).

Per skater-game: all-strength TOI (union of shift seconds, periods 1-4, no shootout), 5v5 TOI (both sides exactly 5 skaters +
1 goalie by shift chart), individual 5v5 goals, primary + secondary assists, shots (shots on goal + goals), on-ice 5v5 xGF / xGA.
5v5 events: official situationCode 1551 AND the shift-chart 5v5 mask at second T-1; credited to the skaters on ice at T-1.
"""
import os
import sys
import gzip
import json
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
sys.path.insert(0, os.path.join(REPO, 'nhl', 'rnd_linemates_points_20261205'))
import build_onice as BO  # noqa: E402

SHOTS = os.path.join(MAIN, 'data/nhl_shots_xg.pkl')
SEASON_FILE = os.path.expanduser('~/sql_practice/nhl/nhl_skaters.csv')
CACHE = os.path.join(HERE, 'cache')
UNBLOCKED = {'goal', 'shot-on-goal', 'missed-shot'}
SEASONS = range(2017, 2026)            # season_start 2017 .. 2025 (2026-27 partial: not used)
NSEC = 4 * 1200                        # periods 1-4 (regular-season OT is period 4)
G = {}


def load_shots():
    sh = pd.read_pickle(SHOTS)
    sh['gid'] = sh['gid'].astype(str)
    sh['unb'] = sh['type'].isin(UNBLOCKED)
    m = sh['unb'] & (sh['en'] == 0)
    scale = sh[m].groupby('season_start')['goal'].sum() / sh[m].groupby('season_start')['xg'].sum()
    print('xG scale per season:', {int(k): round(v, 3) for k, v in scale.items()}, flush=True)
    sh['xgs'] = np.where(m, sh['xg'].fillna(0.0) * sh['season_start'].map(scale), 0.0)
    sh = sh[sh['season_start'].isin(SEASONS)]
    out = {}
    for gid, g in sh.groupby('gid', sort=False):
        out[gid] = (g['xgs'].to_numpy(np.float64), g['is_home'].to_numpy(np.int8), g['type'].to_numpy())
    return out


def game(gid):
    season = int(gid[:4]) * 10000 + int(gid[:4]) + 1
    pp = BO.pbp_path(gid, season)
    if pp is None:
        return gid, 'no_pbp', None
    d = json.loads(gzip.open(pp).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return gid, 'not_final', None
    sh, _src = BO.shift_rows(gid, season)
    if sh is None:
        return gid, 'no_shifts', None
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    pos = {r['playerId']: r['positionCode'] for r in d.get('rosterSpots', [])}
    rteam = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    xg_arr, ih_arr, ty_arr = G['shots'][gid]
    att = BO.attempts(d, {})
    if len(att) != len(xg_arr):
        return gid, 'attempt_mismatch', None
    for i, a in enumerate(att):
        if a[2] != ty_arr[i] or (a[1] == home) != bool(ih_arr[i]):
            return gid, 'attempt_mismatch', None

    allp, aidx, aiv = [], {}, []
    for r in sh:
        if r.get('typeCode') != 517 or r.get('period') is None or r['period'] > 4 or not r.get('startTime') or not r.get('endTime'):
            continue
        pid, tm = r['playerId'], r['teamId']
        if tm not in (home, away):
            continue
        off = (r['period'] - 1) * 1200
        a, b = BO.secs(r['startTime']), BO.secs(r['endTime'])
        a, b = max(0, min(a, 1200)), max(0, min(b, 1200))
        if b <= a:
            continue
        if pid not in aidx:
            aidx[pid] = len(allp)
            allp.append(pid)
        aiv.append((aidx[pid], off + a, off + b))
    if not allp:
        return gid, 'no_shifts', None
    on = np.zeros((len(allp), NSEC), dtype=bool)
    for i, a, b in aiv:
        on[i, a:b] = True                                   # union: overlapping rows cannot double count
    ateam = np.array([rteam.get(p, -1) for p in allp])
    ag = np.array([pos.get(p) == 'G' for p in allp])
    nsk = {t: on[(ateam == t) & ~ag].sum(axis=0) for t in (home, away)}
    ngl = {t: on[(ateam == t) & ag].sum(axis=0) for t in (home, away)}
    fv = (nsk[home] == 5) & (nsk[away] == 5) & (ngl[home] == 1) & (ngl[away] == 1)
    fv[3 * 1200:] = False                                   # periods 1-3 only for 5v5 (OT is 3v3)
    sk = np.where(~ag & np.isin(ateam, [home, away]))[0]
    toi_all = on[sk].sum(axis=1)
    toi5 = (on[sk] & fv).sum(axis=1)
    row = {allp[i]: j for j, i in enumerate(sk)}
    n = len(sk)
    g5, a1, a2, s5, xgf, xga = (np.zeros(n) for _ in range(6))
    for i, a in enumerate(att):
        pid, tm, typ, strength, per, t = a[0], a[1], a[2], a[8], a[12], a[13]
        if per is None or t is None or per > 3 or strength != '5v5' or tm not in (home, away):
            continue
        T = (per - 1) * 1200 + t
        col = max(T - 1, (per - 1) * 1200)
        if not fv[col]:
            continue
        x = xg_arr[i]
        onc = on[sk, col]
        own = ateam[sk] == tm
        xgf[onc & own] += x
        xga[onc & ~own] += x
        if typ in ('goal', 'shot-on-goal') and pid in row:
            s5[row[pid]] += 1
        if typ == 'goal':
            if pid in row:
                g5[row[pid]] += 1
            if a[14] in row:
                a1[row[a[14]]] += 1
            if a[15] in row:
                a2[row[a[15]]] += 1
    df = pd.DataFrame({'gid': gid, 'pid': [allp[i] for i in sk], 'team': ateam[sk], 'pos': [pos.get(allp[i], '?') for i in sk],
                       'toi_all': toi_all, 'toi5': toi5, 'g5': g5, 'a1': a1, 'a2': a2, 's5': s5, 'xgf': xgf, 'xga': xga})
    df = df[df['toi_all'] > 0]
    return gid, 'ok', df


def main():
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    G['shots'] = load_shots()
    gids = sorted(G['shots'])
    if lim:
        gids = gids[:: max(1, len(gids) // lim)][:lim]
    print('games with shot rows 2017-18..2025-26:', len(gids), flush=True)
    with Pool(4) as pool:
        res = pool.map(game, gids, chunksize=25)
    status = pd.Series([r[1] for r in res]).value_counts()
    print('status:', status.to_dict())
    bad = [(r[0], r[1]) for r in res if r[1] != 'ok']
    print('dropped by season:', pd.Series([g[:4] for g, _ in bad], dtype=object).value_counts().sort_index().to_dict())
    pg = pd.concat([r[2] for r in res if r[1] == 'ok'], ignore_index=True)
    pg['season_start'] = pg['gid'].str[:4].astype(int)
    os.makedirs(CACHE, exist_ok=True)
    pg.to_pickle(os.path.join(CACHE, 'player_games.pkl'))
    # player-season
    teams = pg.groupby(['season_start', 'pid'])['team'].agg(lambda s: ','.join(str(t) for t in sorted(set(s))))
    ps = pg.groupby(['season_start', 'pid'])[['toi_all', 'toi5', 'g5', 'a1', 'a2', 's5', 'xgf', 'xga']].sum()
    ps['gp'] = pg.groupby(['season_start', 'pid']).size()
    ps['teams'] = teams
    ps = ps.reset_index().rename(columns={'pid': 'player_id'})
    ps['toi_all'] /= 60.0
    ps['toi5'] /= 60.0
    sf = pd.read_csv(SEASON_FILE)[['season_start', 'player_id', 'age', 'position', 'name']]
    m = ps.merge(sf, on=['season_start', 'player_id'], how='left')
    print('player-seasons:', len(m), ' without age/position in the season file (dropped):', int(m['age'].isna().sum()))
    m = m[m['age'].notna()].copy()
    m['age'] = m['age'].astype(int)
    m['grp'] = np.where(m['position'] == 'D', 'D', 'F')
    m.to_pickle(os.path.join(CACHE, 'tierA.pkl'))
    print('games used by season:', pg.groupby('season_start')['gid'].nunique().to_dict())
    print('5v5 person-minutes by season:', m.groupby('season_start')['toi5'].sum().round(0).astype(int).to_dict())
    print('xGF = xGA check (league):', round(m['xgf'].sum(), 1), round(m['xga'].sum(), 1))
    print('5v5 goals (individual) vs on-ice goals check: g5 sum', int(m['g5'].sum()))
    q = m[m['toi5'] >= 250]
    print('qualified (>= 250 5v5 min) player-seasons by group:', q.groupby('grp').size().to_dict())


if __name__ == '__main__':
    main()
