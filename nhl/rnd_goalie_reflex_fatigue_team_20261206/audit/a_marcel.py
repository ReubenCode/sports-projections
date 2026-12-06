"""Audit: own goalie Marcel, K 22,400, test RMSE on 2023-26."""
import os
import numpy as np, pandas as pd
d = pd.read_csv(os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv'))
print('dup (season,player):', d.duplicated(['season_start', 'player_id']).sum())
g = d.groupby(['season_start', 'player_id'], as_index=False).agg(n=('shots_against', 'sum'), sv=('saves', 'sum'))
lg = g.groupby('season_start').apply(lambda x: x.sv.sum() / x.n.sum())
g['sp'] = g.sv / g.n
g = g[g.n > 0]
G = {(r.season_start, r.player_id): r for r in g.itertuples()}
def proj(Y, pid, K):
    num = den = 0.0
    for w, y in zip((5, 4, 3), (Y - 1, Y - 2, Y - 3)):
        r = G.get((y, pid))
        if r is not None:
            num += w * r.n * (r.sp - lg[y]); den += w * r.n
    return lg[Y - 1] + num / (den + K)
def rows(Ys, K):
    out = []
    for Y in Ys:
        for r in g[g.season_start == Y].itertuples():
            if (Y - 1, r.player_id) in G:
                out.append((Y, r.player_id, r.n, r.sp, proj(Y, r.player_id, K)))
    return pd.DataFrame(out, columns=['Y', 'pid', 'n', 'sp', 'p'])
def rmse(R): return np.sqrt((R.n * (R.sp - R.p) ** 2).sum() / R.n.sum())
R = rows([2023, 2024, 2025], 22400)
print('TEST rows', len(R), 'shots', R.n.sum(), 'RMSE', rmse(R), {y: round(rmse(R[R.Y == y]), 5) for y in (2023, 2024, 2025)},
      'bias', (R.n * (R.sp - R.p)).sum() / R.n.sum())
D = rows(range(2013, 2023), 22400); print('derive', len(D), rmse(D))
best = min(range(0, 20001, 100), key=lambda k: rmse(rows(range(2013, 2023), k)))
print('best K on derive', best)
