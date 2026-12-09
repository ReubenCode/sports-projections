#!/usr/bin/env python3
"""build.py -- per player-season finishing, shot mix and attempt counts, 2021-22..2025-26 (PREREG.md). No speed is read here.

    python3 nhl/rnd_nhl_shot_speed_20261209/build.py > nhl/rnd_nhl_shot_speed_20261209/out/build.txt

Inputs (read only, main checkout, git-ignored caches):
  data/nhl_shots_xg.pkl          walk-forward xG (no shooter id)
  nhl/rnd_goalie_handedness_20261205/out/shots.pkl           same parser + shooter id + normalised x/y
  nhl/rnd_goalie_handedness_20261205/cache/handedness.csv    shooter hand + position
The two shot tables are joined row for row within each game and checked (type, period, shot type, distance, goal, en,
penalty shot, strength); a game with any disagreement is dropped and counted.
Output: out/player_seasons.csv (one row per skater-season with >= 1 attempt; ids only, no names).
"""
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
WF = os.path.join(MAIN, 'research', 'rnd_nhl_b2b_how_20261209', 'cache', 'shots.pkl')
GH = os.path.join(MAIN, 'nhl', 'rnd_goalie_handedness_20261205', 'out', 'shots.pkl')
HAND = os.path.join(MAIN, 'nhl', 'rnd_goalie_handedness_20261205', 'cache', 'handedness.csv')
SEASONS = [2021, 2022, 2023, 2024, 2025]
UNBLOCKED = {'shot-on-goal', 'missed-shot', 'goal'}
CENTER = 3.0
OUT = os.path.join(HERE, 'out')


def join_tables():
    wf = pd.read_pickle(WF)
    wf = wf[wf['season_start'].isin(SEASONS)].copy()
    wf['game_id'] = wf['gid'].astype('int64')
    gh = pd.read_pickle(GH)
    gh = gh[gh['season_start'].isin(SEASONS)].copy()
    print(f'rows: walk-forward {len(wf):,}, shooter table {len(gh):,}')
    print(f'games: walk-forward {wf.game_id.nunique():,}, shooter table {gh.game_id.nunique():,}')
    wf['k'] = wf.groupby('game_id').cumcount()
    gh['k'] = gh.groupby('game_id').cumcount()
    nw = wf.groupby('game_id').size()
    ng = gh.groupby('game_id').size()
    both = nw.index.intersection(ng.index)
    cnt_bad = both[(nw[both] != ng[both]).values]
    only = nw.index.symmetric_difference(ng.index)
    print(f'games in both: {len(both):,}; in one table only: {len(only)}; row-count mismatch: {len(cnt_bad)}')
    keep = both.difference(cnt_bad)
    wf = wf[wf.game_id.isin(keep)]
    gh = gh[gh.game_id.isin(keep)]
    m = wf[['game_id', 'k', 'season_start', 'period', 'type', 'dist', 'shot_type', 'rebound', 'rush', 'strength', 'en',
            'pen_shot', 'goal', 'xg']].merge(
        gh[['game_id', 'k', 'period', 'type', 'dist', 'shot_type', 'goal', 'en', 'pen_shot', 'strength', 'shooter',
            'team', 'xn', 'yn']], on=['game_id', 'k'], suffixes=('', '_g'), validate='one_to_one')
    bad = np.zeros(len(m), bool)
    for c in ['period', 'type', 'shot_type', 'goal', 'en', 'pen_shot', 'strength']:
        bad |= (m[c].values != m[c + '_g'].values)
    dn = m['dist'].isna() != m['dist_g'].isna()
    dd = (m['dist'] - m['dist_g']).abs() > 1e-6
    bad |= dn.values | dd.fillna(False).values
    bad_games = m.loc[bad, 'game_id'].unique()
    print(f'row disagreements: {int(bad.sum())} in {len(bad_games)} games (dropped)')
    m = m[~m.game_id.isin(bad_games)].copy()
    print(f'joined rows {len(m):,}, games {m.game_id.nunique():,}')
    print('games per season:', m.groupby('season_start').game_id.nunique().to_dict())
    return m


