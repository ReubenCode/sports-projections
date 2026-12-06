#!/usr/bin/env python3
"""run_study.py -- goalie save % projection study (PREREG.md). Baseline goalie Marcel + candidates a-d + combined,
tuned on 2013-14..2022-23 targets (c: 2020-21..2022-23), tested once on 2023-24..2025-26, then the Lightning 2026-27 view.

    cd nhl/rnd_goalie_projection_20261205
    python run_study.py --derive-only   # stops before any test season is graded
    python run_study.py > out/run_study.txt

Inputs: ~/sql_practice/nhl/nhl_goalies.csv (CSV, never the DuckDB file), inputs/goalie_birthdates.csv
(fetch_birthdates.py), out/goalie_game_pbp.csv (build_gsax.py). 2026-27 rows are read only in lightning_view().
"""
import argparse
import itertools
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'nhl', 'nhl_goalies.csv')
W = (5, 4, 3)
DERIVE = list(range(2013, 2023))          # target season_start 2013-14 .. 2022-23
DERIVE_C = [2020, 2021, 2022]             # candidate c: three prior seasons of play-by-play
TEST = [2023, 2024, 2025]
K_GRID = np.arange(0, 100001, 100)     # PREREG_ADDENDUM A2 (was 0..20,000)
KQ_GRID = [0, 250, 500, 1000, 2000, 4000, 8000, 16000, np.inf]
PHI_GRID = np.arange(0, 1.51, 0.25)
LAM_GRID = np.arange(0, 1.51, 0.25)
VASY_N = 486                               # Vasilevskiy's 2026-27 shots against in the CSV (empirical check split)


# ----------------------------------------------------------------------------------------------------------- data
def load():
    d = pd.read_csv(CSV)
    full = d.copy()
    d = d[d['season_start'] <= 2025].copy()
    d['sv'] = d['saves'] / d['shots_against'].where(d['shots_against'] > 0)
    lg = d.groupby('season_start')[['saves', 'shots_against']].sum()
    lgsv = (lg['saves'] / lg['shots_against']).to_dict()
    d['dev'] = d['sv'] - d['season_start'].map(lgsv)
    bd = pd.read_csv(os.path.join(HERE, 'inputs', 'goalie_birthdates.csv'))
    bd['birth'] = pd.to_datetime(bd['birth_date'])
    birth = bd.set_index('player_id')['birth'].to_dict()

    def age(pid, s):
        b = birth.get(pid)
        if b is None or pd.isna(b):
            return np.nan
        return (pd.Timestamp(year=s + 1, month=2, day=1) - b).days / 365.25
    d['age'] = [age(p, s) for p, s in zip(d['player_id'], d['season_start'])]
    pbp = pd.read_csv(os.path.join(HERE, 'out', 'goalie_game_pbp.csv'))
    return d, full, lgsv, age, pbp


def pbp_season(pbp):
    """goalie-season g (GSAx per SOG) and q (shot quality faced vs league), season-scaled xGA (league xGA = GA)."""
    ps = pbp.groupby(['season_start', 'goalie'])[['sog', 'ga', 'xga']].sum().reset_index()
    tot = ps.groupby('season_start')[['sog', 'ga', 'xga']].sum()
    scale = (tot['ga'] / tot['xga']).to_dict()
    lgr = (tot['ga'] / tot['sog']).to_dict()
    ps = ps[ps['sog'] > 0].copy()
    ps['xga_adj'] = ps['xga'] * ps['season_start'].map(scale)
    ps['g'] = (ps['xga_adj'] - ps['ga']) / ps['sog']
    ps['q'] = ps['season_start'].map(lgr) - ps['xga_adj'] / ps['sog']
    return ps.rename(columns={'goalie': 'player_id'}), scale


