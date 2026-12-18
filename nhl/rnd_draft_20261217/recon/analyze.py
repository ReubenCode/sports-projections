import json,glob,re,unicodedata,datetime as dt,collections
import pandas as pd,numpy as np
def nm(s): 
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z]','',s)
P=[]
for y in range(2005,2026):
    for p in json.load(open(f'raw/picks_{y}.json'))['picks']:
        P.append(dict(year=y,rnd=p['round'],pick=p['overallPick'],pos=p.get('positionCode'),ctry=p.get('countryCode'),h=p.get('height'),w=p.get('weight'),lg=p.get('amateurLeague'),
          fn=p.get('firstName',{}).get('default',''),ln=p.get('lastName',{}).get('default','')))
P=pd.DataFrame(P); P['key']=P.fn.map(nm)+P.ln.map(nm)
R=[]
for f in glob.glob('raw/rank_*.json'):
    y=int(f.split('_')[1])
    for r in json.load(open(f))['rankings']:
        R.append(dict(year=y,key=nm(r['firstName'])+nm(r['lastName']),shoots=r.get('shootsCatches'),bd=r.get('birthDate'),rh=r.get('heightInInches'),rw=r.get('weightInPounds'),rpos=r.get('positionCode')))
R=pd.DataFrame(R).drop_duplicates(['year','key'])
D=P.merge(R,on=['year','key'],how='left')
D['bd']=pd.to_datetime(D.bd)
D['pg']=D.pos.replace({'L':'LW','R':'RW'})
D['rg']=pd.cut(D.rnd,[0,1,3,7],labels=['R1','R2-3','R4-7'])
D['h']=D.h.where(D.h>0);D['w']=D.w.where(D.w>0)
out=[]
def pr(t,df): out.append('\n### '+t+'\n'); out.append('```\n'+df.to_string()+'\n```'); out.append('')
out.append(f'Picks {len(P)} (2005-2025); height present {D.h.notna().mean():.3f}; birthdate matched {D.bd.notna().mean():.3f} overall; 2008-2025 {D[D.year>=2008].bd.notna().mean():.3f}')
out.append('Match rate by year: '+', '.join(f'{y}:{g.bd.notna().mean():.2f}' for y,g in D[D.year>=2008].groupby('year')))
print(D.pos.value_counts().to_dict())
# 1
pr('Height/weight mean by year (all picks, skaters+G)',D.groupby('year').agg(n=('h','size'),h_mean=('h','mean'),h_med=('h','median'),w_mean=('w','mean'),w_med=('w','median')).round(2))
pr('By round group x era (mean h / w, skaters only)',D[D.pos!='G'].assign(era=pd.cut(D.year,[2004,2009,2014,2019,2025],labels=['05-09','10-14','15-19','20-25'])).groupby(['rg','era'],observed=True).agg(n=('h','size'),h=('h','mean'),w=('w','mean')).round(2))
pr('By position (mean h / w), by era',D[D.pg.isin(['C','LW','RW','D','G'])].assign(era=pd.cut(D.year,[2004,2009,2014,2019,2025],labels=['05-09','10-14','15-19','20-25'])).groupby(['pg','era'],observed=True).agg(n=('h','size'),h=('h','mean'),w=('w','mean')).round(2))
r1=D[(D.rnd==1)&D.h.notna()].assign(era=lambda d:pd.cut(d.year,[2004,2009,2014,2019,2025],labels=['05-09','10-14','15-19','20-25']))
pr('First-rounders height share (all positions) under 5\'10" (<70in) / 6\'3"+ (>=75in) / 6\'0" or less',r1.groupby('era',observed=True).agg(n=('h','size'),lt510=('h',lambda s:(s<70).mean()),ge63=('h',lambda s:(s>=75).mean()),le60=('h',lambda s:(s<=72).mean()),h=('h','mean')).round(3))
sk=r1[r1.pos!='G']
pr('First-round skaters same',sk.groupby('era',observed=True).agg(n=('h','size'),lt510=('h',lambda s:(s<70).mean()),ge63=('h',lambda s:(s>=75).mean()),h=('h','mean'),w=('w','mean')).round(3))
pr('First-round D only',r1[r1.pos=='D'].groupby('era',observed=True).agg(n=('h','size'),h=('h','mean'),w=('w','mean'),ge63=('h',lambda s:(s>=75).mean())).round(3))
# trend slope skaters
s=D[(D.pos!='G')&D.h.notna()]
for g,df in [('all skaters',s),('R1 skaters',s[s.rnd==1])]:
    b=np.polyfit(df.year,df.h,1)[0]; bw=np.polyfit(df.year,df.w.fillna(df.w.mean()),1)[0]
    out.append(f'Linear trend {g}: height {b*10:+.2f} in/decade, weight {bw*10:+.1f} lb/decade')