def main():
    os.makedirs(OUT, exist_ok=True)
    m = join_tables()
    hd = pd.read_csv(HAND)
    hand = hd.set_index('player_id')['shoots_catches'].to_dict()
    pos = hd.set_index('player_id')['position'].to_dict()
    m = m[m['shooter'].notna()].copy()
    m['shooter'] = m['shooter'].astype('int64')
    m['pos'] = m['shooter'].map(pos)
    m['hand'] = m['shooter'].map(hand)
    print('attempts by shooter position:', m['pos'].fillna('missing').value_counts().to_dict())
    m = m[m['pos'].isin(['C', 'L', 'R', 'D'])].copy()
    m['grp'] = np.where(m['pos'] == 'D', 'D', 'F')

    # shot set (PREREG): unblocked, not EN, not penalty shot, coordinates + xG present
    m['unb'] = (m['type'].isin(UNBLOCKED) & (m['en'] == 0) & (m['pen_shot'] == 0) & m['dist'].notna()
                & m['xg'].notna()).astype(int)
    sc = m[m.unb == 1].groupby('season_start').apply(lambda x: x['goal'].sum() / x['xg'].sum(), include_groups=False)
    print('xG scale (league goals / xG on the shot set):', {k: round(v, 4) for k, v in sc.items()})
    m['xs'] = np.where(m.unb == 1, m['xg'] * m['season_start'].map(sc), 0.0)

    # orientation re-check (PREREG): left-shot D point shots on y > 0
    d = m[(m.grp == 'D') & (m.xn < 55) & (m.yn != 0) & m.hand.isin(['L', 'R']) & m.type.isin(UNBLOCKED)]
    ok_all = True
    for s, x in d.groupby('season_start'):
        a = float((x.loc[x.hand == 'L', 'yn'] > 0).mean())
        b = float((x.loc[x.hand == 'R', 'yn'] > 0).mean())
        ok = a >= 0.6 and b <= 0.4
        ok_all &= ok
        print(f'orientation {s}: left-shot D on y>0 {a:.3f}, right-shot D {b:.3f} -> {"ok" if ok else "FAIL"}')
    print('orientation check:', 'PASS (AL = +1)' if ok_all else 'FAIL: off-wing control dropped')

    att = np.where(m.yn > CENTER, 'L', np.where(m.yn < -CENTER, 'R', 'C'))
    m['center'] = (att == 'C').astype(int)
    m['offwing'] = (((m.hand == 'L') & (att == 'R')) | ((m.hand == 'R') & (att == 'L'))).astype(int)
    m['sidek'] = (m.hand.isin(['L', 'R']) & m.yn.notna()).astype(int)
    m['sog'] = m['type'].isin({'shot-on-goal', 'goal'}).astype(int)
    m['five'] = (m['strength'] == '5v5').astype(int)
    m['pp'] = (m['strength'] == 'PP').astype(int)
    # game parity within the player-season (odd/even split-half)
    gord = m[['season_start', 'shooter', 'game_id']].drop_duplicates().sort_values('game_id')
    gord['gn'] = gord.groupby(['season_start', 'shooter']).cumcount()
    m = m.merge(gord, on=['season_start', 'shooter', 'game_id'])
    m['odd'] = (m['gn'] % 2).astype(int)

    u = m[m.unb == 1].copy()
    u['g_sog'] = u['goal'] * u['sog']
    u['xs_sog'] = u['xs'] * u['sog']
    for c in ['slap', 'backhand']:
        u[c] = (u.shot_type == c).astype(int)
    u['tipdef'] = u.shot_type.isin(['tip-in', 'deflected']).astype(int)
    u['ow_k'] = u['offwing'] * u['sidek']
    u['ce_k'] = u['center'] * u['sidek']
    for p in (0, 1):
        u[f'n_{p}'] = (u.odd == p).astype(int)
        u[f'g_{p}'] = u.goal * (u.odd == p)
        u[f'x_{p}'] = u['xs'] * (u.odd == p)
    u['n5'] = u.five
    u['g5'] = u.goal * u.five
    u['x5'] = u['xs'] * u.five
    key = ['season_start', 'shooter']
    agg = u.groupby(key).agg(
        n_unb=('unb', 'sum'), goals=('goal', 'sum'), xg=('xs', 'sum'), sog=('sog', 'sum'), xg_sog=('xs_sog', 'sum'),
        slap=('slap', 'sum'), tipdef=('tipdef', 'sum'), backhand=('backhand', 'sum'), dist_sum=('dist', 'sum'),
        pp=('pp', 'sum'), rebound=('rebound', 'sum'), rush=('rush', 'sum'), sidek=('sidek', 'sum'), ow=('ow_k', 'sum'),
        ce=('ce_k', 'sum'), n_0=('n_0', 'sum'), g_0=('g_0', 'sum'), x_0=('x_0', 'sum'), n_1=('n_1', 'sum'),
        g_1=('g_1', 'sum'), x_1=('x_1', 'sum'), n5=('n5', 'sum'), g5=('g5', 'sum'), x5=('x5', 'sum'),
        games_unb=('game_id', 'nunique'))
    allatt = m.groupby(key).agg(n_all=('type', 'size'), games=('game_id', 'nunique'))
    ps = allatt.join(agg, how='left').fillna(0).reset_index()
    ps['grp'] = ps['shooter'].map(lambda p: 'D' if pos.get(p) == 'D' else 'F')
    ps['pos'] = ps['shooter'].map(pos)
    ps['hand'] = ps['shooter'].map(hand)
    ps = ps.rename(columns={'season_start': 'season'})
    for c in ['n_unb', 'goals', 'sog', 'slap', 'tipdef', 'backhand', 'pp', 'rebound', 'rush', 'sidek', 'ow', 'ce', 'n_0',
              'g_0', 'n_1', 'g_1', 'n5', 'g5', 'games_unb']:
        ps[c] = ps[c].astype(int)
    ps.to_csv(os.path.join(OUT, 'player_seasons.csv'), index=False, float_format='%.6f')
    q = ps[ps.n_unb >= 50]
    print(f'player-seasons with any attempt: {len(ps):,}; with >= 50 unblocked attempts: {len(q):,}')
    print('qualified by season x group:\n' + q.groupby(['season', 'grp']).size().unstack().to_string())
    print(f'shot-set totals check: attempts {int(u.unb.sum()):,}, goals {int(u.goal.sum()):,}, '
          f'scaled xG {u["xs"].sum():,.1f} (should equal goals per season by construction)')


if __name__ == '__main__':
    main()