# ------------------------------------------------------------------------------------------------- projections
def frame(d, lgsv, targets, pg=None):
    """One row per graded goalie-season (shots against > 0 in target and target-1) with the sufficient statistics
    every method needs: S/Wn (5/4/3 x shots weighted dev), age pieces, last/career raw, and the pbp g/q sums."""
    out = []
    for Y in targets:
        tgt = d[(d['season_start'] == Y) & (d['shots_against'] > 0)]
        prev = set(d.loc[(d['season_start'] == Y - 1) & (d['shots_against'] > 0), 'player_id'])
        tgt = tgt[tgt['player_id'].isin(prev)]
        pr = d[(d['season_start'] >= Y - 3) & (d['season_start'] < Y) & (d['shots_against'] > 0)].copy()
        pr['w'] = [W[Y - 1 - s] for s in pr['season_start']]
        pr['wn'] = pr['w'] * pr['shots_against']
        pr['wnd'] = pr['wn'] * pr['dev']
        pr['wna'] = pr['wn'] * pr['age']
        pr['wn_a'] = np.where(pr['age'].notna(), pr['wn'], 0.0)
        agg = pr.groupby('player_id')[['wnd', 'wn', 'wna', 'wn_a']].sum()
        car = d[(d['season_start'] < Y) & (d['shots_against'] > 0)].groupby('player_id')[['saves', 'shots_against']].sum()
        last = d[d['season_start'] == Y - 1].set_index('player_id')['sv']
        r = tgt[['player_id', 'name', 'season_start', 'shots_against', 'sv', 'age']].copy()
        r = r.join(agg, on='player_id')
        r['career_sv'] = r['player_id'].map(car['saves'] / car['shots_against'])
        r['last_sv'] = r['player_id'].map(last)
        r['lg1'], r['lg2'], r['lg3'] = lgsv[Y - 1], lgsv[Y - 2], lgsv[Y - 3]
        r['p_t'] = lgsv[Y]                    # target-season league level (noise floor only, never a projection input)
        r['age_base'] = r['wna'] / r['wn_a'].where(r['wn_a'] > 0)
        if pg is not None:
            pp = pg[(pg['season_start'] >= Y - 3) & (pg['season_start'] < Y)].copy()
            pp['w'] = [W[Y - 1 - s] for s in pp['season_start']]
            pp['wn'] = pp['w'] * pp['sog']
            pp['wng'] = pp['wn'] * pp['g']
            pp['wnq'] = pp['wn'] * pp['q']
            a2 = pp.groupby('player_id')[['wng', 'wnq', 'wn']].sum().rename(columns={'wn': 'wn_p'})
            r = r.join(a2, on='player_id')
        out.append(r)
    f = pd.concat(out, ignore_index=True)
    return f.fillna({'wnd': 0.0, 'wn': 0.0, 'wng': 0.0, 'wnq': 0.0, 'wn_p': 0.0}) if pg is not None else \
        f.fillna({'wnd': 0.0, 'wn': 0.0})


def lg_level(f, phi=0.0):
    return f['lg1'] + phi * (f['lg1'] - f['lg3']) / 2


def age_shift(f, curve, lam):
    if curve is None or lam == 0:
        return 0.0
    ages, C = curve
    at = np.interp(f['age'].clip(ages[0], ages[-1]), ages, C)
    ab = np.interp(f['age_base'].clip(ages[0], ages[-1]), ages, C)
    s = lam * (at - ab)
    return np.where(f['age'].notna() & f['age_base'].notna(), s, 0.0)


def proj_marcel(f, K, phi=0.0, curve=None, lam=0.0):
    return lg_level(f, phi) + f['wnd'] / (f['wn'] + K) + age_shift(f, curve, lam)


def proj_sq(f, Kg, Kq, phi=0.0, curve=None, lam=0.0):
    gq = f['wng'] / (f['wn_p'] + Kg).where(f['wn_p'] + Kg > 0, 1)
    qq = 0.0 if np.isinf(Kq) else f['wnq'] / (f['wn_p'] + Kq).where(f['wn_p'] + Kq > 0, 1)
    return lg_level(f, phi) + gq + qq + age_shift(f, curve, lam)


def wrmse(y, p, w):
    return float(np.sqrt(np.sum(w * (y - p) ** 2) / np.sum(w)))


def tune_marcel(f, phi=0.0, curve=None, lam=0.0):
    errs = [wrmse(f['sv'], proj_marcel(f, K, phi, curve, lam), f['shots_against']) for K in K_GRID]
    i = int(np.argmin(errs))
    return float(K_GRID[i]), errs[i]


def tune_sq(f, phi=0.0, curve=None, lam=0.0):
    best = None
    for Kq in KQ_GRID:
        for Kg in K_GRID[::2]:
            e = wrmse(f['sv'], proj_sq(f, Kg, Kq, phi, curve, lam), f['shots_against'])
            if best is None or e < best[2]:
                best = (float(Kg), Kq, e)
    Kq = best[1]   # refine K_g on the full grid
    errs = [wrmse(f['sv'], proj_sq(f, Kg, Kq, phi, curve, lam), f['shots_against']) for Kg in K_GRID]
    i = int(np.argmin(errs))
    return float(K_GRID[i]), Kq, errs[i]


