#!/usr/bin/env python3
"""Blind audit: independent re-implementation of L2/L3 (own wiring, own on-ice tables from build_mine.py).
Imports only the allowed shared helpers (season_lib.pieces/tune_grid/wstats, run_study.build_frame/attach/m/age_curve/curve_mult,
run_points.load_all). Usage: audit_l2.py [--retune]"""
import json, os, sys
import numpy as np, pandas as pd

WT = 'nhl'
SS, PS = WT + '/rnd_season_improvements_20261205', WT + '/rnd_points_role_20261205'
STUDY_OUT = WT + '/rnd_linemates_points_20261205/out'
Z = '/tmp/audit_scratch'
sys.path[:0] = [SS, PS]
import season_lib as L
import run_study as RS
import run_points as RP

RETUNE = '--retune' in sys.argv
GR = ('F', 'D')
TUNE, TEST = [2018, 2019, 2020, 2021, 2022], [2023, 2024, 2025]
LAM = 0.75
PR = json.load(open(PS + '/out/params_age543.json'))
KR = {g: PR['R']['params'][g]['K'] for g in GR}
Cp = PR['C']['params']
pd.set_option('display.width', 220)

CORRUPT = int(os.environ.get('CORRUPT_FROM', 0))   # leakage test: scramble every season >= this year (features), projections for y=CORRUPT must not move
d, _, _ = RP.load_all()
Mi = pd.read_csv(Z + '/mine_player_season.csv')
xg = pd.read_csv(STUDY_OUT + '/onice_player_season.csv')[['season_start', 'player_id', 'xgf5']]


def scramble(df, keep):
    df = df.copy()
    rng = np.random.default_rng(1)
    m_ = (df['season_start'] >= CORRUPT).values
    for c in df.columns:
        if c in keep or c == 'season_start':
            continue
        v = df.loc[m_, c].values.copy()
        rng.shuffle(v)
        df.loc[m_, c] = v
    return df


if CORRUPT:
    d = scramble(d, {'player_id', 'name', 'grp', 'gp', 'age', 'pos'})
    Mi = scramble(Mi, {'player_id'})
    xg = scramble(xg, {'player_id'})   # xG model taken from study (checked: xG totals = season study xg_fit.json)
d = d.merge(Mi[['season_start', 'player_id', 'toi5', 'gp_sh', 'gf5', 'pts5', 'last_team']].rename(columns={'last_team': 'sh_last'}), on=['season_start', 'player_id'], how='left') \
     .merge(xg, on=['season_start', 'player_id'], how='left')
ds = d[d['season_start'] >= 2017].copy()
for c in ('toi5', 'gp_sh', 'gf5', 'pts5', 'xgf5'):
    ds[c] = ds[c].fillna(0.0)
ds['nf_pts'] = ds['points'] - ds['pts5']
ds['nf_toi'] = (ds['toi'] - ds['toi5']).clip(lower=0)
ds['oth_pts'] = ds['points'] - ds['pts5'] - ds['pp_points']
ds['oth_toi'] = (ds['toi'] - ds['toi5'] - ds['pp_toi'].fillna(0)).clip(lower=0)
lgr = ds.groupby('season_start')[['gf5', 'xgf5']].sum().pipe(lambda x: x['gf5'] / x['xgf5'])
for w in (0, 0.25, 0.5, 0.75, 1.0):
    ds[f'gfx{int(w * 100)}'] = (1 - w) * ds['gf5'] + w * ds['xgf5'] * ds['season_start'].map(lgr)

F = RS.build_frame(d)
F = F[F['y'].isin(TUNE + TEST)].reset_index(drop=True)
tg = d.set_index(['season_start', 'player_id'])
key = list(zip(F['y'], F['player_id']))
F['act_toi5'] = (tg['toi5'] / tg['gp_sh'].where(tg['gp_sh'] > 0)).reindex(key).values
F['open_team'] = tg['open_team'].reindex(key).values
pk = list(zip(F['y'] - 1, F['player_id']))
F['prev_last'] = tg['last_team'].reindex(pk).values
F['changer'] = F['open_team'] != F['prev_last']
F['sh_last_prev'] = tg['sh_last'].reindex(pk).values
ap = pd.read_csv(SS + '/out/all_projections.csv.gz', usecols=['y', 'player_id', 'base_points', 'toi_proj'])
F = F.merge(ap, on=['y', 'player_id'], how='left', validate='1:1')


