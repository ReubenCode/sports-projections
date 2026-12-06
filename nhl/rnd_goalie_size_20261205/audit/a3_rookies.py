"""Audit: rookie set recompute (own code)."""
import sys, os, json, gzip, glob
import numpy as np
import pandas as pd
sys.argv = ['x', 'none']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1_audit as A

first = {}
for f in glob.glob(A.LAND + '*.gz'):
    j = json.load(gzip.open(f))
    ys = [r['season'] // 10000 for r in j['seasonTotals'] if r['leagueAbbrev'] == 'NHL' and r['gameTypeId'] == 2 and (r.get('gamesPlayed') or 0) > 0]
    first[j['playerId']] = min(ys) if ys else 9999
hbar = {y: np.average(g.H, weights=g.shots_against) for y, g in A.d[A.d.shots_against > 0].groupby('season_start')}
ahl_idx = {p: g for p, g in A.ahl.groupby('pid')}


def rk(Ys):
    rows = []
    t = A.d[A.d.shots_against > 0]
    for Y in Ys:
        for _, r in t[(t.season_start == Y) & (t.player_id.map(first) == Y)].iterrows():
            NA = DA = 0.0
            if r.player_id in ahl_idx:
                g = ahl_idx[r.player_id]
                g = g[(g.s >= Y - 3) & (g.s < Y)]
                w = [A.W[Y - s] * n for s, n in zip(g.s, g.sa)]
                NA = sum(w)
                DA = sum(a * b for a, b in zip(w, g.dev_a)) / NA if NA > 0 else 0
            rows.append(dict(pid=r.player_id, Y=Y, n=r.shots_against, sv=r.sv, lg1=A.LG[Y - 1], dH=r.H - hbar[Y - 1], NA=NA, DA=DA))
    return pd.DataFrame(rows)


dv, te = rk(range(2013, 2023)), rk([2023, 2024, 2025])
print('derive rookies', len(dv), 'test rookies', len(te), 'test shots', te.n.sum(), '300+', (te.n >= 300).sum(), 'with AHL', (te.NA > 0).sum())
rm = A.rmse
P = lambda f, mu: f.lg1 + mu
print('R0 test %.5f derive %.5f' % (rm(te.sv, P(te, 0), te.n), rm(dv.sv, P(dv, 0), dv.n)))
aR = np.round(np.arange(-0.02, 0.00501, 0.0005), 4)
a0 = min(aR, key=lambda a: rm(dv.sv, P(dv, a), dv.n))
print('R-level aR', a0, 'test %.5f' % rm(te.sv, P(te, a0), te.n))
bs = np.round(np.arange(-0.003, 0.00301, 0.0001), 4)
best = min(((rm(dv.sv, P(dv, a + b * dv.dH), dv.n), a, b) for a in aR for b in bs))
print('R1', best[1:], 'test %.5f' % rm(te.sv, P(te, best[1] + best[2] * te.dH), te.n))
b1, a1 = best[2], best[1]
A_ = np.round(np.arange(-0.01, 0.00501, 0.0005), 4)
T = np.round(np.arange(0, 1.001, 0.05), 2)
best = (9,)
for a in aR:
    for aa in A_:
        for t in T:
            for K in [0, 500, 1000, 2500, 5000, 10000, 20000, 50000]:
                mu = a + np.where(dv.NA > 0, aa + t * dv.DA * dv.NA / (dv.NA + K), 0)
                e = rm(dv.sv, P(dv, mu), dv.n)
                if e < best[0]:
                    best = (e, a, aa, t, K)
e, a, aa, t, K = best
mu = a + np.where(te.NA > 0, aa + t * te.DA * te.NA / (te.NA + K), 0)
print('R3', best[1:], 'derive %.5f' % e, 'test %.5f' % rm(te.sv, P(te, mu), te.n))
te['p0'] = P(te, 0)
te['pL'] = P(te, a0)
te['p1'] = P(te, a1 + b1 * te.dH)
te['p3'] = P(te, mu)
for k in ('p1', 'p3'):
    per = [rm(s.sv, s[k], s.n) / rm(s.sv, s.pL, s.n) - 1 for _, s in te.groupby('Y')]
    print(k, 'vs R-level %.2f%%' % (100 * (rm(te.sv, te[k], te.n) / rm(te.sv, te.pL, te.n) - 1)), 'per season', np.round(100 * np.array(per), 2))
print('R-level vs R0 %.2f%%' % (100 * (rm(te.sv, te.pL, te.n) / rm(te.sv, te.p0, te.n) - 1)))
