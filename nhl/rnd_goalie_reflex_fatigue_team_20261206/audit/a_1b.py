"""Audit: S1 year-to-year r raw vs re-levelled (own implementation); fastest-fifth check."""
import os
import numpy as np, pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = os.path.join(SCRATCH, '')
S = pd.read_pickle(SCR + 'shots_xg.pkl')
close = S.stype.isin(['slap', 'snap']) & (S.dist <= 25) & ~S.tip & ~S.reb
S['refl'] = S.tip | S.reb | close
S['sogi'] = S.sog.astype(int)
def split_table(S, xcol):
    a = S.groupby(['season', 'goalie', 'refl']).agg(G=('goal', 'sum'), X=(xcol, 'sum'), n=('sogi', 'sum')).unstack('refl').fillna(0)
    a.columns = [f'{c}{int(k)}' for c, k in a.columns]
    a['sog'] = a.n0 + a.n1
    a = a[a.sog >= 1000]
    a['D'] = a.G1 / a.X1 - a.G0 / a.X0
    return a
def yty(a):
    d = a.D.reset_index()
    m = d.merge(d.assign(season=d.season - 1), on=['season', 'goalie'], suffixes=('', '_n'))
    return len(a), len(m), np.corrcoef(m.D, m.D_n)[0, 1]
a = split_table(S, 'xs'); print('raw (per-season xG scale only): goalie-seasons, pairs, r', yty(a))
# re-level: scale xs per season x class so class goals = class xG
S['k'] = S.groupby(['season', 'refl']).goal.transform('sum') / S.groupby(['season', 'refl'])['xs'].transform('sum')
S['xr'] = S['xs'] * S['k']
b = split_table(S, 'xr'); print('re-levelled: ', yty(b))
# derive only
print('raw derive only (<=2022):', yty(a[a.index.get_level_values(0) <= 2022]))
# fastest fifth tti
tv = {'slap': 1, 'snap': .9, 'wrist': .8, 'backhand': .65}
S['tti'] = S.dist / S.stype.map(tv).fillna(.6)
base = ~S.tip & ~S.reb & (S.season <= 2022)
q = S.loc[base, 'tti'].quantile(.2)
S['fast'] = (S.tti < q) & ~S.tip & ~S.reb
nr = ~S.tip & ~S.reb
# S2 FAST - other non-TIP non-REB
T = S[nr].copy()
a2 = T.groupby(['season', 'goalie', 'fast']).agg(G=('goal', 'sum'), X=('xr', 'sum'), n=('sogi', 'sum')).unstack('fast').fillna(0)
a2.columns = [f'{c}{int(k)}' for c, k in a2.columns]
tot = S.groupby(['season', 'goalie']).sogi.sum()
a2 = a2.join(tot.rename('sog')); a2 = a2[a2.sog >= 1000]
a2['D'] = a2.G1 / a2.X1 - a2.G0 / a2.X0
print('S2 re-levelled (by class-season on fast flag?) -- NB uses refl x season levels', yty(a2))
# proper re-level for fast
T['k2'] = T.groupby(['season', 'fast']).goal.transform('sum') / T.groupby(['season', 'fast'])['xs'].transform('sum')
T['xr2'] = T['xs'] * T['k2']
a3 = T.groupby(['season', 'goalie', 'fast']).agg(G=('goal', 'sum'), X=('xr2', 'sum')).unstack('fast').fillna(0)
a3.columns = [f'{c}{int(k)}' for c, k in a3.columns]
a3 = a3.join(tot.rename('sog')); a3 = a3[a3.sog >= 1000]; a3['D'] = a3.G1 / a3.X1 - a3.G0 / a3.X0
print('S2 fast-fifth re-levelled', yty(a3), ' raw-xs', yty(T.groupby(['season', 'goalie', 'fast']).agg(G=('goal', 'sum'), X=('xs', 'sum')).unstack('fast').fillna(0).pipe(lambda z: z.set_axis([f'{c}{int(k)}' for c, k in z.columns], axis=1)).join(tot.rename('sog')).query('sog>=1000').assign(D=lambda z: z.G1 / z.X1 - z.G0 / z.X0)))