# --------------------------------------------------------------------------------------------- derived pieces
def signal_noise(d):
    out = {}
    s = d[(d['season_start'] <= 2022) & (d['shots_against'] > 0)].copy()
    s['p'] = s['sv'] - s['dev']
    for mn in (500, 1000):
        x = s[s['shots_against'] >= mn]
        noise = float(np.mean(x['p'] * (1 - x['p']) / x['shots_against']))
        vt = float(np.var(x['dev'], ddof=1)) - noise
        pq = float(np.mean(x['p'] * (1 - x['p'])))
        out[mn] = {'n': len(x), 'sd_obs': float(np.std(x['dev'], ddof=1)), 'sd_noise': noise ** 0.5,
                   'sd_true': vt ** 0.5 if vt > 0 else float('nan'), 'K': pq / vt if vt > 0 else float('inf')}
    a = s[['player_id', 'season_start', 'dev', 'sv', 'shots_against', 'p']]
    b = a.copy()
    b['season_start'] -= 1
    pr = a.merge(b, on=['player_id', 'season_start'], suffixes=('', '_n'))
    pr = pr[(pr['shots_against'] >= 1000) & (pr['shots_against_n'] >= 1000) & (pr['season_start'] + 1 <= 2022)]
    cov = float(np.cov(pr['dev'], pr['dev_n'])[0, 1])
    pq = float(np.mean(pr['p'] * (1 - pr['p'])))
    out['yty'] = {'pairs': len(pr), 'r_raw': float(np.corrcoef(pr['sv'], pr['sv_n'])[0, 1]),
                  'r_dev': float(np.corrcoef(pr['dev'], pr['dev_n'])[0, 1]),
                  'sd_persistent': cov ** 0.5 if cov > 0 else float('nan'), 'K_cov': pq / cov if cov > 0 else float('inf')}
    return out


def aging_curve(d):
    s = d[(d['shots_against'] >= 300) & d['age'].notna()][['player_id', 'season_start', 'dev', 'shots_against', 'age']]
    n = s.copy()
    n['season_start'] -= 1
    pr = s.merge(n, on=['player_id', 'season_start'], suffixes=('', '_n'))
    pr = pr[pr['season_start'] + 1 <= 2022]
    pr['h'] = 2 / (1 / pr['shots_against'] + 1 / pr['shots_against_n'])
    pr['a'] = np.floor(pr['age_n']).clip(21, 38).astype(int)
    pr['dd'] = pr['dev_n'] - pr['dev']
    g = pr.groupby('a').apply(lambda x: pd.Series({'d': np.sum(x['h'] * x['dd']) / np.sum(x['h']), 'H': x['h'].sum(),
                                                   'pairs': len(x)}), include_groups=False)
    g = g.reindex(range(21, 39)).fillna({'d': 0.0, 'H': 0.0, 'pairs': 0})
    sm = []
    for a in g.index:
        win = g.loc[max(21, a - 1):min(38, a + 1)]
        sm.append(np.sum(win['d'] * win['H']) / np.sum(win['H']) if win['H'].sum() > 0 else 0.0)
    g['d_s'] = sm
    g['C'] = np.concatenate([[0.0], np.cumsum(g['d_s'].values[1:])])
    return (g.index.values.astype(float), g['C'].values), g


# -------------------------------------------------------------------------------------------------- grading
def grades(f, p, mask=None):
    m = np.ones(len(f), bool) if mask is None else np.asarray(mask)
    y, p, w = f['sv'].values[m], np.asarray(p)[m], f['shots_against'].values[m]
    e = p - y
    bias = np.sum(w * e) / np.sum(w)
    mx, my = np.sum(w * p) / np.sum(w), np.sum(w * y) / np.sum(w)
    r = np.sum(w * (p - mx) * (y - my)) / np.sqrt(np.sum(w * (p - mx) ** 2) * np.sum(w * (y - my) ** 2))
    pt = f['p_t'].values[m]
    floor = np.sqrt(np.sum(pt * (1 - pt)) / np.sum(w))
    return {'n': int(m.sum()), 'shots': int(w.sum()), 'MAE': np.sum(w * np.abs(e)) / np.sum(w),
            'RMSE': np.sqrt(np.sum(w * e ** 2) / np.sum(w)), 'bias': bias,
            'RMSE_nobias': np.sqrt(np.sum(w * (e - bias) ** 2) / np.sum(w)), 'r': r, 'floor': floor}


