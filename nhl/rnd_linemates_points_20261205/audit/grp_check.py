import os
import sys
import pandas as pd
WT = 'nhl'
sys.path[:0] = [WT + '/rnd_season_improvements_20261205', WT + '/rnd_points_role_20261205']
import run_points as RP
d, _, _ = RP.load_all()
T = pd.read_csv('/tmp/audit_scratch/audit_test_rows.csv')
prev = d.set_index(['season_start', 'player_id'])['grp']
T['grp_prev'] = prev.reindex(list(zip(T.y - 1, T.player_id))).values
x = T[T.grp != T.grp_prev]
print('test rows whose target-season F/D group differs from the prior-season group:', len(x), 'of', len(T))
print(x[['y', 'name', 'grp', 'grp_prev', 'gp']])
