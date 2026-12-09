"""Sanity/TOI checks on the rebuilt cells: 5v5 seconds per game, max simultaneous skaters, OT handling, heavy-game selection."""
import os

import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
d = pd.read_pickle(os.path.join(H, 'diag_audit.pkl'))
print('games', len(d), ' mean 5v5 seconds/game', round(d.fv.mean()), ' median', d.fv.median())
print('max simultaneous skaters on one team, by game:', d.maxsk.value_counts().sort_index().to_dict())
print('OT games share', round(d.ot.mean(), 4))
T = pd.read_pickle(os.path.join(H, 'cells_audit.pkl'))
print('person-seconds per 5v5 second (10 minus last-5s drops):', round(T.E.sum() / d.fv.sum(), 3))
for g, nm in ((1, 'D'), (0, 'F')):
    P = T[T.isD == g]
    hv = P[P.heavy == 1]
    print(nm, 'share of 5v5 person-time in heavy games', round(hv.E.sum() / P.E.sum(), 4), ' of which OT games', round(hv[hv.ot == 1].E.sum() / hv.E.sum(), 4))
    for h in (0, 1):
        q = P[P.heavy == h]
        p1, p3 = q[q.per == 0], q[q.per == 2]
        print('  ', 'heavy' if h else 'light', 'raw xG share P1', round(p1.xf.sum() / (p1.xf.sum() + p1.xa.sum()), 4), 'P3', round(p3.xf.sum() / (p3.xf.sum() + p3.xa.sum()), 4),
              ' mean score state P1', round((q[q.per == 0].score * q[q.per == 0].E).sum() / p1.E.sum(), 3), 'P3', round((p3.score * p3.E).sum() / p3.E.sum(), 3),
              ' 5v5 person-min P1', round(p1.E.sum() / 60), 'P3', round(p3.E.sum() / 60))
