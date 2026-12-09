"""Audit step 2: independent re-computation of (a) same-season slopes, (b) next-season R2_oos, (c) stability, plus extra checks.
Reads audit/out/ps_audit.csv (from a1_build.py, which rebuilds everything from the primary tables + raw EDGE JSON).
Single process. Bootstrap = cluster over players, B=500 (point estimates are the audit target; CIs are for width comparison)."""
import os, sys
import numpy as np, pandas as pd
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
B = 500
rng0 = 7
d = pd.read_csv(f'{OUT}/ps_audit.csv')
d = d[d.top.notna() & d.avg.notna()].reset_index(drop=True)
d['M1'] = (d.goals - d.xg) / d.n * 100
d['hard'] = (d.b80 + d.b90 + d.b100) / d.n_all * 100
for c, s in [('slap_sh', 'slap'), ('tip_sh', 'tip'), ('back_sh', 'back'), ('pp_sh', 'pp'), ('reb_sh', 'reb'), ('rush_sh', 'rush')]:
    d[c] = d[s] / d.n
d['dist_m'] = d.dist / d.n; d['logatt'] = np.log(d.n_all); d['ow_sh'] = d.ow / d.sk.clip(lower=1); d['ce_sh'] = d.ce / d.sk.clip(lower=1)
d['M2'] = (d.goals - d.xs_sog) / d.sog.clip(lower=1) * 100
d['M3'] = d.sog / d.n * 100
COV = ['slap_sh', 'tip_sh', 'back_sh', 'dist_m', 'pp_sh', 'reb_sh', 'rush_sh', 'logatt']; NC = ['ow_sh', 'ce_sh']
SP = {'top': 'top', 'avg': 'avg', 'hard': 'hard'}
def z(df, c):
    g = df.groupby(['season', 'grp'])[c]
    return ((df[c] - g.transform('mean')) / g.transform('std')).fillna(0.0)
for c in ['top', 'avg', 'hard'] + COV + NC:
    d['z_' + c] = z(d, c)
cells = sorted((d.season.astype(str) + d.grp).unique()); d['cell'] = d.season.astype(str) + d.grp
def wls(X, y, w):
    s = np.sqrt(w); return np.linalg.lstsq(X * s[:, None], y * s, rcond=None)[0]
def design(dd, sp, ctrl):
    cs = sorted(dd.cell.unique())
    X = [(dd.cell.values == c).astype(float) for c in cs] + [dd['z_' + sp].values] + [dd['z_' + c].values for c in ctrl]
    return np.column_stack(X), len(cs)
def groups_of(sh):
    o = np.argsort(sh, kind='stable'); s = sh[o]; return np.split(o, np.flatnonzero(np.diff(s)) + 1)
def boot(groups, n, seed):
    r = np.random.default_rng(seed)
    for _ in range(n):
        yield np.concatenate([groups[i] for i in r.integers(0, len(groups), len(groups))])
def ci(a, l=.95):
    a = np.asarray(a); return np.quantile(a, [(1 - l) / 2, 1 - (1 - l) / 2])
def slope(dd, sp, ctrl, outc='M1', wc='n', boots=B):
    dd = dd[dd[outc].notna()].reset_index(drop=True)
    X, k = design(dd, sp, ctrl); y = dd[outc].values; w = dd[wc].values.astype(float)
    e = wls(X, y, w)[k]
    if boots == 0: return e, (np.nan, np.nan)
    g = groups_of(dd.shooter.values)
    bs = [wls(X[i], y[i], w[i])[k] for i in boot(g, boots, rng0)]
    return e, tuple(ci(bs, .975))
