import os
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
S=os.path.join(SCRATCH, '')
d=pd.read_pickle(S+'aud_shots.pkl'); h=pd.read_csv(S+'hand_study.csv').set_index('player_id')
d['sh']=d.shooter.map(h.shoots_catches); d['spos']=d.shooter.map(h.position)
d['gc']=d.goalie.astype('Int64').map(h.shoots_catches)
print('missing shooter hand',d.sh.isna().sum(),'missing goalie hand',d.gc.isna().sum())
# orientation check, locations only, derive seasons
for s in range(2017,2026):
    q=d[(d.season==s)&(d.spos=='D')&(d.xn<55)&(d.yn!=0)]
    print(s,'left-shot D y>0:',round((q[q.sh=='L'].yn>0).mean(),3),'right-shot D y>0:',round((q[q.sh=='R'].yn>0).mean(),3))
ov=d[d.shooter==8471214]; print('Ovechkin y>3',(ov.yn>3).mean(),'y<-3',(ov.yn<-3).mean())
AL=1
d['yal']=AL*d.yn
d['origin']=np.where(d.yal>3,'AL',np.where(d.yal<-3,'AR','C'))
# glove side: goalie faces shooter; attacker's right is goalie's left; catch-L glove on goalie's left
d['glove_AR']=d.gc=='L'
d['side']=np.where(d.origin=='C','center',np.where((d.origin=='AR')==d.glove_AR,'glove','blocker'))
d['offwing']=np.where(d.origin=='C','c',np.where(((d.sh=='L')&(d.origin=='AR'))|((d.sh=='R')&(d.origin=='AL')),'off','strong'))
d['same']=np.where(d.sh==d.gc,'same','opp')
# own xG: dist, dist^2, ang, shot type dummies; fit 2017-22 unblocked
X=pd.DataFrame({'dist':d.dist,'d2':d.dist**2,'ang':d.ang,'a2':d.ang**2})
X=pd.concat([X,pd.get_dummies(d.shot_type.fillna('na'),dtype=float)],axis=1)
fit=d.season<=2022
mu,sd=X[fit].mean(),X[fit].std()
lr=LogisticRegression(max_iter=2000).fit(((X-mu)/sd)[fit],d.goal[fit])
d['xg']=lr.predict_proba((X-mu)/sd)[:,1]
sc=d.groupby('season').apply(lambda g:g.goal.sum()/g.xg.sum()); d['xg']=d.xg*d.season.map(sc)
sog=d[d.sog==1].copy()
def stat(g): return pd.Series({'goalies':g.goalie.nunique(),'sog':len(g),'sv':1-g.goal.mean(),'g_xg':d.loc[g.index.union(d[(d.sog==0)&d.index.isin([])].index)].goal.sum()})
# goals/xG uses all unblocked attempts (as study: missed shots count in xG denominator? study says "all unblocked attempts in the group")
def tab(col,vals):
    rows=[]
    for v in vals:
        g=d[(d[col]==v)]; gs=g[g.sog==1]
        rows.append((v,gs.goalie.nunique(),len(gs),round(1-gs.goal.mean(),4),round(g.goal.sum()/g.xg.sum(),3),round(gs.goal.sum()/gs.xg.sum(),3)))
    print(pd.DataFrame(rows,columns=[col,'goalies','SOG','sv%','g/xG(all attempts)','g/xG(SOG only)']).to_string(index=False))
print('--- catch hand'); tab('gc',['L','R'])
print('--- side'); tab('side',['glove','center','blocker'])
print('--- same/opp'); tab('same',['same','opp'])
print('--- offwing'); tab('offwing',['off','strong'])
# goalie-cluster bootstrap for differences
rng=np.random.default_rng(7)
gids=d.goalie.dropna().unique()
grp=d.groupby('goalie')
def cell(col,v):
    g=d[d[col]==v]; gs=g[g.sog==1]
    return pd.DataFrame({'sog':gs.groupby('goalie').size(),'sv':gs.groupby('goalie').goal.sum(),'ga':g.groupby('goalie').goal.sum(),'xg':g.groupby('goalie').xg.sum()}).reindex(gids).fillna(0)
for col,a,b in [('side','glove','blocker'),('offwing','off','strong'),('gc','R','L'),('same','same','opp')]:
    A,B=cell(col,a),cell(col,b); diffs=[];dg=[]
    for _ in range(500):
        ix=rng.integers(0,len(gids),len(gids)); a_,b_=A.values[ix].sum(0),B.values[ix].sum(0)
        diffs.append((a_[1]/a_[0])-(b_[1]/b_[0])); dg.append(a_[2]/a_[3]-b_[2]/b_[3])
    a_,b_=A.values.sum(0),B.values.sum(0)
    print(f'{col} {a}-{b}: sv diff {-(a_[1]/a_[0]-b_[1]/b_[0]):+.4f} CI {np.percentile([-x for x in diffs],[2.5,97.5]).round(4)}  g/xG diff {a_[2]/a_[3]-b_[2]/b_[3]:+.3f} CI {np.percentile(dg,[2.5,97.5]).round(3)}')
# right-catch glove-side check
for gc in 'LR':
    q=d[d.gc==gc]; t=[]
    for s in ['glove','blocker']:
        g=q[q.side==s]; t.append(round(g.goal.sum()/g.xg.sum(),3))
    print('catch',gc,'g/xG glove,blocker',t)
d.to_pickle(S+'aud_shots2.pkl')
