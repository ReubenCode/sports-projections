#!/usr/bin/env python3
"""EXPLORATORY (post-hoc, written after the one preregistered run; not part of the pass rule).

    python nhl/rnd_nhl_coach_change_20261210/explore.py

Why: in the real run the changing teams' results (points %, goal differential) rose more than their matched controls', but
their 5-on-5 shot-attempt share did not, and their before-window shot share was ~1 point HIGHER than the controls' (49.7 vs
48.6). Teams with a better shot share but the same results were losing on finishing/goaltending, which tends to regress
upward on its own. Question: does the bounce in points % and goal differential survive when the controls are also matched on
before-window shot share? (2010-11 on only, where shot attempts exist; same N=20, K=5, +-5 games, ITT pool, B=10,000.)
Output: out/explore.txt.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze as an  # noqa: E402

LOG = []


def p(s):
    print(s, flush=True)
    LOG.append(s)


def match_extra(ev, A, o, K, extra):
    """M1 plus extra z-scored before-window features (list of pool keys), candidates must have shot share in both windows."""
    ok = (np.abs(A['k'] - ev['k']) <= an.GN_TOL) & ~np.isnan(A['pre_' + o]) & ~np.isnan(A['post_' + o]) \
        & ~np.isnan(A['pre_sat']) & (A['tkey'] != ev['tkey'])
    feats = [('pre_pts', ev['pre']['pts']), ('std_pts', ev['std_pts'])] + [(f, ev['pre'][f[4:]]) for f in extra]
    d2 = np.zeros(ok.sum())
    for f, v in feats:
        d2 += ((A[f][ok] - v) / an.pool_sd(A, f)) ** 2
    idx = np.nonzero(ok)[0]
    order = np.argsort(d2, kind='stable')
    _, first = np.unique(A['tkey'][idx[order]], return_index=True)
    ids = idx[order][np.sort(first)[:K]]
    return ids


def main():
    seasons, changes, _ = an.load()
    evs, _ = an.make_events(seasons, changes, 20)
    evs = [e for e in evs if not np.isnan(e['pre']['sat']) and not np.isnan(e['post']['sat'])]
    A = an.pool_arrays(an.build_pool(seasons, 20, strict=False))
    p(f'EXPLORATORY (post-hoc). Changes 2010-11 on with shot attempts in both windows: n={len(evs)}')
    for lab, extra in (('M1 (preregistered matching), same 2010-11+ changes, controls with shot data', []),
                       ('M1 + before-window 5v5 shot share', ['pre_sat']),
                       ('M1 + before-window shot share + before-window goal diff', ['pre_sat', 'pre_gd'])):
        p(f'-- {lab}')
        for o in ('pts', 'gd', 'sat'):
            diffs, cpre_sat, epre_sat = [], [], []
            for e in evs:
                ids = match_extra(e, A, o, 5, extra)
                ctrl = float(np.mean(A['post_' + o][ids] - A['pre_' + o][ids]))
                diffs.append(e['post'][o] - e['pre'][o] - ctrl)
                cpre_sat.append(float(np.mean(A['pre_sat'][ids])))
                epre_sat.append(e['pre']['sat'])
            m, lo, hi, se = an.boot_mean(diffs)
            s = an.SCALE[o]
            p(f'   {an.LABEL[o]:26s} n={len(diffs)} beyond control {s * m:+.2f} [{s * lo:+.2f}, {s * hi:+.2f}]'
              f'   (before-window shot share: changes {100 * np.mean(epre_sat):.2f}, controls {100 * np.mean(cpre_sat):.2f})')
    with open(os.path.join(an.OUT, 'explore.txt'), 'w') as fh:
        fh.write('\n'.join(LOG) + '\n')


if __name__ == '__main__':
    main()
