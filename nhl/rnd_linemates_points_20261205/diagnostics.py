#!/usr/bin/env python3
"""diagnostics.py -- follow-ups on the single test read (run AFTER run_linemates.py; not part of the pass rules).

    python nhl/rnd_linemates_points_20261205/diagnostics.py > out/diagnostics.txt

1. Attribution (preregistered as a diagnostic): L2 vs L2_0 = the linemate prior inside L2; L2_0 vs R = the on-ice
   decomposition (5v5 TOI x on-ice GF x IPP + non-5v5) without linemates; L3 vs L2 = the PP split on top.
2. Exploratory (added after the test read): rho grid widened to 0..3 (run_linemates.py --rho-wide), because the
   preregistered grid's top value 1.5 was chosen for F and D.
3. Where L2's gain over R sits: by projected-TOI tercile and by q_new tercile.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'rnd_season_improvements_20261205'))
import season_lib as L  # noqa: E402

OUT = os.path.join(HERE, 'out')


def cmp(T, a, b, label=''):
    out = []
    for g, h in (('All', T), ('F', T[T['grp'] == 'F']), ('D', T[T['grp'] == 'D'])):
        bd = L.boot_diff(h['player_id'].values, h['gp'].values, h['act_points'].values, h[a].values, h[b].values)
        per = [L.wstats(h[h['y'] == y][a], h[h['y'] == y]['act_points'], h[h['y'] == y]['gp'])[1] /
               L.wstats(h[h['y'] == y][b], h[h['y'] == y]['act_points'], h[h['y'] == y]['gp'])[1] - 1 for y in L.TEST]
        out.append(f"{g} {100 * bd['rel']:+.2f}% [{100 * bd['rel_lo']:+.2f}, {100 * bd['rel_hi']:+.2f}] "
                   f"({' / '.join(f'{100 * x:+.1f}' for x in per)})")
    print(f"  {label or a + ' vs ' + b}: " + ' | '.join(out))


def main():
    T = pd.read_csv(os.path.join(OUT, 'test_rows.csv'))
    print('== 1. Attribution on the test (player bootstrap, seasons 2023-24 / 2024-25 / 2025-26) ==')
    cmp(T, 'L2', 'L2_0', 'L2 vs L2_0 (linemate prior)')
    cmp(T, 'L2_0', 'R', 'L2_0 vs R (on-ice decomposition, no linemates)')
    cmp(T, 'L3', 'L2', 'L3 vs L2 (PP split)')
    cmp(T, 'L1a', 'R', 'L1a vs R')
    p = os.path.join(OUT, 'test_rows_rhowide.csv')
    if os.path.exists(p):
        W = pd.read_csv(p)
        print('\n== 2. Exploratory: rho grid 0..3 (tuned on 2018-22 only; chosen after the test was seen) ==')
        W = W.merge(T[['y', 'player_id', 'L2', 'L3', 'L2_0']].rename(columns={'L2': 'L2_pre', 'L3': 'L3_pre', 'L2_0': 'L2_0_pre'}),
                    on=['y', 'player_id'])
        cmp(W, 'L2', 'M', 'L2 wide vs M')
        cmp(W, 'L2', 'R', 'L2 wide vs R')
        cmp(W, 'L3', 'R', 'L3 wide vs R')
        cmp(W, 'L2', 'L2_pre', 'L2 wide vs L2 prereg')
    print('\n== 3. L2 vs R by group (RMSE change, no CI) ==')
    T['tert_q'] = pd.qcut(T['q_new'], 3, labels=['low q_new', 'mid q_new', 'high q_new'])
    T['tert_R'] = pd.qcut(T['R'], 3, labels=['low R', 'mid R', 'high R'])
    for col in ('tert_q', 'tert_R'):
        for k, h in T.groupby(col, observed=True):
            r2 = L.wstats(h['L2'], h['act_points'], h['gp'])
            rr = L.wstats(h['R'], h['act_points'], h['gp'])
            print(f"  {k:11s} n {len(h)}: L2 {100 * (r2[1] / rr[1] - 1):+.2f}% vs R; bias R {rr[2]:+.4f}, L2 {r2[2]:+.4f}")


if __name__ == '__main__':
    main()
