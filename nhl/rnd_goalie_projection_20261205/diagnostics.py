#!/usr/bin/env python3
"""diagnostics.py -- exploratory follow-ups after the single test read (NOT pre-registered; chosen with test knowledge).

    python diagnostics.py > out/diagnostics.txt

1. Year-to-year r of save % (1,000+ shots both seasons) over every era window, raw and vs league (owner's ~0.38).
2. Year-to-year r of play-by-play GSAx/shot (g) and shot quality faced (q), 1,000+ SOG both seasons, 2017-18..2025-26.
3. How much of each test gain is level: mean projection shift vs Marcel by method; aging shift by age band.
"""
import numpy as np
import pandas as pd

import run_study as rs

d, full, lgsv, agefn, pbp = rs.load()
pg, _ = rs.pbp_season(pbp)

print('1. year-to-year save %, 1,000+ shots both seasons')
a = d[d['shots_against'] >= 1000][['player_id', 'season_start', 'sv', 'dev']]
b = a.copy()
b['season_start'] -= 1
pr = a.merge(b, on=['player_id', 'season_start'], suffixes=('', '_n'))
for lo, hi in ((2010, 2016), (2016, 2022), (2010, 2022), (2022, 2025), (2010, 2025)):
    x = pr[(pr['season_start'] >= lo) & (pr['season_start'] + 1 <= hi)]
    print(f'  later season {lo + 1}..{hi}: {len(x)} pairs, r raw {np.corrcoef(x.sv, x.sv_n)[0, 1]:.3f}, '
          f'r vs league {np.corrcoef(x.dev, x.dev_n)[0, 1]:.3f}')

print('\n2. year-to-year play-by-play pieces, 1,000+ SOG both seasons (2017-18..2025-26 pairs)')
a = pg[(pg['sog'] >= 1000) & (pg['season_start'] <= 2025)][['player_id', 'season_start', 'g', 'q']]
b = a.copy()
b['season_start'] -= 1
pr = a.merge(b, on=['player_id', 'season_start'], suffixes=('', '_n'))
print(f'  {len(pr)} pairs: r GSAx/shot {np.corrcoef(pr.g, pr.g_n)[0, 1]:.3f}; r shot quality faced '
      f'{np.corrcoef(pr.q, pr.q_n)[0, 1]:.3f}; sd g {pr.g.std():.4f}, sd q {pr.q.std():.4f}')

print('\n3. test rows: mean projection minus Marcel (shots-weighted), and the aging shift by age band')
t = pd.read_csv('out/test_rows.csv')
w = t['shots_against']
for c in ['p_b era trend', 'p_c shot quality', 'p_d aging', 'p_Combined']:
    diff = t[c] - t['p_Marcel']
    print(f'  {c[2:]:15s} mean shift {np.sum(w * diff) / w.sum():+.4f}, sd of shift {diff.std():.4f}')
t['band'] = pd.cut(t['age'], [0, 25, 28, 31, 34, 50], labels=['<25', '25-27', '28-30', '31-33', '34+'])
for band, x in t.groupby('band', observed=True):
    ww = x['shots_against']
    print(f'  age {band:6s}: {len(x):3d} rows, aging shift '
          f'{np.sum(ww * (x["p_d aging"] - x["p_Marcel"])) / ww.sum():+.4f}, '
          f'Marcel bias {np.sum(ww * (x["p_Marcel"] - x["sv"])) / ww.sum():+.4f}, '
          f'aging bias {np.sum(ww * (x["p_d aging"] - x["sv"])) / ww.sum():+.4f}')