log = []
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); log.append(s)
P('n player-seasons', len(d), 'players', d.shooter.nunique(), 'F/D', (d.grp == 'F').sum(), (d.grp == 'D').sum(), 'median n F/D', d.groupby('grp').n.median().to_dict())
P('M1 weighted mean by grp', {g: round(float(np.average(x.M1, weights=x.n)), 3) for g, x in d.groupby('grp')})
P('\n== (a) same season, slopes per +1 SD (97.5pct boot CI, B=' + str(B) + ') ==')
res = {}
for nm, ctrl in [('A', []), ('B', COV), ('C', COV + NC)]:
    for sp in ['top', 'avg', 'hard']:
        e, c = slope(d, sp, ctrl); res[(sp, nm)] = e
        P(f'  {sp:5s} model {nm}: {e:+.3f} [{c[0]:+.3f}, {c[1]:+.3f}]')
P('\n-- F / D, model C --')
for g in 'FD':
    for sp in ['top', 'avg']:
        e, c = slope(d[d.grp == g], sp, COV + NC); P(f'  {g} {sp}: {e:+.3f} [{c[0]:+.3f}, {c[1]:+.3f}]')
P('\n-- model C, other outcomes --')
for oc, wc in [('M2', 'sog'), ('M3', 'n')]:
    for sp in ['top', 'avg']:
        e, c = slope(d, sp, COV + NC, oc, wc); P(f'  {oc} {sp}: {e:+.3f} [{c[0]:+.3f}, {c[1]:+.3f}]')
P('\n== EXTRA: tracking-drift robustness (a) ==')
for lab, mask in [('drop 2024 season', d.season != 2024), ('drop 2024+2025', d.season <= 2023), ('only 2021-2023', d.season <= 2023), ('only 2025', d.season == 2025)]:
    sub = d[mask]
    for sp in ['top', 'avg']:
        for nm, ctrl in [('A', []), ('C', COV + NC)]:
            e, c = slope(sub, sp, ctrl); P(f'  {lab:18s} {sp} {nm}: {e:+.3f} [{c[0]:+.3f}, {c[1]:+.3f}]')
P('  per-season (A / C) slopes avg speed:')
for s in range(2021, 2026):
    sub = d[d.season == s]
    ea, _ = slope(sub, 'avg', [], boots=0); ec, _ = slope(sub, 'avg', COV + NC, boots=0)
    et, _ = slope(sub, 'top', [], boots=0); etc, _ = slope(sub, 'top', COV + NC, boots=0)
    P(f'   {s}: avg A {ea:+.3f} C {ec:+.3f} | top A {et:+.3f} C {etc:+.3f}')
P('  within season x grp SD of raw speed (does spread change with the tracking jump?):')
P(d.groupby(['grp', 'season'])[['top', 'avg', 'hard']].agg(['mean', 'std']).round(2).to_string())
# rank-normal standardisation alternative
from scipy.stats import norm
for c in ['top', 'avg']:
    d['rz_' + c] = d.groupby(['season', 'grp'])[c].transform(lambda x: norm.ppf((x.rank() - .5) / len(x)))
sv = {}
for c in ['top', 'avg']:
    dd = d.copy(); dd['z_' + c] = dd['rz_' + c]
    for nm, ctrl in [('A', []), ('C', COV + NC)]:
        e, _ = slope(dd, c, ctrl, boots=0); P(f'  rank-normal z {c} {nm}: {e:+.3f}')
P('\n== (c) year-to-year stability of speed; (b) setup ==')
a = d.set_index(['shooter', 'season'])
rows = []
for (p, s), r in a.iterrows():
    if s < 2025 and (p, s + 1) in a.index:
        r2 = a.loc[(p, s + 1)]; rows.append(dict(shooter=p, s=s, grp=r.grp, isD=float(r.grp == 'D'), y=r2.M1, w=float(r2.n), Praw=r.M1, n=float(r.n),
            n0=r.n0, g0=r.g0, x0=r.x0, n1=r.n1, g1=r.g1, x1=r.x1, nn=float(r2.n),
            **{c: r[c] for c in ['top', 'avg', 'hard']}, **{c + '_nx': r2[c] for c in ['top', 'avg', 'hard']},
            **{'z_' + c: r['z_' + c] for c in ['top', 'avg', 'hard']}, **{'zc_' + c: r['z_' + c] for c in COV + NC}))
