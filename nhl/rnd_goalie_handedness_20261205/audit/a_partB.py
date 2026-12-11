import os
import pandas as pd, numpy as np
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
S=os.path.join(SCRATCH, '')
d=pd.read_pickle(S+'aud_shots2.pkl')
d=d[d.goalie.notna()].copy(); d['goalie']=d.goalie.astype(int)
rng=np.random.default_rng(7)
NP=1000
def run(minsog, splitcol, a, b, label):
    q=d[d[splitcol].isin([a,b])]
    sogtot=d[d.sog==1].groupby(['goalie','season']).size()
    keep=sogtot[sogtot>=minsog].index   # eligibility: total SOG (all shots)
    res=[]; perms=[]
    for (g,s),grp in q.groupby(['goalie','season']):
        if (g,s) not in keep: continue
        lab=(grp[splitcol].values==a); sog=grp.sog.values==1
        e=grp.xg.values; go=grp.goal.values
        def D(l):
            out=[]
            for m in (l,~l):
                n=(sog&m).sum(); out.append((e[m].sum()-go[m].sum())/n)
            return out[0]-out[1]
        obs=D(lab)
        p=np.array([D(rng.permutation(lab)) for _ in range(NP)])
        res.append((g,s,obs,len(grp))); perms.append(p)
    r=pd.DataFrame(res,columns=['g','s','D','n']); P=np.array(perms)
    sdobs=r.D.std(ddof=1); sdnull=np.sqrt(P.var(axis=0,ddof=1).mean())
    pv=((P.var(axis=0,ddof=1)>=r.D.var(ddof=1)).mean())
    # yoy
    idx={(g,s):i for i,(g,s) in enumerate(zip(r.g,r.s))}
    pairs=[(idx[(g,s)],idx[(g,s+1)]) for (g,s) in idx if (g,s+1) in idx]
    i0=np.array([p[0] for p in pairs]); i1=np.array([p[1] for p in pairs])
    ry=np.corrcoef(r.D.values[i0],r.D.values[i1])[0,1]
    nullr=np.array([np.corrcoef(P[i0,k],P[i1,k])[0,1] for k in range(NP)])
    # NB: perms of each season independent by construction
    print(f'{label}: seasons {len(r)} goalies {r.g.nunique()} sd_obs {sdobs:.4f} sd_null {sdnull:.4f} p_var {pv:.3f} | yoy pairs {len(pairs)} r {ry:+.3f} null95 [{np.percentile(nullr,2.5):+.3f},{np.percentile(nullr,97.5):+.3f}] p1 {(nullr>=ry).mean():.3f}',flush=True)
for ms in (1000,500):
    run(ms,'side','glove','blocker',f'glove-blocker {ms}+')
    run(ms,'same','same','opp',f'same-opp {ms}+')
