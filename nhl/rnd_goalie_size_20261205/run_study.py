#!/usr/bin/env python3
"""run_study.py -- goalie height/weight (and AHL) as a better Marcel prior (PREREG.md).

    cd nhl/rnd_goalie_size_20261205
    ~/MLB2026_venv311/bin/python run_study.py --reproduce > out/reproduce.txt       # 12/5 Marcel only (asserts .01308)
    ~/MLB2026_venv311/bin/python run_study.py --derive-only > out/derive_only.txt   # Part A <= 2022-23, tune B/R; no test read
    ~/MLB2026_venv311/bin/python run_study.py > out/run_study.txt                   # the single test read + Part A through 2025-26

Inputs: ~/sql_practice/nhl/nhl_goalies.csv (CSV), inputs/goalie_bio.csv, inputs/goalie_league_seasons.csv,
inputs/bios_by_season.csv (fetch_landing.py), and for Part A goals saved above expected the 12/5 handedness study's
out/shots.pkl in the main checkout (read-only). Reuses the 12/5 goalie projection code (frame, proj_marcel, wrmse,
grades, bootstrap, verdict) unchanged.
"""
import argparse
import importlib.util
import itertools
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
_spec = importlib.util.spec_from_file_location(
    'goalie_projection_20261205', os.path.join(REPO, 'nhl', 'rnd_goalie_projection_20261205', 'run_study.py'))
gp = importlib.util.module_from_spec(_spec)          # the 12/5 goalie projection study's code, unchanged
_spec.loader.exec_module(gp)

CSV = os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv')
SHOTS = os.path.expanduser('~/projects/MLB2026/nhl/rnd_goalie_handedness_20261205/out/shots.pkl')   # main checkout, read-only
K0 = 22400.0
W = (5, 4, 3)
DERIVE = list(range(2013, 2023))
TEST = [2023, 2024, 2025]
LOW = 2000                                   # low-history: < 2,000 NHL shots in Y-3..Y-1
B_GRID = np.round(np.arange(-0.0030, 0.00301, 0.0001), 4)
C_GRID = np.round(np.arange(-0.0030, 0.00301, 0.0001), 4)
A_GRID = np.round(np.arange(-0.0100, 0.00501, 0.0005), 4)
T_GRID = np.round(np.arange(0, 1.0001, 0.05), 2)
KA_GRID = [0, 500, 1000, 2500, 5000, 10000, 20000, 50000]
AR_GRID = np.round(np.arange(-0.0200, 0.00501, 0.0005), 4)
NB, SEED = 2000, 7
pd.set_option('display.width', 220)


# ------------------------------------------------------------------------------------------------------- data
def load_csv():
    d = pd.read_csv(CSV)
    d = d[d['season_start'] <= 2025].copy()
    d['sv'] = d['saves'] / d['shots_against'].where(d['shots_against'] > 0)
    lg = d.groupby('season_start')[['saves', 'shots_against']].sum()
    lgsv = (lg['saves'] / lg['shots_against']).to_dict()
    d['dev'] = d['sv'] - d['season_start'].map(lgsv)
    d['age'] = np.nan                     # the 12/5 frame() carries age; Marcel does not use it
    return d, lgsv


def load_bio(d):
    b = pd.read_csv(os.path.join(HERE, 'inputs', 'goalie_bio.csv'))
    ids = set(d['player_id'])
    b = b[b['player_id'].isin(ids)].copy()
    miss = sorted(ids - set(b.loc[b['height_in'].notna() & b['weight_lb'].notna(), 'player_id']))
    assert not miss, f'goalies without height/weight: {miss}'
    a1, a0 = np.polyfit(b['height_in'], b['weight_lb'], 1)          # unweighted OLS, one row per goalie, no save %
    b['wfh'] = b['weight_lb'] - (a0 + a1 * b['height_in'])
    b['bmi'] = 703 * b['weight_lb'] / b['height_in'] ** 2
    return b, (a0, a1)


