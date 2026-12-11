"""Audit: R1/R2 re-implementation with own xG; controls (bias-removed, centred, constant shift, re-levelled)."""
import os
import numpy as np, pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = os.path.join(SCRATCH, '')
S = pd.read_pickle(SCR + 'shots_xg.pkl')
close = S.stype.isin(['slap', 'snap']) & (S.dist <= 25) & ~S.tip & ~S.reb
S['refl'] = S.tip | S.reb | close
S['cls'] = S.refl
# per goalie-season, class: wg = xGA - GA (scaled xG on unblocked attempts), wn = SOG
def agg(S, extra_scale=None):
    S = S.copy()
    S['xa'] = S['xs'] if extra_scale is None else S['xs'] * extra_scale
    S['sogf'] = S.sog.astype(int)
    a = S.groupby(['season', 'goalie', 'refl']).agg(xa=('xa', 'sum'), ga=('goal', 'sum'), sog=('sogf', 'sum')).reset_index()
    a['g'] = a.xa - a.ga
    return a
d = pd.read_csv(os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv'))
g = d.groupby(['season_start', 'player_id'], as_index=False).agg(n=('shots_against', 'sum'), sv=('saves', 'sum'))
lg = g.groupby('season_start').apply(lambda x: x.sv.sum() / x.n.sum()); g['sp'] = g.sv / g.n; g = g[g.n > 0]
G = {(r.season_start, r.player_id): r for r in g.itertuples()}
def marcel(Y, pid, K=22400):
    num = den = 0.0
    for w, y in zip((5, 4, 3), (Y - 1, Y - 2, Y - 3)):
        r = G.get((y, pid))
        if r is not None: num += w * r.n * (r.sp - lg[y]); den += w * r.n
    return lg[Y - 1] + num / (den + K)
def build(a):
    A = {(r.season, r.goalie, r.refl): r for r in a.itertuples()}
    rows = []
    for Y in range(2018, 2026):
        for r in g[g.season_start == Y].itertuples():
            if (Y - 1, r.player_id) not in G: continue
            f = {}
            for cl in (True, False):
                wg = wn = 0.0
                for w, y in zip((5, 4, 3), (Y - 1, Y - 2, Y - 3)):
                    x = A.get((y, r.player_id, cl))
                    if x is not None and y >= 2017: wg += w * x.g; wn += w * x.sog
                f[cl] = (wg, wn)
            rows.append(dict(Y=Y, pid=r.player_id, n=r.n, sp=r.sp, m=marcel(Y, r.player_id), wgR=f[True][0], wnR=f[True][1], wgE=f[False][0], wnE=f[False][1]))
    return pd.DataFrame(rows)
def R2(F, b, K):
    with np.errstate(all='ignore'): return F.m + b * (F.wgR / (F.wnR + K)).fillna(0)
def R1(F, b, K):
    with np.errstate(all='ignore'):
        D = F.wgR / F.wnR - F.wgE / F.wnE; Ne = 4 / (1 / F.wnR + 1 / F.wnE); Dh = D * Ne / (Ne + K)
    return F.m + b * Dh.fillna(0)
def rm(F, p, w=None):
    return np.sqrt((F.n * (F.sp - p) ** 2).sum() / F.n.sum())
def evaluate(F, label, p):
    T = F[F.Y >= 2023]; pm = T.m; pp = p[T.index]
    r0, r1 = rm(T, pm), rm(T, pp)
    # bias removed
    def br(x):
        bb = (T.n * (T.sp - x)).sum() / T.n.sum(); return np.sqrt((T.n * (T.sp - x - bb) ** 2).sum() / T.n.sum())
    # centred within season
    def cen(x):
        o = x.copy()
        for y in (2023, 2024, 2025):
            m = T.Y == y; o[m] = x[m] - (T.n[m] * (x[m] - pm[m])).sum() / T.n[m].sum() * 1.0 + 0  # shift mean to Marcel mean
        return o
    r_cen = np.sqrt((T.n * (T.sp - cen(pp)) ** 2).sum() / T.n.sum())
    print(f'{label:28s} RMSE {r1:.5f} vs Marcel {r0:.5f} -> {100*(r1/r0-1):+.2f}%; bias-removed {br(pp):.5f} vs {br(pm):.5f} ({100*(br(pp)/br(pm)-1):+.2f}%); centred-in-season {100*(r_cen/r0-1):+.2f}%; mean shift {(pp-pm).mean():+.5f} sd {(pp-pm).std():.5f}')
    return T
if __name__ == '__main__':
    a = agg(S)
    F = build(a)
    print('rows', len(F), 'test rows', (F.Y >= 2023).sum(), 'shots', F[F.Y >= 2023].n.sum())
    # tune R2 and R1 on derive 2018-22 with study grid
    D = F[(F.Y <= 2022)]
    Ks = [0, 1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5]; bs = np.round(np.arange(-1, 1.01, .1), 1)
    for nm, fn in (('R1', R1), ('R2', R2)):
        best = min(((rm(D, fn(D, b, K)), b, K) for b in bs for K in Ks))
        print(nm, 'own tuned (derive 2018-22):', best, 'baseline derive', rm(D, D.m))
    print('study params')
    evaluate(F, 'R1 b-0.3 K100k', R1(F, -0.3, 1e5))
    evaluate(F, 'R2 b-0.8 K50k', R2(F, -0.8, 5e4))
    # same shift control: constant tuned on derive
    cs = np.arange(-0.01, 0.01, 0.0001)
    c = min(cs, key=lambda c: rm(D, D.m + c)); print('const shift tuned on derive', c)
    evaluate(F, 'constant shift', F.m + c)
    evaluate(F, 'constant -.0022 (study)', F.m - 0.0022)
    # sign check: bias in test: sp - m mean
    T = F[F.Y >= 2023]; print('test mean(sp-m) weighted', (T.n * (T.sp - T.m)).sum() / T.n.sum())
