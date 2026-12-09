"""AUDIT: shift-chart all-strength TOI/GP vs NHL API season totals; league 5v5 pts/60 sanity; 250-minute qualifier share."""
import sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0]]
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from a_analyze import A, api  # noqa
m = A.merge(api[['season', 'pid', 'gp', 'toipg', 'pts', 'g']].rename(columns={'gp': 'gp_api', 'toipg': 'toi_api', 'pts': 'pts_api', 'g': 'g_api'}), on=['season', 'pid'])
m['toi_sh'] = m.toi_all / m.gp
print('rows', len(m), 'gp equal share', float((m.gp == m.gp_api).mean()), 'toi/gp corr', round(float(np.corrcoef(m.toi_sh, m.toi_api)[0, 1]), 4),
      'mean diff', round(float((m.toi_sh - m.toi_api).mean()), 4), 'max abs diff', round(float((m.toi_sh - m.toi_api).abs().max()), 3))
m['pts5'] = m.g + m.a1 + m.a2
print('league 5v5 pts/60 by season', (m.groupby('season').pts5.sum() / m.groupby('season').toi5.sum() * 60).round(3).to_dict())
print('5v5 goals / all goals (API) ', round(float(m.g.sum() / m.g_api.sum()), 3))
q = m[m.toi5 >= 250]
print('share of player-seasons qualifying', round(len(q) / len(m), 3), 'share of 5v5 minutes in qualifiers', round(float(q.toi5.sum() / m.toi5.sum()), 3))
print('qualified by age band', q.groupby(pd.cut(q.age, [17, 21, 24, 27, 30, 33, 45])).size().to_dict(), 'all', m.groupby(pd.cut(m.age, [17, 21, 24, 27, 30, 33, 45])).size().to_dict())
