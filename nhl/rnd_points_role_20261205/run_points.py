#!/usr/bin/env python3
"""run_points.py -- points/game vs Marcel by modelling role and teammates (PREREG.md, frozen 2026-12-05 17:59 UTC).

    python nhl/rnd_points_role_20261205/run_points.py [--derive-only] > out/run_points.txt

Needs: cache_stats/ (fetch_stats.py) and the season study's rebuilt outputs in
../rnd_season_improvements_20261205/out/ (ixg_player_season.csv + all_projections.csv.gz from its build_ixg.py and
run_study.py, unchanged). Stages:
  0. Data checks; Marcel (M) and the season-study combined points (S) / goals (G) reproduce the published numbers.
  1. Tune R, A, A0, B, C, D on derive targets 2013-14..2022-23 (A/A0 points only gradable on 2020-22).
  2. Combined structure from derive numbers only.
  3. Test 2023-24..2025-26 once: vs M (pass rule 1), vs R (rule 2), vs S; per season, F/D, bias removed.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.join(HERE, '..', 'rnd_season_improvements_20261205')
sys.path.insert(0, SS)
import season_lib as L  # noqa: E402
import run_study as RS  # noqa: E402

OUT = os.path.join(HERE, 'out')
CACHE = os.path.join(HERE, 'cache_stats')
m, fit_apply, curve_mult, attach = RS.m, RS.fit_apply, RS.curve_mult, RS.attach
KR = list(range(0, 8001, 100))
KGF = list(range(0, 20001, 250))
KSH = list(range(0, 1001, 10))
KPT = list(range(0, 301, 5))
KPP = list(range(0, 3001, 25))
BETA = [round(0.1 * i, 1) for i in range(16)]
RHO = [round(0.1 * i, 1) for i in range(11)]
LAM = 0.75                                    # season study hockey-aging strength (points and assists), frozen
TOI_W, TOI_K = '310', {'F': 15, 'D': 20}       # season study TOI/game projection, frozen
DERIVE, TEST, XGD = L.DERIVE, L.TEST, [2020, 2021, 2022]
AGE543 = '--age-543' in sys.argv[1:]
SUF = '_age543' if AGE543 else ''
ALIAS = {'WPG': 'ATL', 'UTA': 'ARI', 'ARI': 'PHX'}   # franchise moves for prior-season team lookups


# ------------------------------------------------------------------------------------------------- data
def load_report(name):
    rows = []
    for f in sorted(glob.glob(os.path.join(CACHE, name, '*.json'))):
        rows += json.load(open(f))['data']
    x = pd.DataFrame(rows)
    x['season_start'] = x['seasonId'] // 10000
    return x


def load_all():
    d = L.load(os.path.join(SS, 'out', 'ixg_player_season.csv'))
    gfa = load_report('skater_goalsForAgainst')
    toi = load_report('skater_timeonice')
    spg = load_report('skater_scoringpergame')
    s = gfa[['playerId', 'season_start', 'evenStrengthGoalsFor', 'powerPlayGoalFor', 'shortHandedGoalsFor',
             'gamesPlayed']].merge(toi[['playerId', 'season_start', 'ppTimeOnIce', 'timeOnIce']],
                                   on=['playerId', 'season_start'], how='outer') \
        .merge(spg[['playerId', 'season_start', 'totalPrimaryAssists', 'totalSecondaryAssists', 'assists']],
               on=['playerId', 'season_start'], how='outer')
    assert not s.duplicated(['playerId', 'season_start']).any()
    s = s.rename(columns={'playerId': 'player_id', 'gamesPlayed': 'api_gp', 'assists': 'api_assists'})
    # the API leaves on-ice GF null for ~25 fringe skater-seasons a year (1-2 GP, 0 points): on-ice zero
    s['ongf'] = s[['evenStrengthGoalsFor', 'powerPlayGoalFor', 'shortHandedGoalsFor']].fillna(0).sum(axis=1)
    s['prim_a'] = s['totalPrimaryAssists']
    s['sec_a'] = s['totalSecondaryAssists']
    s['pp_toi'] = s['ppTimeOnIce'] / 60.0
    s['api_toi'] = s['timeOnIce'] / 60.0
    d = d.merge(s[['player_id', 'season_start', 'ongf', 'prim_a', 'sec_a', 'pp_toi', 'api_toi', 'api_gp', 'api_assists']],
                on=['player_id', 'season_start'], how='left')
    d['nonpp_toi'] = (d['toi'] - d['pp_toi']).clip(lower=0)
    d['open_team'] = d['teams'].astype(str).str.split(',').str[0]
    d['last_team'] = d['teams'].astype(str).str.split(',').str[-1]
    # team scoring relative to league, per season
    tl = {t['id']: t['triCode'] for t in json.load(open(os.path.join(CACHE, 'team_list.json')))['data']}
    ts = load_report('team_summary')
    ts['tri'] = ts['teamId'].map(tl)
    lg = ts.groupby('season_start').apply(lambda g: g['goalsFor'].sum() / g['gamesPlayed'].sum())
    ts['rel'] = ts['goalsFor'] / ts['gamesPlayed'] / ts['season_start'].map(lg)
    rel = {(r.tri, r.season_start): r.rel for r in ts.itertuples()}
    return d, rel, ts


def data_checks(d, rel, ts):
    x = d[d['season_start'] <= 2025]
    print('== 0. Data checks ==')
    for s, g in x.groupby('season_start'):
        cov = g['ongf'].notna().mean()
        print(f"  {s}: skaters {len(g)}, stats-API matched {cov:.4f}, gp equal {(g['api_gp'] == g['gp']).mean():.4f}, "
              f"assists = prim+sec {((g['prim_a'] + g['sec_a']) == g['assists']).mean():.4f}, "
              f"|toi csv - api| > 1 min/gp {((g['toi'] - g['api_toi']).abs() / g['gp'].clip(lower=1) > 1).sum()}, "
              f"teams {ts[ts['season_start'] == s]['tri'].nunique()}, team-abbr unmatched "
              f"{sorted(set(g['open_team']) - set(ts[ts['season_start'] == s]['tri']))}")


def rel_lookup(rel, T, s):
    if (T, s) in rel:
        return rel[(T, s)]
    if T in ALIAS and (ALIAS[T], s) in rel:
        return rel[(ALIAS[T], s)]
    return 1.0                                          # expansion team (VGK 2016, SEA 2020): league average


def wstat(F, proj, act, years):
    r = F['y'].isin(years).values & ~np.isnan(proj)
    e = proj[r] - F.loc[r, act].values
    return float(np.sqrt((F.loc[r, 'gp'].values * e ** 2).sum() / F.loc[r, 'gp'].sum()))


# ------------------------------------------------------------------------------------------------- main
def main():
    derive_only = '--derive-only' in sys.argv[1:]
    pd.set_option('display.width', 220)
    d, rel, ts = load_all()
    data_checks(d, rel, ts)
    F = RS.build_frame(d)
    tgt = d.set_index(['season_start', 'player_id'])
    key = list(zip(F['y'], F['player_id']))
    F['act_pptoi'] = (tgt['pp_toi'] / tgt['gp']).reindex(key).values
    F['open_team'] = tgt['open_team'].reindex(key).values
    prev_last = d.set_index(['season_start', 'player_id'])['last_team']
    F['prev_last_team'] = prev_last.reindex(list(zip(F['y'] - 1, F['player_id']))).values

    # season-study rebuilt projections (unchanged code): Marcel, combined goals (G), combined points (S), TOI proj
    ap_path = os.environ.get('POINTS_DEBUG_AP') or os.path.join(SS, 'out', 'all_projections.csv.gz')
    ap = pd.read_csv(ap_path,
                     usecols=['y', 'player_id', 'base_points', 'base_goals', 'COMB_goals', 'COMB_points', 'toi_proj'])
    F = F.merge(ap, on=['y', 'player_id'], how='left', validate='1:1')
    if AGE543:   # audit fix: the season study's age_b (age the rate was earned at) is 5/4/3 x games; attach() keeps the
        attach(F, d, 'rp', 'points', exp='toi', era=True)   # first call's age_b, which as first run was the 3/1/0 TOI piece
    attach(F, d, 'toi_310', 'toi', exp='gp', weights=(3, 1, 0))
    tp = np.where(F['grp'] == 'F', m(F, 'toi_310', TOI_K['F']), m(F, 'toi_310', TOI_K['D']))
    print(f"  TOI projection recomputed vs season study: max |diff| {np.nanmax(np.abs(tp - F['toi_proj'])):.2e}")
    curves = {(st, g): RS.age_curve(d, st, g) for st in ('points', 'assists') for g in L.GROUPS}

    def age(fr, st):
        return curve_mult(fr, curves[(st, fr['grp'].iloc[0])], LAM)

    T = F[F['y'].isin(TEST)]
    if os.environ.get('POINTS_DEBUG_AP'):
        assert derive_only, 'debug stub only with --derive-only'
    print('\n  reproduction on the pooled test (published: Marcel points 0.1440, S 0.1421, G goals 0.0724):')
    for c, a in (('base_points', 'act_points'), ('COMB_points', 'act_points'), ('COMB_goals', 'act_goals'),
                 ('base_goals', 'act_goals')):
        print(f"    {c:12s} n {T[c].notna().sum()}  RMSE {L.wstats(T[c], T[a], T['gp'])[1]:.4f}")
    assert len(T) == 2351 and round(L.wstats(T['base_points'], T['act_points'], T['gp'])[1], 4) == 0.1440
    assert os.environ.get('POINTS_DEBUG_AP') or round(L.wstats(T['COMB_points'], T['act_points'], T['gp'])[1], 4) == 0.1421
    assert os.environ.get('POINTS_DEBUG_AP') or round(L.wstats(T['COMB_goals'], T['act_goals'], T['gp'])[1], 4) == 0.0724

    # ---------------------------------------------------------------- pieces (prior seasons only)
    attach(F, d, 'rp', 'points', exp='toi', era=True)
    attach(F, d, 'ra', 'assists', exp='toi', era=True)
    attach(F, d, 'gf', 'ongf', exp='toi', era=True)
    attach(F, d, 'pa', 'prim_a', exp='ongf', era=False)
    attach(F, d, 'sa', 'sec_a', exp='ongf', era=False)
    attach(F, d, 'npp', 'nonpp_points', exp='nonpp_toi', era=True)
    attach(F, d, 'ppr', 'pp_points', exp='pp_toi', era=True)
    for W in RS.WSETS:
        attach(F, d, 'pt' + ''.join(map(str, W)), 'pp_toi', exp='gp', weights=W, era=True)
    res = {}

    def rec(name, proj, params, years):
        F[name] = proj
        res[name] = {'params': params, 'years': years}

    # R: TOI x points/min x hockey aging
    projR, pR, _ = fit_apply(F, lambda fr, p: fr['toi_proj'].values * m(fr, 'rp', p['K']) * age(fr, 'points'),
                             {'K': KR}, 'act_points')
    rec('R', projR, pR, DERIVE)
    # A0: G + TOI x assists/min x assists aging (assists K tuned on assists error)
    projA0a, pA0, _ = fit_apply(F, lambda fr, p: fr['toi_proj'].values * m(fr, 'ra', p['K']) * age(fr, 'assists'),
                                {'K': KR}, 'act_assists')
    rec('A0', F['COMB_goals'].values + projA0a, pA0, XGD)
    # A: G + TOI x onGF/min x (primary + secondary share) x assists aging
    def fnA(fr, p):
        return fr['toi_proj'].values * m(fr, 'gf', p['Kgf']) * (m(fr, 'pa', p['Kp']) + m(fr, 'sa', p['Ks'])) \
            * age(fr, 'assists')
    projAa, pA, _ = fit_apply(F, fnA, {'Kgf': KGF, 'Kp': KSH, 'Ks': KSH}, 'act_assists',
                              init={g: {'Kgf': 3000, 'Kp': 100, 'Ks': 100} for g in L.GROUPS})
    rec('A', F['COMB_goals'].values + projAa, pA, XGD)
    F['A_assists'], F['A0_assists'] = projAa, projA0a
    print('\n== 1. Derive tuning ==')
    print(f"  R K (min): {pR}")
    print(f"  A0 assists K: {pA0}; A assists Kgf/Kp/Ks: {pA}")
    print(f"  derive assists RMSE 2013-22: A0-style {wstat(F, projA0a, 'act_assists', DERIVE):.5f}, "
          f"A {wstat(F, projAa, 'act_assists', DERIVE):.5f}")

    # C: PP TOI role x PP rate + non-PP TOI x non-PP rate
    best = None
    for W in RS.WSETS:
        w = ''.join(map(str, W))
        pr_, prm_, dr_ = fit_apply(F, lambda fr, p, w=w: m(fr, f'pt{w}', p['Kpt']), {'Kpt': KPT}, 'act_pptoi')
        print(f"  C PP TOI/game weights {W}: derive RMSE {dr_:.4f} min, K {dict((g, v['Kpt']) for g, v in prm_.items())}")
        if best is None or dr_ < best[2]:
            best = (w, prm_, dr_, pr_)
    F['pptoi_proj'] = best[3]
    F['nppt_proj'] = (F['toi_proj'] - F['pptoi_proj']).clip(lower=0)
    _, _, dr0 = fit_apply(F, lambda fr, p: m(fr, 'pt543', p['Kpt']), None, 'act_pptoi',
                          fixed={g: {'Kpt': 0} for g in L.GROUPS})
    print(f"  C PP TOI chosen: weights {best[0]}, K {best[1]}; derive RMSE {best[2]:.4f} (5/4/3 unregressed {dr0:.4f})")
    projC, pC, _ = fit_apply(F, lambda fr, p: (fr['nppt_proj'].values * m(fr, 'npp', p['K1']) + fr['pptoi_proj'].values
                                               * m(fr, 'ppr', p['K2'])) * age(fr, 'points'),
                             {'K1': KR, 'K2': KPP}, 'act_points', init={g: {'K1': 1500, 'K2': 300} for g in L.GROUPS})
    rec('C', projC, {'pptoi': {'W': best[0], 'K': best[1]}, 'rates': pC}, DERIVE)

    # B: roster-level teammate quality. r_j / w_j for every skater-season 2011..2025 from prior seasons only.
    tq = {}                                      # (team, s) -> (sum w r, sum w); plus per player (s, pid) -> (w, r, team)
    pw = {}
    for s in range(2011, 2026):
        cur = d[(d['season_start'] == s) & (d['gp'] > 0)].set_index('player_id')
        P = L.pieces(d, s, 'points', 'toi', (5, 4, 3), era=True).reindex(cur.index)
        Pt = L.pieces(d, s, 'toi', 'gp', (3, 1, 0), era=False).reindex(cur.index)
        g = cur['grp'].values
        KrA = np.where(g == 'F', pR['F']['K'], pR['D']['K'])
        rate = (P['wx'].fillna(0).values + KrA * P['lg'].values) / (P['we'].fillna(0).values + KrA)
        has = P['we'].fillna(0).values > 0
        ages = pd.DataFrame({'age_t': P['age_t'].values, 'age_b': P['age_b'].values, 'grp': g})
        am = np.ones(len(cur))
        for gg in L.GROUPS:
            sel = (g == gg) & has
            am[sel] = curve_mult(ages[sel], curves[('points', gg)], LAM)
        r = np.where(has, rate / P['lg'].values * am, 1.0)
        lg_toi = {gg: d[(d['season_start'] == s - 1) & (d['grp'] == gg)]['toi'].sum() /
                  d[(d['season_start'] == s - 1) & (d['grp'] == gg)]['gp'].sum() for gg in L.GROUPS}
        KtA = np.where(g == 'F', TOI_K['F'], TOI_K['D'])
        tproj = np.where(Pt['we'].fillna(0).values > 0,
                         (Pt['wx'].fillna(0).values + KtA * Pt['lg'].values) / (Pt['we'].fillna(0).values + KtA),
                         [lg_toi[gg] for gg in g])
        gprev = d[(d['season_start'] == s - 1)].set_index('player_id')['gp'].reindex(cur.index).fillna(0).values
        w = tproj * np.where(gprev > 0, np.minimum(gprev, 82), 10)
        for pid, team, wi, ri in zip(cur.index, cur['open_team'], w, r):
            pw[(s, pid)] = (wi, ri, team)
            a, b = tq.get((team, s), (0.0, 0.0))
            tq[(team, s)] = (a + wi * ri, b + wi)

    def TQ(team, s, pid):
        a, b = tq.get((team, s), (np.nan, np.nan))
        if (s, pid) in pw and pw[(s, pid)][2] == team:
            wi, ri, _ = pw[(s, pid)]
            a, b = a - wi * ri, b - wi
        return a / b if b and b > 0 else np.nan

    def hist(y, pid, fn):
        num = den = 0.0
        for s, wt in zip((y - 1, y - 2, y - 3), (5, 4, 3)):
            if (s, pid) not in tgt.index:
                continue
            row = tgt.loc[(s, pid)]
            if row['gp'] <= 0:
                continue
            v = fn(row['open_team'], s, pid)
            if v is None or np.isnan(v):
                continue
            num += wt * row['toi'] * v
            den += wt * row['toi']
        return num / den if den > 0 else np.nan

    F['tq_new'] = [TQ(t, y, p) for t, y, p in zip(F['open_team'], F['y'], F['player_id'])]
    F['tq_new_prev'] = [TQ(t, y, p) for t, y, p in zip(F['prev_last_team'], F['y'], F['player_id'])]
    F['tq_old'] = [hist(y, p, TQ) for y, p in zip(F['y'], F['player_id'])]
    relf = lambda T, s, pid: rel_lookup(rel, T, s)  # noqa: E731
    F['rel_prev_new'] = [rel_lookup(rel, t, y - 1) for t, y in zip(F['open_team'], F['y'])]
    F['rel_prev_sens'] = [rel_lookup(rel, t, y - 1) for t, y in zip(F['prev_last_team'], F['y'])]
    F['rel_hist'] = [hist(y, p, relf) for y, p in zip(F['y'], F['player_id'])]
    for c in ('tq_new', 'tq_old', 'tq_new_prev', 'rel_hist'):
        print(f"  {c}: missing {F[c].isna().mean():.4f}, mean {F[c].mean():.3f}, sd {F[c].std():.3f}")
    F['tqB'] = (F['tq_new'] / F['tq_old']).fillna(1.0)
    F['tqB_sens'] = (F['tq_new_prev'] / F['tq_old']).fillna(1.0)
    print(f"  B ratio TQ_new/TQ_old: sd {F['tqB'].std():.3f}, 5-95% {F['tqB'].quantile(.05):.3f}..{F['tqB'].quantile(.95):.3f}"
          f"; changed team {(F['open_team'] != F['prev_last_team']).mean():.3f} of rows")

    projB, pB, _ = fit_apply(F, lambda fr, p: fr['R'].values * fr['tqB'].values ** p['beta'], {'beta': BETA}, 'act_points',
                             init={g: {'beta': 0.5} for g in L.GROUPS})
    rec('B', projB, pB, DERIVE)

    def dmult(fr, p, col='rel_prev_new'):
        P_ = 1 + p['rho'] * (fr[col].values - 1)
        H_ = fr['rel_hist'].fillna(1.0).values
        return (P_ / H_) ** p['beta']
    projD, pD, _ = fit_apply(F, lambda fr, p: fr['R'].values * dmult(fr, p), {'rho': RHO, 'beta': BETA}, 'act_points',
                             init={g: {'rho': 0.5, 'beta': 0.5} for g in L.GROUPS})
    rec('D', projD, pD, DERIVE)
    # sensitivities (B, D with T_new = last team of the prior season), same tuning
    projBs, pBs, _ = fit_apply(F, lambda fr, p: fr['R'].values * fr['tqB_sens'].values ** p['beta'], {'beta': BETA},
                               'act_points', init={g: {'beta': 0.5} for g in L.GROUPS})
    rec('B_sens', projBs, pBs, DERIVE)
    projDs, pDs, _ = fit_apply(F, lambda fr, p: fr['R'].values * dmult(fr, p, 'rel_prev_sens'), {'rho': RHO, 'beta': BETA},
                               'act_points', init={g: {'rho': 0.5, 'beta': 0.5} for g in L.GROUPS})
    rec('D_sens', projDs, pDs, DERIVE)

    # derive table
    rows = []
    for name in ('R', 'A0', 'A', 'B', 'C', 'D', 'B_sens', 'D_sens'):
        for yrs, lab in ((DERIVE, '2013-22'), (XGD, '2020-22')):
            if name in ('A', 'A0') and lab == '2013-22':
                continue
            rows.append({'method': name, 'years': lab, 'rmse': wstat(F, F[name].values, 'act_points', yrs),
                         'marcel': wstat(F, F['base_points'].values, 'act_points', yrs),
                         'R': wstat(F, F['R'].values, 'act_points', yrs),
                         'S': wstat(F, F['COMB_points'].values, 'act_points', yrs),
                         'params': json.dumps(RS.jsonable(res[name]['params']))})
    D_ = pd.DataFrame(rows)
    D_['vs_M_%'] = 100 * (D_['rmse'] / D_['marcel'] - 1)
    D_['vs_R_%'] = 100 * (D_['rmse'] / D_['R'] - 1)
    print('\n  Derive-season points RMSE (what tuning saw):')
    print(D_.to_string(index=False, float_format=lambda x: f'{x:.5f}'))
    D_.to_csv(os.path.join(OUT, 'derive_points' + SUF + '.csv'), index=False)

    # ---------------------------------------------------------------- 2. combined structure (derive only)
    d2022 = {n: wstat(F, F[n].values, 'act_points', XGD) for n in ('R', 'C', 'A')}
    base_name = min(d2022, key=d2022.get)
    dR = wstat(F, F['R'].values, 'act_points', DERIVE)
    mults = [n for n in ('B', 'D') if wstat(F, F[n].values, 'act_points', DERIVE) < dR]
    print(f"\n== 2. Combined: base by 2020-22 derive RMSE {d2022} -> {base_name}; multipliers that lowered 2013-22 "
          f"derive RMSE vs R: {mults}")
    F['comb_base'] = F[base_name].values

    def fn_comb(fr, p):
        out = fr['comb_base'].values.copy()
        if 'B' in mults:
            out = out * fr['tqB'].values ** p['bB']
        if 'D' in mults:
            out = out * dmult(fr, {'rho': p['rho'], 'beta': p['bD']})
        return out
    grids = {}
    if 'B' in mults:
        grids['bB'] = BETA
    if 'D' in mults:
        grids.update({'rho': RHO, 'bD': BETA})
    if grids:
        yrs = XGD if base_name == 'A' else DERIVE
        Fx = F[F['comb_base'].notna()].copy() if base_name == 'A' else F
        projX, pX, _ = fit_apply(Fx, fn_comb, grids, 'act_points', tune_years=yrs,
                                 init={g: {k: 0.5 for k in grids} for g in L.GROUPS})
        full = np.full(len(F), np.nan)
        full[F['comb_base'].notna().values if base_name == 'A' else np.ones(len(F), bool)] = projX
        rec('COMBINED', full, pX, yrs)
    else:
        rec('COMBINED', F['comb_base'].values, {}, XGD if base_name == 'A' else DERIVE)
    print(f"  combined = {base_name}{' x ' + ' x '.join(mults) if mults else ''}; params {res['COMBINED']['params']}; "
          f"derive RMSE {wstat(F, F['COMBINED'].values, 'act_points', res['COMBINED']['years']):.5f}")
    with open(os.path.join(OUT, 'params' + SUF + '.json'), 'w') as f:
        json.dump(RS.jsonable({k: v for k, v in res.items()}) | {'combined_base': base_name, 'combined_mults': mults},
                  f, indent=1)
    if derive_only:
        print('--derive-only: stopping before the test seasons')
        return

    # ---------------------------------------------------------------- 3. test (first and only read of candidates)
    print('\n== 3. Test 2023-24..2025-26 (points/game) ==')
    T = F[F['y'].isin(TEST)].copy()
    T['M'], T['S'] = T['base_points'], T['COMB_points']
    methods = ['M', 'S', 'R', 'A0', 'A', 'B', 'C', 'D', 'COMBINED', 'B_sens', 'D_sens']
    assert all(T[c].notna().all() for c in methods), {c: int(T[c].isna().sum()) for c in methods}
    rows, ver = [], []
    for grp in ('All', 'F', 'D'):
        g = T if grp == 'All' else T[T['grp'] == grp]
        for c in methods:
            for season in TEST + ['pooled']:
                h = g if season == 'pooled' else g[g['y'] == season]
                mae, rmse, bias, r = L.wstats(h[c], h['act_points'], h['gp'])
                e = h[c] - h['act_points']
                rmse_nb = np.sqrt((h['gp'] * (e - bias) ** 2).sum() / h['gp'].sum())
                rows.append({'grp': grp, 'method': c, 'season': season if season == 'pooled' else L.season_name(season),
                             'n': len(h), 'MAE': mae, 'RMSE': rmse, 'bias': bias, 'r': r, 'RMSE_bias_removed': rmse_nb})
        for c in methods[1:]:
            out = {'grp': grp, 'method': c}
            for ref in ('M', 'R', 'S'):
                if ref == c:
                    continue
                b = L.boot_diff(g['player_id'].values, g['gp'].values, g['act_points'].values, g[c].values, g[ref].values)
                per = [L.wstats(g[g['y'] == y][c], g[g['y'] == y]['act_points'], g[g['y'] == y]['gp'])[1] /
                       L.wstats(g[g['y'] == y][ref], g[g['y'] == y]['act_points'], g[g['y'] == y]['gp'])[1] - 1
                       for y in TEST]
                out.update({f'{ref}_rel': b['rel'], f'{ref}_lo': b['rel_lo'], f'{ref}_hi': b['rel_hi'],
                            f'{ref}_rmse_hi': b['rmse_hi'], f'{ref}_seasons': ' / '.join(f'{100 * x:+.1f}' for x in per),
                            f'{ref}_worst': max(per)})
            if c != 'R' and c not in ('M', 'S'):
                r1 = out['M_rmse_hi'] < 0 and out['M_worst'] <= 0.01
                r2 = out['R_rmse_hi'] < 0 and out['R_worst'] <= 0.01
                out['verdict'] = 'PASS' if (r1 and r2) else ('beats Marcel only through R' if r1 else 'FAIL')
            elif c == 'R':
                r1 = out['M_rmse_hi'] < 0 and out['M_worst'] <= 0.01
                out['verdict'] = ('beats Marcel' if r1 else 'does not beat Marcel') + ' (reference, test-informed)'
            else:
                r1 = out['M_rmse_hi'] < 0 and out['M_worst'] <= 0.01
                out['verdict'] = ('beats Marcel' if r1 else 'FAIL') + ' (season study, known)'
            ver.append(out)
    Rm = pd.DataFrame(rows)
    Rm.to_csv(os.path.join(OUT, 'test_metrics' + SUF + '.csv'), index=False)
    V = pd.DataFrame(ver)
    V.to_csv(os.path.join(OUT, 'test_verdicts' + SUF + '.csv'), index=False)
    print(Rm[(Rm['grp'] == 'All')].pivot_table(index='method', columns='season', values='RMSE', sort=False)
          .round(4).to_string())
    print('\n  pooled, All:')
    print(Rm[(Rm['grp'] == 'All') & (Rm['season'] == 'pooled')][['method', 'n', 'MAE', 'RMSE', 'bias', 'r',
                                                                  'RMSE_bias_removed']]
          .to_string(index=False, float_format=lambda x: f'{x:.4f}'))
    mnb = Rm[(Rm['grp'] == 'All') & (Rm['season'] == 'pooled') & (Rm['method'] == 'M')]['RMSE_bias_removed'].iloc[0]
    print('  bias-removed RMSE change vs Marcel (bias-removed): ' + ', '.join(
        f"{r.method} {100 * (r.RMSE_bias_removed / mnb - 1):+.2f}%" for r in
        Rm[(Rm['grp'] == 'All') & (Rm['season'] == 'pooled')].itertuples()))
    print('\n  Verdicts (% RMSE change, player-bootstrap 95% CI; seasons = 2023-24 / 2024-25 / 2025-26):')
    for _, r in V.iterrows():
        line = f"  {r['grp']:3s} {r['method']:9s} vs M {100 * r['M_rel']:+.2f}% [{100 * r['M_lo']:+.2f}, {100 * r['M_hi']:+.2f}]" \
               f" ({r['M_seasons']})"
        if r['method'] != 'R':
            line += f" | vs R {100 * r['R_rel']:+.2f}% [{100 * r['R_lo']:+.2f}, {100 * r['R_hi']:+.2f}] ({r['R_seasons']})"
        if r['method'] != 'S':
            line += f" | vs S {100 * r['S_rel']:+.2f}% [{100 * r['S_lo']:+.2f}, {100 * r['S_hi']:+.2f}]"
        print(line + (f"  {r['verdict']}" if r['grp'] == 'All' else ''))
    # assists piece check (A vs A0) on test
    for c in ('A_assists', 'A0_assists'):
        print(f"  test assists/game RMSE {c}: {L.wstats(T[c], T['act_assists'], T['gp'])[1]:.4f}")
    T[['y', 'player_id', 'name', 'grp', 'gp', 'act_points'] + methods].to_csv(os.path.join(OUT, 'test_rows' + SUF + '.csv'),
                                                                             index=False)


if __name__ == '__main__':
    main()