# 2 age
A=D[D.bd.notna()].copy()
A['age']=(pd.to_datetime(A.year.astype(str)+'-06-27')-A.bd).dt.days/365.25
A['ey']=np.where((A.bd.dt.month>9)|((A.bd.dt.month==9)&(A.bd.dt.day>15)),A.bd.dt.year+19,A.bd.dt.year+18)
A['over']=(A.year-A.ey).clip(upper=3)
A['ovl']=A.over.map({-1:'early(<elig?)',0:'first-time',1:'1yr over',2:'2yr over',3:'3+ over'})
pr('Draft-year overage distribution (share), 2008-2025, by round group',pd.crosstab(A.rg,A.ovl,normalize='index').round(3))
pr('Counts',pd.crosstab(A.rg,A.ovl))
A['era']=pd.cut(A.year,[2007,2012,2017,2021,2025],labels=['08-12','13-17','18-21','22-25'])
pr('Overager share (1+ yr) by era x round group',A.assign(o=A.over>=1).pivot_table(index='era',columns='rg',values='o',aggfunc='mean',observed=True).round(3))
pr('Mean age at draft (Jun 27) first-time vs overage by round',A.assign(grp=np.where(A.over>=1,'over','first')).pivot_table(index='rg',columns='grp',values='age',aggfunc='mean',observed=True).round(2))
pr('Mean age at draft by year',A.groupby('year').agg(n=('age','size'),age=('age','mean'),over_share=('over',lambda s:(s>=1).mean())).round(3))
pr('Overager share by position',A.assign(o=A.over>=1).groupby('pg').o.agg(['size','mean']).round(3))
pr('Overager share by country (n>=40)',A.assign(o=A.over>=1).groupby('ctry').o.agg(['size','mean']).query('size>=40').round(3).sort_values('mean'))
# 3 RAE
fs=A[A.over==0]
fs=A[A.over==0]
dm=np.array([31,28.25,31,30,31,30,31,31,30,31,30,31]);dm=dm/dm.sum()
def mdist(df):
    c=df.bd.dt.month.value_counts().reindex(range(1,13),fill_value=0);return c
