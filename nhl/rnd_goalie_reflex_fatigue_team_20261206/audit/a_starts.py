"""Audit: starts, back-to-back, tandem r."""
import os
import numpy as np, pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = os.path.join(SCRATCH, '')
S = pd.read_pickle(SCR + 'shots_xg.pkl')
S['def'] = np.where(S.team == S.home, S.away, S.home)
S = S.reset_index().rename(columns={'index': 'idx'}).sort_values('idx')
# starter = goalie on first unblocked study attempt vs that team in that game
first = S.groupby(['game', 'def']).goalie.first().rename('starter')
S = S.join(first, on=['game', 'def'])
G = S.groupby(['game', 'def']).agg(season=('season', 'first'), date=('date', 'first'), starter=('starter', 'first'))
sh = S[S.sog].groupby(['game', 'def', 'goalie']).agg(sog=('goal', 'size'), ga=('goal', 'sum')).reset_index()
st = sh.merge(G.reset_index()[['game', 'def', 'starter', 'season', 'date']], on=['game', 'def'])
print('starter share of SOG', st[st.goalie == st.starter].sog.sum() / st.sog.sum())
starts = st[st.goalie == st.starter].copy()
# games in which starter had zero SOG excluded (no row) -> check
allg = G.reset_index()
print('team-games', len(allg), 'starts with SOG rows', len(starts), 'starter n goalies', allg.starter.nunique())
starts['date'] = pd.to_datetime(starts.date)
starts = starts.sort_values(['season', 'goalie', 'date'])
starts['prev'] = starts.groupby(['season', 'goalie']).date.shift(1)
starts['b2b'] = (starts.date - starts.prev).dt.days == 1
# first-ever starter row from allg for starts with no SOG? use allg
print('starts (allg)', len(allg))
b = starts[starts.b2b]; nb = starts[~starts.b2b]
print('b2b starts', len(b), 'sv', 1 - b.ga.sum() / b.sog.sum(), 'non', len(nb), 1 - nb.ga.sum() / nb.sog.sum())
# goals/xG b2b
xs = S[S.ok].groupby(['game', 'def', 'goalie'])['xs'].sum().rename('xs').reset_index()
starts = starts.merge(xs, on=['game', 'def', 'goalie'], how='left')
# note xs here is over all unblocked attempts incl missed (study xG convention over attempts); use goals incl.
gall = S[S.ok].groupby(['game', 'def', 'goalie']).goal.sum().rename('g_all').reset_index()
starts = starts.merge(gall, on=['game', 'def', 'goalie'], how='left')
for lab, m in [('b2b', starts.b2b), ('non', ~starts.b2b)]:
    d = starts[m]
    print(lab, 'goals/xs', d.g_all.sum() / d['xs'].sum())
# also with 'same date no more than one day' via ordering within team? fine
starts.to_pickle(SCR + 'starts.pkl')
# tandem
T = S[S.sog].groupby(['season', 'def', 'goalie']).agg(sog=('goal', 'size'), ga=('goal', 'sum')).reset_index()
# for tandem: goalies with team 500+ SOG
T = T[T.sog >= 500]
lg = S[S.sog].groupby('season').goal.mean()
T['dev'] = (1 - T.ga / T.sog) - (1 - T.season.map(lg))
rows = []
for (s, tm), d in T.groupby(['season', 'def']):
    if len(d) >= 2:
        d = d.sort_values('sog', ascending=False).head(2)
        rows.append((s, tm, d.dev.iloc[0], d.dev.iloc[1], d.goalie.iloc[0], d.goalie.iloc[1]))
R = pd.DataFrame(rows, columns=['s', 'tm', 'a', 'b', 'ga', 'gb'])
print('tandems', len(R), 'r (top-first order) ', np.corrcoef(R.a, R.b)[0, 1])
# order-agnostic: random assignment
rng = np.random.default_rng(1); sw = rng.random(len(R)) < .5
a2 = np.where(sw, R.b, R.a); b2 = np.where(sw, R.a, R.b)
print('r (random order)', np.corrcoef(a2, b2)[0, 1])
# bootstrap
rs = []
for _ in range(2000):
    i = rng.integers(0, len(R), len(R)); rs.append(np.corrcoef(R.a.values[i], R.b.values[i])[0, 1])
print('CI', np.percentile(rs, [2.5, 97.5]))
# permutation null: shuffle partner within season
nulls = []
for _ in range(1000):
    bb = R.b.values.copy()
    for s in R.s.unique():
        ix = np.where(R.s.values == s)[0]; bb[ix] = rng.permutation(bb[ix])
    nulls.append(np.corrcoef(R.a.values, bb)[0, 1])
print('null sd', np.std(nulls), 'p', (np.array(nulls) >= np.corrcoef(R.a, R.b)[0, 1]).mean())
a_, b_ = np.r_[R.a, R.b], np.r_[R.b, R.a]
print('symmetrised (both orders) pooled r', np.corrcoef(a_, b_)[0, 1])
rs = [np.corrcoef(*(lambda sw: (np.where(sw, R.b, R.a), np.where(sw, R.a, R.b)))(rng.random(len(R)) < .5))[0, 1] for _ in range(2000)]
print('random-order r mean', np.mean(rs), 'sd', np.std(rs))
