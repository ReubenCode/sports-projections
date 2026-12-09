#!/usr/bin/env python3
"""posthoc.py -- EXPLORATORY (not pre-registered; decided after reading out/analyze.txt).

    python3 nhl/rnd_nhl_shot_speed_20261209/posthoc.py > nhl/rnd_nhl_shot_speed_20261209/out/posthoc.txt

Why: PREREG test (b) has no shot-mix controls, so "speed adds to prior finishing next season" could be a lasting xG
mispricing by shooter type (tips, slap share, PP share, off-wing) that speed only indexes. Here every (b) model also gets
the season-s shot-mix controls of model C (covered + not covered, z within season x group). Same CV, same bootstrap
(B = 2,000 over players, seed 1). Also: forwards only.
"""
import numpy as np
import pandas as pd

import analyze as A


def cv_mix(pr, speeds):
    s = pr['s'].values
    y, w = pr['y'].values, pr['w'].values
    mix = np.column_stack([pr['zc_' + c].values for c in A.MODELS['C']])
    base = np.column_stack([np.ones(len(pr)), pr['isD'].values, mix])
    names = ['mix', 'P'] + [f'S:{sp}' for sp in speeds] + [f'PS:{sp}' for sp in speeds]
    preds = {nm: np.full(len(pr), np.nan) for nm in ['pos'] + names}
    arr = {c: pr[c].values for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1', 'n_s', 'P_raw']}
    for k in sorted(set(s)):
        tr, te = s != k, s == k
        K, _, _ = A.split_half_K(*(arr[c][tr] for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1', 'n_s']))
        P = arr['P_raw'] * arr['n_s'] / (arr['n_s'] + K)
        feats = {'pos': base[:, :2], 'mix': base, 'P': np.column_stack([base, P])}
        for sp in speeds:
            z = pr['z_' + sp].values
            feats[f'S:{sp}'] = np.column_stack([base, z])
            feats[f'PS:{sp}'] = np.column_stack([base, P, z])
        for nm, X in feats.items():
            preds[nm][te] = X[te] @ A.wls(X[tr], y[tr], w[tr])
    sse = {nm: float((w * (y - p) ** 2).sum()) for nm, p in preds.items()}
    return {nm: 1 - sse[nm] / sse['pos'] for nm in names}


def run(pr, label, speeds=A.SPEEDS):
    est = cv_mix(pr, speeds)
    groups = A.player_rows(pr.shooter.values)
    rng = np.random.default_rng(A.SEED)
    bs = {nm: [] for nm in est}
    d2 = {sp: [] for sp in speeds}
    for idx in A.boot_index(groups, rng, A.B):
        r = cv_mix(pr.iloc[idx].reset_index(drop=True), speeds)
        for nm in est:
            bs[nm].append(r[nm])
        for sp in speeds:
            d2[sp].append(r[f'PS:{sp}'] - r['P'])
    print(f'\n== {label}: pairs {len(pr)}, players {len(groups)}; R2_oos vs a position-only baseline ==')
    for nm in est:
        c = A.ci(bs[nm], .95)
        print(f'  {nm:14s} {est[nm]*100:+.2f}%  95% [{c[0]*100:+.2f}, {c[1]*100:+.2f}]')
    for sp in speeds:
        e = est[f'PS:{sp}'] - est['P']
        c = A.ci(d2[sp], .95)
        print(f'  speed adds over mix + P ({sp}): {e*100:+.2f} pts  95% [{c[0]*100:+.2f}, {c[1]*100:+.2f}]')


def main():
    d = A.load_real()
    pr = A.make_pairs(d)
    zc = d.set_index(['shooter', 'season'])[['z_' + c for c in A.MODELS['C']]]
    zc.columns = ['zc_' + c[2:] for c in zc.columns]
    pr = pr.merge(zc, left_on=['shooter', 's'], right_index=True, how='left')
    print('EXPLORATORY (not pre-registered). Shot-mix controls from season s added to every (b) model.')
    run(pr, 'all skaters')
    run(pr[pr.grp == 'F'].reset_index(drop=True), 'forwards only')


if __name__ == '__main__':
    main()
