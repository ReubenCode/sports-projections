#!/usr/bin/env python3
"""build_gsax.py -- goals saved above expected per goalie-game, 2017-18..2026-27 (candidate c, PREREG.md).

    python nhl/rnd_goalie_projection_20261205/build_gsax.py > nhl/rnd_goalie_projection_20261205/out/build_gsax.txt

Inputs (raw api-web play-by-play, gzipped JSON, read-only, in the MAIN checkout -- caches are git-ignored):
  2017-18..2019-20: nhl/rnd_season_improvements_20261205/cache_pbp/
  2020-21..2026-27: nhl/rnd_shots_goalies_st_20261119/cache_pbp/  (2026-27 is partial: the games cached so far)
Parsing is the 12/5 build_ixg.py parser (same attempt types, strength, empty net, penalty shots, rebound, rush, shot type,
distance/angle, attacked-net rule), plus the defending goalie (details.goalieInNetId) and the game date.
xG = the 12/5 design, refit here on unblocked non-empty-net non-penalty-shot attempts with coordinates from
2017-18..2022-23 ONLY (the coefficients are printed next to that study's xg_fit.json as a check), applied to every season.
Writes out/goalie_game_pbp.csv: season_start, game_id, game_date, goalie, sog, ga, xga (raw, unscaled; unblocked
non-penalty-shot attempts with that goalie in net).
"""
import glob
import gzip
import json
import math
import os
import sys
from collections import defaultdict
from multiprocessing import Pool

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'nhl', 'rnd_season_improvements_20261205'))
from build_ixg import ATTEMPTS, SHOT_TYPES, UNBLOCKED, design, secs  # noqa: E402  (the 12/5 parser's pieces)

MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
OLD_CACHE = os.path.join(MAIN, 'nhl', 'rnd_season_improvements_20261205', 'cache_pbp')
NEW_CACHE = os.path.join(MAIN, 'nhl', 'rnd_shots_goalies_st_20261119', 'cache_pbp')
OLD = [20172018, 20182019, 20192020]
NEW = [20202021, 20212022, 20222023, 20232024, 20242025, 20252026, 20262027]
FIT = [2017, 2018, 2019, 2020, 2021, 2022]


