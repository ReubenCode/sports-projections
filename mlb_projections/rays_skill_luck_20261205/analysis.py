"""Skill vs luck (MLB hitters) + Rays 2026 luck table. Reads CSVs only.
Run from this folder: python analysis.py"""
import os, numpy as np, pandas as pd
D = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
h = pd.read_csv(D+'mlb_hitting.csv'); s = pd.read_csv(D+'savant_expected.csv')
d = h.merge(s[['season','player_id','woba','xwoba']], on=['season','player_id'], how='inner')
d['k'] = d.so/d.pa; d['bb_'] = d.bb/d.pa; d['hrpa'] = d.hr/d.pa
d['iso'] = (d.doubles+2*d.triples+3*d.hr)/d.ab
d['babip'] = (d.h-d.hr)/(d.ab-d.so-d.hr+d.sf)
d['gap'] = d.woba-d.xwoba
assert not d.duplicated(['season','player_id']).any()
d = d[d.season != 2020]  # 60-game season; seasons 2019->2021 are never paired (consecutive only)
stats = ['k','bb_','iso','hrpa','babip','woba','xwoba','gap']
nm = {'k':'K%','bb_':'BB%','iso':'ISO','hrpa':'HR/PA','babip':'BABIP','woba':'wOBA','xwoba':'xwOBA','gap':'wOBA-xwOBA gap'}
nx = d[['season','player_id','pa']+stats].copy(); nx['season'] -= 1
p = d.merge(nx, on=['season','player_id'], suffixes=('','_n'))

def r_for(cut, st):
    q = p[(p.pa >= cut) & (p.pa_n >= cut)].dropna(subset=[st, st+'_n'])
    return q[st].corr(q[st+'_n']), len(q)

rows = [[nm[st]] + [round(r_for(c, st)[0], 2) for c in (200, 300, 400, 500)] for st in stats]
tab = pd.DataFrame(rows, columns=['stat','200 PA','300 PA','400 PA','500 PA'])
print('pairs per cutoff', [r_for(c, 'k')[1] for c in (200, 300, 400, 500)])
print(tab.to_string(index=False))

out = []
for cut in (200, 300, 400):
    q = p[(p.pa >= cut) & (p.pa_n >= cut)].dropna(subset=['woba','xwoba','woba_n'])
    y = q.woba_n; res = [cut, len(q)]
    for c in ('woba','xwoba'):
        res += [round(q[c].corr(y), 3), round(np.sqrt(((q[c]-y)**2).mean()), 4)]
    for c in ('woba','xwoba'):
        b = np.polyfit(q[c], y, 1); res.append(round(np.sqrt(((np.polyval(b, q[c])-y)**2).mean()), 4))
    out.append(res)
pr = pd.DataFrame(out, columns=['min PA','n','r woba','RMSE woba raw','r xwoba','RMSE xwoba raw','RMSE woba fit','RMSE xwoba fit'])
print(pr.to_string(index=False))

q = p[(p.pa >= 300) & (p.pa_n >= 300)].dropna(subset=['woba','xwoba','woba_n'])
tr, te = q[q.season <= 2022], q[q.season > 2022]
for c in ('woba','xwoba'):
    b = np.polyfit(tr[c], tr.woba_n, 1)
    print('holdout', c, len(tr), len(te), round(np.sqrt(((np.polyval(b, te[c])-te.woba_n)**2).mean()), 4))

q = p[(p.pa >= 300) & (p.pa_n >= 300)].dropna(subset=['gap','woba','woba_n'])
q = q.assign(chg=q.woba_n-q.woba)
q['bin'] = pd.qcut(q.gap, 5, labels=['unluckiest','2','3','4','luckiest'])
bt = q.groupby('bin', observed=True).agg(n=('chg','size'), gap=('gap','mean'), next_change=('chg','mean')).round(3)
print(bt.to_string())
tab.to_csv('stickiness.csv', index=False); pr.to_csv('predict.csv', index=False); bt.to_csv('gap_quintiles.csv')

r26 = d[d.season == 2026]
tb = r26[r26.team == 'Tampa Bay Rays']
two = r26[r26.team.str.endswith('TM')]
print('Rays-team rows 2026', len(tb), 'multi-team rows', len(two))
tb.to_csv('rays_team_rows_2026.csv', index=False)
two[['player_id','name','team','pa']].to_csv('multi_team_2026.csv', index=False)