def load_leagues():
    L = pd.read_csv(os.path.join(HERE, 'inputs', 'goalie_league_seasons.csv'))
    L['season_start'] = (L['season'] // 10000).astype(int)
    return L


def ahl_table(L, lgsv, verbose=True):
    """AHL regular-season shots / GA per goalie-season; dev_A vs the same season's NHL league save % (PREREG Data)."""
    a = L[(L['league'] == 'AHL') & (L['game_type'] == 2)].copy()
    sa = a['shots_against'].astype(float)
    back = (a['goals_against'] / (1 - a['save_pct'])).where(a['save_pct'].notna() & a['goals_against'].notna()
                                                           & (a['save_pct'] < 1)).round()
    a['shots'] = sa.where(sa.notna(), back)
    a['how'] = np.where(sa.notna(), 'shotsAgainst', np.where(back.notna(), 'back-out', 'none'))
    win = a[(a['season_start'] >= 2007) & (a['season_start'] <= 2024)]
    rows = win.groupby('how').agg(rows=('gp', 'size'), gp=('gp', 'sum'))
    usable = rows.loc[rows.index != 'none', 'rows'].sum() / rows['rows'].sum()
    if verbose:
        print('AHL regular-season rows 2007-08..2024-25 by shots source:', rows.to_dict('index'))
        print(f'  usable share {usable:.1%} (PREREG: AHL candidates dropped if < 90%)')
    a = a[a['shots'].notna() & (a['shots'] > 0)]
    t = a.groupby(['player_id', 'season_start'])[['shots', 'goals_against']].sum().reset_index()
    t['sv_A'] = 1 - t['goals_against'] / t['shots']
    t['dev_A'] = t['sv_A'] - t['season_start'].map(lgsv)
    return t[t['dev_A'].notna()], usable >= 0.90


def nhl_prior_shots(L):
    """NHL regular-season shots against per goalie-season from api-web (covers seasons before the CSV)."""
    n = L[(L['league'] == 'NHL') & (L['game_type'] == 2)]
    return n.groupby(['player_id', 'season_start']).agg(nhl_shots=('shots_against', 'sum'), nhl_gp=('gp', 'sum'))


def add_cols(f, d, bio, ahl):
    """size (centered on last season's shot-weighted league mean), prior 3-season raw shots, AHL sums."""
    f = f.copy()
    hb = bio.set_index('player_id')
    f['H'] = f['player_id'].map(hb['height_in'])
    f['WfH'] = f['player_id'].map(hb['wfh'])
    f['Wt'] = f['player_id'].map(hb['weight_lb'])
    dd = d[d['shots_against'] > 0].copy()
    dd['H'] = dd['player_id'].map(hb['height_in'])
    dd['WfH'] = dd['player_id'].map(hb['wfh'])
    lvl = dd.groupby('season_start').apply(lambda x: pd.Series({
        'Hbar': np.average(x['H'], weights=x['shots_against']),
        'WfHbar': np.average(x['WfH'], weights=x['shots_against'])}), include_groups=False)
    f['hc'] = (f['H'] - f['season_start'].sub(1).map(lvl['Hbar'])).fillna(0.0)
    f['wc'] = ((f['WfH'] - f['season_start'].sub(1).map(lvl['WfHbar'])) / 10).fillna(0.0)
    sh = dd.set_index(['player_id', 'season_start'])['shots_against']
    f['prior3'] = [sum(sh.get((p, s - k), 0) for k in (1, 2, 3)) for p, s in zip(f['player_id'], f['season_start'])]
    av = ahl.set_index(['player_id', 'season_start'])
    NA, SA = [], []
    for p, s in zip(f['player_id'], f['season_start']):
        n = sd = 0.0
        for k, w in zip((1, 2, 3), W):
            if (p, s - k) in av.index:
                r = av.loc[(p, s - k)]
                n += w * r['shots']
                sd += w * r['shots'] * r['dev_A']
        NA.append(n)
        SA.append(sd)
    f['NA'] = NA
    f['DA'] = np.where(f['NA'] > 0, np.array(SA) / np.where(f['NA'] > 0, f['NA'], 1), 0.0)
    f['hasA'] = (f['NA'] > 0).astype(float)
    return f


# ------------------------------------------------------------------------------------------------ projections
def proj_prior(f, mu):
    return f['lg1'].values + (K0 * np.asarray(mu) + f['wnd'].values) / (f['wn'].values + K0)


def mu_size(f, b, c=0.0):
    return b * f['hc'].values + c * f['wc'].values


def mu_ahl(f, a, t, KA):
    NA = f['NA'].values
    shr = np.where(NA > 0, NA / (NA + KA) if KA > 0 else 1.0, 0.0)
    return f['hasA'].values * (a + t * f['DA'].values * shr)


def rmse(f, p):
    return gp.wrmse(f['sv'].values, np.asarray(p), f['shots_against'].values)


def tune_B(fd, ahl_ok):
    P = {}
    e0 = rmse(fd, gp.proj_marcel(fd, K0))
    P['Marcel'] = {'rmse': e0}
    best = min(((rmse(fd, proj_prior(fd, mu_size(fd, b))), b) for b in B_GRID))
    P['B1'] = {'rmse': best[0], 'b': best[1]}
    best = min(((rmse(fd, proj_prior(fd, mu_size(fd, b, c))), b, c) for b in B_GRID for c in C_GRID))
    P['B2'] = {'rmse': best[0], 'b': best[1], 'c': best[2]}
    if ahl_ok:
        best = min(((rmse(fd, proj_prior(fd, mu_ahl(fd, a, t, k))), a, t, k)
                    for a in A_GRID for t in T_GRID for k in KA_GRID))
        P['B3'] = {'rmse': best[0], 'a': best[1], 't': best[2], 'KA': best[3]}
        best = min(((rmse(fd, proj_prior(fd, mu_ahl(fd, a, 0.0, 0))), a) for a in A_GRID))
        P['B3 t=0'] = {'rmse': best[0], 'a': best[1], 't': 0.0, 'KA': 0}
        size = 'B1' if P['B1']['rmse'] <= P['B2']['rmse'] else 'B2'
        if P[size]['rmse'] < e0 and P['B3']['rmse'] < e0:
            p = {'b': P[size]['b'], 'c': P[size].get('c', 0.0), 'a': P['B3']['a'], 't': P['B3']['t'],
                 'KA': P['B3']['KA']}
            grids = {'b': B_GRID, 'a': A_GRID, 't': T_GRID, 'KA': KA_GRID}
            if size == 'B2':
                grids['c'] = C_GRID

            def e(q):
                return rmse(fd, proj_prior(fd, mu_size(fd, q['b'], q['c']) + mu_ahl(fd, q['a'], q['t'], q['KA'])))
            for _ in range(2):
                for k, g in grids.items():
                    p[k] = min(g, key=lambda v: e({**p, k: v}))
            P['B4'] = {'rmse': e(p), 'size': size, **p}
        else:
            P['B4'] = {'rmse': None, 'note': f'not built (size {size} {P[size]["rmse"]:.5f}, B3 {P["B3"]["rmse"]:.5f}, '
                                              f'Marcel {e0:.5f})'}
    return P


def predict_B(f, P, m):
    if m == 'Marcel':
        return np.asarray(gp.proj_marcel(f, K0), float)
    q = P[m]
    if m == 'B1':
        return proj_prior(f, mu_size(f, q['b']))
    if m == 'B2':
        return proj_prior(f, mu_size(f, q['b'], q['c']))
    if m in ('B3', 'B3 t=0'):
        return proj_prior(f, mu_ahl(f, q['a'], q['t'], q['KA']))
    if m == 'B4':
        return proj_prior(f, mu_size(f, q['b'], q['c']) + mu_ahl(f, q['a'], q['t'], q['KA']))
    raise ValueError(m)


# ------------------------------------------------------------------------------------------------- rookies
def rookie_frame(d, lgsv, targets, nhlp, bio, ahl):
    prev_gp = nhlp['nhl_gp'].reset_index()
    out = []
    for Y in targets:
        t = d[(d['season_start'] == Y) & (d['shots_against'] > 0)]
        before = set(prev_gp.loc[(prev_gp['season_start'] < Y) & (prev_gp['nhl_gp'] > 0), 'player_id'])
        before |= set(d.loc[(d['season_start'] < Y) & (d['shots_against'] > 0), 'player_id'])
        r = t[~t['player_id'].isin(before)][['player_id', 'name', 'season_start', 'shots_against', 'sv']].copy()
        r['lg1'] = lgsv[Y - 1]
        r['p_t'] = lgsv[Y]
        r['wnd'] = 0.0
        r['wn'] = 0.0
        out.append(r)
    f = pd.concat(out, ignore_index=True)
    return add_cols(f, d, bio, ahl)


def tune_R(fr, ahl_ok):
    P = {}
    P['R0'] = {'rmse': rmse(fr, fr['lg1'])}
    best = min(((rmse(fr, fr['lg1'] + a), a) for a in AR_GRID))
    P['R-level'] = {'rmse': best[0], 'aR': best[1]}
    best = min(((rmse(fr, fr['lg1'] + a + mu_size(fr, b)), a, b) for a in AR_GRID for b in B_GRID))
    P['R1'] = {'rmse': best[0], 'aR': best[1], 'b': best[2]}
    lg, hc, wc = fr['lg1'].values, fr['hc'].values, fr['wc'].values
    best = None
    for a in AR_GRID:
        for b in B_GRID:
            base = lg + a + b * hc
            for c in C_GRID:
                e = rmse(fr, base + c * wc)
                if best is None or e < best[0]:
                    best = (e, a, b, c)
    P['R2'] = {'rmse': best[0], 'aR': best[1], 'b': best[2], 'c': best[3]}
    if ahl_ok:
        best = None
        for k in KA_GRID:
            for t in T_GRID:
                m1 = mu_ahl(fr, 0.0, t, k)
                for aA in A_GRID:
                    m = m1 + aA * fr['hasA'].values
                    for a in AR_GRID:
                        e = rmse(fr, lg + a + m)
                        if best is None or e < best[0]:
                            best = (e, a, aA, t, k)
        P['R3'] = {'rmse': best[0], 'aR': best[1], 'a': best[2], 't': best[3], 'KA': best[4]}
    return P


def predict_R(f, P, m):
    q = P[m]
    if m == 'R0':
        return f['lg1'].values.astype(float)
    if m == 'R-level':
        return f['lg1'].values + q['aR']
    if m == 'R1':
        return f['lg1'].values + q['aR'] + mu_size(f, q['b'])
    if m == 'R2':
        return f['lg1'].values + q['aR'] + mu_size(f, q['b'], q['c'])
    if m == 'R3':
        return f['lg1'].values + q['aR'] + mu_ahl(f, q['a'], q['t'], q['KA'])
    raise ValueError(m)


def verdict_sub(f, pc, pb):
    """subgroup / rookie rule: goalie-bootstrap CI fully below 0 AND lower RMSE in >= 2 of 3 test seasons."""
    pooled = rmse(f, pc) / rmse(f, pb) - 1
    lo, hi = gp.bootstrap(f, pc, pb, B=NB, seed=SEED)
    by = []
    for Y in TEST:
        m = (f['season_start'] == Y).values
        by.append(rmse(f[m], np.asarray(pc)[m]) / rmse(f[m], np.asarray(pb)[m]) - 1 if m.any() else np.nan)
    ok = hi < 0 and sum(x < 0 for x in by) >= 2
    v = 'PASS' if ok else ('FAIL (worse or tied)' if pooled >= 0 else 'FAIL (no clear gain)')
    return pooled, lo, hi, by, v


# ------------------------------------------------------------------------------------------------- Part A
def boot_counts(G, B=NB, seed=SEED):
    rng = np.random.default_rng(seed)
    return rng.multinomial(G, np.full(G, 1 / G), size=B).astype(float)


def wslope(x, y, w):
    xm, ym = np.sum(w * x) / np.sum(w), np.sum(w * y) / np.sum(w)
    return np.sum(w * (x - xm) * (y - ym)) / np.sum(w * (x - xm) ** 2)


def boot_slope(gid, x, y, w, cnt):
    """goalie-cluster bootstrap of the weighted LS slope; cnt is B x G counts."""
    Wb = cnt[:, gid] * w                                   # B x R
    S = Wb.sum(1)
    xm = (Wb @ x) / S
    ym = (Wb @ y) / S
    sxy = (Wb @ (x * y)) / S - xm * ym
    sxx = (Wb @ (x * x)) / S - xm ** 2
    return sxy / sxx


def boot_two(gid, x1, x2, y, w, cnt):
    """bootstrap of the two-variable weighted LS (y ~ 1 + x1 + x2); returns B x 2 slopes."""
    X = np.column_stack([np.ones_like(x1), x1, x2])
    Wb = cnt[:, gid] * w
    XtWX = np.einsum('br,ri,rj->bij', Wb, X, X)
    XtWy = np.einsum('br,ri->bi', Wb, X * y[:, None])
    beta = np.linalg.solve(XtWX, XtWy[..., None])[..., 0]
    return beta[:, 1:]


def ci(v):
    return float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))