pr = pd.DataFrame(rows); P('pairs', len(pr), 'players', pr.shooter.nunique(), 'F/D', (pr.grp == 'F').sum(), (pr.grp == 'D').sum())
g = groups_of(pr.shooter.values)
for sp in ['top', 'avg', 'hard']:
    for gr in 'FD':
        m = (pr.grp == gr).values; x, y = pr[sp].values, pr[sp + '_nx'].values
        r = np.corrcoef(x[m], y[m])[0, 1]
        bs = []
        for i in boot(g, B, rng0):
            mm = m[i]; bs.append(np.corrcoef(x[i][mm], y[i][mm])[0, 1])
        c = ci(bs); P(f'  speed y2y {sp:5s} {gr}: r {r:.3f} [{c[0]:.3f}, {c[1]:.3f}] n {m.sum()}')
P('  y2y speed r by pair, avg speed F (tracking jump):')
for s in range(2021, 2025):
    m = ((pr.grp == 'F') & (pr.s == s)).values
    P(f'   {s}->{s+1}: avg r {np.corrcoef(pr.avg[m], pr.avg_nx[m])[0,1]:.3f}  top r {np.corrcoef(pr.top[m], pr.top_nx[m])[0,1]:.3f}  hard r {np.corrcoef(pr.hard[m], pr.hard_nx[m])[0,1]:.3f} n {m.sum()}')
def wcorr(x, y, w):
    w = w / w.sum(); mx, my = (w * x).sum(), (w * y).sum()
    return (w * (x - mx) * (y - my)).sum() / np.sqrt((w * (x - mx) ** 2).sum() * (w * (y - my) ** 2).sum())
hm = (pr.n * pr.nn / (pr.n + pr.nn)).values
P('\n-- finishing y2y r (weight = harmonic mean of attempts) --')
for gr in ['all', 'F', 'D']:
    m = np.ones(len(pr), bool) if gr == 'all' else (pr.grp == gr).values
    r = wcorr(pr.Praw.values[m], pr.y.values[m], hm[m])
    bs = [wcorr(pr.Praw.values[i][m[i]], pr.y.values[i][m[i]], hm[i][m[i]]) for i in boot(g, B, rng0)]
    c = ci(bs); P(f'  finishing y2y {gr}: {r:.3f} [{c[0]:.3f}, {c[1]:.3f}] n {m.sum()}')
P('  unweighted Pearson all:', round(float(np.corrcoef(pr.Praw, pr.y)[0, 1]), 3))
P('  y2y of finishing by pair (all):', {s: round(float(wcorr(pr.Praw.values[(pr.s == s).values], pr.y.values[(pr.s == s).values], hm[(pr.s == s).values])), 3) for s in range(2021, 2025)})
# split-half
def sbK(n0, g0, x0, n1, g1, x1, n):
    ok = (n0 > 0) & (n1 > 0); m0 = (g0[ok] - x0[ok]) / n0[ok] * 100; m1 = (g1[ok] - x1[ok]) / n1[ok] * 100
    r = wcorr(m0, m1, n0[ok] * n1[ok] / (n0[ok] + n1[ok]))
    if not np.isfinite(r) or r <= 0: return 1e9, r
    rf = 2 * r / (1 + r); return n[ok].mean() * (1 - rf) / rf, rf
