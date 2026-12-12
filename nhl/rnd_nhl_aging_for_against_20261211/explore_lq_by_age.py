#!/usr/bin/env python3
"""EXPLORATORY (written after the one real run, not pre-registered): why does the linemate adjustment move the age curves
so little although beta is large? Prints, per age transition (survivor pairs, weights h), the weighted mean change in
teammate quality, log(LQ_{y+1}/LQ_y) in %, for Pts, FF and FA quality, F and D.  Also the cumulative 24 -> 30 change, and
beta x that change (the size of the adjustment).

    ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/explore_lq_by_age.py > nhl/rnd_nhl_aging_for_against_20261211/out/explore_lq_by_age.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location('fa_analyze', os.path.join(HERE, 'analyze.py'))   # avoid the aging study's
A = importlib.util.module_from_spec(_spec)                                                          # module of the same name
_spec.loader.exec_module(A)

BETA = {('F', 'PTS'): 0.265, ('F', 'FF'): 0.846, ('F', 'FA'): 0.885,
        ('D', 'PTS'): 0.370, ('D', 'FF'): 0.924, ('D', 'FA'): 0.857}   # from out/analyze.txt (S, point estimates)

T = A.load()
for g in ('F', 'D'):
    for key in ('PTS', 'FF', 'FA'):
        t = A.make_table(T, key)
        t = t[t['grp'] == g]
        s, _, _ = A.make_pairs(t, A.METRICS[key][2])
        s = s[(s['age'] >= 19) & (s['age'] <= 35)].copy()
        s['dq'] = np.log(s['lq2'] / s['lq1'])
        by = s.groupby('age').apply(lambda x: np.average(x['dq'], weights=x['h']), include_groups=False)
        w = s[(s['age'] >= 24) & (s['age'] <= 29)]
        cum = by.loc[24:29].sum()
        sd = np.sqrt(np.average((s['dq'] - np.average(s['dq'], weights=s['h'])) ** 2, weights=s['h']))
        print(f'{g} {key:3s} LQ change by age (% per year): ' + ' '.join(f'{a}:{100 * v:+.1f}' for a, v in by.items()))
        print(f'      24->30 cumulative mean LQ change {100 * cum:+.2f}% | spread of one-year LQ changes (SD) {100 * sd:.1f}% | '
              f'beta x cumulative = {100 * BETA[(g, key)] * cum:+.2f}% (approx. the size of the adjustment) | pairs 24..29 {len(w)}')
        # level of teammate quality by age (qualified seasons)
        q = t[t['qual']]
        lv = q.groupby('age').apply(lambda x: np.average(x['lq'], weights=x['expo']), include_groups=False)
        print('      LQ level by age (qualified seasons, minutes-weighted): ' +
              ' '.join(f'{a}:{v:.3f}' for a, v in lv.loc[19:36].items()))
