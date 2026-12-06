import os
import pandas as pd, numpy as np
d=pd.read_csv(os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv'))
print('dup player-season rows:',d.duplicated(['player_id','season_start']).sum(), 'rows',len(d))
d=d[(d.season_start<=2025)&(d.shots_against>0)]
lg=d.groupby('season_start')[['saves','shots_against']].sum(); lgsv=(lg.saves/lg.shots_against)
d=d.assign(sv=d.saves/d.shots_against); d['dev']=d.sv-d.season_start.map(lgsv)
def frame(Y):
    t=d[d.season_start==Y]; prev=set(d[d.season_start==Y-1].player_id); t=t[t.player_id.isin(prev)]
    pr=d[(d.season_start>=Y-3)&(d.season_start<Y)].copy(); pr['w']=pr.season_start.map({Y-1:5,Y-2:4,Y-3:3}); pr['wn']=pr.w*pr.shots_against
    pr['wnd']=pr.wn*pr.dev; a=pr.groupby('player_id')[['wn','wnd']].sum()
    t=t.join(a,on='player_id'); t['lg1']=lgsv[Y-1]; return t
def rmse(f,K):
    p=f.lg1+f.wnd/(f.wn+K); e=f.sv-p; return np.sqrt((f.shots_against*e**2).sum()/f.shots_against.sum()),e
T=pd.concat([frame(Y) for Y in (2023,2024,2025)])
r,e=rmse(T,22400); print('TEST rows',len(T),'shots',T.shots_against.sum(),'RMSE',round(r,5),'bias',round(np.average(e,weights=T.shots_against),4))
for Y in (2023,2024,2025):
    f=T[T.season_start==Y]; print(Y,len(f),round(rmse(f,22400)[0],5))
Dv=pd.concat([frame(Y) for Y in range(2013,2023)])
print('derive rows',len(Dv),'RMSE',round(rmse(Dv,22400)[0],5))
ks=np.arange(0,100001,100); best=min(ks,key=lambda k:rmse(Dv,k)[0]); print('own tuned K on 2013-22 targets:',best, round(rmse(Dv,best)[0],5),'-> test at that K',round(rmse(T,best)[0],5))
# 1000+ shots
big=T[T.shots_against>=1000]; print('1000+ rows',len(big),round(rmse(big,22400)[0],5))
# tuning-window for study C1 tuning rows
