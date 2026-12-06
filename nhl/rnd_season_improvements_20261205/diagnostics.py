#!/usr/bin/env python3
"""diagnostics.py -- EXPLORATORY follow-ups after the one test read (not part of the pre-registered verdicts).

    python nhl/rnd_season_improvements_20261205/diagnostics.py > nhl/rnd_season_improvements_20261205/out/diagnostics.txt

Reads out/all_projections.csv.gz, out/params.json, out/c4_age_curves.csv (written by run_study.py).
  1. Bias vs spread: per test season, bias and bias-removed RMSE (sqrt(RMSE^2 - bias^2)) for Marcel and each candidate.
     Does a gain come from ranking players better, or only from projecting a lower level in a falling-shots era?
  2. Hockey aging (C4) vs Tango by age band on the test seasons; and the derive-season bias of both.
  3. "Best of the test-passers" (chosen WITH test knowledge, so not out of sample): shots = TOI x rate + era + hockey
     aging; goals = those shots x xG/shot x finishing; points = TOI x rate + hockey aging (no PP split).
     K's tuned on derive seasons exactly as run_study.py does.
"""
import json
import os

import numpy as np
import pandas as pd

import season_lib as L
from run_study import KG, KQ, KF, KR, XG_DERIVE, fit_apply, m

HERE = L.HERE
OUT = os.path.join(HERE, 'out')


def curve_mult_from(fr, cv, col, lam):
    ages = cv.index.values.astype(float)
    lc = np.log(cv[col].values)
    at, ab = fr['age_t'].values.astype(float), fr['age_b'].values.astype(float)
    mlt = np.exp(lam * (np.interp(at, ages, lc) - np.interp(ab, ages, lc)))
    return np.where(np.isnan(at) | np.isnan(ab), 1.0, mlt)


def main():
    pd.set_option('display.width', 220)
    F = pd.read_csv(os.path.join(OUT, 'all_projections.csv.gz'))
    P = json.load(open(os.path.join(OUT, 'params.json')))
    cv = pd.read_csv(os.path.join(OUT, 'c4_age_curves.csv'), index_col='age')
    lam = P['c4_lambda']
    T = F[F['y'].isin(L.TEST)]

    print('== 1. Bias and bias-removed RMSE by test season (All skaters) ==')
    meths = {'shots': ['base', 'C1', 'C2', 'C4', 'COMB'], 'goals': ['base', 'C2', 'C3', 'C4', 'C5', 'COMB'],
             'points': ['base', 'C2', 'C3', 'C4', 'C6', 'COMB']}
    for st, ms in meths.items():
        rows = []
        for y in L.TEST + ['pooled']:
            h = T if y == 'pooled' else T[T['y'] == y]
            for mm in ms:
                _, rmse, bias, r = L.wstats(h[f'{mm}_{st}'], h[f'act_{st}'], h['gp'])
                rows.append({'season': y, 'method': mm, 'bias': bias, 'rmse': rmse,
                             'spread': np.sqrt(max(rmse ** 2 - bias ** 2, 0))})
        R = pd.DataFrame(rows)
        print(f'\n-- {st}: bias --')
        print(R.pivot(index='season', columns='method', values='bias')[ms].round(4).to_string())
        print(f'-- {st}: bias-removed RMSE --')
        print(R.pivot(index='season', columns='method', values='spread')[ms].round(4).to_string())

    print('\n== 2. Hockey aging (C4) vs Marcel (Tango) by age in the target season, test pooled ==')
    for st in ('shots', 'goals', 'points'):
        rows = []
        for lo, hi in ((18, 23), (24, 26), (27, 29), (30, 32), (33, 45)):
            h = T[(T['age_t'] >= lo) & (T['age_t'] <= hi)]
            a, b = L.wstats(h[f'base_{st}'], h[f'act_{st}'], h['gp']), L.wstats(h[f'C4_{st}'], h[f'act_{st}'], h['gp'])
            rows.append({'age': f'{lo}-{hi}', 'n': len(h), 'marcel_bias': a[2], 'C4_bias': b[2], 'marcel_rmse': a[1],
                         'C4_rmse': b[1]})
        print(f'-- {st} --')
        print(pd.DataFrame(rows).round(4).to_string(index=False))
    Dv = F[F['y'].isin(L.DERIVE)]
    for st in ('shots', 'goals', 'points'):
        print(f"  derive seasons {st}: bias Marcel {L.wstats(Dv[f'base_{st}'], Dv[f'act_{st}'], Dv['gp'])[2]:+.4f}, "
              f"C4 {L.wstats(Dv[f'C4_{st}'], Dv[f'act_{st}'], Dv['gp'])[2]:+.4f}")

    print('\n== 3. Best of the test-passers (EXPLORATORY: chosen with test knowledge) ==')

    def age4(fr, st):
        g = fr['grp'].iloc[0]
        return curve_mult_from(fr, cv, f'{st}_{g}', lam[st][g])
    sh, prm_s, _ = fit_apply(F, lambda fr, p: fr['toi_proj'].values * m(fr, 'r_shots_era', p['K']) * age4(fr, 'shots'),
                             {'K': KR}, 'act_shots')
    F['best_shots'] = sh
    F5 = (F['y'] >= 2020).values
    Fx = F[F5].copy()
    g5, prm_g, _ = fit_apply(Fx, lambda fr, p: fr['best_shots'].values * m(fr, 'q', p['Kq']) * fr['s_lg'].values
                             * m(fr, 'f', p['Kf']), {'Kq': KQ, 'Kf': KF}, 'act_goals', tune_years=XG_DERIVE,
                             init={g: {'Kq': 100, 'Kf': 40} for g in L.GROUPS})
    F['best_goals'] = np.nan
    F.loc[F5, 'best_goals'] = g5
    pt, prm_p, _ = fit_apply(F, lambda fr, p: fr['toi_proj'].values * m(fr, 'r_points', p['K']) * age4(fr, 'points'),
                             {'K': KR}, 'act_points')
    F['best_points'] = pt
    print('  params:', {'shots': prm_s, 'goals': prm_g, 'points': prm_p})
    T = F[F['y'].isin(L.TEST)]
    for st in ('shots', 'goals', 'points'):
        mae, rmse, bias, r = L.wstats(T[f'best_{st}'], T[f'act_{st}'], T['gp'])
        b = L.boot_diff(T['player_id'].values, T['gp'].values, T[f'act_{st}'].values, T[f'best_{st}'].values,
                        T[f'base_{st}'].values)
        per = [L.wstats(h[f'best_{st}'], h[f'act_{st}'], h['gp'])[1] / L.wstats(h[f'base_{st}'], h[f'act_{st}'],
                                                                                 h['gp'])[1] - 1
               for _, h in T.groupby('y')]
        print(f"  {st:7s} MAE {mae:.4f} RMSE {rmse:.4f} bias {bias:+.4f} r {r:.3f} | vs Marcel RMSE {100 * b['rel']:+.2f}% "
              f"[{100 * b['rel_lo']:+.2f}, {100 * b['rel_hi']:+.2f}]  by season "
              + ' / '.join(f'{100 * x:+.1f}%' for x in per))
    T[['y', 'player_id', 'name', 'teams', 'grp', 'gp'] + [f'best_{s}' for s in ('shots', 'goals', 'points')]].to_csv(
        os.path.join(OUT, 'best_of_passers_test.csv'), index=False)


if __name__ == '__main__':
    main()
