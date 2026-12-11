import os
import pandas as pd, numpy as np
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
S=os.path.join(SCRATCH, '')
df=pd.read_pickle(S+'aud_raw.pkl')
med=df.groupby(['game','per','team']).x.transform('median')
df['sign_med']=np.where(med>=0,1,-1)
a=df[df.sign.notna()]
print('sign agreement median-vs-defendingSide (seasons 2019+):',(a.sign==a.sign_med).mean())
df['sign_f']=df.sign.fillna(df.sign_med).astype(int)
df['xn']=df.x*df.sign_f; df['yn']=df.y*df.sign_f
# exclusions
df['en']=(df.og==0)|df.goalie.isna()
df['ps']=(df.osk<=1)&(df.psk<=1)   # study rule
print('EN',df.en.sum(),'PS-rule',df.ps.sum(), 'goalie null',df.goalie.isna().sum())
print('situationCode patterns for PS-rule:',df[df.ps].sc.value_counts().head(8).to_dict())
d=df[~df.en&~df.ps].copy()
d['sog']=d.type.isin(['shot-on-goal','goal']).astype(int); d['goal']=(d.type=='goal').astype(int)
d['dist']=np.hypot(89-d.xn,d.yn).clip(lower=1); d['ang']=np.degrees(np.arctan2(d.yn.abs(),89-d.xn))
d.to_pickle(S+'aud_shots.pkl')
print(len(d), d.sog.sum(), d.groupby('season').sog.sum().to_dict())
print('shots with xn<0 share',(d.xn<0).mean())
