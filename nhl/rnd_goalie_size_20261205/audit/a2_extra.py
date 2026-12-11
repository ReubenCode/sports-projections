"""Audit extras: bootstrap seed stability, share lowered, api-web low-history definition, WfH, rookies. Own code."""
import sys, os, json, gzip, glob
import numpy as np
import pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
sys.argv = ['x', 'none']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1_audit as A

SP = os.path.join(SCRATCH, '')
te = pd.read_pickle(SP + 'te.pkl')
dv = pd.read_pickle(SP + 'dv.pkl')
rmse = A.rmse


def boot(te, k, seed, n=2000, mask=None):
    m = np.ones(len(te), bool) if mask is None else mask
    g = {p: np.where(m & (te.pid.values == p))[0] for p in te.pid.unique()}
    g = {p: v for p, v in g.items() if len(v)}
    keys = list(g)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        pk = rng.integers(0, len(keys), len(keys))
        ix = np.concatenate([g[keys[i]] for i in pk])
        s = te.iloc[ix]
        out.append(rmse(s.sv, s['p_' + k], s.n) / rmse(s.sv, s.p_Marcel, s.n) - 1)
    return np.percentile(out, [2.5, 97.5]), np.mean(np.array(out) < 0), np.mean(np.array(out) < 0)


print('== seed stability of full-set CI upper bound / share of resamples with gain>0')
for k in ('B3', 'B4'):
    ups = []
    for seed in (7, 1, 2, 3, 4, 5, 6, 8, 9, 10):
        ci, _, _ = boot(te, k, seed, 1000)
        ups.append(round(100 * ci[1], 2))
    print(k, 'CI upper bounds across 10 seeds', ups)

print('== shares')
print('test rows with NA>0:', (te.NA > 0).mean(), 'shot-weighted', np.average(te.NA > 0, weights=te.n))
print('derive rows with NA>0:', (dv.NA > 0).mean(), ' low-history derive with NA>0:', (dv[dv.prior3 < 2000].NA > 0).sum(), 'of', (dv.prior3 < 2000).sum())
for k, cols in (('B3', 'p_B3'), ('B4', 'p_B4')):
    sh = te[cols] - te.p_Marcel
    print(k, 'rows lowered', (sh < -1e-9).mean(), 'shot-weighted', np.average(sh < -1e-9, weights=te.n), 'rows raised', (sh > 1e-9).mean())

# bias accounting for B3: MSE gain split
for k in ('B3', 'B4', 'B3t0'):
    m0 = np.average((te.sv - te.p_Marcel) ** 2, weights=te.n)
    m1 = np.average((te.sv - te['p_' + k]) ** 2, weights=te.n)
    b0 = np.average(te.sv - te.p_Marcel, weights=te.n)
    b1 = np.average(te.sv - te['p_' + k], weights=te.n)
    print(k, 'MSE gain %.3e of which bias^2 part %.3e (%.0f%%)' % (m0 - m1, b0 ** 2 - b1 ** 2, 100 * (b0 ** 2 - b1 ** 2) / (m0 - m1)))

# per-group shift in test: recent-AHL vs not
for nm, m in (('AHL>0', te.NA > 0), ('AHL=0', te.NA == 0)):
    s = te[m]
    print(nm, len(s), 'mean err Marcel %.4f B3 %.4f' % (np.average(s.sv - s.p_Marcel, weights=s.n), np.average(s.sv - s.p_B3, weights=s.n)))

# a constant-shift control: Marcel + best single constant on derive -> test
best = min(np.arange(-0.01, 0.005, 0.0001), key=lambda c: rmse(dv.sv, A.proj(dv, c), dv.n))
print('constant-prior control: derive-tuned a=%.4f, test rmse %.5f (Marcel %.5f)' % (best, rmse(te.sv, A.proj(te, best), te.n), rmse(te.sv, A.proj(te, 0.0), te.n)))

# WfH coef with 312 goalies
ids312 = A.d[(A.d.season_start >= 2010) & (A.d.shots_against > 0)].player_id.unique()
H = np.array([A.hw[p][0] for p in ids312], float)
Wt = np.array([A.hw[p][1] for p in ids312], float)
print('WfH coef n=%d' % len(ids312), np.polyfit(H, Wt, 1)[::-1])

# api-web prior shots low-history definition (all NHL regular seasons)
nhl = {}
for f in glob.glob(A.LAND + '*.gz'):
    j = json.load(gzip.open(f))
    for r in j['seasonTotals']:
        if r['leagueAbbrev'] == 'NHL' and r['gameTypeId'] == 2 and r.get('shotsAgainst'):
            nhl[(j['playerId'], r['season'] // 10000)] = nhl.get((j['playerId'], r['season'] // 10000), 0) + r['shotsAgainst']
x = A.d[(A.d.season_start >= 2010) & (A.d.shots_against > 0)].reset_index(drop=True)
x['prior'] = [sum(nhl.get((p, s), 0) for s in range(Y - 3, Y)) for p, Y in zip(x.player_id, x.season_start)]


def slope(ix):
    s = x.iloc[ix]
    w = s.shots_against.values
    X = s.H.values
    Y = s.dev.values
    xm, ym = np.average(X, weights=w), np.average(Y, weights=w)
    return np.sum(w * (X - xm) * (Y - ym)) / np.sum(w * (X - xm) ** 2)


grp = {p: np.array(v) for p, v in x.groupby('player_id').indices.items()}
for nm, m in (('low(api-web prior)', x.prior < 2000), ('est', x.prior >= 2000)):
    ix = np.where(m)[0]
    sub = {p: np.intersect1d(v, ix) for p, v in grp.items()}
    sub = {p: v for p, v in sub.items() if len(v)}
    print(nm, len(ix), len(sub), 'slope %.5f' % slope(ix), 'CI [%.5f, %.5f]' % tuple(A.boot_ci(slope, sub, 1000)))

# shot-weighted weight by season
for y in (2016, 2017, 2018, 2025):
    s = x[x.season_start == y]
    print(y, 'shot-weighted weight %.1f' % np.average(s.Wt, weights=s.shots_against))
