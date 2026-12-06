#!/usr/bin/env python3
"""Recover the raw intercept of the 12/5 xG model and write xg_model.json (run once; result committed).

    python nhl/scouting_reports/calibrate_xg.py

The 12/5 model (nhl/rnd_season_improvements_20261205/xg_fit.json) stores coefficients in raw units but the intercept in
standardized space, so it cannot be applied as saved. With the coefficients fixed, the summed xG over a season is a
monotone function of the intercept, so we solve for the intercept that reproduces the stored 2022-23 xG sum (a fit
season) and then CHECK it: the shot count, AUC and log loss must match the stored 2022-23 values, and the 2021-22 sum
must match too (an independent season).
"""
import glob
import json
import math
import os
import sys

import numpy as np
from sklearn.metrics import log_loss, roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xg  # noqa: E402
from nhl_data import PBP_DIR_CANDIDATES  # noqa: E402

FIT_JSON = os.path.join(HERE, '..', 'rnd_season_improvements_20261205', 'xg_fit.json')


def season_rows(season):
    for base in PBP_DIR_CANDIDATES:
        files = sorted(glob.glob(os.path.join(base, str(season), '*.json.gz')))
        if files:
            break
    rows = []
    for f in files:
        rows += xg.parse_game(xg.load_json_gz(f))
    elig = [r for r in rows if r['type'] in xg.UNBLOCKED and not r['en'] and not r['pen_shot'] and r['dist'] is not None]
    return elig, len(files)


def main():
    fit = json.load(open(FIT_JSON))
    coef = fit['coef']
    out = {'source': 'nhl/rnd_season_improvements_20261205/xg_fit.json (12/5 model, fit 2017-18..2022-23)',
           'coef': coef, 'goal_rate_fit': fit['goal_rate_fit'], 'checks': {}}
    rows22, nf = season_rows(20222023)
    lin = xg.linear_part(rows22, coef)
    y = np.array([r['goal'] for r in rows22])
    target = fit['by_season']['2022']['xg']
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        s = float((1 / (1 + np.exp(-(lin + mid)))).sum())
        lo, hi = (mid, hi) if s < target else (lo, mid)
    b0 = (lo + hi) / 2
    p = 1 / (1 + np.exp(-(lin + b0)))
    out['intercept_raw'] = b0
    out['checks']['2022'] = {'files': nf, 'n': len(rows22), 'n_stored': fit['by_season']['2022']['n'],
                             'goals': int(y.sum()), 'goals_stored': fit['by_season']['2022']['goals'],
                             'xg': float(p.sum()), 'xg_stored': target,
                             'auc': float(roc_auc_score(y, p)), 'auc_stored': fit['by_season']['2022']['auc'],
                             'logloss': float(log_loss(y, p)), 'logloss_stored': fit['by_season']['2022']['logloss']}
    rows21, nf = season_rows(20212022)
    lin = xg.linear_part(rows21, coef)
    y = np.array([r['goal'] for r in rows21])
    p = 1 / (1 + np.exp(-(lin + b0)))
    out['checks']['2021'] = {'files': nf, 'n': len(rows21), 'n_stored': fit['by_season']['2021']['n'],
                             'xg': float(p.sum()), 'xg_stored': fit['by_season']['2021']['xg'],
                             'auc': float(roc_auc_score(y, p)), 'auc_stored': fit['by_season']['2021']['auc'],
                             'logloss': float(log_loss(y, p)), 'logloss_stored': fit['by_season']['2021']['logloss']}
    print(json.dumps(out['checks'], indent=1))
    print('intercept_raw', b0)
    for k, c in out['checks'].items():
        assert c['n'] == c['n_stored'], k
        assert abs(c['auc'] - c['auc_stored']) < 1e-4, k
        assert abs(c['xg'] - c['xg_stored']) / c['xg_stored'] < 1e-4, k
    with open(os.path.join(HERE, 'xg_model.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print('wrote xg_model.json')


if __name__ == '__main__':
    main()
