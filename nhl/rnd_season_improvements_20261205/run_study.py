#!/usr/bin/env python3
"""run_study.py -- can we beat NHL Marcel at the season level? (PREREG.md, frozen 2026-12-05 15:39 UTC)

    python nhl/rnd_season_improvements_20261205/run_study.py > nhl/rnd_season_improvements_20261205/out/run_study.txt

Order (each stage only reads what the prereg allows):
  0. Baseline = Part B Marcel; must reproduce the published pooled test RMSE (0.379 / 0.0753 / 0.144, 2,351 rows).
  1. Tune every candidate on derive target seasons 2013-14..2022-23 (C5: 2020-21..2022-23, where xG priors exist).
     Print derive RMSE vs baseline; choose the combined model's structure from these numbers only.
  2. Test (2023-24..2025-26): each candidate and the combined model vs baseline; pass rule from PREREG.md.
  3. Lightning 2025-26 illustration.
Needs out/ixg_player_season.csv from build_ixg.py for candidate 5.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

import season_lib as L

HERE = L.HERE
OUT = os.path.join(HERE, 'out')
KJ = json.load(open(os.path.join(L.PARTB, 'out', 'marcel_K.json')))
BASE_K = KJ['K']
BASE_ERA = KJ['use_era']                 # shots False, goals True, points True
BASE_AGE = KJ['use_age']                 # all True
STATS = ('shots', 'goals', 'points')
KG = list(range(0, 401, 5))              # K grid in games
KR = list(range(0, 8001, 100))           # K grid in TOI minutes
KT = list(range(0, 61, 5))               # TOI/game K grid in games
WSETS = [(5, 4, 3), (6, 3, 1), (3, 1, 0)]
LAMS = [0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5]
KQ = [0, 25, 50, 100, 200, 400, 800, np.inf]
KF = [0, 5, 10, 20, 40, 80, 160, 320, np.inf]
XG_DERIVE = [2020, 2021, 2022]
SEASONS = L.DERIVE + L.TEST


def build_frame(d):
    rows = []
    for y in SEASONS:
        p = L.population(d, y)
        rows.append(pd.DataFrame({'y': y, 'player_id': p.index, 'name': p['name'].values, 'teams': p['teams'].values,
                                  'grp': p['grp'].values, 'gp': p['gp'].values,
                                  'act_shots': (p['shots'] / p['gp']).values, 'act_goals': (p['goals'] / p['gp']).values,
                                  'act_points': (p['points'] / p['gp']).values,
                                  'act_assists': (p['assists'] / p['gp']).values,
                                  'act_toi': p['toi_per_gp_min'].values}))
    return pd.concat(rows, ignore_index=True)


def attach(F, d, tag, num, exp='gp', weights=(5, 4, 3), era=False):
    """Add tag_wx, tag_we, tag_lg (and age_t, age_b once) to F, per target season."""
    if f'{tag}_wx' in F:
        return
    parts = []
    for y, g in F.groupby('y', sort=False):
        p = L.pieces(d, y, num, exp, weights, era).reindex(g['player_id'].values)
        p.index = g.index
        parts.append(p)
    P = pd.concat(parts).loc[F.index]
    for c in ('wx', 'we', 'lg'):
        F[f'{tag}_{c}'] = P[c].values
    if 'age_t' not in F:
        F['age_t'] = P['age_t'].values
        F['age_b'] = P['age_b'].values


def m(fr, tag, K):
    if np.isinf(K):
        return fr[f'{tag}_lg'].values
    return (fr[f'{tag}_wx'].values + K * fr[f'{tag}_lg'].values) / (fr[f'{tag}_we'].values + K)


# ------------------------------------------------------------------------------------------------- age curves (C4)
def age_curve(d, stat, grp, last=2022, lo=20, hi=37):
    x = d[(d['gp'] >= 20) & (d['grp'] == grp) & (d['season_start'] <= last)].copy()
    lg = x.groupby('season_start').apply(lambda g: g[stat].sum() / g['gp'].sum())
    x['rel'] = x[stat] / x['gp'] / x['season_start'].map(lg)
    a = x[['player_id', 'season_start', 'rel', 'gp', 'age']]
    b = a.copy()
    b['season_start'] -= 1
    pr = a.merge(b, on=['player_id', 'season_start'], suffixes=('1', '2'))
    pr = pr[pr['season_start'] + 1 <= last]
    pr['h'] = 2 / (1 / pr['gp1'] + 1 / pr['gp2'])
    pr['a'] = pr['age2'].clip(lo, hi)
    s = pr.groupby('a').apply(lambda g: pd.Series({'num': (g['h'] * g['rel2']).sum(), 'den': (g['h'] * g['rel1']).sum(),
                                                   'H': g['h'].sum(), 'n': len(g)}))
    s = s.reindex(range(lo, hi + 1)).fillna({'num': 1, 'den': 1, 'H': 0, 'n': 0})
    s['logd'] = np.log(s['num'] / s['den'])
    sm = []
    for age in s.index:
        win = s.loc[max(lo, age - 1):min(hi, age + 1)]
        sm.append((win['H'] * win['logd']).sum() / win['H'].sum())
    s['logd_s'] = sm
    s['logC'] = np.concatenate([[0.0], np.cumsum(s['logd_s'].values[1:])])
    return s


def curve_mult(fr, curve, lam):
    ages = np.array(curve.index, dtype=float)
    lc = curve['logC'].values
    at, ab = fr['age_t'].values.astype(float), fr['age_b'].values.astype(float)
    mlt = np.exp(lam * (np.interp(at, ages, lc) - np.interp(ab, ages, lc)))
    return np.where(np.isnan(at) | np.isnan(ab), 1.0, mlt)


# ------------------------------------------------------------------------------------------------- fit + apply helper
def fit_apply(F, fn, grids, act, fixed=None, tune_years=L.DERIVE, init=None):
    """Tune params per group on tune_years rows (unless fixed is given), apply per group to every row.
    Returns (projection array over F, params {grp: p}, derive RMSE over tune_years)."""
    proj = np.full(len(F), np.nan)
    params = {}
    sse, W = 0.0, 0.0
    for g in L.GROUPS:
        rows = F['grp'] == g
        if fixed is not None:
            p = fixed[g]
        else:
            tr = F[rows & F['y'].isin(tune_years)]
            p, _ = L.tune_grid(tr, tr[act].values, tr['gp'].values, fn, grids, init=(init or {}).get(g))
        params[g] = p
        proj[rows.values] = fn(F[rows], p)
        tr = rows & F['y'].isin(tune_years)
        e = proj[tr.values] - F.loc[tr, act].values
        sse += (F.loc[tr, 'gp'].values * e ** 2).sum()
        W += F.loc[tr, 'gp'].sum()
    return proj, params, float(np.sqrt(sse / W))


def derive_rmse(F, proj, act, years):
    r = F['y'].isin(years).values
    e = proj[r] - F.loc[r, act].values
    return float(np.sqrt((F.loc[r, 'gp'].values * e ** 2).sum() / F.loc[r, 'gp'].sum()))


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if np.isinf(o) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    return o


def main():
    derive_only = '--derive-only' in sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    pd.set_option('display.width', 220)
    ixg_path = os.path.join(OUT, 'ixg_player_season.csv')
    d = L.load(ixg_path)
    have_xg = 'ixg' in d
    F = build_frame(d)
    print(f"rows: {len(F)} player-seasons ({F['y'].min()}..{F['y'].max()}); test rows "
          f"{int(F['y'].isin(L.TEST).sum())}")

    # ---------------------------------------------------------------- pieces
    attach(F, d, 'sh0', 'shots', era=False)
    attach(F, d, 'sh1', 'shots', era=True)
    attach(F, d, 'g1', 'goals', era=True)
    attach(F, d, 'p1', 'points', era=True)
    attach(F, d, 'a1', 'assists', era=True)
    for st in ('shots', 'goals', 'points', 'assists', 'nonpp_goals', 'nonpp_points', 'nonpp_assists'):
        attach(F, d, f'r_{st}', st, exp='toi', era=(BASE_ERA.get(st, True) if st in STATS else True))
    attach(F, d, 'r_shots_era', 'shots', exp='toi', era=True)
    for W in WSETS:
        w = ''.join(map(str, W))
        attach(F, d, f'toi_{w}', 'toi', exp='gp', weights=W)
        for st in ('pp_goals', 'pp_points', 'pp_assists'):
            attach(F, d, f'{st}_{w}', st, weights=W, era=True)
            attach(F, d, f'r_{st}_{w}', st, exp='toi', weights=W, era=True)
    attach(F, d, 'nonpp_goals', 'nonpp_goals', era=True)
    attach(F, d, 'nonpp_points', 'nonpp_points', era=True)
    attach(F, d, 'nonpp_assists', 'nonpp_assists', era=True)
    tg = F['age_t'].values
    TANGO = L.tango(tg)

    # ---------------------------------------------------------------- 0. baseline
    base_tag = {'shots': 'sh0', 'goals': 'g1', 'points': 'p1'}
    base = {}
    for st in STATS:
        fx = {g: {'K': BASE_K[st][g]} for g in L.GROUPS}
        proj, _, dr = fit_apply(F, lambda fr, p, t=base_tag[st]: m(fr, t, p['K']) * L.tango(fr['age_t'].values),
                                None, f'act_{st}', fixed=fx)
        base[st] = proj
        F[f'base_{st}'] = proj
    T = F[F['y'].isin(L.TEST)]
    print('\n== 0. Baseline reproduction (pooled test, GP-weighted) ==')
    for st in STATS:
        mae, rmse, bias, r = L.wstats(T[f'base_{st}'], T[f'act_{st}'], T['gp'])
        print(f"  {st:7s} n {len(T)}  MAE {mae:.4f}  RMSE {rmse:.4f}  bias {bias:+.4f}  r {r:.3f}")
    chk = {st: L.wstats(T[f'base_{st}'], T[f'act_{st}'], T['gp'])[1] for st in STATS}
    assert len(T) == 2351 and round(chk['shots'], 3) == 0.379 and round(chk['goals'], 4) == 0.0753 \
        and round(chk['points'], 3) == 0.144, chk
    print('  reproduced Part B exactly (n 2351; RMSE 0.379 / 0.0753 / 0.144)')

    cands = {}          # (cand, stat) -> dict(proj, params, derive_rmse, base_derive_rmse, years)

    def record(name, st, proj, params, years=L.DERIVE):
        cands[(name, st)] = {'proj': proj, 'params': params, 'years': years,
                             'derive': derive_rmse(F, proj, f'act_{st}', years),
                             'derive_base': derive_rmse(F, base[st], f'act_{st}', years)}
        F[f'{name}_{st}'] = proj

    # ---------------------------------------------------------------- 1. candidates, tuned on derive seasons
    # C1 era for shots
    proj, prm, _ = fit_apply(F, lambda fr, p: m(fr, 'sh1', p['K']) * L.tango(fr['age_t'].values), {'K': KG},
                             'act_shots')
    record('C1', 'shots', proj, prm)

    # C2 TOI x rate: TOI piece tuned on TOI error first
    best_toi = None
    for W in WSETS:
        w = ''.join(map(str, W))
        pr_, prm_, dr_ = fit_apply(F, lambda fr, p, w=w: m(fr, f'toi_{w}', p['Kt']), {'Kt': KT}, 'act_toi')
        print(f"  C2 TOI/game weights {W}: derive RMSE {dr_:.4f} min, K {dict((g, v['Kt']) for g, v in prm_.items())}")
        if best_toi is None or dr_ < best_toi[2]:
            best_toi = (w, prm_, dr_, pr_)
    toi_w, toi_prm = best_toi[0], best_toi[1]
    F['toi_proj'] = best_toi[3]
    _, _, toi_base = fit_apply(F, lambda fr, p: m(fr, 'toi_543', p['Kt']), None, 'act_toi',
                               fixed={g: {'Kt': 0} for g in L.GROUPS})
    print(f"  C2 TOI chosen: weights {toi_w}, K {toi_prm}; derive RMSE {best_toi[2]:.4f} (5/4/3 unregressed {toi_base:.4f})")
    for st in STATS:
        proj, prm, _ = fit_apply(F, lambda fr, p, st=st: fr['toi_proj'].values * m(fr, f'r_{st}', p['Kr'])
                                 * L.tango(fr['age_t'].values), {'Kr': KR}, f'act_{st}')
        record('C2', st, proj, prm)

    # C3 PP split (goals, points)
    for st in ('goals', 'points'):
        best = None
        for W in WSETS:
            w = ''.join(map(str, W))
            proj, prm, dr_ = fit_apply(
                F, lambda fr, p, st=st, w=w: (m(fr, f'nonpp_{st}', p['K1']) + m(fr, f'pp_{st}_{w}', p['K2']))
                * L.tango(fr['age_t'].values), {'K1': KG, 'K2': KG}, f'act_{st}')
            print(f"  C3 {st} PP weights {W}: derive RMSE {dr_:.5f}, {prm}")
            if best is None or dr_ < best[2]:
                best = (proj, {g: dict(v, W=w) for g, v in prm.items()}, dr_)
        record('C3', st, best[0], best[1])

    # C4 hockey aging curves (delta method, pairs ending <= 2022-23)
    curves = {(st, g): age_curve(d, st, g) for st in ('shots', 'goals', 'points', 'assists') for g in L.GROUPS}
    cv = pd.DataFrame({f'{st}_{g}': np.exp(c['logC']) for (st, g), c in curves.items()})
    cv.index.name = 'age'
    cv.to_csv(os.path.join(OUT, 'c4_age_curves.csv'))
    print('\n  C4 age curves (cumulative, age 20 = 1.00; rates relative to league):')
    print(cv.loc[[20, 22, 24, 25, 26, 27, 28, 29, 30, 32, 34, 36]].round(3).T.to_string())
    print('  pairs per age (shots, F):', curves[('shots', 'F')]['n'].astype(int).to_dict())
    tag4 = {'shots': 'sh0', 'goals': 'g1', 'points': 'p1'}
    c4_lam = {}
    for st in STATS:
        def fn4(fr, p, st=st):
            g = fr['grp'].iloc[0]
            return m(fr, tag4[st], p['K']) * curve_mult(fr, curves[(st, g)], p['lam'])
        proj, prm, _ = fit_apply(F, fn4, {'lam': LAMS, 'K': KG}, f'act_{st}',
                                 init={g: {'lam': 1.0, 'K': BASE_K[st][g]} for g in L.GROUPS})
        record('C4', st, proj, prm)
        c4_lam[st] = {g: prm[g]['lam'] for g in L.GROUPS}
    # assists curve strength for the combination (tuned the same way, on assists)
    _, prm_a4, _ = fit_apply(F, lambda fr, p: m(fr, 'a1', p['K']) * curve_mult(fr, curves[('assists', fr['grp'].iloc[0])],
                                                                             p['lam']),
                             {'lam': LAMS, 'K': KG}, 'act_assists', init={g: {'lam': 1.0, 'K': 50} for g in L.GROUPS})
    c4_lam['assists'] = {g: prm_a4[g]['lam'] for g in L.GROUPS}

    # C5 shot quality (goals), tuned on 2020-21..2022-23 only
    if have_xg:
        lgr = d.groupby(['season_start', 'grp']).apply(lambda g: g['goals'].sum() / g['ixg'].sum())
        d['ixgn'] = d['ixg'] * pd.Series([lgr.get((s, g), np.nan) for s, g in zip(d['season_start'], d['grp'])],
                                         index=d.index)
        d['ixgn'] = d['ixgn'].where(d['season_start'] >= 2017)
        d['shots_x'] = d['shots'].where(d['ixg'].notna(), 0)      # shot exposure only where the player has pbp xG
        F5 = F['y'] >= 2020
        sub = F[F5].copy()
        attach(sub, d, 'q', 'ixg', exp='shots_x', era=True)
        attach(sub, d, 'f', 'goals', exp='ixgn', era=False)
        sub['s_lg'] = [lgr[(y - 1, g)] for y, g in zip(sub['y'], sub['grp'])]
        for c in ('q_wx', 'q_we', 'q_lg', 'f_wx', 'f_we', 'f_lg', 's_lg'):
            F.loc[F5, c] = sub[c].values

        def fn5(fr, p, shots_col='base_shots'):
            return fr[shots_col].values * m(fr, 'q', p['Kq']) * fr['s_lg'].values * m(fr, 'f', p['Kf'])
        Fx = F[F5].copy()
        proj5, prm, _ = fit_apply(Fx, fn5, {'Kq': KQ, 'Kf': KF}, 'act_goals', tune_years=XG_DERIVE,
                                  init={g: {'Kq': 100, 'Kf': 40} for g in L.GROUPS})
        full = np.full(len(F), np.nan)
        full[F5.values] = proj5
        record('C5', 'goals', full, prm, years=XG_DERIVE)
        # Part B's shots x sh% split as a reference row on the same seasons
        print(f"  C5 xG/SOG league (F, 2022-23 for target 2023-24): {F.loc[(F['y'] == 2023) & (F['grp'] == 'F'), 'q_lg'].iloc[0]:.4f}"
              f"; goals per xG s: " + ', '.join(f"{y}: {lgr[(y, 'F')]:.3f}F/{lgr[(y, 'D')]:.3f}D" for y in range(2017, 2026)))

    # C6 assists separately (points = baseline goals + assists)
    proj, prm, _ = fit_apply(F, lambda fr, p: fr['base_goals'].values + m(fr, 'a1', p['K']) * L.tango(fr['age_t'].values),
                             {'K': KG}, 'act_points')
    record('C6', 'points', proj, prm)

    print('\n== 1. Derive-season RMSE (what tuning saw; lower = better) ==')
    drows = []
    for (c, st), v in cands.items():
        drows.append({'cand': c, 'stat': st, 'years': f"{L.season_name(v['years'][0])}..{L.season_name(v['years'][-1])}",
                      'base': v['derive_base'], 'cand_rmse': v['derive'], 'pct': 100 * (v['derive'] / v['derive_base'] - 1),
                      'params': json.dumps(jsonable(v['params']))})
    D = pd.DataFrame(drows)
    print(D.to_string(index=False, float_format=lambda x: f'{x:.5f}'))
    D.to_csv(os.path.join(OUT, 'derive_rmse.csv'), index=False)
    sel = {(r['cand'], r['stat']) for _, r in D.iterrows() if r['cand_rmse'] < r['base']}
    print('selected for the combined model (derive RMSE below baseline):', sorted(sel))

    # ---------------------------------------------------------------- combined model (structure from derive only)
    use = lambda c, st: (c, st) in sel  # noqa: E731

    def piece(fr, stat_num, K, w='543', toi=False, era_tag=None):
        """One projected per-game piece: Marcel per game, or TOI/game x Marcel per minute (C2)."""
        pp = stat_num.startswith('pp_')
        if toi:
            tag = era_tag or (f'r_{stat_num}_{w}' if pp else f'r_{stat_num}')
            return fr['toi_proj'].values * m(fr, tag, K)
        return m(fr, f'{stat_num}_{w}' if pp else stat_num, K)

    def age_for(fr, st):
        g = fr['grp'].iloc[0]
        if use('C4', st) or (st == 'assists' and use('C4', 'points')):
            return curve_mult(fr, curves[(st, g)], c4_lam[st][g])
        return L.tango(fr['age_t'].values)

    comb, comb_prm, comb_struct = {}, {}, {}
    # shots
    toi_s = use('C2', 'shots')
    era_s = use('C1', 'shots')

    def fn_sh(fr, p):
        if toi_s:
            b = piece(fr, 'shots', p['K'], toi=True, era_tag='r_shots_era' if era_s else None)
        else:
            b = m(fr, 'sh1' if era_s else 'sh0', p['K'])
        return b * age_for(fr, 'shots')
    comb_struct['shots'] = f"{'TOI x rate' if toi_s else 'Marcel'}{' + era' if era_s else ''}, " \
                           f"{'hockey aging' if use('C4', 'shots') else 'Tango aging'}"
    proj, prm, _ = fit_apply(F, fn_sh, {'K': KR if toi_s else KG}, 'act_shots')
    comb['shots'], comb_prm['shots'] = proj, prm
    F['comb_shots'] = proj

    def split_fn(st, toi, aging_stat):
        def fn(fr, p):
            if use('C3', st if st != 'assists' else 'points'):
                b = piece(fr, f'nonpp_{st}', p['K1'], toi=toi) + piece(fr, f'pp_{st}', p['K2'], w=p['W'], toi=toi)
            else:
                b = piece(fr, st, p['K'], toi=toi) if toi else m(fr, {'goals': 'g1', 'points': 'p1', 'assists': 'a1'}[st],
                                                                 p['K'])
            return b * age_for(fr, aging_stat)
        return fn

    def grids_for(st, toi):
        kg = KR if toi else KG
        if use('C3', st if st != 'assists' else 'points'):
            return {'K1': kg, 'K2': kg, 'W': [''.join(map(str, W)) for W in WSETS]}
        return {'K': kg}

    def init_for(st, toi):
        if use('C3', st if st != 'assists' else 'points'):
            return {g: {'K1': 2000 if toi else 100, 'K2': 2000 if toi else 100, 'W': '543'} for g in L.GROUPS}
        return None

    # goals
    toi_g = use('C2', 'goals')
    if use('C5', 'goals'):
        F5 = (F['y'] >= 2020).values
        Fx = F[F5].copy()
        proj5, prm, _ = fit_apply(Fx, lambda fr, p: fr['comb_shots'].values * m(fr, 'q', p['Kq']) * fr['s_lg'].values
                                  * m(fr, 'f', p['Kf']), {'Kq': KQ, 'Kf': KF}, 'act_goals', tune_years=XG_DERIVE,
                                  init={g: {'Kq': 100, 'Kf': 40} for g in L.GROUPS})
        full = np.full(len(F), np.nan)
        full[F5] = proj5
        comb['goals'], comb_prm['goals'] = full, prm
        comb_struct['goals'] = 'combined shots x xG/shot x finishing (C5)'
    else:
        proj, prm, _ = fit_apply(F, split_fn('goals', toi_g, 'goals'), grids_for('goals', toi_g), 'act_goals',
                                 init=init_for('goals', toi_g))
        comb['goals'], comb_prm['goals'] = proj, prm
        comb_struct['goals'] = f"{'PP split' if use('C3', 'goals') else 'one piece'}{', TOI x rate' if toi_g else ''}, " \
                               f"{'hockey aging' if use('C4', 'goals') else 'Tango aging'}"
    F['comb_goals'] = comb['goals']
    # points
    toi_p = use('C2', 'points')
    if use('C6', 'points'):
        fa = split_fn('assists', toi_p, 'assists')
        proj, prm, _ = fit_apply(F, lambda fr, p: fr['comb_goals'].values + fa(fr, p), grids_for('assists', toi_p),
                                 'act_points', init=init_for('assists', toi_p),
                                 tune_years=XG_DERIVE if use('C5', 'goals') else L.DERIVE)
        comb_struct['points'] = 'combined goals + assists (C6)' + (', assists PP split' if use('C3', 'points') else '') \
            + (', TOI x rate' if toi_p else '') + (', hockey aging' if use('C4', 'points') else ', Tango aging')
    else:
        proj, prm, _ = fit_apply(F, split_fn('points', toi_p, 'points'), grids_for('points', toi_p), 'act_points',
                                 init=init_for('points', toi_p))
        comb_struct['points'] = f"{'PP split' if use('C3', 'points') else 'one piece'}{', TOI x rate' if toi_p else ''}, " \
                                f"{'hockey aging' if use('C4', 'points') else 'Tango aging'}"
    comb['points'], comb_prm['points'] = proj, prm
    for st in STATS:
        yrs = XG_DERIVE if (st in ('goals',) and use('C5', 'goals')) or (st == 'points' and use('C6', 'points')
                                                                          and use('C5', 'goals')) else L.DERIVE
        record('COMB', st, comb[st], comb_prm[st], years=yrs)
        print(f"  combined {st}: {comb_struct[st]}; derive RMSE {cands[('COMB', st)]['derive']:.5f} vs base "
              f"{cands[('COMB', st)]['derive_base']:.5f}; params {jsonable(comb_prm[st])}")

    if derive_only:
        print('--derive-only: stopping before the test seasons')
        return
    # ---------------------------------------------------------------- 2. test
    print('\n== 2. Test seasons 2023-24..2025-26 (first and only read) ==')
    T = F[F['y'].isin(L.TEST)].copy()
    rows, verdicts = [], []
    for (c, st), v in cands.items():
        col = f'{c}_{st}'
        for grp in ('All', 'F', 'D'):
            g = T if grp == 'All' else T[T['grp'] == grp]
            for season in L.TEST + ['pooled']:
                h = g if season == 'pooled' else g[g['y'] == season]
                for meth, pc in (('marcel', f'base_{st}'), (c, col)):
                    mae, rmse, bias, r = L.wstats(h[pc], h[f'act_{st}'], h['gp'])
                    rows.append({'cand': c, 'stat': st, 'grp': grp, 'season': season if season == 'pooled'
                                 else L.season_name(season), 'method': meth, 'n': len(h), 'MAE': mae, 'RMSE': rmse,
                                 'bias': bias, 'r': r})
        for grp in ('All', 'F', 'D'):
            g = T if grp == 'All' else T[T['grp'] == grp]
            b = L.boot_diff(g['player_id'].values, g['gp'].values, g[f'act_{st}'].values, g[col].values,
                            g[f'base_{st}'].values)
            per_season = []
            for y in L.TEST:
                h = g[g['y'] == y]
                per_season.append(L.wstats(h[col], h[f'act_{st}'], h['gp'])[1] /
                                  L.wstats(h[f'base_{st}'], h[f'act_{st}'], h['gp'])[1] - 1)
            worst = max(per_season)
            passed = b['rmse_hi'] < 0 and worst <= 0.01
            verdict = 'PASS' if passed else ('FAIL (worse or tied)' if b['rmse'] >= 0 else
                                             ('FAIL (season >1% worse)' if b['rmse_hi'] < 0 else 'FAIL (no clear gain)'))
            verdicts.append({'cand': c, 'stat': st, 'grp': grp, **b, 'worst_season_rel': worst,
                             'season_rel': ' / '.join(f'{100 * x:+.1f}%' for x in per_season),
                             'verdict': verdict if grp == 'All' else '(split)'})
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(OUT, 'test_metrics.csv'), index=False)
    V = pd.DataFrame(verdicts)
    V.to_csv(os.path.join(OUT, 'test_verdicts.csv'), index=False)
    for st in STATS:
        print(f"\n-- {st}/game: pooled test, All --")
        t = R[(R['stat'] == st) & (R['grp'] == 'All') & (R['season'] == 'pooled')].drop_duplicates(['cand', 'method'])
        print(t[['cand', 'method', 'n', 'MAE', 'RMSE', 'bias', 'r']].to_string(index=False, float_format=lambda x: f'{x:.4f}'))
        print(R[(R['stat'] == st) & (R['grp'] == 'All') & (R['season'] != 'pooled')]
              .pivot_table(index='season', columns=['cand', 'method'], values='RMSE').round(4).to_string())
    print('\n-- Verdicts (RMSE candidate minus Marcel, player bootstrap 95% CI; rel = % RMSE change) --')
    for _, r in V.iterrows():
        print(f"  {r['cand']:5s} {r['stat']:7s} {r['grp']:3s} RMSE {r['rmse']:+.5f} [{r['rmse_lo']:+.5f}, {r['rmse_hi']:+.5f}]"
              f"  rel {100 * r['rel']:+.2f}% [{100 * r['rel_lo']:+.2f}, {100 * r['rel_hi']:+.2f}]  MAE {r['mae']:+.5f} "
              f"[{r['mae_lo']:+.5f}, {r['mae_hi']:+.5f}]  by season {r['season_rel']}  {r['verdict']}")

    # C5 context: the derive seasons and the test seasons on the same rows as Part B's split
    # ---------------------------------------------------------------- 3. Lightning 2025-26
    tb = T[(T['y'] == 2025) & T['teams'].astype(str).str.contains('TBL')].copy()
    cols = ['name', 'grp', 'gp']
    for st in STATS:
        tb[f'{st}_act'] = tb[f'act_{st}']
        tb[f'{st}_marcel'] = tb[f'base_{st}']
        tb[f'{st}_comb'] = tb[f'COMB_{st}']
        cols += [f'{st}_act', f'{st}_marcel', f'{st}_comb']
    tb = tb.sort_values('gp', ascending=False)
    tb[cols].to_csv(os.path.join(OUT, 'lightning_2025_26.csv'), index=False)
    print('\n== 3. Lightning 2025-26 (per game; marcel = baseline, comb = combined model) ==')
    print(tb[cols].round(3).to_string(index=False))
    for st in STATS:
        a = L.wstats(tb[f'{st}_marcel'], tb[f'{st}_act'], tb['gp'])
        b = L.wstats(tb[f'{st}_comb'], tb[f'{st}_act'], tb['gp'])
        print(f"  TBL {st}: Marcel RMSE {a[1]:.4f} bias {a[2]:+.4f} | combined RMSE {b[1]:.4f} bias {b[2]:+.4f} "
              f"({len(tb)} players)")

    with open(os.path.join(OUT, 'params.json'), 'w') as f:
        json.dump(jsonable({'toi': {'weights': toi_w, 'K': toi_prm}, 'c4_lambda': c4_lam,
                            'selected': sorted(sel), 'combined_structure': comb_struct,
                            'cands': {f'{c}|{st}': {'params': v['params'], 'derive': v['derive'],
                                                     'derive_base': v['derive_base']} for (c, st), v in cands.items()}}),
                  f, indent=1)
    F.to_csv(os.path.join(OUT, 'all_projections.csv.gz'), index=False)


if __name__ == '__main__':
    main()
