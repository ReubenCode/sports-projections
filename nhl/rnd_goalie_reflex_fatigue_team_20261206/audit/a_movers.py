"""Audit: movers count and basic predictor correlations (own implementation)."""
import os
import numpy as np, pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = os.path.join(SCRATCH, '')
S = pd.read_pickle(SCR + 'shots_xg.pkl')
S['def'] = np.where(S.team == S.home, S.away, S.home)
sg = S[S.sog]
gt = sg.groupby(['season', 'goalie', 'def']).agg(sog=('goal', 'size'), ga=('goal', 'sum')).reset_index()
gs = gt.groupby(['season', 'goalie']).agg(sog=('sog', 'sum'), ga=('ga', 'sum')).reset_index()
lg = sg.groupby('season').goal.mean()
gs['dev'] = (1 - gs.ga / gs.sog) - (1 - gs.season.map(lg))
main = gt.sort_values('sog').groupby(['season', 'goalie']).tail(1).set_index(['season', 'goalie'])['def']
# first team of season for goalie: team of earliest game he faced shots in
S2 = S[S.sog].sort_values('date')
first = S2.groupby(['season', 'goalie']).first()['def']
rows = []
for r in gs.itertuples():
    Y, p = r.season, r.goalie
    if Y < 2018 or r.sog < 500: continue
    pv = gs[(gs.season == Y - 1) & (gs.goalie == p)]
    if len(pv) == 0 or pv.sog.iloc[0] < 500: continue
    rows.append(dict(Y=Y, p=p, mover=first[(Y, p)] != main[(Y - 1, p)], sog=r.sog, dev=r.dev, prev=pv.dev.iloc[0]))
R = pd.DataFrame(rows)
print('eligible', len(R), 'movers', R.mover.sum(), 'goalies', R[R.mover].p.nunique(), 'stayers', (~R.mover).sum())
def wr(a, b, w):
    ma, mb = np.average(a, weights=w), np.average(b, weights=w)
    return np.sum(w * (a - ma) * (b - mb)) / np.sqrt(np.sum(w * (a - ma) ** 2) * np.sum(w * (b - mb) ** 2))
for lab, m in (('movers', R.mover), ('stayers', ~R.mover)):
    d = R[m]; print(lab, 'own last season r', wr(d.prev.values, d.dev.values, d.sog.values))
