"""Independent audit parser: own code, own filters. Output: shots parquet/pkl in scratchpad."""
import os
import glob, gzip, json, math, sys
import pandas as pd, numpy as np
from multiprocessing import Pool
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
M=os.path.expanduser('~/projects/MLB2026/nhl/')
DIRS={}
for s in (20172018,20182019,20192020): DIRS[s]=M+f'rnd_season_improvements_20261205/cache_pbp/{s}'
for s in range(20202021,20262027): DIRS[s]=M+f'rnd_shots_goalies_st_20261119/cache_pbp/{s}'
def parse(path):
    d=json.loads(gzip.open(path).read())
    if d.get('gameType')!=2 or d.get('gameState') not in('OFF','FINAL'): return [],1
    home=d['homeTeam']['id']; out=[]
    for p in d['plays']:
        t=p.get('typeDescKey')
        if t not in('shot-on-goal','missed-shot','goal'): continue
        if p['periodDescriptor'].get('periodType')=='SO': continue
        de=p.get('details') or {}
        if de.get('xCoord') is None or de.get('yCoord') is None: continue
        pid=de.get('scoringPlayerId') if t=='goal' else de.get('shootingPlayerId')
        team=de.get('eventOwnerTeamId')
        sd=p.get('homeTeamDefendingSide')
        if sd not in('left','right'): sign=None
        else:
            home_att_right = sd=='left'
            att_right = home_att_right if team==home else (not home_att_right)
            sign=1 if att_right else -1
        sc=p.get('situationCode') or ''
        if len(sc)==4 and sc.isdigit():
            ag,ask,hsk,hg=map(int,sc)
            if team==home: osk,psk,og=hsk,ask,ag
            else: osk,psk,og=ask,hsk,hg
        else: osk=psk=og=-1
        out.append((d['id'],p.get('eventId'),p['periodDescriptor']['number'],pid,team,de.get('goalieInNetId'),t,
                    de['xCoord'],de['yCoord'],sign,osk,psk,og,de.get('shotType'),sc,d['gameDate']))
    return out,0
if __name__=='__main__':
    files=[]
    for s,dr in DIRS.items(): files+= [(s,f) for f in sorted(glob.glob(dr+'/*.json.gz'))]
    with Pool(3) as pl: res=pl.map(parse,[f for _,f in files],chunksize=40)
    rows=[]; 
    for (s,_),(r,_x) in zip(files,res): rows+=[(s//10000,)+x for x in r]
    df=pd.DataFrame(rows,columns='season ,game,eid,per,shooter,team,goalie,type,x,y,sign,osk,psk,og,shot_type,sc,date'.replace(' ','').split(','))
    df.to_pickle(os.path.join(SCRATCH, 'aud_raw.pkl'))
    print(len(df), df.groupby('season').size().to_dict())
    print('dup (game,eid):',df.duplicated(['game','eid']).sum(),'sign missing',df.sign.isna().sum(),'goalie null',df.goalie.isna().sum())