def parse_file(path):
    """build_ixg.parse_file with the defending goalie and game date added (same filters, same features)."""
    d = json.loads(gzip.open(path).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return []
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    ros = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    plays = sorted(d['plays'], key=lambda p: p.get('sortOrder', 0))
    xs = defaultdict(list)
    for p in plays:
        det = p.get('details', {}) or {}
        if p.get('typeDescKey') in UNBLOCKED and det.get('xCoord') is not None:
            pid = det.get('scoringPlayerId') if p['typeDescKey'] == 'goal' else det.get('shootingPlayerId')
            tm = ros.get(pid, det.get('eventOwnerTeamId'))
            xs[(p.get('periodDescriptor', {}).get('number'), tm)].append(det['xCoord'])
    maj = {k: (1 if np.median(v) >= 0 else -1) for k, v in xs.items()}
    rows = []
    last_coord, last_att = None, {}
    for p in plays:
        pdsc = p.get('periodDescriptor', {})
        per, ptype = pdsc.get('number'), pdsc.get('periodType')
        det = p.get('details', {}) or {}
        tip = p.get('timeInPeriod')
        t = secs(tip) if tip else None
        typ = p.get('typeDescKey')
        if ptype == 'SO':
            continue
        if typ in ATTEMPTS:
            pid = det.get('scoringPlayerId') if typ == 'goal' else det.get('shootingPlayerId')
            team = ros.get(pid)
            if team is None and typ != 'blocked-shot':
                team = det.get('eventOwnerTeamId')
            if team not in (home, away):
                continue
            is_home = team == home
            sc = p.get('situationCode')
            if sc and len(sc) == 4 and sc.isdigit():
                ag, ask, hsk, hg = (int(c) for c in sc)
                own_sk, opp_sk = (hsk, ask) if is_home else (ask, hsk)
                own_g, opp_g = (hg, ag) if is_home else (ag, hg)
            else:
                own_sk = opp_sk = own_g = opp_g = None
            pen_shot = own_sk is not None and own_sk <= 1 and opp_sk <= 1
            en = opp_g == 0
            if own_sk is None:
                strength = 'other'
            elif sc == '1551':
                strength = '5v5'
            elif own_g == 1 and opp_g == 1 and own_sk > opp_sk:
                strength = 'PP'
            elif own_g == 1 and opp_g == 1 and own_sk < opp_sk:
                strength = 'SH'
            else:
                strength = 'other'
            x, y = det.get('xCoord'), det.get('yCoord')
            side = p.get('homeTeamDefendingSide')
            msign = maj.get((per, team))
            if side in ('left', 'right'):
                sign = 1 if (side == 'left') == is_home else -1
            elif msign is not None:
                sign = msign
            else:
                sign = (1 if x >= 0 else -1) if x is not None else 1
            if x is not None and y is not None:
                xo = x * sign
                dist = max(math.hypot(89 - xo, y), 1.0)
                ang = math.degrees(math.atan2(abs(y), 89 - xo))
            else:
                dist = ang = None
            reb = 0
            la = last_att.get(team)
            if la and t is not None and la[0] == per and 0 <= t - la[1] <= 3:
                reb = 1
            rush = 0
            if last_coord and t is not None and last_coord[0] == per and 0 <= t - last_coord[1] <= 4:
                if last_coord[2] * sign < 25:
                    rush = 1
            st = det.get('shotType')
            st = st if st in SHOT_TYPES else 'other'
            rows.append((d['id'], d.get('gameDate'), det.get('goalieInNetId'), typ, dist, ang, st, reb, rush,
                         strength, int(en), int(pen_shot), int(typ == 'goal')))
            if t is not None:
                last_att[team] = (per, t)
        if det.get('xCoord') is not None and t is not None:
            last_coord = (per, t, det['xCoord'], det.get('yCoord'))
    return rows


def main():
    files = []
    for s in OLD:
        files += [(s, f) for f in sorted(glob.glob(os.path.join(OLD_CACHE, str(s), '*.json.gz')))]
    for s in NEW:
        files += [(s, f) for f in sorted(glob.glob(os.path.join(NEW_CACHE, str(s), '*.json.gz')))]
    print('files per season:', pd.Series([s for s, _ in files]).value_counts().sort_index().to_dict())
    with Pool(3) as pool:
        res = pool.map(parse_file, [f for _, f in files], chunksize=40)
    rows = []
    for (s, _), r in zip(files, res):
        rows += [(s // 10000,) + x for x in r]
    sh = pd.DataFrame(rows, columns=['season_start', 'game_id', 'game_date', 'goalie', 'type', 'dist', 'ang',
                                     'shot_type', 'rebound', 'rush', 'strength', 'en', 'pen_shot', 'goal'])
    unb = sh['type'].isin(UNBLOCKED) & (sh['en'] == 0) & (sh['pen_shot'] == 0)
    ok = unb & sh['dist'].notna()
    fit = ok & sh['season_start'].isin(FIT)
    X = design(sh[fit])
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(penalty=None, max_iter=5000).fit(sc.transform(X), sh.loc[fit, 'goal'])
    base = float(sh.loc[fit, 'goal'].mean())
    coef = dict(zip(X.columns, (lr.coef_[0] / sc.scale_).round(5).tolist()))
    ref = json.load(open(os.path.join(REPO, 'nhl', 'rnd_season_improvements_20261205', 'xg_fit.json')))
    print(f'xG refit on {FIT}: n_fit {int(fit.sum())} (12/5 study: {ref["n_fit"]}); goal rate {base:.5f} '
          f'(12/5: {ref["goal_rate_fit"]:.5f})')
    print('coef here vs 12/5 xg_fit.json, max abs diff:',
          max(abs(coef[k] - ref['coef'][k]) for k in coef))
    sh['xg'] = np.nan
    sh.loc[ok, 'xg'] = lr.predict_proba(sc.transform(design(sh[ok])))[:, 1]
    sh.loc[unb & ~ok, 'xg'] = base

    # per goalie-game: SOG faced (shots on goal + goals, goalie in net, no penalty shot), GA, raw xGA (unblocked)
    g = sh[sh['goalie'].notna() & (sh['pen_shot'] == 0)].copy()
    g['goalie'] = g['goalie'].astype('int64')
    g['is_sog'] = g['type'].isin({'shot-on-goal', 'goal'}).astype(int)
    g['xg_unb'] = np.where(g['type'].isin(UNBLOCKED), g['xg'].fillna(0.0), 0.0)
    out = g.groupby(['season_start', 'game_id', 'game_date', 'goalie']).agg(
        sog=('is_sog', 'sum'), ga=('goal', 'sum'), xga=('xg_unb', 'sum')).reset_index()
    out.to_csv(os.path.join(HERE, 'out', 'goalie_game_pbp.csv'), index=False)
    print('goalie-games written:', len(out))

    # match check vs the season lines (shots against, goals against)
    cs = pd.read_csv(os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'nhl', 'nhl_goalies.csv'))
    ps = out.groupby(['season_start', 'goalie'])[['sog', 'ga']].sum().reset_index().rename(columns={'goalie': 'player_id'})
    m = cs.merge(ps, on=['season_start', 'player_id'], how='left')
    m = m[m['season_start'] >= 2017]
    for s, x in m.groupby('season_start'):
        rel = (x['sog'].fillna(0) - x['shots_against']).abs() / x['shots_against'].clip(lower=1)
        print(f'  {s}: CSV shots against {int(x.shots_against.sum())}, pbp SOG {int(x.sog.sum())}; GA '
              f'{int(x.goals_against.sum())} vs {int(x.ga.sum())}; goalies {len(x)}, no pbp row '
              f'{int(x.sog.isna().sum())}, off by >3% (100+ shots) {int(((rel > 0.03) & (x.shots_against >= 100)).sum())}')


if __name__ == '__main__':
    main()
