#!/usr/bin/env python3
"""build_reflex_shots.py -- per-shot table for the reflex / fatigue / team study (PREREG.md, Data).

    ~/MLB2026_venv311/bin/python nhl/rnd_goalie_reflex_fatigue_team_20261206/build_reflex_shots.py \
        > nhl/rnd_goalie_reflex_fatigue_team_20261206/out/build_reflex_shots.txt

Parser = the handedness study's build_shots.parse_file (itself the 12/5 build_gsax/build_ixg parser), unchanged, run on the
same files in the same order; this script walks each game a second time to add, per attempt row (same order):
game seconds, defending team, and the previous attempt by the same team in the same period (gap s, type, normalised x/y)
plus whether a faceoff / stoppage / goal / period start lies between them.
xG: the handedness fit procedure (2017-18..2022-23); asserted equal to xg_fit.json AND row-for-row equal to the handedness
out/shots.pkl (same rows, same xG). Prints counts only (no goal rates).
Writes out/shots_rf.pkl (git-ignored).
"""
import glob
import gzip
import importlib.util
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
HAND = os.path.join(REPO, 'nhl', 'rnd_goalie_handedness_20261205')
_spec = importlib.util.spec_from_file_location('hand_build_shots', os.path.join(HAND, 'build_shots.py'))
bs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bs)                       # handedness parser, unchanged
from build_ixg import ATTEMPTS, design, secs  # noqa: E402  (path added by build_shots)

MAIN = os.path.expanduser('~/projects/MLB2026')
HAND_PKL = os.path.join(MAIN, 'nhl', 'rnd_goalie_handedness_20261205', 'out', 'shots.pkl')
BREAK = {'faceoff', 'stoppage', 'goal', 'period-start', 'period-end'}
EXTRA = ['t_game', 'def_team', 'home', 'away', 'prev_gap', 'prev_type', 'prev_xn', 'prev_yn', 'prev_break']


def parse_extra(path):
    """Second walk of the same game, mirroring parse_file's row filter so rows align 1:1."""
    d = json.loads(gzip.open(path).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return [], []
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    ros = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    plays = sorted(d['plays'], key=lambda p: p.get('sortOrder', 0))
    base = bs.parse_file(path)                     # gives the per-row normalised coords (sign logic unchanged)
    out = []
    last = {}                                      # team -> (period, t, type, xn, yn, break_counter_at_that_time)
    nbreak = 0
    i = 0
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
            if team in (home, away):
                row = base[i]
                assert row[3] == pid and row[6] == typ, 'row alignment broken'
                xn, yn = row[7], row[8]
                la = last.get(team)
                if la and t is not None and la[0] == per:
                    gap, ptyp, pxn, pyn, brk = t - la[1], la[2], la[3], la[4], int(nbreak != la[5])
                else:
                    gap, ptyp, pxn, pyn, brk = None, None, None, None, None
                tg = (per - 1) * 1200 + t if (t is not None and per is not None) else None
                out.append((tg, away if team == home else home, home, away, gap, ptyp, pxn, pyn, brk))
                i += 1
                if t is not None:
                    last[team] = (per, t, typ, xn, yn, nbreak)
        if typ in BREAK:
            nbreak += 1
    assert i == len(base)
    return base, out


def main():
    files = []
    for s in bs.OLD:
        files += [(s, f) for f in sorted(glob.glob(os.path.join(bs.OLD_CACHE, str(s), '*.json.gz')))]
    for s in bs.NEW:
        files += [(s, f) for f in sorted(glob.glob(os.path.join(bs.NEW_CACHE, str(s), '*.json.gz')))]
    print('files per season:', pd.Series([s for s, _ in files]).value_counts().sort_index().to_dict())
    with Pool(3) as pool:
        res = pool.map(parse_extra, [f for _, f in files], chunksize=40)
    rows = []
    for (s, _), r in zip(files, res):
        rb, re_ = r if r else ([], [])
        assert len(rb) == len(re_)
        rows += [(s // 10000,) + a + b for a, b in zip(rb, re_)]
    sh = pd.DataFrame(rows, columns=['season_start'] + bs.COLS + EXTRA)
    unb = sh['type'].isin(bs.UNBLOCKED) & (sh['en'] == 0) & (sh['pen_shot'] == 0)
    ok = unb & sh['dist'].notna()
    fit = ok & sh['season_start'].isin(bs.FIT)
    X = design(sh[fit])
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(penalty=None, max_iter=5000).fit(sc.transform(X), sh.loc[fit, 'goal'])
    base = float(sh.loc[fit, 'goal'].mean())
    coef = dict(zip(X.columns, (lr.coef_[0] / sc.scale_).round(5).tolist()))
    ref = json.load(open(os.path.join(REPO, 'nhl', 'rnd_season_improvements_20261205', 'xg_fit.json')))
    diff = max(abs(coef[k] - ref['coef'][k]) for k in coef)
    print(f'xG refit: n_fit {int(fit.sum())} (12/5: {ref["n_fit"]}); max abs coef diff vs xg_fit.json {diff:.2e}')
    assert int(fit.sum()) == ref['n_fit'] and diff <= 1e-4
    sh['xg'] = np.nan
    sh.loc[ok, 'xg'] = lr.predict_proba(sc.transform(design(sh[ok])))[:, 1]
    sh.loc[unb & ~ok, 'xg'] = base
    sh['unb'] = unb.astype(int)
    for c in ('shooter', 'goalie'):
        sh[c] = sh[c].astype('Int64')
    # row-for-row check vs the handedness shots.pkl
    hp = pd.read_pickle(HAND_PKL)
    assert len(hp) == len(sh), (len(hp), len(sh))
    for c in ('game_id', 'type', 'goal', 'shot_type', 'rebound'):
        assert (hp[c].values == sh[c].values).all(), c
    dx = np.nanmax(np.abs(hp['xg'].values.astype(float) - sh['xg'].values.astype(float)))
    print(f'row-for-row vs handedness shots.pkl: {len(sh)} rows identical; max |xG diff| {dx:.2e}')
    assert dx < 1e-9
    sh.to_pickle(os.path.join(HERE, 'out', 'shots_rf.pkl'))
    st = sh[unb & sh['dist'].notna() & sh['goalie'].notna()]
    print('study shots per season (counts only):', st.groupby('season_start').size().to_dict())


if __name__ == '__main__':
    main()