K, rf = sbK(*(d[c].values for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1']), d.n.values)
P(f'  split-half Spearman-Brown reliability (all player-seasons): {rf:.3f}, K {K:.0f}')
# (b) CV
def cv(pr, sps, mix):
    s = pr.s.values; y = pr.y.values; w = pr.w.values
    Mx = np.column_stack([pr['zc_' + c].values for c in COV + NC]) if mix else np.zeros((len(pr), 0))
    base = np.column_stack([np.ones(len(pr)), pr.isD.values])
    names = ['pos', 'mix', 'P'] + [f'S:{c}' for c in sps] + [f'PS:{c}' for c in sps] + [f'MS:{c}' for c in sps] + [f'MPS:{c}' for c in sps] + ['MP']
    pred = {n: np.full(len(pr), np.nan) for n in names}
    arr = {c: pr[c].values for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1', 'n']}
    for k in sorted(set(s)):
        tr, te = s != k, s == k
        K, _ = sbK(*(arr[c][tr] for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1', 'n']))
        Pv = pr.Praw.values * arr['n'] / (arr['n'] + K)
        F = {'pos': base, 'P': np.column_stack([base, Pv])}
        if mix: F.update({'mix': np.column_stack([base, Mx]), 'MP': np.column_stack([base, Mx, Pv])})
        for c in sps:
            zz = pr['z_' + c].values
            F[f'S:{c}'] = np.column_stack([base, zz]); F[f'PS:{c}'] = np.column_stack([base, Pv, zz])
            if mix: F[f'MS:{c}'] = np.column_stack([base, Mx, zz]); F[f'MPS:{c}'] = np.column_stack([base, Mx, Pv, zz])
        for n, X in F.items(): pred[n][te] = X[te] @ wls(X[tr], y[tr], w[tr])
    sse = {n: float((w * (y - p) ** 2).sum()) for n, p in pred.items() if not np.isnan(p).all()}
    return {n: 1 - v / sse['pos'] for n, v in sse.items() if n != 'pos'}
sps = ['top', 'avg', 'hard']
e = cv(pr, sps, True)
P('\n== (b) R2_oos (leave-one-season-pair-out) vs position-only baseline ==')
for n, v in e.items(): P(f'  {n:10s} {v*100:+.2f}%')
bs = {n: [] for n in e}
for i in boot(g, B, rng0):
    r = cv(pr.iloc[i].reset_index(drop=True), sps, True)
    for n in e: bs[n].append(r[n])
P('  d1 = S - P, d2 = PS - P (97.5pct boot CI, B=' + str(B) + '); exploratory mix-adjusted d = MPS - MP:')
for c in sps:
    for lab, a_, b_ in [('d1', f'S:{c}', 'P'), ('d2', f'PS:{c}', 'P'), ('d_mix', f'MPS:{c}', 'MP')]:
        est = (e[a_] - e[b_]) * 100; cc = ci(np.array(bs[a_]) - np.array(bs[b_]), .975) * 100
        P(f'  {c:5s} {lab:6s} {est:+.2f} pts [{cc[0]:+.2f}, {cc[1]:+.2f}]')
P('  P alone', round(e['P'] * 100, 2), ' mix alone', round(e['mix'] * 100, 2), ' MP', round(e['MP'] * 100, 2))
P('\n-- (b) robustness: drop pair 2023->24 and 2024->25 (tracking-jump pairs); and drop 2024-25 target only --')
for lab, keep in [('pairs s=2021,2022 only', pr.s <= 2022), ('drop s=2024 (2024->25) ', pr.s != 2024), ('drop s in (2023,2024)', ~pr.s.isin([2023, 2024]))]:
    sub = pr[keep].reset_index(drop=True)
    try:
        e2 = cv(sub, ['avg', 'top'], False)
        P(f'  {lab}: pairs {len(sub)}  P {e2["P"]*100:+.2f}  S:avg {e2["S:avg"]*100:+.2f}  PS:avg {e2["PS:avg"]*100:+.2f} d2 {100*(e2["PS:avg"]-e2["P"]):+.2f} | S:top {e2["S:top"]*100:+.2f} d2top {100*(e2["PS:top"]-e2["P"]):+.2f}')
    except Exception as ex: P(lab, 'err', ex)
open(f'{OUT}/a2_results.txt', 'w').write('\n'.join(log))