def part_a(d, lgsv, bio, coef, nhlp, bios, last):
    print(f'\n================ PART A (descriptive), seasons through {last} ================')
    hb = bio.set_index('player_id')
    s = d[(d['shots_against'] > 0) & (d['season_start'] <= last)].copy()
    s['H'] = s['player_id'].map(hb['height_in'])
    s['Wt'] = s['player_id'].map(hb['weight_lb'])
    s['WfH'] = s['player_id'].map(hb['wfh'])
    s['BMI'] = s['player_id'].map(hb['bmi'])
    s['w'] = s['shots_against'].astype(float)

    # A1 height by season
    print('\nA1. Goalie height by season (CSV goalies; listed height = one current/final listing per goalie)')
    rows = []
    for Y, x in s.groupby('season_start'):
        rows.append({'season': f'{Y}-{(Y + 1) % 100:02d}', 'goalies': x['player_id'].nunique(),
                     'shot_wtd_H': np.average(x['H'], weights=x['w']), 'goalie_mean_H': x['H'].mean(),
                     'share_shots_76plus': x.loc[x['H'] >= 76, 'w'].sum() / x['w'].sum(),
                     'share_shots_74orless': x.loc[x['H'] <= 74, 'w'].sum() / x['w'].sum(),
                     'shot_wtd_Wt': np.average(x['Wt'], weights=x['w']), 'shot_wtd_sd_H': np.sqrt(
                         np.average((x['H'] - np.average(x['H'], weights=x['w'])) ** 2, weights=x['w']))})
    a1 = pd.DataFrame(rows)
    print(a1.round(3).to_string(index=False))
    first, lastY = s['season_start'].min(), last
    g = sorted(set(s.loc[s.season_start.isin([first, lastY]), 'player_id']))
    gi = {p: i for i, p in enumerate(g)}
    cnt = boot_counts(len(g))

    def wmean_boot(Y):
        x = s[s.season_start == Y]
        idx = x['player_id'].map(gi).values
        Wb = cnt[:, idx] * x['w'].values
        return (Wb @ x['H'].values) / Wb.sum(1)
    diff = wmean_boot(lastY) - wmean_boot(first)
    pt = a1.iloc[-1]['shot_wtd_H'] - a1.iloc[0]['shot_wtd_H']
    print(f'  change {first}-{(first + 1) % 100:02d} -> {lastY}-{(lastY + 1) % 100:02d} in shot-weighted mean height: '
          f'{pt:+.2f} in, goalie-bootstrap 95% CI {ci(diff)[0]:+.2f} to {ci(diff)[1]:+.2f}')
    bb = bios[bios['season_start'] <= last]
    hist = bb[bb['games_played'] > 0].groupby('season_start').apply(lambda x: pd.Series({
        'goalies': len(x), 'games_wtd_H': np.average(x['height'], weights=x['games_played']),
        'games_wtd_Wt': np.average(x['weight'], weights=x['games_played']),
        'share_games_76plus': x.loc[x['height'] >= 76, 'games_played'].sum() / x['games_played'].sum(),
        'share_games_72orless': x.loc[x['height'] <= 72, 'games_played'].sum() / x['games_played'].sum()}),
        include_groups=False)
    print('\n  games-weighted listed height/weight by season (stats REST bios, regular season):')
    print(hist.round(2).to_string())

    # A2 spread
    print('\nA2. Spread / restriction of range')
    one = bio[bio['player_id'].isin(s['player_id'])]
    for col, lab in (('height_in', 'height (in)'), ('weight_lb', 'weight (lb)')):
        q = one[col].quantile([.05, .25, .5, .75, .95]).round(1).tolist()
        print(f'  {lab}: {len(one)} goalies, mean {one[col].mean():.2f}, sd {one[col].std():.2f}, p5/25/50/75/95 {q}, '
              f'min {one[col].min()}, max {one[col].max()}')
    tot = s.groupby('player_id')['w'].sum()
    inr = one['height_in'].between(73, 78)
    print(f'  share 73-78 in (6\'1"-6\'6"): {inr.mean():.1%} of goalies, '
          f'{tot[one.loc[inr, "player_id"]].sum() / tot.sum():.1%} of shots faced')
    print('  height distribution (goalies; share of shots):')
    hd = one.groupby('height_in')['player_id'].count()
    hs = s.groupby('H')['w'].sum() / s['w'].sum()
    print('   ' + ', '.join(f'{int(h)} in: {n} ({hs.get(h, 0):.1%})' for h, n in hd.items()))
    print(f'  weight-for-height: weight = {coef[0]:.1f} + {coef[1]:.2f} x height (lb per in), sd of WfH '
          f'{one["wfh"].std():.1f} lb; corr(height, weight) {one["height_in"].corr(one["weight_lb"]):.2f}')

    # A3 raw relation
    print('\nA3. Raw relation of size to save % vs league (goalie-seasons, weighted by shots against)')
    gids = sorted(s['player_id'].unique())
    gi = {p: i for i, p in enumerate(gids)}
    s['gid'] = s['player_id'].map(gi)
    cntA = boot_counts(len(gids))
    s['bin'] = pd.cut(s['H'], [0, 73, 74, 75, 76, 77, 99], labels=['<=73', '74', '75', '76', '77', '>=78'])
    brow = []
    for bn, x in s.groupby('bin', observed=True):
        Wb = cntA[:, x['gid'].values] * x['w'].values
        bt = (Wb @ x['dev'].values) / Wb.sum(1)
        lo, hi = ci(bt)
        brow.append({'height': bn, 'goalies': x['player_id'].nunique(), 'goalie_seasons': len(x),
                     'shots': int(x['w'].sum()), 'dev': np.average(x['dev'], weights=x['w']), 'lo': lo, 'hi': hi,
                     'save_pct_equiv': np.average(x['sv'], weights=x['w'])})
    print(pd.DataFrame(brow).round(4).to_string(index=False))
    sl = []

    def slope_line(lab, x, xcol, scale=1.0, ycol='dev', wcol='w'):
        xv = x[xcol].values / scale
        b = wslope(xv, x[ycol].values, x[wcol].values)
        bt = boot_slope(x['gid'].values, xv, x[ycol].values, x[wcol].values.astype(float), cntA)
        lo, hi = ci(bt)
        sl.append({'fit': lab, 'n': len(x), 'goalies': x['player_id'].nunique(), 'slope': b, 'lo': lo, 'hi': hi})
    slope_line('height, per inch (all)', s, 'H')
    slope_line('weight, per 10 lb (all)', s, 'Wt', 10)
    slope_line('weight-for-height, per 10 lb (all)', s, 'WfH', 10)
    slope_line('BMI, per unit (all)', s, 'BMI')
    big = s[s['w'] >= 1000]
    slope_line('height, per inch (1,000+ shot seasons)', big, 'H')
    pr = nhlp['nhl_shots'].reset_index()
    prs = pr.set_index(['player_id', 'season_start'])['nhl_shots']
    s['prior3'] = [sum(float(prs.get((p, y - k), 0) or 0) for k in (1, 2, 3))
                   for p, y in zip(s['player_id'], s['season_start'])]
    slope_line(f'height, per inch (low-history: < {LOW:,} prior-3 NHL shots)', s[s['prior3'] < LOW], 'H')
    slope_line(f'height, per inch (established: >= {LOW:,})', s[s['prior3'] >= LOW], 'H')
    xx = s
    bt2 = boot_two(xx['gid'].values, xx['H'].values, xx['WfH'].values / 10, xx['dev'].values, xx['w'].values, cntA)
    X = np.column_stack([np.ones(len(xx)), xx['H'], xx['WfH'] / 10])
    Wd = xx['w'].values
    beta = np.linalg.solve(X.T @ (X * Wd[:, None]), X.T @ (Wd * xx['dev'].values))
    sl.append({'fit': 'two-variable: height per inch', 'n': len(xx), 'goalies': xx['player_id'].nunique(),
               'slope': beta[1], 'lo': ci(bt2[:, 0])[0], 'hi': ci(bt2[:, 0])[1]})
    sl.append({'fit': '  ... + weight-for-height per 10 lb', 'n': len(xx), 'goalies': xx['player_id'].nunique(),
               'slope': beta[2], 'lo': ci(bt2[:, 1])[0], 'hi': ci(bt2[:, 1])[1]})
    # (iv) one row per goalie (1,000+ total shots in the window), unweighted
    pg = s.groupby('player_id').apply(lambda x: pd.Series({'dev': np.average(x['dev'], weights=x['w']),
                                                           'w': x['w'].sum(), 'H': x['H'].iloc[0]}),
                                      include_groups=False).reset_index()
    pg = pg[pg['w'] >= 1000].copy()
    pg['gid'] = np.arange(len(pg))
    cg = boot_counts(len(pg))
    b = wslope(pg['H'].values, pg['dev'].values, np.ones(len(pg)))
    bt = boot_slope(pg['gid'].values, pg['H'].values, pg['dev'].values, np.ones(len(pg)), cg)
    sl.append({'fit': 'height per inch, one row per goalie (1,000+ shots), unweighted', 'n': len(pg),
               'goalies': len(pg), 'slope': b, 'lo': ci(bt)[0], 'hi': ci(bt)[1]})
    # play-by-play goals saved above expected
    if os.path.exists(SHOTS):
        sh = pd.read_pickle(SHOTS)
        sh = sh[(sh['unb'] == 1) & sh['dist'].notna() & sh['goalie'].notna() & (sh['season_start'] <= last)
                & (sh['en'] == 0) & (sh['pen_shot'] == 0)].copy()
        sh['goalie'] = sh['goalie'].astype('int64')
        sh['is_sog'] = sh['type'].isin({'shot-on-goal', 'goal'}).astype(int)
        sc = sh.groupby('season_start').apply(lambda x: x['goal'].sum() / x['xg'].sum(), include_groups=False)
        sh['xs'] = sh['xg'] * sh['season_start'].map(sc)
        q = sh.groupby(['season_start', 'goalie']).agg(sog=('is_sog', 'sum'), ga=('goal', 'sum'),
                                                       xs=('xs', 'sum')).reset_index()
        q = q[q['sog'] > 0]
        q['g'] = (q['xs'] - q['ga']) / q['sog']
        q['H'] = q['goalie'].map(hb['height_in'])
        q = q[q['H'].notna()].rename(columns={'goalie': 'player_id'})
        q['gid'] = q['player_id'].map(gi)
        q = q[q['gid'].notna()].copy()
        q['gid'] = q['gid'].astype(int)
        q['w'] = q['sog'].astype(float)
        slope_line(f'height per inch on goals saved above expected per SOG ({q.season_start.min()}-'
                   f'{q.season_start.max()} pbp)', q, 'H', ycol='g')
        print(f'  pbp goalie-seasons {len(q)}; league GSAx per SOG is 0 by construction (season-scaled xG)')
    print(pd.DataFrame(sl).to_string(index=False, float_format=lambda v: f'{v:+.5f}'))
    print('  (slope units: save % points per unit; e.g. +0.00100 per inch = +.001 save % per inch)')

    # A4 stale weights
    print('\nA4. Listed weights')
    print(f'  multiples of 5: {(one["weight_lb"] % 5 == 0).mean():.1%}; multiples of 10: '
          f'{(one["weight_lb"] % 10 == 0).mean():.1%} (of {len(one)} goalies; ~20% / ~10% if uniform)')
    one = one.assign(dec=(pd.to_datetime(one['birth_date']).dt.year // 5 * 5))
    print('  mean listed height / weight by 5-year birth cohort:')
    print(one.groupby('dec').agg(goalies=('player_id', 'size'), height=('height_in', 'mean'),
                                 weight=('weight_lb', 'mean')).round(1).to_string())
    multi = bios.groupby('player_id')[['height', 'weight']].nunique()
    print(f'  stats REST bios: goalies with more than one listed height / weight across 1990-91..2025-26 seasons: '
          f'{int((multi.height > 1).sum())} / {int((multi.weight > 1).sum())} of {len(multi)}')
    return a1, pd.DataFrame(brow), pd.DataFrame(sl), hist


# ---------------------------------------------------------------------------------------------------- main
def show_B_derive(fd, P):
    print('\n  derive (targets 2013-14..2022-23) RMSE and tuned parameters:')
    low = (fd['prior3'] < LOW).values
    for m, q in P.items():
        if q.get('rmse') is None:
            print(f'   {m:8s} {q.get("note")}')
            continue
        p = predict_B(fd, P, m)
        print(f'   {m:8s} all {q["rmse"]:.5f} | low-history {rmse(fd[low], p[low]):.5f} | established '
              f'{rmse(fd[~low], p[~low]):.5f} | params ' +
              json.dumps({k: v for k, v in q.items() if k != 'rmse'}, default=str))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reproduce', action='store_true')
    ap.add_argument('--derive-only', action='store_true')
    a = ap.parse_args()
    d, lgsv = load_csv()
    if a.reproduce:
        fd = gp.frame(d, lgsv, DERIVE)
        e = gp.wrmse(fd['sv'], gp.proj_marcel(fd, K0), fd['shots_against'])
        ft = gp.frame(d, lgsv, TEST)
        et = gp.wrmse(ft['sv'], gp.proj_marcel(ft, K0), ft['shots_against'])
        print(f'reproduce 12/5 Marcel (K {K0:.0f}): derive 2013-22 RMSE {e:.5f} ({len(fd)} rows); TEST RMSE {et:.5f} '
              f'({len(ft)} rows, {int(ft.shots_against.sum())} shots)')
        assert round(et, 5) == 0.01308 and len(ft) == 246 and int(ft.shots_against.sum()) == 215538
        print('reproduced: matches the published .01308 on the same 246 goalie-seasons')
        return

    bio, coef = load_bio(d)
    L = load_leagues()
    ahl, ahl_ok = ahl_table(L, lgsv)
    nhlp = nhl_prior_shots(L)
    bios = pd.read_csv(os.path.join(HERE, 'inputs', 'bios_by_season.csv'))
    # landing NHL shots vs CSV (sanity, shot counts only)
    chk = d[d['shots_against'] > 0].merge(nhlp.reset_index(), on=['player_id', 'season_start'], how='left')
    print(f'landing NHL shots == CSV shots for {np.mean(chk.nhl_shots == chk.shots_against):.1%} of '
          f'{len(chk)} CSV goalie-seasons (within 2%: {np.mean(abs(chk.nhl_shots - chk.shots_against) <= 0.02 * chk.shots_against):.1%})')

    last = 2022 if a.derive_only else 2025
    part_a(d, lgsv, bio, coef, nhlp, bios, last)

    print('\n================ PART B (projection; Marcel prior) ================')
    fd = add_cols(gp.frame(d, lgsv, DERIVE), d, bio, ahl)
    print(f'derive rows {len(fd)} ({int(fd.shots_against.sum())} shots); low-history rows {(fd.prior3 < LOW).sum()} '
          f'({int(fd.loc[fd.prior3 < LOW, "shots_against"].sum())} shots); with recent AHL shots {(fd.NA > 0).sum()} '
          f'(of them low-history {((fd.NA > 0) & (fd.prior3 < LOW)).sum()})')
    P = tune_B(fd, ahl_ok)
    show_B_derive(fd, P)
    fr_d = rookie_frame(d, lgsv, DERIVE, nhlp, bio, ahl)
    print(f'\n  rookie derive rows {len(fr_d)} ({int(fr_d.shots_against.sum())} shots; with recent AHL shots '
          f'{(fr_d.NA > 0).sum()}; 300+ shots {(fr_d.shots_against >= 300).sum()})')
    R = tune_R(fr_d, ahl_ok)
    for m, q in R.items():
        print(f'   {m:8s} derive RMSE {q["rmse"]:.5f} | params ' +
              json.dumps({k: v for k, v in q.items() if k != 'rmse'}, default=str))
    json.dump({'B': P, 'R': R, 'wfh_coef': coef, 'ahl_ok': bool(ahl_ok)},
              open(os.path.join(HERE, 'out', 'params.json'), 'w'), indent=1, default=float)
    if a.derive_only:
        print('\n--derive-only: stopping before the test seasons.')
        return

    # ------------------------------------------------------------------ the single test read
    ft = add_cols(gp.frame(d, lgsv, TEST), d, bio, ahl)
    low = (ft['prior3'] < LOW).values
    print(f'\n== TEST 2023-24..2025-26: {len(ft)} goalie-seasons ({int(ft.shots_against.sum())} shots); low-history '
          f'{low.sum()} rows ({int(ft.shots_against[low].sum())} shots, {ft.player_id[low].nunique()} goalies); '
          f'established {(~low).sum()} ==')
    methods = ['Marcel', 'B1', 'B2'] + (['B3', 'B3 t=0'] if ahl_ok else []) + \
        (['B4'] if ahl_ok and P['B4'].get('rmse') is not None else [])
    PR = {m: predict_B(ft, P, m) for m in methods}
    groups = {'All': np.ones(len(ft), bool), 'Low-history': low, 'Established': ~low,
              '1000+ target shots': (ft['shots_against'] >= 1000).values}
    rows = []
    for m in methods:
        for gname, msk in groups.items():
            g = gp.grades(ft, PR[m], msk)
            g.update(method=m, group=gname)
            rows.append(g)
    tab = pd.DataFrame(rows)
    print(tab[['method', 'group', 'n', 'shots', 'MAE', 'RMSE', 'RMSE_nobias', 'bias', 'r', 'floor']]
          .round(5).to_string(index=False))
    tab.to_csv(os.path.join(HERE, 'out', 'test_grades.csv'), index=False)
    print('\n  per test season RMSE (All | Low-history):')
    ps = []
    for Y in TEST:
        for gname, msk in (('All', groups['All']), ('Low-history', low)):
            m = msk & (ft['season_start'] == Y).values
            ps.append({'season': Y, 'group': gname, 'n': int(m.sum()), 'shots': int(ft.shots_against[m].sum()),
                       **{k: rmse(ft[m], PR[k][m]) for k in methods}})
    print(pd.DataFrame(ps).round(5).to_string(index=False))
    print('\n  how far each candidate moves projections from Marcel (shot-weighted sd of the shift):')
    for k in methods[1:]:
        sh = PR[k] - PR['Marcel']
        w = ft['shots_against'].values
        print(f'   {k:7s} low-history {np.sqrt(np.average(sh[low] ** 2, weights=w[low])):.5f}, established '
              f'{np.sqrt(np.average(sh[~low] ** 2, weights=w[~low])):.5f}')

    print('\n  verdicts vs Marcel: pooled RMSE change [goalie-bootstrap 95% CI], by season 23-24 / 24-25 / 25-26')
    vrows = []
    for k in methods[1:]:
        pooled, lo, hi, by, v = gp.verdict(ft, PR[k], PR['Marcel'])
        if k == 'B3 t=0':
            v = 'reference (secondary)'
        vrows.append({'method': k, 'group': 'All', 'change': pooled, 'lo': lo, 'hi': hi,
                      'by_season': ' / '.join(f'{x:+.2%}' for x in by), 'verdict': v})
        fl = ft[low].reset_index(drop=True)
        pooled, lo, hi, by, v = verdict_sub(fl, PR[k][low], PR['Marcel'][low])
        if k == 'B3 t=0':
            v = 'reference (secondary)'
        vrows.append({'method': k, 'group': 'Low-history', 'change': pooled, 'lo': lo, 'hi': hi,
                      'by_season': ' / '.join(f'{x:+.2%}' for x in by), 'verdict': v})
        fe = ft[~low].reset_index(drop=True)
        pooled, lo, hi, by, _ = verdict_sub(fe, PR[k][~low], PR['Marcel'][~low])
        vrows.append({'method': k, 'group': 'Established', 'change': pooled, 'lo': lo, 'hi': hi,
                      'by_season': ' / '.join(f'{x:+.2%}' for x in by), 'verdict': 'reported (no rule)'})
    vt = pd.DataFrame(vrows)
    for r in vt.itertuples():
        print(f'   {r.method:7s} {r.group:12s} {r.change:+.2%} [{r.lo:+.2%}, {r.hi:+.2%}]  {r.by_season}  {r.verdict}')
    vt.to_csv(os.path.join(HERE, 'out', 'test_verdicts.csv'), index=False)
    for k in ('B1', 'B2'):
        lowv = vt[(vt.method == k) & (vt.group == 'Low-history')].iloc[0]
        allv = vt[(vt.method == k) & (vt.group == 'All')].iloc[0]
        print(f'  owner hypothesis via {k}: low-history {lowv.verdict}; full-set change {allv.change:+.2%} -> '
              f'{"SUPPORTED" if lowv.verdict == "PASS" and allv.change <= 0 else "not supported"}')
    ft.assign(**{f'p_{k}': v for k, v in PR.items()}).to_csv(os.path.join(HERE, 'out', 'test_rows.csv'), index=False)

    # ---------------------------------------------------------------------------- rookie set test
    fr = rookie_frame(d, lgsv, TEST, nhlp, bio, ahl)
    print(f'\n== ROOKIE SET TEST (separate set): {len(fr)} rookies ({int(fr.shots_against.sum())} shots); 300+ shots '
          f'{(fr.shots_against >= 300).sum()}; with recent AHL shots {(fr.NA > 0).sum()} ==')
    rm = list(R.keys())
    PRr = {m: predict_R(fr, R, m) for m in rm}
    rr = []
    for m in rm:
        for gname, msk in (('All', None), ('300+', fr['shots_against'] >= 300)):
            g = gp.grades(fr, PRr[m], msk)
            g.update(method=m, group=gname)
            rr.append(g)
    print(pd.DataFrame(rr)[['method', 'group', 'n', 'shots', 'MAE', 'RMSE', 'RMSE_nobias', 'bias', 'r', 'floor']]
          .round(5).to_string(index=False))
    print('  per season RMSE:')
    print(pd.DataFrame([{'season': Y, 'n': int((fr.season_start == Y).sum()),
                         **{m: rmse(fr[fr.season_start == Y], PRr[m][(fr.season_start == Y).values]) for m in rm}}
                        for Y in TEST]).round(5).to_string(index=False))
    rv = []
    pooled, lo, hi, by, _ = verdict_sub(fr, PRr['R-level'], PRr['R0'])
    rv.append({'method': 'R-level vs R0 (reference)', 'change': pooled, 'lo': lo, 'hi': hi,
               'by_season': ' / '.join(f'{x:+.2%}' for x in by), 'verdict': 'reference'})
    for m in [x for x in rm if x not in ('R0', 'R-level')]:
        pooled, lo, hi, by, v = verdict_sub(fr, PRr[m], PRr['R-level'])
        rv.append({'method': f'{m} vs R-level', 'change': pooled, 'lo': lo, 'hi': hi,
                   'by_season': ' / '.join(f'{x:+.2%}' for x in by), 'verdict': v})
        pooled, lo, hi, by, _ = verdict_sub(fr, PRr[m], PRr['R0'])
        rv.append({'method': f'{m} vs R0 (info)', 'change': pooled, 'lo': lo, 'hi': hi,
                   'by_season': ' / '.join(f'{x:+.2%}' for x in by), 'verdict': 'reported'})
    for r in rv:
        print(f"   {r['method']:26s} {r['change']:+.2%} [{r['lo']:+.2%}, {r['hi']:+.2%}]  {r['by_season']}  {r['verdict']}")
    pd.DataFrame(rv).to_csv(os.path.join(HERE, 'out', 'rookie_verdicts.csv'), index=False)
    fr.assign(**{f'p_{k}': v for k, v in PRr.items()}).to_csv(os.path.join(HERE, 'out', 'rookie_rows.csv'), index=False)


if __name__ == '__main__':
    main()
