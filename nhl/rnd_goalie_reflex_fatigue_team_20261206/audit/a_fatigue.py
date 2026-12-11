"""Audit: baseline B, F1 (b2b) and F4 (rest), constant-factor control."""
import os
import numpy as np, pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = os.path.join(SCRATCH, '')
S = pd.read_pickle(SCR + 'shots_xg.pkl')
S['def'] = np.where(S.team == S.home, S.away, S.home)
st = pd.read_pickle(SCR + 'starts.pkl')
# season scale (my xs = xg*scale_s)
scale = (S.groupby('season').goal.sum() / S.groupby('season').xg.sum())
# goalie-season A (goals) and E (scaled xG) over all unblocked attempts
ga = S.groupby(['season', 'goalie']).agg(A=('goal', 'sum'), E=('xs', 'sum'))
Ad = ga.A.to_dict(); Ed = ga.E.to_dict()
def Rg(Y, pid, K=1280.0):
    A = E = 0.0
    for w, y in zip((5, 4, 3), (Y - 1, Y - 2, Y - 3)):
        if (y, pid) in Ad: A += w * Ad[(y, pid)]; E += w * Ed[(y, pid)]
    return (A + K) / (E + K)
S = S[S.season >= 2018].copy()
keys = S[['season', 'goalie']].drop_duplicates()
rg = {(r.season, r.goalie): Rg(r.season, r.goalie) for r in keys.itertuples()}
S['rg'] = [rg[(a, b)] for a, b in zip(S.season, S.goalie)]
S['pB'] = np.clip(S.xg * (S.season - 1).map(scale) * S.rg, 1e-4, 0.99)
# start flags
st = st[['game', 'def', 'goalie', 'b2b', 'prev', 'date', 'season']].copy()
st['rest'] = (st.date - st.prev).dt.days
S = S.merge(st[['game', 'def', 'goalie', 'b2b', 'rest']], on=['game', 'def', 'goalie'], how='left')
S['isstart'] = S.b2b.notna()
def ll(p, y): return -(y * np.log(p) + (1 - y) * np.log(1 - p))
S['llB'] = ll(S.pB, S.goal)
D = S[S.season <= 2022]; T = S[S.season >= 2023].copy()
print('test shots', len(T), 'goals', T.goal.sum(), 'B logloss', T.llB.mean(), 'pred/obs goals', T.pB.sum() / T.goal.sum())
# F1
def fac(d, col):
    out = {}
    for b, x in d[d.isstart].groupby(col):
        out[b] = (x.goal.sum() + 50) / (x.pB.sum() + 50)
    return out
f1 = fac(D.assign(bb=D.b2b.astype(object)), 'bb'); print('F1 factors', f1)
T['F1'] = T.b2b.map(lambda v: f1.get(bool(v), 1.0) if v == v else 1.0)
Dd = D.copy(); Dd['rb'] = pd.cut(Dd.rest, [0, 1, 2, 3, 6, 13, 999], labels=['1', '2', '3', '4-6', '7-13', '14+']).astype(object).fillna('none')
f4 = fac(Dd, 'rb'); print('F4 factors', {k: round(v, 4) for k, v in f4.items()})
T['rb'] = pd.cut(T.rest, [0, 1, 2, 3, 6, 13, 999], labels=['1', '2', '3', '4-6', '7-13', '14+']).astype(object)
T['rb'] = T.rb.where(T.isstart, 'x').fillna('none')
T['F4'] = T.rb.map(lambda v: f4.get(v, 1.0))
base = T.llB.mean()
for nm, f in (('F1', T.F1), ('F4', T.F4), ('const .998', 0.998), ('const .9895', 0.9895)):
    p = np.clip(T.pB * f, 1e-4, 0.99); d = (ll(p, T.goal)).mean() - base
    print(f'{nm:12s} dLL {d:+.3e}')
for y in (2023, 2024, 2025):
    m = T.season == y
    for nm, f in (('F1', T.F1), ('const .998', 0.998)):
        p = np.clip(T.pB * f, 1e-4, 0.99)
        print(y, nm, f'{(ll(p, T.goal)[m].mean() - T.llB[m].mean()):+.2e}')
# b2b test ratio vs baseline
m = T.b2b == True
print('b2b test goals/pB', T[m].goal.sum() / T[m].pB.sum(), 'others starts', T[T.isstart & ~m].goal.sum() / T[T.isstart & ~m].pB.sum(), 'n b2b starts', T[m].groupby(['game', 'def']).ngroups)