def piece(src, tag, num, exp, w=(5, 4, 3), era=False):
    """wx, we, lg for each F row (own wiring around season_lib.pieces; rows with no history: wx=we=0, lg = league rate y-1)."""
    for y, g in F.groupby('y'):
        p = L.pieces(src, y, num, exp, w, era).reindex(g['player_id'].values)
        h = src[src['season_start'] == y - 1]
        lgl = {gg: h[h['grp'] == gg][num].sum() / h[h['grp'] == gg][exp].sum() for gg in GR}
        wx, we, lg = p['wx'].values.copy(), p['we'].values.copy(), p['lg'].values.copy()
        miss = np.isnan(lg)
        wx[miss] = 0
        we[miss] = 0
        lg[miss] = g['grp'].map(lgl).values[miss]
        F.loc[g.index, f'{tag}_wx'], F.loc[g.index, f'{tag}_we'], F.loc[g.index, f'{tag}_lg'] = wx, we, lg
        if 'age_t' not in F and False:
            pass
    return F


def mm(tag, K):
    return (F[f'{tag}_wx'].values + K * F[f'{tag}_lg'].values) / (F[f'{tag}_we'].values + K)


# ---- R, C, M (reference pieces from d; age_b weighted 5/4/3 by gp as the corrected run)
RS.attach(F, d, 'rp', 'points', exp='toi', era=True)
curves = {g: RS.age_curve(d, 'points', g) for g in GR}
F['agem'] = np.nan
for g in GR:
    s = (F['grp'] == g).values
    F.loc[s, 'agem'] = RS.curve_mult(F[s], curves[g], LAM)
F['M'] = F['base_points']
F['R'] = F['toi_proj'] * np.where(F['grp'] == 'F', RS.m(F, 'rp', KR['F']), RS.m(F, 'rp', KR['D'])) * F['agem']
RS.attach(F, d, 'ptC', 'pp_toi', exp='gp', weights=tuple(int(c) for c in Cp['pptoi']['W']), era=True)
RS.attach(F, d, 'ppr', 'pp_points', exp='pp_toi', era=True)
RS.attach(F, d, 'npp', 'nonpp_points', exp='nonpp_toi', era=True)
isF = (F['grp'] == 'F').values
F['pptoi_proj'] = np.where(isF, RS.m(F, 'ptC', Cp['pptoi']['K']['F']['Kpt']), RS.m(F, 'ptC', Cp['pptoi']['K']['D']['Kpt']))
F['pprate'] = np.where(isF, RS.m(F, 'ppr', Cp['rates']['F']['K2']), RS.m(F, 'ppr', Cp['rates']['D']['K2']))
F['C'] = ((F['toi_proj'] - F['pptoi_proj']).clip(lower=0) * np.where(isF, RS.m(F, 'npp', Cp['rates']['F']['K1']), RS.m(F, 'npp', Cp['rates']['D']['K1']))
          + F['pptoi_proj'] * F['pprate']) * F['agem']

# ---- linemate quality, own wiring
pairs = pd.read_csv(Z + '/mine_pairs.csv.gz')
if CORRUPT:
    pairs = pairs.assign(sec=np.where(pairs['season_start'] >= CORRUPT, pairs['sec'].sample(frac=1, random_state=3).values, pairs['sec']))
pairs2 = pd.concat([pairs.rename(columns={'p1': 'i', 'p2': 'j'}), pairs.rename(columns={'p2': 'i', 'p1': 'j'})[['season_start', 'team', 'i', 'j', 'sec']]], ignore_index=True)
grp_last = d.sort_values('season_start').groupby('player_id')['grp'].last()