def bootstrap(f, pa, pb, B=2000, seed=7):
    """goalie bootstrap of RMSE(pa) - RMSE(pb) (relative to RMSE(pb)), all of a goalie's rows move together."""
    w = f['shots_against'].values
    ea, eb = w * (f['sv'].values - np.asarray(pa)) ** 2, w * (f['sv'].values - np.asarray(pb)) ** 2
    gid, idx = np.unique(f['player_id'].values, return_inverse=True)
    A, Bs, Wg = (np.bincount(idx, weights=v, minlength=len(gid)) for v in (ea, eb, w))
    rng = np.random.default_rng(seed)
    cnt = rng.multinomial(len(gid), np.full(len(gid), 1 / len(gid)), size=B)
    ra, rb = np.sqrt(cnt @ A / (cnt @ Wg)), np.sqrt(cnt @ Bs / (cnt @ Wg))
    rel = (ra - rb) / rb
    return float(np.percentile(rel, 2.5)), float(np.percentile(rel, 97.5))


def verdict(f, p_c, p_b):
    pooled = (wrmse(f['sv'], p_c, f['shots_against']) / wrmse(f['sv'], p_b, f['shots_against']) - 1)
    lo, hi = bootstrap(f, p_c, p_b)
    by = []
    for Y in TEST:
        m = (f['season_start'] == Y).values
        by.append(wrmse(f['sv'][m], np.asarray(p_c)[m], f['shots_against'][m]) /
                  wrmse(f['sv'][m], np.asarray(p_b)[m], f['shots_against'][m]) - 1)
    ok = hi < 0 and max(by) <= 0.01
    v = 'PASS' if ok else ('FAIL (worse or tied)' if pooled >= 0 else 'FAIL (no clear gain)')
    return pooled, lo, hi, by, v


