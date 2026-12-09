"""Audit step 4: (b) with a PLAYER-held-out CV (5 folds, all of a player's pairs held out together) instead of leave-one-season-pair-out.
Checks whether player overlap across the study's folds inflates the (b) numbers. Reuses the analysis-frame construction of a2 by import-free copy."""
import os
import numpy as np, pandas as pd
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
d = pd.read_csv(f'{OUT}/ps_audit.csv'); d = d[d.top.notna() & d.avg.notna()].reset_index(drop=True)
d['M1'] = (d.goals - d.xg) / d.n * 100; d['hard'] = (d.b80 + d.b90 + d.b100) / d.n_all * 100
for c, s in [('slap_sh', 'slap'), ('tip_sh', 'tip'), ('back_sh', 'back'), ('pp_sh', 'pp'), ('reb_sh', 'reb'), ('rush_sh', 'rush')]: d[c] = d[s] / d.n
d['dist_m'] = d.dist / d.n; d['logatt'] = np.log(d.n_all); d['ow_sh'] = d.ow / d.sk.clip(lower=1); d['ce_sh'] = d.ce / d.sk.clip(lower=1)
COV = ['slap_sh', 'tip_sh', 'back_sh', 'dist_m', 'pp_sh', 'reb_sh', 'rush_sh', 'logatt']; NC = ['ow_sh', 'ce_sh']
for c in ['top', 'avg', 'hard'] + COV + NC:
    g = d.groupby(['season', 'grp'])[c]; d['z_' + c] = ((d[c] - g.transform('mean')) / g.transform('std')).fillna(0.0)
a = d.set_index(['shooter', 'season']); rows = []
for (p, s), r in a.iterrows():
    if s < 2025 and (p, s + 1) in a.index:
        r2 = a.loc[(p, s + 1)]
        rows.append(dict(shooter=p, s=s, isD=float(r.grp == 'D'), y=r2.M1, w=float(r2.n), Praw=r.M1, n=float(r.n), n0=r.n0, g0=r.g0, x0=r.x0, n1=r.n1, g1=r.g1, x1=r.x1,
                         **{'z_' + c: r['z_' + c] for c in ['top', 'avg', 'hard'] + COV + NC}))
pr = pd.DataFrame(rows)
def wls(X, y, w):
    s = np.sqrt(w); return np.linalg.lstsq(X * s[:, None], y * s, rcond=None)[0]
def wcorr(x, y, w):
    w = w / w.sum(); mx, my = (w * x).sum(), (w * y).sum(); return (w * (x - mx) * (y - my)).sum() / np.sqrt((w * (x - mx) ** 2).sum() * (w * (y - my) ** 2).sum())
def K_of(t):
    ok = (t.n0 > 0) & (t.n1 > 0); t = t[ok]
    r = wcorr(((t.g0 - t.x0) / t.n0 * 100).values, ((t.g1 - t.x1) / t.n1 * 100).values, (t.n0 * t.n1 / (t.n0 + t.n1)).values)
    rf = 2 * r / (1 + r); return t.n.mean() * (1 - rf) / rf
res = {}
for seed in range(5):  # 5 random player partitions
    rng = np.random.default_rng(seed); pl = pr.shooter.unique(); fold = dict(zip(pl, rng.integers(0, 5, len(pl)))); f = pr.shooter.map(fold).values
    Mx = pr[['z_' + c for c in COV + NC]].values; base = np.column_stack([np.ones(len(pr)), pr.isD]); y = pr.y.values; w = pr.w.values
    pred = {}
    for k in range(5):
        tr, te = f != k, f == k; K = K_of(pr[tr]); Pv = pr.Praw.values * pr.n.values / (pr.n.values + K)
        F = {'pos': base, 'P': np.column_stack([base, Pv]), 'S:avg': np.column_stack([base, pr.z_avg]), 'PS:avg': np.column_stack([base, Pv, pr.z_avg]),
             'S:top': np.column_stack([base, pr.z_top]), 'PS:top': np.column_stack([base, Pv, pr.z_top]), 'mix': np.column_stack([base, Mx]),
             'MP': np.column_stack([base, Mx, Pv]), 'MPS:avg': np.column_stack([base, Mx, Pv, pr.z_avg]), 'MPS:top': np.column_stack([base, Mx, Pv, pr.z_top])}
        for n, X in F.items(): pred.setdefault(n, np.full(len(pr), np.nan))[te] = X[te] @ wls(X[tr], y[tr], w[tr])
    sse = {n: (w * (y - p) ** 2).sum() for n, p in pred.items()}
    for n in sse:
        if n != 'pos': res.setdefault(n, []).append(1 - sse[n] / sse['pos'])
lines = ['PLAYER-held-out 5-fold CV, mean over 5 random partitions (R2_oos vs position-only, %):']
for n, v in res.items(): lines.append(f'  {n:8s} {100*np.mean(v):+.2f}')
lines.append('  d2 avg (PS-P) %+.2f   d2 top %+.2f   d1 avg (S-P) %+.2f   d1 top %+.2f   mix-adjusted avg (MPS-MP) %+.2f  top %+.2f' % tuple(100 * (np.mean(res[a_]) - np.mean(res[b_])) for a_, b_ in [('PS:avg', 'P'), ('PS:top', 'P'), ('S:avg', 'P'), ('S:top', 'P'), ('MPS:avg', 'MP'), ('MPS:top', 'MP')]))
print('\n'.join(lines)); open(f'{OUT}/a4_results.txt', 'w').write('\n'.join(lines))
