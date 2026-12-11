"""Audit: own xG (no rush feature), season scaling, drift on quick rebounds. Writes ra/shots_xg.pkl"""
import os
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = os.path.join(SCRATCH, '')
df = pd.read_pickle(SCR + 'shots.pkl')
S = df[df.ok].copy()
STY = ['snap', 'slap', 'backhand', 'tip-in', 'deflected', 'wrap-around']
def design(d):
    X = pd.DataFrame({'dist': d.dist, 'logd': np.log(d.dist), 'ang': d.ang}, index=d.index)
    for s in STY: X['st_' + s] = (d.stype == s).astype(float)
    X['st_other'] = (~d.stype.isin(['wrist'] + STY)).astype(float)
    X['reb'] = d.reb_any.astype(float)
    sk = d.own_sk.astype(float); ok = d.opp_sk.astype(float)
    X['pp'] = ((sk > ok) & (d.own_g == 1) & (d.opp_g == 1)).astype(float)
    X['sh'] = ((sk < ok) & (d.own_g == 1) & (d.opp_g == 1)).astype(float)
    X['oth'] = ((d.sc != '1551') & ~(X.pp.astype(bool)) & ~(X.sh.astype(bool))).astype(float)
    return X.fillna(0.0)
fit = S.season <= 2022
X = design(S[fit]); sc = StandardScaler().fit(X)
lr = LogisticRegression(penalty=None, max_iter=5000).fit(sc.transform(X), S.loc[fit, 'goal'])
S['xg'] = lr.predict_proba(sc.transform(design(S)))[:, 1]
# scale per season so xG sums to goals (all study shots)
sc_s = S.groupby('season').apply(lambda d: d.goal.sum() / d.xg.sum())
S['xs'] = S.xg * S.season.map(sc_s)
print('season scale', sc_s.round(3).to_dict())
S.to_pickle(SCR + 'shots_xg.pkl')
def gx(d): return d.goal.sum() / d['xs'].sum()
close = S.stype.isin(['slap', 'snap']) & (S.dist <= 25) & ~S.tip & ~S.reb
S['refl'] = S.tip | S.reb | close
G = S[S.sog | (S.typ == 'goal')]
print('overall (all attempts) goals/xs: SOG-only is not what the study uses; using all unblocked attempts')
tab = pd.DataFrame({
    'reb': S[S.reb].groupby('season').apply(gx), 'lat': S[S.lat].groupby('season').apply(gx),
    'same': S[S.reb & ~S.lat].groupby('season').apply(gx), 'tip': S[S.tip].groupby('season').apply(gx),
    'close': S[close].groupby('season').apply(gx), 'refl': S[S.refl].groupby('season').apply(gx),
    'rest': S[~S.refl].groupby('season').apply(gx)})
print(tab.round(2))
print('pooled', {k: round(gx(S[m]), 3) for k, m in [('reb', S.reb), ('lat', S.lat), ('same', S.reb & ~S.lat), ('tip', S.tip), ('close', close), ('refl', S.refl), ('rest', ~S.refl)]})