def rel_for(s):
    """projected points/min for season s from seasons < s, x aging, / league rate (no history -> missing -> 1.0)."""
    P = L.pieces(d, s, 'points', 'toi', (5, 4, 3), era=True)
    P = P[P['we'] > 0]
    g = grp_last.reindex(P.index).values
    K = np.where(g == 'F', KR['F'], KR['D'])
    rate = (P['wx'].values + K * P['lg'].values) / (P['we'].values + K)
    am = np.ones(len(P))
    for gg in GR:
        s_ = g == gg
        am[s_] = RS.curve_mult(pd.DataFrame({'age_t': P['age_t'].values[s_], 'age_b': P['age_b'].values[s_]}), curves[gg], LAM)
    return pd.Series(rate / P['lg'].values * am, index=P.index)


REL = {s: rel_for(s) for s in range(2017, 2026)}


def lq(season, relmap, team_of=None):
    x = pairs2[pairs2['season_start'] == season].copy()
    if team_of is not None:
        x = x[x['team'].values == x['i'].map(team_of).values]
    x['sr'] = x['sec'] * x['j'].map(relmap).fillna(1.0)
    g = x.groupby('i')[['sr', 'sec']].sum()
    return g['sr'] / g['sec']


LQ_same = {s: lq(s, REL[s]) for s in range(2017, 2025)}
F['q_new'] = np.nan
F['q_hist'] = np.nan
for y, g in F.groupby('y'):
    team_of = dict(zip(g['player_id'], g['sh_last_prev']))
    F.loc[g.index, 'q_new'] = lq(y - 1, REL[y], team_of).reindex(g['player_id']).values
    num = np.zeros(len(g))
    den = np.zeros(len(g))
    for s, w in zip((y - 1, y - 2, y - 3), (5, 4, 3)):
        if s < 2017:
            continue
        q = LQ_same[s].reindex(g['player_id']).values
        t5 = tg['toi5'].reindex(list(zip([s] * len(g), g['player_id']))).values
        ok = ~np.isnan(q) & ~np.isnan(t5)
        num[ok] += w * t5[ok] * q[ok]
        den[ok] += w * t5[ok]
    F.loc[g.index, 'q_hist'] = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
F['qn1'] = F['q_new'].fillna(1.0)
QMODE = os.environ.get('QMODE', '')
if QMODE == 'team':     # placebo: roster-level quality (all teammates on his last y-1 team, weighted by their y-1 5v5 TOI, himself excluded)
    PT = pd.read_csv(Z + '/mine_player_team.csv')
    qt = []
    for r in F.itertuples():
        t = PT[(PT.season_start == r.y - 1) & (PT.team == r.sh_last_prev) & (PT.player_id != r.player_id)]
        rv = t['player_id'].map(REL[r.y]).fillna(1.0)
        qt.append((rv * t['toi5']).sum() / t['toi5'].sum() if t['toi5'].sum() > 0 else 1.0)
    F['qn1'] = qt
if QMODE == 'const':    # placebo: every player gets the mean q_new (pure level shift of the prior)
    F['qn1'] = F['q_new'].mean()
if QMODE == 'shuffle':  # placebo: q_new permuted among players of the same season and group
    rng_ = np.random.default_rng(5)
    for (y_, g_), ix in F.groupby(['y', 'grp']).groups.items():
        F.loc[ix, 'qn1'] = rng_.permutation(F.loc[ix, 'qn1'].values)
print('QMODE', QMODE or 'real', 'sd qn1', F['qn1'].std(), 'corr with q_new', np.corrcoef(F['qn1'], F['q_new'].fillna(1.0))[0, 1])
print('q_new missing', F['q_new'].isna().mean(), 'q_hist missing', F['q_hist'].isna().mean(), 'mean q_new', F['q_new'].mean())

# ---- on-ice pieces
for w in (0, 25, 50, 75, 100):
    piece(ds, f'g{w}', f'gfx{w}', 'toi5', era=True)
piece(ds, 't5', 'toi5', 'gp_sh', w=(3, 1, 0), era=False)
piece(ds, 'ip', 'pts5', 'gf5', era=False)
piece(ds, 'nf', 'nf_pts', 'nf_toi', era=True)
piece(ds, 'ot', 'oth_pts', 'oth_toi', era=True)