# --------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--derive-only', action='store_true')
    a = ap.parse_args()
    d, full, lgsv, agefn, pbp = load()
    pg, scale = pbp_season(pbp)
    print('league save % by season:', {k: round(v, 4) for k, v in lgsv.items()})
    print('xGA season scale (league GA / league xGA):', {k: round(v, 3) for k, v in scale.items()})
    print('goalies without a birth date:', int(d.drop_duplicates('player_id')['age'].isna().sum()))

    # ---- reference facts (derive-era data only)
    sn = signal_noise(d)
    print('\n== signal vs noise (goalie-seasons 2010-11..2022-23) ==')
    for k in (500, 1000):
        x = sn[k]
        print(f"  {k}+ shots: n {x['n']}, sd observed {x['sd_obs']:.4f}, sd luck {x['sd_noise']:.4f}, "
              f"sd true talent {x['sd_true']:.4f}  ->  K (signal = noise) {x['K']:.0f} shots")
    y = sn['yty']
    print(f"  year to year, 1,000+ shots both seasons: {y['pairs']} pairs, r raw save % {y['r_raw']:.3f}, r vs league "
          f"{y['r_dev']:.3f}; persistent sd {y['sd_persistent']:.4f} -> K_cov {y['K_cov']:.0f}")
    K_sn = round(sn[500]['K'] / 100) * 100          # raw single-season shots
    K_snw = 5 * K_sn                                  # PREREG_ADDENDUM A1: in the 5/4/3-weighted units of the formula

    curve, ctab = aging_curve(d)
    print('\n== goalie aging curve (delta method, pairs <= 2022-23, 300+ shots both) ==')
    print(ctab.round(4).to_string())

    # ---- derive
    fd = frame(d, lgsv, DERIVE)
    fdc = frame(d, lgsv, DERIVE_C, pg)
    K0, e0 = tune_marcel(fd)
    print(f'\n== derive (targets 2013-14..2022-23, {len(fd)} goalie-seasons) ==')
    print(f'  baseline Marcel: K {K0:.0f} weighted = {K0 / 5:.0f} last-season-equivalent shots, RMSE {e0:.5f}')
    ea = wrmse(fd['sv'], proj_marcel(fd, K_snw), fd['shots_against'])
    ea_lit = wrmse(fd['sv'], proj_marcel(fd, K_sn), fd['shots_against'])
    print(f'  a  signal-vs-noise K {K_sn} shots -> {K_snw} weighted: RMSE {ea:.5f}  '
          f'(as written, K {K_sn} weighted (unit error): {ea_lit:.5f})')
    best_b = min(((phi,) + tune_marcel(fd, phi=phi) for phi in PHI_GRID), key=lambda t: t[2])
    phi_b, Kb, eb = best_b
    print(f'  b  era trend: phi {phi_b}, K {Kb:.0f}, RMSE {eb:.5f}')
    best_d = min(((lam,) + tune_marcel(fd, curve=curve, lam=lam) for lam in LAM_GRID), key=lambda t: t[2])
    lam_d, Kd, ed = best_d
    print(f'  d  aging: lambda {lam_d}, K {Kd:.0f}, RMSE {ed:.5f}')
    K0c, e0c = tune_marcel(fdc)
    e0c_fixed = wrmse(fdc['sv'], proj_marcel(fdc, K0), fdc['shots_against'])
    Kg, Kq, ec = tune_sq(fdc)
    print(f'  c  shot quality (targets 2020-21..2022-23, {len(fdc)} goalie-seasons): K_g {Kg:.0f}, K_q {Kq}, '
          f'RMSE {ec:.5f}  | baseline there: K {K0:.0f} -> {e0c_fixed:.5f}; re-tuned K {K0c:.0f} -> {e0c:.5f}')
    for name, src in (('league avg', fd['lg1']), ('last season', fd['last_sv']), ('career', fd['career_sv'])):
        print(f'  reference {name}: RMSE {wrmse(fd["sv"], src, fd["shots_against"]):.5f}')

    inc = {'a': ea < e0, 'b': eb < e0, 'c': ec < e0c, 'd': ed < e0}
    print('  enters the combined model:', inc)
    phi_c = phi_b if inc['b'] else 0.0
    lam_c = lam_d if inc['d'] else 0.0
    if inc['c']:
        kg, kq = Kg, Kq
        for _ in range(2):
            kg = float(K_GRID[int(np.argmin([wrmse(fdc['sv'], proj_sq(fdc, k, kq, phi_c, curve, lam_c),
                                                     fdc['shots_against']) for k in K_GRID]))])
            kq = KQ_GRID[int(np.argmin([wrmse(fdc['sv'], proj_sq(fdc, kg, k, phi_c, curve, lam_c),
                                              fdc['shots_against']) for k in KQ_GRID]))]
        comb = ('sq', kg, kq)
        ecomb = wrmse(fdc['sv'], proj_sq(fdc, kg, kq, phi_c, curve, lam_c), fdc['shots_against'])
    else:
        kk = K_snw if inc['a'] else tune_marcel(fd, phi_c, curve, lam_c)[0]
        comb = ('marcel', kk, None)
        ecomb = wrmse(fd['sv'], proj_marcel(fd, kk, phi_c, curve, lam_c), fd['shots_against'])
    print(f'  combined: {comb}, phi {phi_c}, lambda {lam_c}, derive RMSE {ecomb:.5f}')
    params = {'K0': K0, 'K_sn': K_sn, 'K_snw': K_snw, 'phi_b': phi_b, 'Kb': Kb, 'lam_d': lam_d, 'Kd': Kd, 'Kg': Kg, 'Kq': Kq,
              'K0c': K0c, 'combined': comb, 'phi_c': phi_c, 'lam_c': lam_c, 'include': inc}
    json.dump(params, open(os.path.join(HERE, 'out', 'params.json'), 'w'), indent=1, default=str)

    def predict(f, which):
        if which == 'Marcel':
            return proj_marcel(f, K0)
        if which == 'a K_sn':
            return proj_marcel(f, K_snw)
        if which == 'a as written':
            return proj_marcel(f, K_sn)
        if which == 'b era trend':
            return proj_marcel(f, Kb, phi=phi_b)
        if which == 'c shot quality':
            return proj_sq(f, Kg, Kq)
        if which == 'd aging':
            return proj_marcel(f, Kd, curve=curve, lam=lam_d)
        if which == 'Combined':
            if comb[0] == 'sq':
                return proj_sq(f, comb[1], comb[2], phi_c, curve, lam_c)
            return proj_marcel(f, comb[1], phi_c, curve, lam_c)
        if which == 'league avg':
            return f['lg1']
        if which == 'last season':
            return f['last_sv']
        if which == 'career':
            return f['career_sv']
        raise ValueError(which)

    # K_in: true-talent spread around the preseason (Marcel) projection, derive goalie-seasons with 1,000+ shots
    big = fd['shots_against'] >= 1000
    res = (fd['sv'] - proj_marcel(fd, K0))[big]
    wb = fd['shots_against'][big]
    bias = np.sum(wb * res) / np.sum(wb)
    pt = fd['p_t'][big]
    vt = np.sum(wb * ((res - bias) ** 2 - pt * (1 - pt) / wb)) / np.sum(wb)
    K_in = float(np.mean(pt * (1 - pt)) / vt) if vt > 0 else float('inf')
    print(f'\n  K_in (talent spread around Marcel, derive, 1,000+ shots, n {int(big.sum())}): sd talent '
          f'{np.sqrt(max(vt, 0)):.4f} -> K_in {K_in:.0f} shots')
    params['K_in'] = K_in
    json.dump(params, open(os.path.join(HERE, 'out', 'params.json'), 'w'), indent=1, default=str)

    if a.derive_only:
        print('\n--derive-only: stopping before the test seasons.')
        return

    # ---- test (read once)
    ft = frame(d, lgsv, TEST, pg)
    print(f'\n== TEST 2023-24..2025-26: {len(ft)} goalie-seasons, {int(ft.shots_against.sum())} shots against ==')
    methods = ['Marcel', 'a K_sn', 'a as written', 'b era trend', 'c shot quality', 'd aging', 'Combined',
               'league avg', 'last season', 'career']
    P = {m: np.asarray(predict(ft, m), float) for m in methods}
    rows = []
    for m in methods:
        for lab, mask in (('All', None), ('1000+', ft['shots_against'] >= 1000)):
            g = grades(ft, P[m], mask)
            g.update(method=m, group=lab)
            rows.append(g)
    tab = pd.DataFrame(rows)
    base = tab[(tab.method == 'Marcel')].set_index('group')
    tab['reducible_removed_vs_Marcel'] = [
        (base.loc[r.group, 'RMSE'] ** 2 - r.RMSE ** 2) / (base.loc[r.group, 'RMSE'] ** 2 - r.floor ** 2)
        for r in tab.itertuples()]
    pd.set_option('display.width', 200)
    print(tab[['method', 'group', 'n', 'shots', 'MAE', 'RMSE', 'RMSE_nobias', 'bias', 'r', 'floor',
               'reducible_removed_vs_Marcel']].round(5).to_string(index=False))
    tab.to_csv(os.path.join(HERE, 'out', 'test_grades.csv'), index=False)

    print('\n  per test season, RMSE (All):')
    ps = []
    for Y in TEST:
        m = (ft['season_start'] == Y).values
        fy = ft[m]
        ps.append({'season': Y, 'n': int(m.sum()), 'floor': grades(fy, P['Marcel'][m])['floor'],
                   **{k: wrmse(fy['sv'], P[k][m], fy['shots_against']) for k in methods}})
    print(pd.DataFrame(ps).round(5).to_string(index=False))

    print('\n  verdicts vs Marcel (RMSE change, goalie bootstrap 95% CI, by season 23-24/24-25/25-26):')
    vrows = []
    for m in ['a K_sn', 'a as written', 'b era trend', 'c shot quality', 'd aging', 'Combined', 'league avg', 'last season', 'career']:
        pooled, lo, hi, by, v = verdict(ft, P[m], P['Marcel'])
        if m in ('league avg', 'last season', 'career'):
            v = 'reference'
        vrows.append({'method': m, 'change': pooled, 'lo': lo, 'hi': hi, 'by_season': ' / '.join(f'{x:+.2%}' for x in by),
                      'verdict': v})
        print(f'  {m:15s} {pooled:+.2%} [{lo:+.2%}, {hi:+.2%}]  {vrows[-1]["by_season"]}  {v}')
    pd.DataFrame(vrows).to_csv(os.path.join(HERE, 'out', 'test_verdicts.csv'), index=False)

    # correlation facts on the test seasons (owner's r)
    t2 = ft[(ft['shots_against'] >= 1000)]
    lastn = d.set_index(['player_id', 'season_start'])['shots_against']
    t2 = t2[[lastn.get((p, s - 1), 0) >= 1000 for p, s in zip(t2['player_id'], t2['season_start'])]]
    print(f"\n  test seasons, 1,000+ shots both years ({len(t2)} goalies): r(last season, this season) "
          f"{np.corrcoef(t2['last_sv'], t2['sv'])[0, 1]:.3f}; r(Marcel, this season) "
          f"{np.corrcoef(proj_marcel(t2, K0), t2['sv'])[0, 1]:.3f}")
    ft.assign(**{f'p_{k}': v for k, v in P.items()}).to_csv(os.path.join(HERE, 'out', 'test_rows.csv'), index=False)

    empirical_split(d, lgsv, pbp, K0, K_in)
    lightning_view(full, d, lgsv, agefn, pbp, pg, K0, K_in, comb, phi_c, curve, lam_c, vrows)