c=mdist(A);ex=dm*len(A)
t=pd.DataFrame({'n':c,'share':(c/len(A)).round(3),'uniform_share':dm.round(3)});out.append('\n### Birth month all matched draftees 2008-25\n');out.append(t.to_string())
from scipy.stats import chi2_contingency,chisquare
out.append(f'chi2 vs day-weighted uniform: {chisquare(c.values,ex)}')
A['q']=(A.bd.dt.month-1)//3+1
pr('Quarter share by round group',pd.crosstab(A.rg,A.q,normalize='index').round(3))
pr('Quarter counts by round group',pd.crosstab(A.rg,A.q))
pr('Quarter share, first-time eligible only, by round group',pd.crosstab(A[A.over==0].rg,A[A.over==0].q,normalize='index').round(3))
pr('Quarter share by position',pd.crosstab(A.pg,A.q,normalize='index').round(3))
sep=A[(A.bd.dt.month==9)&(A.bd.dt.day<=15)&(A.bd.dt.day>=1)]
sep1=A[(A.bd.dt.month==9)&(A.bd.dt.day<=15)]
exp=15/365.25
out.append(f'Sept 1-15 births: {len(sep1)} of {len(A)} = {len(sep1)/len(A):.4f} vs {15/365.25:.4f} uniform; first-rounders {((sep1.rnd==1).sum())} of {(A.rnd==1).sum()} = {(sep1.rnd==1).sum()/(A.rnd==1).sum():.4f}')
sep2=A[((A.bd.dt.month==9)&(A.bd.dt.day>=16))]
out.append(f'Sept 16-30 births (just missed cutoff, drafted a yr later at 19): {len(sep2)} = {len(sep2)/len(A):.4f} vs {15/365.25:.4f}; mean pick {sep2.pick.mean():.1f} vs Sep1-15 {sep1.pick.mean():.1f} vs all {A.pick.mean():.1f}')
# Jan-Mar vs Oct-Dec first-time R1
for q in (1,2,3,4): out.append(f'Q{q} mean overall pick (first-time eligible): {A[(A.over==0)&(A.q==q)].pick.mean():.1f} n={((A.over==0)&(A.q==q)).sum()}')
# NA-born only
pr('Quarter share, Canada-listed (countryCode CAN) draftees',pd.crosstab(A[A.ctry=='CAN'].rg,A[A.ctry=='CAN'].q,normalize='index').round(3))
# 4 shoots
S=D[D.shoots.notna()&(D.pg.isin(['C','LW','RW','D']))]
pr('Shoots by position (drafted, matched)',pd.crosstab(S.pg,S.shoots,normalize='index').round(3))
pr('Shoots counts',pd.crosstab(S.pg,S.shoots))
S2=S.assign(era=pd.cut(S.year,[2007,2012,2017,2021,2025],labels=['08-12','13-17','18-21','22-25']))
pr('R-shot share of D by era',S2[S2.pg=='D'].groupby('era',observed=True).shoots.apply(lambda s:(s=='R').mean()).round(3).to_frame('R_share'))
pr('R-shot share of D by round group',S[S.pg=='D'].groupby('rg',observed=True).shoots.apply(lambda s:(s=='R').mean()).round(3).to_frame('R_share'))
pr('R-shot share of D by country (n>=30)',S[S.pg=='D'].groupby('ctry').shoots.agg(n='size',R=lambda s:(s=='R').mean()).query('n>=30').round(3))
# all ranked (not just drafted) D
allD=R[R.rpos=='D'];out.append(f'All Central Scouting-ranked D 2008-25 (incl. undrafted): n={len(allD)}, R share {(allD.shoots=="R").mean():.3f}')
d1=S[(S.pg=='D')&(S.rnd==1)];out.append(f'R1 D: n={len(d1)} R share {(d1.shoots=="R").mean():.3f}')
d1=S[(S.pg=='D')];out.append(f'R-shot D mean pick {d1[d1.shoots=="R"].pick.mean():.1f} vs L {d1[d1.shoots=="L"].pick.mean():.1f}')
# G height
pr('Goalie height/weight by era',D[D.pos=='G'].assign(era=pd.cut(D.year,[2004,2009,2014,2019,2025],labels=['05-09','10-14','15-19','20-25'])).groupby('era',observed=True).agg(n=('h','size'),h=('h','mean'),w=('w','mean'),ge76=('h',lambda s:(s>=76).mean())).round(3))
# height vs pick rank-corr
pr('Mean height by pick bucket skaters',s.assign(b=pd.cut(s.pick,[0,10,32,64,100,150,250])).groupby('b',observed=True).agg(n=('h','size'),h=('h','mean'),w=('w','mean')).round(2))
open('results.md','w').write('\n'.join(out))
