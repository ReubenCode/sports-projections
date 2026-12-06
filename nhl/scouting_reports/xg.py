"""Shot parsing + expected goals (xG) for the scouting report.

The xG model is NOT new: it is the 12/5 season-improvements model (nhl/rnd_season_improvements_20261205/build_ixg.py,
blind-audited SOUND WITH FIXES), a logistic regression fit on 2017-18..2022-23 unblocked, non-empty-net, non-penalty-shot
attempts. Its saved coefficients (xg_fit.json) are in raw-feature units, but the intercept was saved in standardized
space. calibrate_xg.py recovers the raw intercept exactly (a logistic fit reproduces its fit-season goal total; we solve
for the intercept that reproduces the stored 2022-23 xG sum and check the stored AUC) and writes xg_model.json here.

parse_game() follows build_ixg.parse_file() line for line for every xG feature (attempt types, strength from
situationCode, attacked net from homeTeamDefendingSide or the majority side, rebound <= 3 s, rush flag, shot type,
distance/angle), and additionally keeps the situation code, period/time, normalised coordinates and the goalie in net.
"""
import gzip
import json
import math
import os
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT_TYPES = ['wrist', 'snap', 'slap', 'backhand', 'tip-in', 'deflected', 'wrap-around']
ATTEMPTS = {'shot-on-goal', 'missed-shot', 'blocked-shot', 'goal'}
UNBLOCKED = {'shot-on-goal', 'missed-shot', 'goal'}
FEATURES = ['dist', 'logdist', 'ang'] + [f'st_{s}' for s in SHOT_TYPES[1:] + ['other']] + \
    ['rebound', 'rush', 'str_PP', 'str_SH', 'str_other']


def secs(t):
    m, s = t.split(':')
    return int(m) * 60 + int(s)


def load_json_gz(path):
    with gzip.open(path) as f:
        return json.loads(f.read().decode())


def parse_game(d):
    """Return a list of attempt dicts for one finished regular-season game (raw api-web play-by-play JSON)."""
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
                yo = y * sign
            else:
                xo = yo = dist = ang = None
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
            rows.append(dict(game_id=d['id'], shooter=pid, team=team, opp=away if is_home else home, is_home=is_home,
                             type=typ, period=per, t=t, sc=sc, x=xo, y=yo, dist=dist, ang=ang, shot_type=st,
                             rebound=reb, rush=rush, strength=strength, en=int(en), pen_shot=int(pen_shot),
                             goal=int(typ == 'goal'), goalie=det.get('goalieInNetId')))
            if t is not None:
                last_att[team] = (per, t)
        if det.get('xCoord') is not None and t is not None:
            last_coord = (per, t, det['xCoord'], det.get('yCoord'))
    return rows


def design_row(r):
    v = {'dist': r['dist'], 'logdist': math.log(r['dist']), 'ang': r['ang']}
    for s in SHOT_TYPES[1:] + ['other']:
        v[f'st_{s}'] = float(r['shot_type'] == s)
    v['rebound'] = float(r['rebound'])
    v['rush'] = float(r['rush'])
    for s in ('PP', 'SH', 'other'):
        v[f'str_{s}'] = float(r['strength'] == s)
    return [v[f] for f in FEATURES]


def linear_part(rows, coef):
    """Sum of coef * feature (no intercept) for rows that have coordinates."""
    c = np.array([coef[f] for f in FEATURES])
    X = np.array([design_row(r) for r in rows]) if rows else np.zeros((0, len(FEATURES)))
    return X @ c


def load_model():
    with open(os.path.join(HERE, 'xg_model.json')) as f:
        return json.load(f)


def add_xg(rows, model):
    """xG on unblocked, non-empty-net, non-penalty-shot attempts (build_ixg convention); None elsewhere.
    Attempts without coordinates get the fit seasons' goal rate."""
    coef, b0, base = model['coef'], model['intercept_raw'], model['goal_rate_fit']
    elig = [r for r in rows if r['type'] in UNBLOCKED and not r['en'] and not r['pen_shot']]
    loc = [r for r in elig if r['dist'] is not None]
    z = linear_part(loc, coef) + b0
    for r, zz in zip(loc, z):
        r['xg'] = float(1 / (1 + math.exp(-zz)))
    for r in elig:
        if r['dist'] is None:
            r['xg'] = base
    for r in rows:
        r.setdefault('xg', None)
    return rows