# ------------------------------------------------------------------------------------- empirical in-season check
def empirical_split(d, lgsv, pbp, K0, K_in):
    print(f'\n== empirical check of K_in: split each 1,000+ SOG goalie-season at {VASY_N} SOG (play-by-play) ==')
    rows = []
    for Y in range(2017, 2026):
        f = frame(d, lgsv, [Y])
        pre = dict(zip(f['player_id'], proj_marcel(f, K0) - f['lg1']))   # preseason dev
        g = pbp[pbp['season_start'] == Y].sort_values(['game_date', 'game_id'])
        for pid, x in g.groupby('goalie'):
            if x['sog'].sum() < 1000 or pid not in pre:
                continue
            cs = x['sog'].cumsum().values
            k = int(np.argmax(cs >= VASY_N))
            st, rest = x.iloc[:k + 1], x.iloc[k + 1:]
            date = st['game_date'].iloc[-1]
            lgs = g[g['game_date'] <= date]
            lg_sofar = 1 - lgs['ga'].sum() / lgs['sog'].sum()
            n = st['sog'].sum()
            rows.append({'season': Y, 'player_id': pid, 'n_start': n, 'sv_start': 1 - st['ga'].sum() / n,
                         'lg_sofar': lg_sofar, 'pre_dev': pre[pid], 'lg_prev': lgsv[Y - 1],
                         'n_rest': rest['sog'].sum(), 'sv_rest': 1 - rest['ga'].sum() / rest['sog'].sum()})
    e = pd.DataFrame(rows)
    e['dev_start'] = e['sv_start'] - e['lg_sofar']
    ks = [0, 250, 500, 1000, 1500, 2000, 3000, 4000, 6000, 8000, 12000, 20000, np.inf]
    for lab, m in (('2017-18..2022-23', e['season'] <= 2022), ('2023-24..2025-26', e['season'] >= 2023)):
        x = e[m]
        w = x['n_rest']
        out = {'preseason Marcel (last season level)': wrmse(x['sv_rest'], x['lg_prev'] + x['pre_dev'], w),
               'preseason dev on league-so-far level': wrmse(x['sv_rest'], x['lg_sofar'] + x['pre_dev'], w),
               f'blend K_in {K_in:.0f}': wrmse(x['sv_rest'], x['lg_sofar'] + (K_in * x['pre_dev'] + x['n_start'] *
                                                                               x['dev_start']) / (K_in + x['n_start']), w),
               'start only (raw)': wrmse(x['sv_rest'], x['sv_start'], w)}
        print(f'  {lab}: {len(x)} goalie-seasons, rest-of-season shots {int(w.sum())}')
        for k2, v in out.items():
            print(f'    {k2:42s} RMSE {v:.5f}')
        grid = {k: wrmse(x['sv_rest'], x['lg_sofar'] + (0 if np.isinf(k) else
                         (k * x['pre_dev'] + x['n_start'] * x['dev_start']) / (k + x['n_start']))
                         + (x['pre_dev'] if np.isinf(k) else 0), w) for k in ks}
        print('    blend RMSE by K: ' + ', '.join(f'{k}: {v:.5f}' for k, v in grid.items()))
    e.to_csv(os.path.join(HERE, 'out', 'empirical_split.csv'), index=False)