def gfproj(sl, p):
    t = f"g{int(round(p['omega'] * 100))}"
    prior = F[f'{t}_lg'].values[sl] * F['qn1'].values[sl] ** p['rho']
    return (F[f'{t}_wx'].values[sl] + p['Kg'] * prior) / (F[f'{t}_we'].values[sl] + p['Kg'])


def sub(tag, sl, K):
    return (F[f'{tag}_wx'].values[sl] + K * F[f'{tag}_lg'].values[sl]) / (F[f'{tag}_we'].values[sl] + K)


def mk(kind, sl, p, t5):
    toi = F['toi_proj'].values[sl]
    core = t5 * gfproj(sl, dict(p, rho=p.get('rho', 0.0))) * sub('ip', sl, p['Ki'])
    if kind == 'L2':
        rest = (toi - t5).clip(min=0) * sub('nf', sl, p['Kn'])
    else:
        pp = F['pptoi_proj'].values[sl]
        rest = pp * F['pprate'].values[sl] + (toi - t5 - pp).clip(min=0) * sub('ot', sl, p['Ko'])
    return (core + rest) * F['agem'].values[sl]


def tune_group(g, kind, grids, init, yrs=TUNE):
    sl = (F['grp'] == g).values
    tr = sl & F['y'].isin(yrs).values & F['act_points'].notna().values
    idx = np.where(tr)[0]
    t5g = F['toi5_proj'].values

    def fn(_, p):
        mask = np.zeros(len(F), bool)
        mask[idx] = True
        return mk(kind, mask, p, t5g[mask])
    # tune_grid wants (frame, act, w, fn, grids)
    p, r = L.tune_grid(F.iloc[idx], F['act_points'].values[idx], F['gp'].values[idx], fn, grids, init=init)
    return p


# toi5 projection: own tuning on actual 5v5 TOI/game
F['toi5_proj'] = np.nan
KT = list(range(0, 61, 5))
for g in GR:
    sl = (F['grp'] == g).values
    tr = np.where(sl & F['y'].isin(TUNE).values & F['act_toi5'].notna().values)[0]
    best = min(KT, key=lambda K: (F['gp'].values[tr] * (((F['t5_wx'].values[tr] + K * F['t5_lg'].values[tr]) / (F['t5_we'].values[tr] + K)) - F['act_toi5'].values[tr]) ** 2).sum())
    F.loc[sl, 'toi5_proj'] = mm('t5', best)[sl]
    print('toi5 K', g, best)

P0 = json.load(open(STUDY_OUT + '/params.json'))
if RETUNE:
    OM, KG, RH, KI, KN = [0, .25, .5, .75, 1.0], list(range(0, 20001, 250)), [round(.1 * i, 1) for i in range(16)], list(range(0, 301, 5)), list(range(0, 8001, 100))
    par = {'L2': {}, 'L3': {}}
    for g in GR:
        par['L2'][g] = tune_group(g, 'L2', {'omega': OM, 'Kg': KG, 'rho': RH, 'Ki': KI, 'Kn': KN}, {'omega': .5, 'Kg': 3000, 'rho': 0.0, 'Ki': 50, 'Kn': 1000})
        par['L3'][g] = tune_group(g, 'L3', {'omega': OM, 'Kg': KG, 'rho': RH, 'Ki': KI, 'Ko': KN}, {'omega': .5, 'Kg': 3000, 'rho': 0.0, 'Ki': 50, 'Ko': 1000})
        par.setdefault('L2_0', {})[g] = tune_group(g, 'L2', {'omega': OM, 'Kg': KG, 'Ki': KI, 'Kn': KN}, {'omega': .5, 'Kg': 3000, 'Ki': 50, 'Kn': 1000})
    print('re-tuned', json.dumps(par))
    print('study   ', json.dumps({k: P0[k] for k in par}))
else:
    par = {k: P0[k] for k in ('L2', 'L2_0', 'L3')}

