"""Blind audit recompute. Own implementation from PREREG.md. Run: python a1_audit.py [partA|partB]"""
import json, gzip, glob, os, sys, itertools
import numpy as np
import pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)

HERE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(HERE, '..', 'inputs')
LAND = os.path.join(os.environ.get('LANDING_CACHE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'landing'), '')
CSV = os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv')
W = {1: 5, 2: 4, 3: 3}
K0 = 22400.0

raw = pd.read_csv(CSV)
d = raw[raw.season_start <= 2025].copy()
lg = d.groupby('season_start')[['saves', 'shots_against']].sum()
LG = (lg.saves / lg.shots_against).to_dict()
d['sv'] = d.saves / d.shots_against.where(d.shots_against > 0)
d['dev'] = d.sv - d.season_start.map(LG)

# own height/weight/AHL from raw landing json
hw = {}
ahl_rows = []
for f in glob.glob(LAND + '*.gz'):
    j = json.load(gzip.open(f))
    pid = j['playerId']
    hw[pid] = (j['heightInInches'], j['weightInPounds'])
    for r in j['seasonTotals']:
        if r['leagueAbbrev'] == 'AHL' and r['gameTypeId'] == 2 and r.get('shotsAgainst') and r.get('goalsAgainst') is not None:
            ahl_rows.append((pid, r['season'] // 10000, r['shotsAgainst'], r['goalsAgainst']))
ahl = pd.DataFrame(ahl_rows, columns=['pid', 's', 'sa', 'ga']).groupby(['pid', 's'], as_index=False).sum()
ahl = ahl[ahl.s >= 2010]
ahl['dev_a'] = (1 - ahl.ga / ahl.sa) - ahl.s.map(LG)
d['H'] = d.player_id.map(lambda p: hw[p][0])
d['Wt'] = d.player_id.map(lambda p: hw[p][1])


def boot_ci(stat_fn, groups, n=2000, seed=7):
    """groups: dict goalie-> index array. stat_fn(list of index arrays concatenated)."""
    rng = np.random.default_rng(seed)
    keys = list(groups)
    out = []
    for _ in range(n):
        pick = rng.integers(0, len(keys), len(keys))
        out.append(stat_fn(np.concatenate([groups[keys[k]] for k in pick])))
    return np.percentile(out, [2.5, 97.5])


def partA():
    b = pd.read_csv(os.path.join(INP, 'bios_by_season.csv'))
    print('== A(a) games-weighted, stats REST bios')
    for y in (1990, 1995, 2000, 2005, 2010, 2015, 2020, 2025):
        x = b[b.season_start == y]
        g = x.games_played
        print(y, len(x), 'meanH %.2f' % np.average(x.height, weights=g), 'meanW %.0f' % np.average(x.weight, weights=g),
              '<=72in(6\'0") %.1f%%' % (100 * g[x.height <= 72].sum() / g.sum()),
              '>=76in %.1f%%' % (100 * g[x.height >= 76].sum() / g.sum()))
    # goalie-count weighted, and ones with GP>0
    for y in (1990, 2025):
        x = b[b.season_start == y]
        print(y, 'unweighted mean H %.2f' % x.height.mean(), 'n gp>0', (x.games_played > 0).sum())
    print('total goalie-seasons', len(b), 'goalies', b.player_id.nunique())
    print('== shot-weighted from CSV')
    for y in (2010, 2025):
        x = d[(d.season_start == y) & (d.shots_against > 0)]
        w = x.shots_against
        print(y, len(x), 'meanH %.2f' % np.average(x.H, weights=w), '>=76 %.1f%%' % (100 * w[x.H >= 76].sum() / w.sum()),
              '<=74 %.1f%%' % (100 * w[x.H <= 74].sum() / w.sum()), '<=72 %.1f%%' % (100 * w[x.H <= 72].sum() / w.sum()))
        # games-weighted CSV
        g = x.gp
        print('   csv gp-weighted meanH %.2f >=76 %.1f%%' % (np.average(x.H, weights=g), 100 * g[x.H >= 76].sum() / g.sum()))
    # bios heights vs landing heights agreement
    bb = b.drop_duplicates('player_id').set_index('player_id').height
    m = [(p, bb[p], hw[p][0]) for p in hw if p in bb.index]
    print('bios vs landing height agreement', sum(a == c for _, a, c in m), '/', len(m))
    # restriction of range
    x = d[(d.season_start >= 2010) & (d.shots_against > 0)]
    print('goalie-seasons', len(x), 'goalies', x.player_id.nunique())
    print('shots share 73-78 in %.1f%%' % (100 * x.shots_against[(x.H >= 73) & (x.H <= 78)].sum() / x.shots_against.sum()))
    gl = x.drop_duplicates('player_id')
    print('goalie H mean %.2f sd %.2f; share 73-78 %.1f%%' % (gl.H.mean(), gl.H.std(), 100 * ((gl.H >= 73) & (gl.H <= 78)).mean()))
    # slope
    x = x.reset_index(drop=True)

    def slope(idx, col='H', xs=None):
        s = x.iloc[idx]
        w = s.shots_against.values
        X = s[col].values
        Y = s.dev.values
        xm = np.average(X, weights=w)
        ym = np.average(Y, weights=w)
        return np.sum(w * (X - xm) * (Y - ym)) / np.sum(w * (X - xm) ** 2)
    allidx = np.arange(len(x))
    grp = {p: np.array(v) for p, v in x.groupby('player_id').indices.items()}
    s0 = slope(allidx)
    ci = boot_ci(slope, grp)
    print('height slope per inch %.5f [%.5f, %.5f]' % (s0, *ci))
    # low-history subgroup slope
    prior = []
    for _, r in x.iterrows():
        p = d[(d.player_id == r.player_id) & (d.season_start >= r.season_start - 3) & (d.season_start < r.season_start)].shots_against.sum()
        prior.append(p)
    x['prior'] = prior
    low = np.where(x.prior < 2000)[0]
    est = np.where(x.prior >= 2000)[0]
    for nm, ix in (('low', low), ('est', est)):
        sub = {p: np.intersect1d(v, ix) for p, v in grp.items()}
        sub = {p: v for p, v in sub.items() if len(v)}
        print(nm, len(ix), len(sub), 'slope %.5f' % slope(ix), 'CI [%.5f, %.5f]' % tuple(boot_ci(slope, sub, 1000)))
    ix = np.where(x.shots_against >= 1000)[0]
    print('1000+ shots', len(ix), 'slope %.5f' % slope(ix))


def build(Y_list):
    """graded rows with sufficient stats (own implementation)."""
    rows = []
    hbar = {}
    for y in range(2009, 2026):
        s = d[(d.season_start == y) & (d.shots_against > 0)]
        if len(s):
            hbar[y] = np.average(s.H, weights=s.shots_against)
    ahl_idx = {p: g for p, g in ahl.groupby('pid')}
    for Y in Y_list:
        tgt = d[(d.season_start == Y) & (d.shots_against > 0)]
        prev = set(d[(d.season_start == Y - 1) & (d.shots_against > 0)].player_id)
        for _, r in tgt[tgt.player_id.isin(prev)].iterrows():
            ps = d[(d.player_id == r.player_id) & (d.season_start >= Y - 3) & (d.season_start < Y) & (d.shots_against > 0)]
            wn = sum(W[Y - s] * n for s, n in zip(ps.season_start, ps.shots_against))
            wnd = sum(W[Y - s] * n * dv for s, n, dv in zip(ps.season_start, ps.shots_against, ps.dev))
            NA = DA = 0.0
            if r.player_id in ahl_idx:
                g = ahl_idx[r.player_id]
                g = g[(g.s >= Y - 3) & (g.s < Y)]
                wns = [W[Y - s] * n for s, n in zip(g.s, g.sa)]
                NA = sum(wns)
                DA = sum(a * b for a, b in zip(wns, g.dev_a)) / NA if NA > 0 else 0.0
            rows.append(dict(pid=r.player_id, Y=Y, n=r.shots_against, sv=r.sv, lg1=LG[Y - 1], wn=wn, wnd=wnd,
                             dH=r.H - hbar[Y - 1], H=r.H, Wt=r.Wt, NA=NA, DA=DA, prior3=ps.shots_against.sum()))
    f = pd.DataFrame(rows)
    return f


def rmse(y, p, w):
    return float(np.sqrt(np.sum(w * (y - p) ** 2) / np.sum(w)))


def proj(f, mu):
    return f.lg1 + (K0 * mu + f.wnd) / (f.wn + K0)


def mu_size(f, b, c=0.0, wfh=None):
    return b * f.dH + (c * f.wfh_d / 10 if c else 0.0)


def mu_ahl(f, a, t, KA):
    return np.where(f.NA > 0, a + t * f.DA * f.NA / (f.NA + KA), 0.0)


def partB():
    dv = build(range(2013, 2023))
    te = build([2023, 2024, 2025])
    print('derive rows', len(dv), 'test rows', len(te), 'test shots', te.n.sum(), 'low-hist test', (te.prior3 < 2000).sum(), 'derive low', (dv.prior3 < 2000).sum())
    # WfH
    gl = d.drop_duplicates('player_id') if False else None
    ids = sorted(hw)
    Hh = np.array([hw[p][0] for p in ids], float)
    Ww = np.array([hw[p][1] for p in ids], float)
    a1, a0 = np.polyfit(Hh, Ww, 1)
    print('WfH coef a0 %.2f a1 %.3f (n=%d)' % (a0, a1, len(ids)))
    for f in (dv, te):
        f['wfh'] = f.Wt - (a0 + a1 * f.H)
    # Wfhbar_{Y-1}
    wb = {}
    for y in range(2012, 2025):
        s = d[(d.season_start == y) & (d.shots_against > 0)]
        wb[y] = np.average(s.Wt - (a0 + a1 * s.H), weights=s.shots_against)
    for f in (dv, te):
        f['wfh_d'] = f.wfh - f.Y.map(lambda y: wb[y - 1])
    # baseline
    z = pd.Series(0.0, index=dv.index)
    print('Marcel derive %.5f' % rmse(dv.sv, proj(dv, 0.0), dv.n), 'test %.5f' % rmse(te.sv, proj(te, 0.0), te.n))
    res = {}
    # B1
    bs = np.round(np.arange(-0.0030, 0.00301, 0.0001), 4)
    e = [rmse(dv.sv, proj(dv, b * dv.dH), dv.n) for b in bs]
    b1 = bs[int(np.argmin(e))]
    print('B1 b', b1, 'derive %.5f' % min(e))
    # B2
    best = (9, 0, 0)
    cs = bs
    for b in bs:
        for c in cs:
            ee = rmse(dv.sv, proj(dv, b * dv.dH + c * dv.wfh_d / 10), dv.n)
            if ee < best[0]:
                best = (ee, b, c)
    print('B2 b,c', best[1], best[2], 'derive %.5f' % best[0])
    b2, c2 = best[1], best[2]
    # B3
    A = np.round(np.arange(-0.0100, 0.00501, 0.0005), 4)
    T = np.round(np.arange(0, 1.001, 0.05), 2)
    KAs = [0, 500, 1000, 2500, 5000, 10000, 20000, 50000]
    best = (9, 0, 0, 0)
    best0 = (9, 0)
    for a in A:
        for t in T:
            for KA in KAs:
                ee = rmse(dv.sv, proj(dv, mu_ahl(dv, a, t, KA)), dv.n)
                if ee < best[0]:
                    best = (ee, a, t, KA)
        ee = rmse(dv.sv, proj(dv, mu_ahl(dv, a, 0, 0)), dv.n)
        if ee < best0[0]:
            best0 = (ee, a)
    print('B3 a,t,KA', best[1:], 'derive %.5f' % best[0], ' t=0: a', best0[1], 'derive %.5f' % best0[0])
    a3, t3, K3 = best[1:]
    # B4 coordinate descent from B2 optimum + B3 optimum
    cur = dict(b=b2, c=c2, a=a3, t=t3, KA=K3)

    def ev(p):
        return rmse(dv.sv, proj(dv, p['b'] * dv.dH + p['c'] * dv.wfh_d / 10 + mu_ahl(dv, p['a'], p['t'], p['KA'])), dv.n)
    cur_e = ev(cur)
    for _ in range(2):
        for k, grid in (('b', bs), ('c', bs), ('a', A), ('t', T), ('KA', KAs)):
            for v in grid:
                p = dict(cur); p[k] = v
                ee = ev(p)
                if ee < cur_e - 1e-15:
                    cur, cur_e = p, ee
    print('B4 params', cur, 'derive %.5f' % cur_e)
    # test
    methods = {
        'Marcel': lambda f: 0.0 * f.n,
        'B1': lambda f: b1 * f.dH,
        'B2': lambda f: b2 * f.dH + c2 * f.wfh_d / 10,
        'B3': lambda f: pd.Series(mu_ahl(f, a3, t3, K3), index=f.index),
        'B3t0': lambda f: pd.Series(mu_ahl(f, best0[1], 0, 0), index=f.index),
        'B4': lambda f: cur['b'] * f.dH + cur['c'] * f.wfh_d / 10 + mu_ahl(f, cur['a'], cur['t'], cur['KA']),
    }
    te = te.copy()
    for k, fn in methods.items():
        te['p_' + k] = proj(te, fn(te))
    te['low'] = te.prior3 < 2000
    grp = {p: np.array(v) for p, v in te.groupby('pid').indices.items()}

    def bias_rm(y, p, w):
        e = y - p
        m = np.sum(w * e) / np.sum(w)
        return float(np.sqrt(np.sum(w * (e - m) ** 2) / np.sum(w))), m

    for nm, mask in (('FULL', np.ones(len(te), bool)), ('LOW', te.low.values), ('EST', ~te.low.values)):
        sub = te[mask]
        print('---', nm, len(sub), 'goalies', sub.pid.nunique(), 'shots', sub.n.sum())
        base = rmse(sub.sv, sub.p_Marcel, sub.n)
        print('Marcel %.5f bias-removed %.5f bias %.4f' % (base, *bias_rm(sub.sv, sub.p_Marcel, sub.n)))
        sg = {p: np.where(mask & (te.pid.values == p))[0] for p in grp}
        sg = {p: v for p, v in sg.items() if len(v)}
        for k in methods:
            if k == 'Marcel':
                continue
            def stat(ix, k=k):
                s = te.iloc[ix]
                return rmse(s.sv, s['p_' + k], s.n) / rmse(s.sv, s.p_Marcel, s.n) - 1
            r = rmse(sub.sv, sub['p_' + k], sub.n)
            lo, hi = boot_ci(stat, sg)
            br, bb = bias_rm(sub.sv, sub['p_' + k], sub.n)
            br0 = bias_rm(sub.sv, sub.p_Marcel, sub.n)[0]
            per = []
            for Y in (2023, 2024, 2025):
                ss = sub[sub.Y == Y]
                per.append('%.2f' % (100 * (rmse(ss.sv, ss['p_' + k], ss.n) / rmse(ss.sv, ss.p_Marcel, ss.n) - 1)))
            print('%-6s rmse %.5f chg %.2f%% [%.2f, %.2f] per-season %s bias %.4f bias-removed %.5f (%.2f%% vs Marcel bias-removed)' % (
                k, r, 100 * (r / base - 1), 100 * lo, 100 * hi, '/'.join(per), bb, br, 100 * (br / br0 - 1)))
    # bias removed via B3 etc: shift stats
    for k in ('B1', 'B3', 'B4'):
        sh = te['p_' + k] - te.p_Marcel
        print(k, 'mean shift %.5f (shot-weighted)' % np.average(sh, weights=te.n), 'share rows lowered', float((sh < -1e-9).mean()))
    print('league sv by season', {y: round(LG[y], 4) for y in range(2019, 2026)})
    te.to_pickle(os.path.join(SCRATCH, 'te.pkl'))
    dv.to_pickle(os.path.join(SCRATCH, 'dv.pkl'))


if __name__ == '__main__':
    {'partA': partA, 'partB': partB}[sys.argv[1]]()