# ---------------------------------------------------------------------------------------- Lightning 2026-27 view
def lightning_view(full, d, lgsv, agefn, pbp, pg, K0, K_in, comb, phi_c, curve, lam_c, vrows):
    print('\n== Lightning 2026-27 view (first read of 2026-27 data) ==')
    cur = full[full['season_start'] == 2026].copy()
    lg26 = cur['saves'].sum() / cur['shots_against'].sum()
    print(f'  2026-27 league save % so far: {lg26:.4f} ({int(cur.shots_against.sum())} shots); 2025-26 {lgsv[2025]:.4f}')
    tb = cur[cur['teams'].str.contains('TBL')]
    combined_passed = [v for v in vrows if v['method'] == 'Combined'][0]['verdict'] == 'PASS'
    # projection frame for target 2026 (priors 2023-25); target columns are placeholders, filled from 2026 rows below
    d26 = pd.concat([d, cur.assign(sv=cur['saves'] / cur['shots_against'], dev=np.nan, age=[
        agefn(p, 2026) for p in cur['player_id']])], ignore_index=True)
    lgsv2 = dict(lgsv)
    lgsv2[2026] = lg26
    f = frame(d26, lgsv2, [2026], pg)
    f = f[f['player_id'].isin(tb['player_id'])]
    pg26, _ = pbp_season(pbp[pbp['season_start'] == 2026])
    for r in f.itertuples():
        pre_m = r.lg1 + r.wnd / (r.wn + K0)
        if combined_passed and comb[0] == 'sq':
            pre_c = float(proj_sq(f[f.player_id == r.player_id], comb[1], comb[2], phi_c, curve, lam_c).iloc[0])
        elif combined_passed:
            pre_c = float(proj_marcel(f[f.player_id == r.player_id], comb[1], phi_c, curve, lam_c).iloc[0])
        else:
            pre_c = pre_m
        pre_dev = pre_c - r.lg1
        n = r.shots_against
        sv = r.sv
        dev_now = sv - lg26
        luck = np.sqrt(lg26 * (1 - lg26) / n)
        trust = n / (K_in + n)
        post_dev = (K_in * pre_dev + n * dev_now) / (K_in + n)
        rest = lg26 + post_dev
        sd_talent = np.sqrt(lg26 * (1 - lg26) / (K_in + n))
        sd_1000 = np.sqrt(rest * (1 - rest) / 1000)
        lo, hi = rest - 1.2816 * np.hypot(sd_1000, sd_talent), rest + 1.2816 * np.hypot(sd_1000, sd_talent)
        hist = d[d['player_id'] == r.player_id][['season', 'shots_against', 'sv', 'dev']]
        print(f'\n  {r.name} (age {r.age:.1f}), 2026-27: {n} shots, save % {sv:.4f} ({dev_now:+.4f} vs league so far)')
        print('    history: ' + '; '.join(f'{h.season} {h.shots_against} sh {h.sv:.4f} ({h.dev:+.4f})'
                                         for h in hist.itertuples()))
        print(f'    preseason projection: Marcel {pre_m:.4f} (dev {pre_m - r.lg1:+.4f} on 2025-26 level {r.lg1:.4f})'
              + ('' if pre_c == pre_m else f'; combined {pre_c:.4f}') + f'; used dev {pre_dev:+.4f}')
        print(f'    luck sd at {n} shots: {luck:.4f}; start vs projection: {dev_now - pre_dev:+.4f} = '
              f'{(dev_now - pre_dev) / luck:+.2f} sd')
        print(f'    share of the gap to believe n/(K_in+n) = {n}/({K_in:.0f}+{n}) = {trust:.1%}')
        print(f'    rest-of-season true save % estimate: {rest:.4f} (dev {post_dev:+.4f} on the 2026-27 level '
              f'{lg26:.4f}); talent sd {sd_talent:.4f}')
        print(f'    80% range for his save % over the next 1,000 shots: {lo:.4f} - {hi:.4f} '
              f'(luck alone +/-{1.2816 * sd_1000:.4f})')
        x = pg26[pg26['player_id'] == r.player_id]
        if len(x):
            x = x.iloc[0]
            print(f'    play-by-play so far (partial: {pbp[pbp.season_start == 2026].game_id.nunique()} cached games): '
                  f'{int(x.sog)} SOG, GA {int(x.ga)}, xGA {x.xga_adj:.1f} -> GSAx {x.xga_adj - x.ga:+.1f} '
                  f'({x.g:+.4f}/shot); shot quality faced q {x.q:+.4f}')


if __name__ == '__main__':
    main()
