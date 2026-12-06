#!/usr/bin/env python3
"""run_linemates.py -- points/game vs Marcel and R with real 5v5 linemates (PREREG.md, hashed 2026-12-05 21:17 UTC).

    python nhl/rnd_linemates_points_20261205/run_linemates.py [--derive-only] > out/run_linemates.txt

Needs: out/ from build_onice.py; the season study's rebuilt out/ (ixg_player_season.csv, all_projections.csv.gz); the
points study's cache_stats/ (fetch_stats.py) and its corrected-run test rows out/test_rows_age543.csv (A and C).
Stages: 0 data + reproduction checks; 1 linemate quality + stickiness (descriptive); 2 tuning on targets 2018-22;
3 single test read 2023-25; 4 Lightning illustration.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.join(HERE, '..', 'rnd_season_improvements_20261205')
PS = os.path.join(HERE, '..', 'rnd_points_role_20261205')
sys.path.insert(0, SS)
sys.path.insert(0, PS)
import season_lib as L  # noqa: E402
import run_study as RS  # noqa: E402
import run_points as RP  # noqa: E402

OUT = os.path.join(HERE, 'out')
m, curve_mult, attach = RS.m, RS.curve_mult, RS.attach
TUNE = [2018, 2019, 2020, 2021, 2022]
TEST = L.TEST
SH0 = 2017                                    # first season with shift charts
LAM = 0.75
PR = json.load(open(os.path.join(PS, 'out', 'params_age543.json')))
KR = {g: PR['R']['params'][g]['K'] for g in L.GROUPS}            # R corrected: F1000 / D1200
BETA = [round(-0.5 + 0.1 * i, 1) for i in range(21)]
RHO_WIDE = '--rho-wide' in sys.argv[1:]   # exploratory, added AFTER the test read: rho grid 0..3 instead of 0..1.5
RHO = [round(0.1 * i, 1) for i in range(31 if RHO_WIDE else 16)]
SUF = '_rhowide' if RHO_WIDE else ''
OMEGA = [0, 0.25, 0.5, 0.75, 1.0]
KT = list(range(0, 61, 5))
KG = list(range(0, 20001, 250))
KI = list(range(0, 301, 5))
KN = list(range(0, 8001, 100))
TBL = ['Brayden Point', 'Jake Guentzel', 'Nikita Kucherov', 'Brandon Hagel', 'Anthony Cirelli', 'Victor Hedman',
       'Darren Raddysh']


def tune(F, fn, grids, act, years, init=None, fixed=None):
    """Per F/D: coordinate descent (season_lib.tune_grid) on rows of `years` with a non-missing target. Applies to all."""
    proj = np.full(len(F), np.nan)
    params = {}
    for g in L.GROUPS:
        rows = (F['grp'] == g).values
        if fixed is not None:
            p = fixed[g]
        else:
            tr = F[rows & F['y'].isin(years).values & F[act].notna().values]
            p, _ = L.tune_grid(tr, tr[act].values, tr['gp'].values, fn, grids, init=(init or {}).get(g))
        params[g] = p
        proj[rows] = fn(F[rows], p)
    return proj, params


def wrmse(F, proj, act, years, extra=None):
    r = F['y'].isin(years).values & ~np.isnan(proj) & F[act].notna().values
    if extra is not None:
        r &= extra
    e = proj[r] - F.loc[r, act].values
    return float(np.sqrt((F.loc[r, 'gp'].values * e ** 2).sum() / F.loc[r, 'gp'].sum()))


def attach_sh(F, ds, tag, num, exp, weights=(5, 4, 3), era=False):
    """RS.attach on shift-era seasons only; players with no shift history get wx=we=0 and the group league rate."""
    attach(F, ds, tag, num, exp=exp, weights=weights, era=era)
    for y, idx in F.groupby('y').groups.items():
        h = ds[ds['season_start'] == y - 1]
        for g in L.GROUPS:
            hh = h[h['grp'] == g]
            lg = hh[num].sum() / hh[exp].sum()
            sel = F.index.isin(idx) & (F['grp'] == g).values & F[f'{tag}_lg'].isna().values
            F.loc[sel, f'{tag}_wx'] = 0.0
            F.loc[sel, f'{tag}_we'] = 0.0
            F.loc[sel, f'{tag}_lg'] = lg


# ------------------------------------------------------------------------------------------------- linemate quality
def rel_table(d, curves, seasons):
    """rel[s][pid] = R-style projected points/min for season s (data before s) x aging / positional league rate."""
    out = {}
    grp_of = d.sort_values('season_start').groupby('player_id')['grp'].last()
    for s in seasons:
        P = L.pieces(d, s, 'points', 'toi', (5, 4, 3), era=True)
        P = P[P['we'] > 0]
        g = grp_of.reindex(P.index).values
        K = np.where(g == 'F', KR['F'], KR['D'])
        rate = (P['wx'].values + K * P['lg'].values) / (P['we'].values + K)
        am = np.ones(len(P))
        for gg in L.GROUPS:
            sel = g == gg
            am[sel] = curve_mult(pd.DataFrame({'age_t': P['age_t'].values[sel], 'age_b': P['age_b'].values[sel]}),
                                 curves[('points', gg)], LAM)
        out[s] = pd.Series(rate / P['lg'].values * am, index=P.index)
    return out


def lq(pairs_s, rel_q, team=None):
    """Per player: sum sec * rel_q(j) / sum sec over linemates j (pairs both ways), optional team filter (dict pid->team)."""
    a = pairs_s[['team', 'p1', 'p2', 'sec']].rename(columns={'p1': 'i', 'p2': 'j'})
    b = pairs_s[['team', 'p2', 'p1', 'sec']].rename(columns={'p2': 'i', 'p1': 'j'})
    x = pd.concat([a, b], ignore_index=True)
    if team is not None:
        x = x[x['team'].values == x['i'].map(team).values]
    x['r'] = x['j'].map(rel_q).fillna(1.0)
    x['sr'] = x['sec'] * x['r']
    gsum = x.groupby('i')[['sr', 'sec']].sum()
    return gsum['sr'] / gsum['sec'], gsum['sec']


def main():
    derive_only = '--derive-only' in sys.argv[1:]
    pd.set_option('display.width', 230)
    d, rel_, ts = RP.load_all()
    O = pd.read_csv(os.path.join(OUT, 'onice_player_season.csv'))
    O['pts5'] = O['g5'] + O['a1_5'] + O['a2_5']
    d = d.merge(O[['season_start', 'player_id', 'toi5', 'toi_all', 'gp_sh', 'gf5', 'ga5', 'xgf5', 'xga5', 'pts5', 'g5',
                   'pts_pbp', 'last_team']].rename(columns={'last_team': 'sh_last_team'}),
                on=['season_start', 'player_id'], how='left')
    print('== 0. Data checks ==')
    for s, g in d[d['season_start'] >= SH0].groupby('season_start'):
        has = g['toi5'].notna()
        print(f"  {s}: skaters {len(g)}, with shift rows {has.mean():.4f}, pbp points = season points "
              f"{(g.loc[has, 'pts_pbp'] == g.loc[has, 'points']).mean():.4f} (|diff|>1: "
              f"{((g.loc[has, 'pts_pbp'] - g.loc[has, 'points']).abs() > 1).sum()}), games-with-chart / gp "
              f"{g.loc[has, 'gp_sh'].sum() / g.loc[has, 'gp'].sum():.4f}, 5v5 share of TOI "
              f"{g['toi5'].sum() / g.loc[has, 'toi'].sum():.3f}, 5v5 share of points {g['pts5'].sum() / g.loc[has, 'points'].sum():.3f}")
    ds = d[d['season_start'] >= SH0].copy()
    for c in ('toi5', 'gp_sh', 'gf5', 'xgf5', 'pts5'):
        ds[c] = ds[c].fillna(0.0)
    ds['nf_pts'] = ds['points'] - ds['pts5']
    ds['nf_toi'] = (ds['toi'] - ds['toi5']).clip(lower=0)
    ds['oth_pts'] = ds['points'] - ds['pts5'] - ds['pp_points']
    ds['oth_toi'] = (ds['toi'] - ds['toi5'] - ds['pp_toi'].fillna(0)).clip(lower=0)
    lgr = ds.groupby('season_start').apply(lambda g: g['gf5'].sum() / g['xgf5'].sum())
    for w in OMEGA:
        ds[f'gfx{int(w * 100)}'] = (1 - w) * ds['gf5'] + w * ds['xgf5'] * ds['season_start'].map(lgr)
    print('  league 5v5 goals per xG by season: ' + ', '.join(f'{s}: {v:.3f}' for s, v in lgr.items()))

    F = RS.build_frame(d)
    F = F[F['y'].isin(TUNE + TEST)].reset_index(drop=True)
    tgt = d.set_index(['season_start', 'player_id'])
    key = list(zip(F['y'], F['player_id']))
    F['act_toi5'] = (tgt['toi5'] / tgt['gp_sh'].where(tgt['gp_sh'] > 0)).reindex(key).values
    F['act_pptoi'] = (tgt['pp_toi'] / tgt['gp']).reindex(key).values
    F['open_team'] = tgt['open_team'].reindex(key).values
    pk = list(zip(F['y'] - 1, F['player_id']))
    F['prev_last_team'] = tgt['last_team'].reindex(pk).values
    F['sh_last_prev'] = tgt['sh_last_team'].reindex(pk).values
    F['changer'] = F['open_team'] != F['prev_last_team']
    ap = pd.read_csv(os.path.join(SS, 'out', 'all_projections.csv.gz'),
                     usecols=['y', 'player_id', 'base_points', 'COMB_goals', 'toi_proj'])
    F = F.merge(ap, on=['y', 'player_id'], how='left', validate='1:1')

    # ---------------------------------------------------------------- R (corrected) and C pieces, as the points study
    attach(F, d, 'rp', 'points', exp='toi', era=True)          # first: age_b weighted 5/4/3 (corrected run)
    curves = {(st, g): RS.age_curve(d, st, g) for st in ('points', 'assists') for g in L.GROUPS}
    F['agem'] = np.nan
    for g in L.GROUPS:
        sel = (F['grp'] == g).values
        F.loc[sel, 'agem'] = curve_mult(F[sel], curves[('points', g)], LAM)
    F['M'] = F['base_points']
    F['R'] = F['toi_proj'].values * np.where(F['grp'] == 'F', m(F, 'rp', KR['F']), m(F, 'rp', KR['D'])) * F['agem'].values
    Cp = PR['C']['params']
    W = tuple(int(c) for c in Cp['pptoi']['W'])
    attach(F, d, 'ptC', 'pp_toi', exp='gp', weights=W, era=True)
    attach(F, d, 'ppr', 'pp_points', exp='pp_toi', era=True)
    attach(F, d, 'npp', 'nonpp_points', exp='nonpp_toi', era=True)
    F['pptoi_proj'] = np.where(F['grp'] == 'F', m(F, 'ptC', Cp['pptoi']['K']['F']['Kpt']), m(F, 'ptC', Cp['pptoi']['K']['D']['Kpt']))
    F['pprate'] = np.where(F['grp'] == 'F', m(F, 'ppr', Cp['rates']['F']['K2']), m(F, 'ppr', Cp['rates']['D']['K2']))
    F['C'] = ((F['toi_proj'] - F['pptoi_proj']).clip(lower=0) * np.where(
        F['grp'] == 'F', m(F, 'npp', Cp['rates']['F']['K1']), m(F, 'npp', Cp['rates']['D']['K1']))
        + F['pptoi_proj'] * F['pprate']) * F['agem']
    pub = pd.read_csv(os.path.join(PS, 'out', 'derive_points_age543.csv'))
    pubR = pub[(pub['method'] == 'R') & (pub['years'] == '2013-22')]['rmse'].iloc[0]
    print(f"  R corrected derive check is in the points study (2013-22 RMSE {pubR:.5f}); here R on targets 2018-22: "
          f"{wrmse(F, F['R'].values, 'act_points', TUNE):.5f}, Marcel {wrmse(F, F['M'].values, 'act_points', TUNE):.5f}")

    # ---------------------------------------------------------------- 1. linemate quality
    pairs = pd.read_csv(os.path.join(OUT, 'pairs_season.csv.gz'))
    rel = rel_table(d, curves, range(SH0, 2026))
    LQs = {}
    for s in range(SH0, 2025):
        LQs[s] = lq(pairs[pairs['season_start'] == s], rel[s])[0]           # deployment in s, linemates as of s
    F['q_new'] = np.nan
    F['q_hist'] = np.nan
    F['lm_sec_prev'] = np.nan
    for y, idx in F.groupby('y').groups.items():
        sub = F.loc[idx]
        team = dict(zip(sub['player_id'], sub['sh_last_prev']))
        qn, sec = lq(pairs[pairs['season_start'] == y - 1], rel[y], team=team)
        F.loc[idx, 'q_new'] = qn.reindex(sub['player_id']).values
        F.loc[idx, 'lm_sec_prev'] = sec.reindex(sub['player_id']).values
        num = np.zeros(len(sub))
        den = np.zeros(len(sub))
        for s, w in zip((y - 1, y - 2, y - 3), (5, 4, 3)):
            if s < SH0:
                continue
            q = LQs[s].reindex(sub['player_id']).values
            t5 = tgt['toi5'].reindex(list(zip([s] * len(sub), sub['player_id']))).values
            ok = ~np.isnan(q) & ~np.isnan(t5)
            num[ok] += w * t5[ok] * q[ok]
            den[ok] += w * t5[ok]
        F.loc[idx, 'q_hist'] = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
    print(f"\n== 1. Linemate quality ==\n  q_new missing {F['q_new'].isna().mean():.4f}, q_hist missing {F['q_hist'].isna().mean():.4f}")
    for c in ('q_new', 'q_hist'):
        print(f"  {c}: mean {F[c].mean():.3f}, sd {F[c].std():.3f}, 5-95% {F[c].quantile(.05):.3f}..{F[c].quantile(.95):.3f}")
    F['qratio'] = (F['q_new'] / F['q_hist']).fillna(1.0)
    F['qn1'] = F['q_new'].fillna(1.0)
    print(f"  q_new/q_hist sd {F['qratio'].std():.3f}; corr(q_new, R per-minute rate) "
          f"{np.corrcoef(F['qn1'], m(F, 'rp', 1000))[0, 1]:.3f}")
    stickiness(d, ds, pairs, rel, LQs)

    # ---------------------------------------------------------------- 2. tuning (targets 2018-22)
    for w in OMEGA:
        attach_sh(F, ds, f'gfx{int(w * 100)}', f'gfx{int(w * 100)}', 'toi5', era=True)
    attach_sh(F, ds, 't5', 'toi5', 'gp_sh', weights=(3, 1, 0), era=False)
    attach_sh(F, ds, 'ipp', 'pts5', 'gf5', era=False)
    attach_sh(F, ds, 'nf', 'nf_pts', 'nf_toi', era=True)
    attach_sh(F, ds, 'oth', 'oth_pts', 'oth_toi', era=True)
    res = {}
    print('\n== 2. Tuning on targets 2018-19..2022-23 ==')
    F['L1r'], res['L1r'] = tune(F, lambda fr, p: fr['R'].values * fr['qratio'].values ** p['beta'], {'beta': BETA},
                                'act_points', TUNE, init={g: {'beta': 0.0} for g in L.GROUPS})
    F['L1a'], res['L1a'] = tune(F, lambda fr, p: fr['R'].values * fr['qn1'].values ** p['beta'], {'beta': BETA},
                                'act_points', TUNE, init={g: {'beta': 0.0} for g in L.GROUPS})
    F['toi5_proj'], res['toi5'] = tune(F, lambda fr, p: m(fr, 't5', p['Kt']), {'Kt': KT}, 'act_toi5', TUNE)
    print(f"  TOI5/game K: {res['toi5']}; tune RMSE {wrmse(F, F['toi5_proj'].values, 'act_toi5', TUNE):.3f} min")

    def gf(fr, p):
        tag = f"gfx{int(p['omega'] * 100)}"
        prior = fr[f'{tag}_lg'].values * fr['qn1'].values ** p['rho']
        return (fr[f'{tag}_wx'].values + p['Kg'] * prior) / (fr[f'{tag}_we'].values + p['Kg'])

    def L2(fr, p):
        t5 = fr['toi5_proj'].values
        return (t5 * gf(fr, p) * m(fr, 'ipp', p['Ki']) + (fr['toi_proj'].values - t5).clip(min=0) * m(fr, 'nf', p['Kn'])) \
            * fr['agem'].values

    def L3(fr, p):
        t5, pp = fr['toi5_proj'].values, fr['pptoi_proj'].values
        return (t5 * gf(fr, p) * m(fr, 'ipp', p['Ki']) + pp * fr['pprate'].values
                + (fr['toi_proj'].values - t5 - pp).clip(min=0) * m(fr, 'oth', p['Ko'])) * fr['agem'].values
    g2 = {'omega': OMEGA, 'Kg': KG, 'rho': RHO, 'Ki': KI, 'Kn': KN}
    init2 = {g: {'omega': 0.5, 'Kg': 3000, 'rho': 0.0, 'Ki': 50, 'Kn': 1000} for g in L.GROUPS}
    F['L2'], res['L2'] = tune(F, L2, g2, 'act_points', TUNE, init=init2)
    g20 = {k: v for k, v in g2.items() if k != 'rho'}
    F['L2_0'], res['L2_0'] = tune(F, lambda fr, p: L2(fr, dict(p, rho=0.0)), g20, 'act_points', TUNE,
                                  init={g: {k: v for k, v in init2[g].items() if k != 'rho'} for g in L.GROUPS})
    g3 = {'omega': OMEGA, 'Kg': KG, 'rho': RHO, 'Ki': KI, 'Ko': KN}
    F['L3'], res['L3'] = tune(F, L3, g3, 'act_points', TUNE,
                              init={g: {'omega': 0.5, 'Kg': 3000, 'rho': 0.0, 'Ki': 50, 'Ko': 1000} for g in L.GROUPS})
    for k in ('L1r', 'L1a', 'L2_0', 'L2', 'L3'):
        print(f"  {k}: {res[k]}")
    # descriptive: pieces on tuning rows
    p2 = res['L2']
    for g in L.GROUPS:
        fr = F[(F['grp'] == g) & F['y'].isin(TUNE)]
        print(f"  {g} tuning rows: mean TOI5 proj {fr['toi5_proj'].mean():.2f} min, GF5/60 proj "
              f"{60 * gf(fr, p2[g]).mean():.3f}, IPP proj {m(fr, 'ipp', p2[g]['Ki']).mean():.3f}")
    methods = ['M', 'R', 'C', 'L1r', 'L1a', 'L2_0', 'L2', 'L3']
    rows = []
    for c in methods:
        rows.append({'method': c, 'tune_rmse_2018_22': wrmse(F, F[c].values, 'act_points', TUNE),
                     'vs_M_%': 100 * (wrmse(F, F[c].values, 'act_points', TUNE) / wrmse(F, F['M'].values, 'act_points', TUNE) - 1),
                     'vs_R_%': 100 * (wrmse(F, F[c].values, 'act_points', TUNE) / wrmse(F, F['R'].values, 'act_points', TUNE) - 1),
                     'params': json.dumps(RS.jsonable(res.get(c, {})))})
    Dt = pd.DataFrame(rows)
    print('\n  Tuning-season points RMSE (what tuning saw):')
    print(Dt.to_string(index=False, float_format=lambda x: f'{x:.5f}'))
    Dt.to_csv(os.path.join(OUT, 'tune_points' + SUF + '.csv'), index=False)
    json.dump(RS.jsonable(res), open(os.path.join(OUT, 'params' + SUF + '.json'), 'w'), indent=1)
    if derive_only:
        print('--derive-only: stopping before the test seasons')
        return

    # ---------------------------------------------------------------- 3. test (single read)
    print('\n== 3. Test 2023-24..2025-26 (points/game) ==')
    T = F[F['y'].isin(TEST)].copy()
    tr = pd.read_csv(os.path.join(PS, 'out', 'test_rows_age543.csv'))[['y', 'player_id', 'M', 'R', 'A', 'C']]
    T = T.merge(tr.rename(columns={'M': 'M_ps', 'R': 'R_ps', 'A': 'A', 'C': 'C_ps'}), on=['y', 'player_id'], how='left',
                validate='1:1')
    print(f"  rows {len(T)}; max |M - points study M| {np.abs(T['M'] - T['M_ps']).max():.2e}, |R - R_ps| "
          f"{np.abs(T['R'] - T['R_ps']).max():.2e}, |C - C_ps| {np.abs(T['C'] - T['C_ps']).max():.2e}")
    mr = L.wstats(T['M'], T['act_points'], T['gp'])[1]
    rr = L.wstats(T['R'], T['act_points'], T['gp'])[1]
    print(f"  reproduction: Marcel {mr:.4f} (published 0.1440), R {rr:.4f} (published 0.1412, {100 * (rr / mr - 1):+.2f}%)")
    assert len(T) == 2351 and round(mr, 4) == 0.1440 and round(rr, 4) == 0.1412
    methods = ['M', 'R', 'A', 'C', 'L1r', 'L1a', 'L2_0', 'L2', 'L3']
    assert all(T[c].notna().all() for c in methods), {c: int(T[c].isna().sum()) for c in methods}
    mets, ver = [], []
    groups = [('All', T), ('F', T[T['grp'] == 'F']), ('D', T[T['grp'] == 'D']), ('changer', T[T['changer']]),
              ('stayer', T[~T['changer']])]
    for gname, g in groups:
        for c in methods:
            for season in TEST + ['pooled']:
                h = g if season == 'pooled' else g[g['y'] == season]
                mae, rmse, bias, r = L.wstats(h[c], h['act_points'], h['gp'])
                e = h[c] - h['act_points']
                nb = np.sqrt((h['gp'] * (e - bias) ** 2).sum() / h['gp'].sum())
                mets.append({'grp': gname, 'method': c, 'season': season if season == 'pooled' else L.season_name(season),
                             'n': len(h), 'MAE': mae, 'RMSE': rmse, 'bias': bias, 'r': r, 'RMSE_bias_removed': nb})
        for c in methods[1:]:
            out = {'grp': gname, 'method': c}
            for ref in ('M', 'R', 'A', 'C'):
                if ref == c:
                    continue
                b = L.boot_diff(g['player_id'].values, g['gp'].values, g['act_points'].values, g[c].values, g[ref].values)
                per = [L.wstats(g[g['y'] == y][c], g[g['y'] == y]['act_points'], g[g['y'] == y]['gp'])[1] /
                       L.wstats(g[g['y'] == y][ref], g[g['y'] == y]['act_points'], g[g['y'] == y]['gp'])[1] - 1 for y in TEST]
                out.update({f'{ref}_rel': b['rel'], f'{ref}_lo': b['rel_lo'], f'{ref}_hi': b['rel_hi'],
                            f'{ref}_rmse_hi': b['rmse_hi'], f'{ref}_seasons': ' / '.join(f'{100 * x:+.1f}' for x in per),
                            f'{ref}_worst': max(per)})
            r1 = out['M_rmse_hi'] < 0 and out['M_worst'] <= 0.01
            if c in ('R', 'A', 'C'):
                out['verdict'] = ('beats Marcel' if r1 else 'does not beat Marcel') + ' (known comparator)'
            else:
                r2 = out['R_rmse_hi'] < 0 and out['R_worst'] <= 0.01
                out['verdict'] = 'PASS' if (r1 and r2) else ('beats Marcel only through R' if r1 else 'FAIL')
            ver.append(out)
    Rm, V = pd.DataFrame(mets), pd.DataFrame(ver)
    Rm.to_csv(os.path.join(OUT, 'test_metrics' + SUF + '.csv'), index=False)
    V.to_csv(os.path.join(OUT, 'test_verdicts' + SUF + '.csv'), index=False)
    print(Rm[Rm['grp'] == 'All'].pivot_table(index='method', columns='season', values='RMSE', sort=False).round(4).to_string())
    print('\n  pooled, All:')
    P_ = Rm[(Rm['grp'] == 'All') & (Rm['season'] == 'pooled')]
    print(P_[['method', 'n', 'MAE', 'RMSE', 'bias', 'r', 'RMSE_bias_removed']].to_string(index=False, float_format=lambda x: f'{x:.4f}'))
    mnb = P_[P_['method'] == 'M']['RMSE_bias_removed'].iloc[0]
    print('  bias-removed RMSE vs Marcel bias-removed: ' + ', '.join(f"{r.method} {100 * (r.RMSE_bias_removed / mnb - 1):+.2f}%"
                                                                     for r in P_.itertuples()))
    print('\n  Verdicts (% RMSE change, player-bootstrap 95% CI; seasons 2023-24 / 2024-25 / 2025-26):')
    for _, r in V.iterrows():
        line = f"  {r['grp']:7s} {r['method']:5s} vs M {100 * r['M_rel']:+.2f}% [{100 * r['M_lo']:+.2f}, {100 * r['M_hi']:+.2f}] ({r['M_seasons']})"
        for ref in ('R', 'A', 'C'):
            if r['method'] != ref:
                line += f" | vs {ref} {100 * r[f'{ref}_rel']:+.2f}% [{100 * r[f'{ref}_lo']:+.2f}, {100 * r[f'{ref}_hi']:+.2f}]"
                if ref == 'R':
                    line += f" ({r['R_seasons']})"
        print(line + (f"  {r['verdict']}" if r['grp'] == 'All' else ''))
    T[['y', 'player_id', 'name', 'grp', 'gp', 'changer', 'act_points', 'q_new', 'q_hist'] + methods].to_csv(
        os.path.join(OUT, 'test_rows' + SUF + '.csv'), index=False)

    # ---------------------------------------------------------------- 4. Lightning illustration (2025-26)
    print('\n== 4. Lightning 2025-26 (illustration) ==')
    names = dict(zip(d['player_id'], d['name']))
    pr24 = pairs[pairs['season_start'] == 2024]
    lt = []
    for nm in TBL:
        row = T[(T['y'] == 2025) & (T['name'] == nm)]
        if row.empty:
            print(f'  {nm}: not in the graded rows')
            continue
        row = row.iloc[0]
        pid = row['player_id']
        x = pd.concat([pr24[pr24['p1'] == pid].rename(columns={'p2': 'j'}), pr24[pr24['p2'] == pid].rename(columns={'p1': 'j'})])
        x = x[x['team'] == row['sh_last_prev']] if 'sh_last_prev' in row else x
        x = x.groupby('j')['sec'].sum().sort_values(ascending=False)
        top = ', '.join(f"{names.get(j, j)} {s / 60:.0f}" for j, s in x.head(4).items())
        o = tgt.loc[(2024, pid)]
        ipp = o['pts5'] / o['gf5'] if o['gf5'] else np.nan
        lt.append({'player': nm, 'gp': row['gp'], 'top_linemates_2024_25_5v5_min': top, 'q_new': row['q_new'],
                   'q_hist': row['q_hist'], 'ipp_2024_25': ipp, 'onGF60_2024_25': 60 * o['gf5'] / o['toi5'],
                   'toi5_pg_2024_25': o['toi5'] / o['gp_sh'], 'act': row['act_points'],
                   **{c: row[c] for c in methods}})
    LT = pd.DataFrame(lt)
    LT.to_csv(os.path.join(OUT, 'lightning_2025_26' + SUF + '.csv'), index=False)
    print(LT.to_string(index=False, float_format=lambda v: f'{v:.3f}'))


def stickiness(d, ds, pairs, rel, LQs):
    """Year-to-year r of IPP, on-ice rates, linemate quality, top-6/top-4 share, top linemate (descriptive)."""
    print('\n  Stickiness (year s -> s+1, Pearson r; n pairs):')
    x = ds.set_index(['season_start', 'player_id'])
    pt = pd.read_csv(os.path.join(OUT, 'onice_player_team_season.csv'))
    # top-6 F / top-4 D per team-season by 5v5 TOI with that team
    pt['grp'] = np.where(pt['pos'] == 'D', 'D', 'F')
    pt['rk'] = pt.groupby(['season_start', 'team', 'grp'])['toi5'].rank(ascending=False, method='first')
    top = set(zip(pt['season_start'], pt['team'], pt['player_id'])) & set(
        zip(*[pt.loc[(pt['grp'] == 'F') & (pt['rk'] <= 6) | (pt['grp'] == 'D') & (pt['rk'] <= 4), c]
              for c in ('season_start', 'team', 'player_id')]))
    a = pairs.rename(columns={'p1': 'i', 'p2': 'j'})
    b = pairs.rename(columns={'p2': 'i', 'p1': 'j'})
    pp = pd.concat([a, b], ignore_index=True)
    pp['jtop'] = [(s, t, j) in top for s, t, j in zip(pp['season_start'], pp['team'], pp['j'])]
    pp['jsec'] = pp['sec'] * pp['jtop']
    sh = pp.groupby(['season_start', 'i'])[['jsec', 'sec']].sum()
    topshare = sh['jsec'] / sh['sec']
    toplm = pp.groupby(['season_start', 'i', 'j'])['sec'].sum().reset_index().sort_values('sec').groupby(
        ['season_start', 'i']).last()['j']
    lqs = pd.concat({s: v for s, v in LQs.items()}, names=['season_start', 'player_id'])
    feats = {
        'IPP (5v5 pts / on-ice GF)': (lambda k: x['pts5'] / x['gf5'], lambda k: x['gf5'] >= 20),
        'on-ice GF/60': (lambda k: 60 * x['gf5'] / x['toi5'], lambda k: x['toi5'] >= 300),
        'on-ice xGF/60': (lambda k: 60 * x['xgf5'] / x['toi5'], lambda k: x['toi5'] >= 300),
        'linemate quality LQ': (lambda k: lqs.reindex(x.index), lambda k: x['toi5'] >= 300),
        'share of linemate time w/ top-6F/top-4D': (lambda k: topshare.reindex(x.index), lambda k: x['toi5'] >= 300),
        'individual 5v5 pts/60': (lambda k: 60 * x['pts5'] / x['toi5'], lambda k: x['toi5'] >= 300),
    }
    last = x['last_team'] if 'last_team' in x else None
    rows = []
    for nm, (fv, fok) in feats.items():
        v, ok = fv(None), fok(None)
        for g in L.GROUPS:
            for split in ('all', 'same team', 'changed team'):
                a_, b_ = [], []
                for s in range(SH0, 2025):
                    i0 = x.index[(x.index.get_level_values(0) == s) & ok.values & (x['grp'] == g).values]
                    pids = i0.get_level_values(1)
                    k1 = list(zip([s + 1] * len(pids), pids))
                    sel = np.array([k in x.index for k in k1])
                    pids = pids[sel]
                    k0 = list(zip([s] * len(pids), pids))
                    k1 = list(zip([s + 1] * len(pids), pids))
                    ok1 = ok.reindex(k1).fillna(False).values
                    same = (x['last_team'].reindex(k0).values == x['teams'].reindex(k1).astype(str).str.split(',').str[0].values)
                    keep = ok1 & {'all': np.ones(len(pids), bool), 'same team': same, 'changed team': ~same}[split]
                    a_ += list(v.reindex(k0).values[keep])
                    b_ += list(v.reindex(k1).values[keep])
                a_, b_ = np.array(a_, float), np.array(b_, float)
                good = ~np.isnan(a_) & ~np.isnan(b_)
                r = np.corrcoef(a_[good], b_[good])[0, 1] if good.sum() > 10 else np.nan
                rows.append({'feature': nm, 'grp': g, 'split': split, 'r': r, 'n': int(good.sum())})
    # top linemate the same next season (same team)
    for g in L.GROUPS:
        same = tot = 0
        for s in range(SH0, 2025):
            for pid in toplm.loc[s].index if s in toplm.index.get_level_values(0) else []:
                if (s + 1, pid) in toplm.index and (s, pid) in x.index and x.loc[(s, pid), 'grp'] == g \
                        and x.loc[(s, pid), 'toi5'] >= 300 and (s + 1, pid) in x.index and x.loc[(s + 1, pid), 'toi5'] >= 300:
                    tot += 1
                    same += int(toplm.loc[(s + 1, pid)] == toplm.loc[(s, pid)])
        rows.append({'feature': 'top linemate is the same player next season (share)', 'grp': g, 'split': 'all',
                     'r': same / max(tot, 1), 'n': tot})
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(OUT, 'stickiness' + SUF + '.csv'), index=False)
    print(S.pivot_table(index=['feature', 'grp'], columns='split', values='r', sort=False).round(3).to_string())
    print('  n (all): ' + ', '.join(f"{r.feature[:18]}/{r.grp} {r.n}" for r in S[S['split'] == 'all'].itertuples()))


if __name__ == '__main__':
    main()
