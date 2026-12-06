import os
import pandas as pd, numpy as np
S = 'nhl/rnd_linemates_points_20261205/out/'
Z = '/tmp/audit_scratch/'
a = pd.read_csv(S + 'onice_player_season.csv')
a['pts5'] = a.g5 + a.a1_5 + a.a2_5
b = pd.read_csv(Z + 'mine_player_season.csv')
m = a.merge(b, on=['season_start', 'player_id'], how='outer', suffixes=('_s', '_m'), indicator=True)
print(m._merge.value_counts().to_dict())
mm = m[m._merge == 'both']
ro = m[m._merge == 'right_only']
print('rows only in mine with any stat:', ((ro.toi5_m > 0) | (ro.gf5_m > 0) | (ro.pts5_m > 0)).sum())
print('rows only in study:', (m._merge == 'left_only').sum())
for c, (x, y) in {'toi5': ('toi5_s', 'toi5_m'), 'gf5': ('gf5_s', 'gf5_m'), 'ga5': ('ga5_s', 'ga5_m'), 'pts5': ('pts5_s', 'pts5_m'),
                  'g5': ('g5_s', 'g5_m'), 'pts_all': ('pts_pbp', 'pts_all')}.items():
    dd = (mm[x] - mm[y]).abs()
    print(c, 'exact share', round((dd < 1e-6).mean(), 5), 'n diff', int((dd > 1e-6).sum()), 'max', round(dd.max(), 4))
bad = mm[(mm.gf5_s != mm.gf5_m) | ((mm.toi5_s - mm.toi5_m).abs() > 1e-6)]
print(bad[['season_start', 'player_id', 'toi5_s', 'toi5_m', 'gf5_s', 'gf5_m']].head(15))
ids = {'Kucherov': 8476453, 'Point': 8478010, 'Guentzel': 8477404, 'Hedman': 8475167}
print(mm[(mm.season_start == 2024) & mm.player_id.isin(ids.values())][['player_id', 'toi5_s', 'toi5_m', 'gf5_s', 'gf5_m', 'pts5_s', 'pts5_m']])
p1 = pd.read_csv(S + 'pairs_season.csv.gz')
p2 = pd.read_csv(Z + 'mine_pairs.csv.gz')


def canon(p):
    q = p.copy()
    lo = np.minimum(q.p1, q.p2)
    hi = np.maximum(q.p1, q.p2)
    q['p1'] = lo
    q['p2'] = hi
    return q.groupby(['season_start', 'team', 'p1', 'p2'], as_index=False)['sec'].sum()


p1, p2 = canon(p1), canon(p2)
j = p1.merge(p2, on=['season_start', 'team', 'p1', 'p2'], how='outer', suffixes=('_s', '_m')).fillna(0)
print('pairs rows', len(p1), len(p2), 'exact share', (j.sec_s == j.sec_m).mean(), 'max abs diff', (j.sec_s - j.sec_m).abs().max(), 'n diff', int((j.sec_s != j.sec_m).sum()))
print(j[j.sec_s != j.sec_m].head())
