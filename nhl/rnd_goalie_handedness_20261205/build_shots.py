#!/usr/bin/env python3
"""build_shots.py -- per-shot table with xG, shooter, goalie and normalised coordinates, 2017-18..2025-26 (PREREG.md).

    ~/MLB2026_venv311/bin/python nhl/rnd_goalie_handedness_20261205/build_shots.py > nhl/rnd_goalie_handedness_20261205/out/build_shots.txt

Parser = the 12/5 build_gsax.py parser (itself the 12/5 build_ixg.py parser: same attempt types, strength, empty net,
penalty shots, rebound, rush, shot types, attacked-net rule) with the shooter id, period, game date and the normalised
coordinates (x, y) * sign added (a 180-degree rotation, so the side of the ice keeps its handedness). The xG fit is the
build_gsax.py fit (2017-18..2022-23 shots only) and is asserted to match xg_fit.json. 2026-27 is not read.
Writes out/shots.pkl (all attempts, incl. blocked, with flags; the study filters later).
Prints shot counts per season and fit-season checks only: no per-group goal rates are computed here.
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
from build_ixg import ATTEMPTS, SHOT_TYPES, UNBLOCKED, design, secs  # noqa: E402

MAIN = os.path.expanduser('~/projects/MLB2026')
OLD_CACHE = os.path.join(MAIN, 'nhl', 'rnd_season_improvements_20261205', 'cache_pbp')
NEW_CACHE = os.path.join(MAIN, 'nhl', 'rnd_shots_goalies_st_20261119', 'cache_pbp')
OLD = [20172018, 20182019, 20192020]
NEW = [20202021, 20212022, 20222023, 20232024, 20242025, 20252026]
FIT = [2017, 2018, 2019, 2020, 2021, 2022]
COLS = ['game_id', 'game_date', 'period', 'shooter', 'team', 'goalie', 'type', 'xn', 'yn', 'dist', 'ang', 'shot_type',
        'rebound', 'rush', 'strength', 'en', 'pen_shot', 'goal']


def parse_file(path):
    """build_gsax.parse_file plus shooter, team, period and normalised coordinates (identical filters/features)."""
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
                xn, yn = float(x * sign), float(y * sign)
            else:
                dist = ang = xn = yn = None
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
            rows.append((d['id'], d.get('gameDate'), per, pid, team, det.get('goalieInNetId'), typ, xn, yn, dist, ang,
                         st, reb, rush, strength, int(en), int(pen_shot), int(typ == 'goal')))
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
    sh = pd.DataFrame(rows, columns=['season_start'] + COLS)
    unb = sh['type'].isin(UNBLOCKED) & (sh['en'] == 0) & (sh['pen_shot'] == 0)
    ok = unb & sh['dist'].notna()
    fit = ok & sh['season_start'].isin(FIT)
    X = design(sh[fit])
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(penalty=None, max_iter=5000).fit(sc.transform(X), sh.loc[fit, 'goal'])
    base = float(sh.loc[fit, 'goal'].mean())
    coef = dict(zip(X.columns, (lr.coef_[0] / sc.scale_).round(5).tolist()))
    ref = json.load(open(os.path.join(REPO, 'nhl', 'rnd_season_improvements_20261205', 'xg_fit.json')))
    diff = max(abs(coef[k] - ref['coef'][k]) for k in coef)
    print(f'xG refit on {FIT}: n_fit {int(fit.sum())} (12/5: {ref["n_fit"]}); goal rate {base:.5f} '
          f'(12/5: {ref["goal_rate_fit"]:.5f}); max abs coef diff vs xg_fit.json {diff:.2e}')
    assert int(fit.sum()) == ref['n_fit'] and diff <= 1e-4, 'xG refit does not match the 12/5 fit'
    sh['xg'] = np.nan
    sh.loc[ok, 'xg'] = lr.predict_proba(sc.transform(design(sh[ok])))[:, 1]
    sh.loc[unb & ~ok, 'xg'] = base
    sh['unb'] = unb.astype(int)
    for c in ('shooter', 'goalie'):
        sh[c] = sh[c].astype('Int64')
    sh.to_pickle(os.path.join(HERE, 'out', 'shots.pkl'))
    st = sh[unb & sh['dist'].notna()]
    print('unblocked non-EN non-PS attempts with coordinates, per season (counts only):')
    print(st.groupby('season_start').agg(attempts=('goal', 'size'), with_goalie=('goalie', lambda v: int(v.notna().sum())),
                                         games=('game_id', 'nunique')).to_string())


if __name__ == '__main__':
    main()
