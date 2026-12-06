#!/usr/bin/env python3
"""build_ixg.py -- individual expected goals (ixG) per player-season, 2017-18..2025-26 (candidate 5, PREREG.md).

    python nhl/rnd_season_improvements_20261205/build_ixg.py > nhl/rnd_season_improvements_20261205/out/build_ixg.txt

Inputs (raw api-web play-by-play, gzipped JSON, read-only):
  2017-18..2019-20: this folder's cache_pbp/ (fetch_pbp_old.py)
  2020-21..2025-26: the main checkout's nhl/rnd_shots_goalies_st_20261119/cache_pbp/ (--old-cache to override)
Parsing follows the 11/19 build_pbp.py (same attempt types, strength from situationCode, empty net, penalty shots,
rebound = same team's attempt <= 3 s earlier in the period, rush = last located event <= 4 s earlier in the team's
own half/neutral zone, shot types, distance/angle to the attacked net), plus the SHOOTER id, which 11/19 did not keep.
Attacked net: homeTeamDefendingSide when the feed has it; when it does not (older seasons), the side the team took most
of its unblocked attempts on in that period (agreement with the official side is printed for the seasons that have both).
xG = logistic regression, the 11/19 design, fit on unblocked non-empty-net non-penalty-shot attempts with coordinates from
2017-18..2022-23 ONLY (no test-season shot), applied to every season. Attempts without coordinates get the fit seasons'
goal rate. Writes out/ixg_player_season.csv (season_start, player_id, ixg, att_unb, sog_pbp, goals_pbp) and xg_fit.json.
"""
import argparse
import glob
import gzip
import json
import math
import os
from collections import defaultdict
from multiprocessing import Pool

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN_CACHE = os.path.join(os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections')), 'nhl/rnd_shots_goalies_st_20261119/cache_pbp')
NEW = [20202021, 20212022, 20222023, 20232024, 20242025, 20252026]
OLD = [20172018, 20182019, 20192020]
FIT = [2017, 2018, 2019, 2020, 2021, 2022]          # season_start of the xG fit seasons (all before the test seasons)
SHOT_TYPES = ['wrist', 'snap', 'slap', 'backhand', 'tip-in', 'deflected', 'wrap-around']
ATTEMPTS = {'shot-on-goal', 'missed-shot', 'blocked-shot', 'goal'}
UNBLOCKED = {'shot-on-goal', 'missed-shot', 'goal'}


def secs(t):
    m, s = t.split(':')
    return int(m) * 60 + int(s)


def parse_file(path):
    d = json.loads(gzip.open(path).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return [], {'skipped': 1}
    cnt = defaultdict(int)
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    ros = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    plays = sorted(d['plays'], key=lambda p: p.get('sortOrder', 0))
    # majority side per (period, team) from unblocked attempts (fallback when homeTeamDefendingSide is missing)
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
            if team is None:
                if typ == 'blocked-shot':
                    cnt['no_team_blocked'] += 1
                else:
                    team = det.get('eventOwnerTeamId')
                    cnt['team_fallback'] += 1
            if team not in (home, away):
                continue
            is_home = team == home
            sc = p.get('situationCode')
            if sc and len(sc) == 4 and sc.isdigit():
                ag, ask, hsk, hg = (int(c) for c in sc)
                own_sk, opp_sk = (hsk, ask) if is_home else (ask, hsk)
                own_g, opp_g = (hg, ag) if is_home else (ag, hg)
            else:
                cnt['no_situation'] += 1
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
                if msign is not None and typ in UNBLOCKED:
                    cnt['side_both'] += 1
                    cnt['side_agree'] += int(msign == sign)
            elif msign is not None:
                sign = msign
                cnt['side_majority'] += 1
            else:
                sign = (1 if x >= 0 else -1) if x is not None else 1
                cnt['side_none'] += 1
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
            rows.append((d['id'], pid, team, typ, dist, ang, st, reb, rush, strength, int(en), int(pen_shot),
                         int(typ == 'goal')))
            if t is not None:
                last_att[team] = (per, t)
        if det.get('xCoord') is not None and t is not None:
            last_coord = (per, t, det['xCoord'], det.get('yCoord'))
    return rows, dict(cnt)


def design(df):
    """The 11/19 build_pbp.py xG design."""
    X = pd.DataFrame({'dist': df.dist, 'logdist': np.log(df.dist), 'ang': df.ang})
    for st in SHOT_TYPES[1:] + ['other']:
        X[f'st_{st}'] = (df.shot_type == st).astype(float)
    X['rebound'] = df.rebound.astype(float)
    X['rush'] = df.rush.astype(float)
    for s in ('PP', 'SH', 'other'):
        X[f'str_{s}'] = (df.strength == s).astype(float)
    return X


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old-cache', default=MAIN_CACHE, help='cache_pbp holding 2020-21..2025-26')
    a = ap.parse_args()
    files = []
    for s in OLD:
        files += [(s, f) for f in sorted(glob.glob(os.path.join(HERE, 'cache_pbp', str(s), '*.json.gz')))]
    for s in NEW:
        files += [(s, f) for f in sorted(glob.glob(os.path.join(a.old_cache, str(s), '*.json.gz')))]
    print('files per season:', pd.Series([s for s, _ in files]).value_counts().sort_index().to_dict())
    with Pool(4) as pool:
        res = pool.map(parse_file, [f for _, f in files], chunksize=50)
    cnt = defaultdict(int)
    rows = []
    for (s, _), (r, c) in zip(files, res):
        rows += [(s // 10000,) + x for x in r]
        for k, v in c.items():
            cnt[(s // 10000, k)] += v
    sh = pd.DataFrame(rows, columns=['season_start', 'game_id', 'shooter', 'team', 'type', 'dist', 'ang', 'shot_type',
                                     'rebound', 'rush', 'strength', 'en', 'pen_shot', 'goal'])
    cn = pd.Series(dict(cnt)).unstack(fill_value=0)
    print('parse counters by season:\n' + cn.to_string())
    if 'side_both' in cn:
        print('majority-side rule agrees with the official side on unblocked attempts: ' + ', '.join(
            f"{s}: {cn.loc[s, 'side_agree'] / cn.loc[s, 'side_both']:.4f}" for s in cn.index if cn.loc[s, 'side_both'] > 0))

    unb = sh['type'].isin(UNBLOCKED) & (sh['en'] == 0) & (sh['pen_shot'] == 0)
    ok = unb & sh['dist'].notna()
    fit = ok & sh['season_start'].isin(FIT)
    X = design(sh[fit])
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(penalty=None, max_iter=5000).fit(sc.transform(X), sh.loc[fit, 'goal'])
    base = float(sh.loc[fit, 'goal'].mean())
    sh['xg'] = np.nan
    sh.loc[ok, 'xg'] = lr.predict_proba(sc.transform(design(sh[ok])))[:, 1]
    sh.loc[unb & ~ok, 'xg'] = base
    info = {'fit_seasons': FIT, 'n_fit': int(fit.sum()), 'goal_rate_fit': base,
            'coef': dict(zip(X.columns, (lr.coef_[0] / sc.scale_).round(5).tolist())),
            'intercept_std': float(lr.intercept_[0]), 'by_season': {}}
    for s in sorted(sh['season_start'].unique()):
        m = ok & (sh['season_start'] == s)
        y, p = sh.loc[m, 'goal'].values, sh.loc[m, 'xg'].values
        info['by_season'][int(s)] = {'n': int(m.sum()), 'goals': int(y.sum()), 'xg': float(p.sum()),
                                     'auc': float(roc_auc_score(y, p)), 'logloss': float(log_loss(y, p)),
                                     'no_coords': int((unb & ~ok & (sh['season_start'] == s)).sum()),
                                     'in_fit': bool(s in FIT)}
    print('xG fit on', FIT, json.dumps(info['by_season'], indent=0))
    with open(os.path.join(HERE, 'xg_fit.json'), 'w') as f:
        json.dump(info, f, indent=1)

    u = sh[unb].copy()
    ps = u.groupby(['season_start', 'shooter']).agg(ixg=('xg', 'sum'), att_unb=('xg', 'size')).reset_index()
    sog = sh[sh['type'].isin({'shot-on-goal', 'goal'})].groupby(['season_start', 'shooter']).size().rename('sog_pbp')
    gl = sh[sh['type'] == 'goal'].groupby(['season_start', 'shooter']).size().rename('goals_pbp')
    ps = ps.join(sog, on=['season_start', 'shooter']).join(gl, on=['season_start', 'shooter']).fillna(
        {'sog_pbp': 0, 'goals_pbp': 0})
    ps = ps.rename(columns={'shooter': 'player_id'})
    ps['player_id'] = ps['player_id'].astype('int64')
    ps.to_csv(os.path.join(HERE, 'out', 'ixg_player_season.csv'), index=False)

    # match check against the season lines (shots on goal and goals per player-season)
    d = pd.read_csv(os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'nhl', 'nhl_skaters.csv'))
    m = d.merge(ps, on=['season_start', 'player_id'], how='left')
    m = m[m['season_start'].between(2017, 2025)]
    for s, g in m.groupby('season_start'):
        print(f"  {s}: season-line shots {int(g['shots'].sum())}, pbp SOG matched {int(g['sog_pbp'].sum())}; goals "
              f"{int(g['goals'].sum())} vs {int(g['goals_pbp'].sum())}; skaters with shots but no pbp row "
              f"{int(((g['shots'] > 0) & g['ixg'].isna()).sum())}; |shots - pbp SOG| > 3: "
              f"{int(((g['shots'] - g['sog_pbp'].fillna(0)).abs() > 3).sum())}")


if __name__ == '__main__':
    main()