for nm, kind in (('L2', 'L2'), ('L2_0', 'L2'), ('L3', 'L3')):
    F[nm] = np.nan
    for g in GR:
        sl = (F['grp'] == g).values
        F.loc[sl, nm] = mk(kind, sl, par[nm][g], F['toi5_proj'].values[sl])

# ---- grade
T = F[F['y'].isin(TEST)].copy()
tr_ = pd.read_csv(PS + '/out/test_rows_age543.csv')[['y', 'player_id', 'M', 'R', 'A', 'C']].rename(columns=lambda c: c if c in ('y', 'player_id') else c + '_pub')
T = T.merge(tr_, on=['y', 'player_id'], how='left')
print('test rows', len(T), 'max|M-pub|', (T.M - T.M_pub).abs().max(), 'max|R-pub|', (T.R - T.R_pub).abs().max(), 'max|C-pub|', (T.C - T.C_pub).abs().max())
st = pd.read_csv(STUDY_OUT + '/test_rows.csv')
Tm = T.merge(st[['y', 'player_id', 'L2', 'L3', 'L2_0', 'q_new', 'q_hist']], on=['y', 'player_id'], suffixes=('', '_study'))
for c in ('L2', 'L3', 'L2_0', 'q_new', 'q_hist'):
    dd = (Tm[c] - Tm[c + '_study']).abs()
    print(f'  mine vs study {c}: max abs diff {dd.max():.2e}, mean {dd.mean():.2e}')


def rm(h, c):
    e = (h[c] - h['act_points']).values
    w = h['gp'].values
    return np.sqrt((w * e ** 2).sum() / w.sum())


def boot(h, a, b, reps=2000, seed=7):
    rng = np.random.default_rng(seed)
    u, inv = np.unique(h['player_id'].values, return_inverse=True)
    w = h['gp'].values.astype(float)
    ea, eb = (h[a] - h['act_points']).values, (h[b] - h['act_points']).values
    per = np.vstack([np.bincount(inv, w * ea ** 2), np.bincount(inv, w * eb ** 2), np.bincount(inv, w)])
    f = lambda s: np.sqrt(s[0] / s[2]) / np.sqrt(s[1] / s[2]) - 1
    bs = [f(per[:, rng.integers(0, len(u), len(u))].sum(axis=1)) for _ in range(reps)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return f(per.sum(axis=1)), lo, hi


print('\nPOOLED RMSE', {c: round(rm(T, c), 4) for c in ('M', 'R', 'C', 'L2_0', 'L2', 'L3')})
for c in ('R', 'L2_0', 'L2', 'L3'):
    ps = ' / '.join(f"{100 * (rm(T[T.y == y], c) / rm(T[T.y == y], 'M') - 1):+.1f}" for y in TEST)
    print(f'{c} vs M {100 * (rm(T, c) / rm(T, "M") - 1):+.2f}%  by season {ps}')
for c, ref in (('L2', 'R'), ('L3', 'R'), ('L2', 'L2_0'), ('L3', 'L2'), ('L2_0', 'R'), ('L2', 'M'), ('L3', 'M')):
    for gn, h in (('All', T), ('F', T[T.grp == 'F']), ('D', T[T.grp == 'D']), ('changer', T[T.changer]), ('stayer', T[~T.changer])):
        r, lo, hi = boot(h, c, ref)
        ps = ' / '.join(f"{100 * (rm(h[h.y == y], c) / rm(h[h.y == y], ref) - 1):+.1f}" for y in TEST)
        print(f'  {gn:8s} {c} vs {ref}: {100 * r:+.2f}% [{100 * lo:+.2f}, {100 * hi:+.2f}]  ({ps})  n={len(h)}')
T[['y', 'player_id', 'name', 'grp', 'gp', 'changer', 'act_points', 'q_new', 'q_hist', 'M', 'R', 'C', 'L2_0', 'L2', 'L3']].to_csv(Z + f'/audit_test_rows{CORRUPT or ""}{QMODE}.csv', index=False)
F.to_pickle(Z + '/audit_F.pkl')
