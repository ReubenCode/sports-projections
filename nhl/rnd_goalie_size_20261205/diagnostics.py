#!/usr/bin/env python3
"""diagnostics.py -- EXPLORATORY, chosen after the single test read (not preregistered).

    cd nhl/rnd_goalie_size_20261205
    ~/MLB2026_venv311/bin/python diagnostics.py > out/diagnostics.txt

1. Bias-removed RMSE change vs Marcel with a goalie bootstrap (2,000, seed 7): how much of B3/B4's gain is the level.
2. Marcel's miss (actual - projection, shot-weighted) for goalies with vs without recent AHL shots, derive and test.
3. Size candidates' shift by height group in the low-history test rows (what B1 actually did).
Reads out/test_rows.csv (run_study.py) and rebuilds the derive frame with the committed code.
"""
import os

import numpy as np
import pandas as pd

import run_study as rs

HERE = os.path.dirname(os.path.abspath(__file__))


def nobias_boot(f, pa, pb, B=2000, seed=7):
    w = f['shots_against'].values
    ea, eb = pa - f['sv'].values, pb - f['sv'].values
    gid, idx = np.unique(f['player_id'].values, return_inverse=True)
    S = {k: np.bincount(idx, weights=v, minlength=len(gid)) for k, v in
         (('w', w), ('a1', w * ea), ('a2', w * ea ** 2), ('b1', w * eb), ('b2', w * eb ** 2))}
    rng = np.random.default_rng(seed)
    c = rng.multinomial(len(gid), np.full(len(gid), 1 / len(gid)), size=B)
    W = c @ S['w']
    ra = np.sqrt(c @ S['a2'] / W - (c @ S['a1'] / W) ** 2)
    rb = np.sqrt(c @ S['b2'] / W - (c @ S['b1'] / W) ** 2)
    pt = np.sqrt(np.sum(w * ea ** 2) / w.sum() - (np.sum(w * ea) / w.sum()) ** 2) / \
        np.sqrt(np.sum(w * eb ** 2) / w.sum() - (np.sum(w * eb) / w.sum()) ** 2) - 1
    rel = ra / rb - 1
    return pt, np.percentile(rel, 2.5), np.percentile(rel, 97.5)


def main():
    ft = pd.read_csv(os.path.join(HERE, 'out', 'test_rows.csv'))
    low = (ft['prior3'] < rs.LOW).values
    print('1. Bias-removed RMSE change vs Marcel, test 2023-26 (EXPLORATORY), goalie bootstrap 95% CI')
    for k in ('B1', 'B2', 'B3', 'B3 t=0', 'B4'):
        for lab, m in (('All', np.ones(len(ft), bool)), ('Low-history', low)):
            f = ft[m]
            pt, lo, hi = nobias_boot(f, f[f'p_{k}'].values, f['p_Marcel'].values)
            print(f'   {k:7s} {lab:12s} {pt:+.2%} [{lo:+.2%}, {hi:+.2%}]')

    print('\n2. Marcel miss (actual - Marcel, shot-weighted) by recent AHL shots (Y-3..Y-1)')
    d, lgsv = rs.load_csv()
    bio, _ = rs.load_bio(d)
    ahl, _ = rs.ahl_table(rs.load_leagues(), lgsv, verbose=False)
    fd = rs.add_cols(rs.gp.frame(d, lgsv, rs.DERIVE), d, bio, ahl)
    fd['p_Marcel'] = rs.gp.proj_marcel(fd, rs.K0)
    for lab, f in (('derive 2013-22', fd), ('test 2023-25', ft)):
        for g, m in (('recent AHL', f['NA'] > 0), ('no recent AHL', f['NA'] == 0)):
            for h, mm in (('low-history', f['prior3'] < rs.LOW), ('established', f['prior3'] >= rs.LOW)):
                x = f[m & mm]
                res = x['sv'] - x['p_Marcel']
                print(f'   {lab:15s} {g:14s} {h:12s} rows {len(x):4d} shots {int(x.shots_against.sum()):7d}  '
                      f'miss {np.average(res, weights=x.shots_against):+.4f}')

    print('\n3. Low-history test rows: B1 shift and Marcel miss by height (shot-weighted)')
    x = ft[low].copy()
    x['hb'] = pd.cut(x['H'], [0, 73, 75, 99], labels=['<=73', '74-75', '>=76'])
    for hb, y in x.groupby('hb', observed=True):
        print(f'   {hb:6s} rows {len(y):3d} shots {int(y.shots_against.sum()):6d}  B1 shift '
              f'{np.average(y.p_B1 - y.p_Marcel, weights=y.shots_against):+.4f}  actual - Marcel '
              f'{np.average(y.sv - y.p_Marcel, weights=y.shots_against):+.4f}')


if __name__ == '__main__':
    main()
