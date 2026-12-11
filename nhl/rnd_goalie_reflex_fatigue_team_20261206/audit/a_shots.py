"""Audit: build the study-shot table with own flags + own xG. Writes ra/shots.pkl"""
import os
import numpy as np, pandas as pd, math
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = os.path.join(SCRATCH, '')
df = pd.read_pickle(SCR + 'att.pkl').reset_index(drop=True)
# previous attempt by same team in same period (df is in game/play order)
df['key'] = df['game'].astype(str) + '_' + df['team'].astype(str) + '_' + df['per'].astype(str)
g = df.groupby('key', sort=False)
for c in ['t', 'typ', 'x', 'y', 'nbreak']:
    df['p_' + c] = g[c].shift(1)
df['gap'] = df['t'] - df['p_t']
df['sameseg'] = df['nbreak'] == df['p_nbreak']
df['sog'] = df['typ'].isin(['shot-on-goal', 'goal'])
df['unb'] = df['typ'].isin(['shot-on-goal', 'missed-shot', 'goal'])
df['en'] = df['opp_g'] == 0
df['pen'] = (df['own_sk'] <= 1) & (df['opp_sk'] <= 1)
df['ok'] = df['unb'] & ~df['en'] & ~df['pen'] & df['x'].notna() & df['goalie'].notna()
df['goal'] = (df['typ'] == 'goal').astype(int)
df['dist'] = np.maximum(np.hypot(89 - df['x'].astype(float), df['y'].astype(float)), 1.0)
df['ang'] = np.degrees(np.arctan2(np.abs(df['y'].astype(float)), 89 - df['x'].astype(float)))
# own rebound flag for xG (any attempt <=3s, same period) as in the 11/19 design
df['reb_any'] = ((df['gap'] >= 0) & (df['gap'] <= 3)).astype(int)
df['reb'] = (df['reb_any'] == 1) & (df['p_typ'] == 'shot-on-goal') & df['sameseg']
th = np.degrees(np.arctan2(df['y'].astype(float), 89 - df['x'].astype(float)))
pth = np.degrees(np.arctan2(df['p_y'].astype(float), 89 - df['p_x'].astype(float)))
df['dth'] = (th - pth).abs()
df['lat'] = df['reb'] & (df['dth'] > 30)
df['tip'] = df['stype'].isin(['tip-in', 'deflected'])
df['strength'] = np.where(df['sc'] == '1551', '5v5', 'x')
df.to_pickle(SCR + 'shots.pkl')
s = df[df.ok]
print('study shots per season', s.groupby('season').size().to_dict(), 'total', len(s), 'SOG', int(s.sog.sum()))
# reflex counts
close = s['stype'].isin(['slap', 'snap']) & (s['dist'] <= 25) & ~s.tip & ~s.reb
refl = s.tip | s.reb | close
S = s[s.sog]
def rep(name, m):
    m = m.loc[S.index]
    print(f'{name:10s} SOG {int(m.sum()):7d} share {m.mean():.4f} sv% {1-S.goal[m].mean():.4f}')
rep('TIP', S.tip); rep('REB', S.reb); rep('LAT', S.lat); rep('REBsame', S.reb & ~S.lat); rep('CLOSEF', close); rep('REFLEX', refl); rep('REST', ~refl)
print('reb, gap NaN dth?', S.reb.sum(), S[S.reb].dth.isna().sum())
print('goal rate LAT, same', S[S.lat].goal.mean(), S[S.reb & ~S.lat].goal.mean())
# by season
print(S.groupby('season').apply(lambda d: pd.Series(dict(n=len(d), reb=d.reb.mean(), reb_sv=1 - d.goal[d.reb].mean(), tip_sv=1-d.goal[d.tip].mean(), all_sv=1 - d.goal.mean()))))
