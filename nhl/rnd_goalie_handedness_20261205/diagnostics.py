#!/usr/bin/env python3
"""diagnostics.py -- EXPLORATORY, chosen after the single test read (not preregistered).

    cd nhl/rnd_goalie_handedness_20261205
    ~/MLB2026_venv311/bin/python diagnostics.py > out/diagnostics.txt

Question: G1 (league matchup cells: goalie catch hand x origin side vs his glove x same/opposite hand) passed on the test
shots. Is that a goalie-handedness effect, or the off-wing shooter effect that the xG model misses (Part A4)?
Each variant uses G1's exact recipe (cells from all shots 2017-18..Y-1, F = (goals + 50) / (scaled xG + 50), times the
tuned baseline B) and only changes the cell definition:
  wing only           off-wing / strong / center (shooter hand x attacker side; no goalie information)
  shooter x side      shooter hand x attacker side (L/C/R): 6 cells, no goalie information
  catch x side        goalie catch hand x side vs his glove: no shooter information
  G1 (preregistered)  catch x side vs glove x same/opposite hand: 12 cells
Same test shots, same goalie bootstrap (2,000, seed 7). Also: how much each catch hand's goalies gain from G1.
"""
import importlib.util
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('hand_study', os.path.join(HERE, 'run_study.py'))
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)


def main():
    prm = json.load(open(os.path.join(HERE, 'out', 'params.json')))
    KR = float(prm['K_R'])
    sh, sc, hand = rs.load_shots()
    sh = rs.label(sh, int(prm['AL']))
    tot, side, hnd = rs.shot_level_inputs(sh, sc, rs.ALL)
    zt = rs.shot_frame(sh, sc, rs.TEST, tot, side, hnd, rs.ALL)
    y = zt['goal'].values
    pb = np.asarray(rs.p_base(zt, KR), float)
    lb = rs.ll(y, pb)
    gid, gi = np.unique(zt['goalie'].values, return_inverse=True)
    cnt = rs.boot_counts(len(gid))
    Ng = np.bincount(gi, minlength=len(gid)).astype(float)
    defs = {'wing only': ['wing'], 'shooter x side': ['shand', 'att_side'], 'catch x side': ['catch', 'gside'],
            'G1 (preregistered)': ['catch', 'gside', 'hmatch']}
    print(f'test shots {len(zt)}, baseline log loss {lb.mean():.6f}')
    for name, cols in defs.items():
        F = np.ones(len(zt))
        for Y in rs.TEST:
            past = sh[(sh['season_start'] < Y) & sh['hmatch'].notna() & sh['gside'].notna()]
            cell = past.groupby(cols).agg(g=('goal', 'sum'), x=('xs', 'sum'))
            f = ((cell['g'] + 50) / (cell['x'] + 50)).to_dict()
            m = (zt['season_start'] == Y).values
            keys = zip(*[zt.loc[m, c] for c in cols]) if len(cols) > 1 else zt.loc[m, cols[0]]
            F[m] = [f.get(k, 1.0) for k in keys]
            if Y == rs.TEST[0]:
                print(f'  {name}: factors fit on 2017-22 ->', {k: round(v, 3) for k, v in f.items()})
        p = np.clip(pb * F, 1e-4, 0.99)
        dl = rs.ll(y, p) - lb
        bd = (cnt @ np.bincount(gi, weights=dl, minlength=len(gid))) / (cnt @ Ng)
        by = ' / '.join(f'{dl[(zt.season_start == Y).values].mean():+.2e}' for Y in rs.TEST)
        byc = {c: float(dl[(zt['catch'] == c).values].mean()) for c in ('L', 'R')}
        print(f'  {name:20s} log loss change {dl.mean():+.2e} [{np.percentile(bd, 2.5):+.2e}, {np.percentile(bd, 97.5):+.2e}]'
              f'  by season {by}  | per shot, catch-L goalies {byc["L"]:+.2e}, catch-R {byc["R"]:+.2e}')


if __name__ == '__main__':
    main()
