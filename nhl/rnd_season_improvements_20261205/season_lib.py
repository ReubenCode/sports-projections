#!/usr/bin/env python3
"""season_lib.py -- shared machinery for the season-level Marcel improvement study (PREREG.md).

A "piece" is Marcel for one numerator column over one exposure column (games, or TOI minutes, or shots...) for a target
season y: the three prior seasons weighted (default 5/4/3), regressed toward the player's positional league rate with K
units of exposure:
    proj = (sum w_i * x_i + K * lg) / (sum w_i * e_i + K)
The league rate is the player's own w x e mix of each prior season's positional rate (Tango's way, as Part B's marcel.py);
era=True rescales each past season's x to the last prior season's positional league rate and regresses toward that.
With num=stat, exp='gp', weights 5/4/3 this is exactly nhl/rnd_marcel_vs_model_20261205/marcel.py (checked in run_study.py
by reproducing the published Part B test RMSEs).
Only seasons before the target are read for any projection. The 2026-27 partial season is never loaded.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PARTB = os.path.join(HERE, '..', 'rnd_marcel_vs_model_20261205')
sys.path.insert(0, PARTB)
import marcel as M  # noqa: E402

DERIVE = list(range(2013, 2023))
TEST = [2023, 2024, 2025]
GROUPS = ('F', 'D')


def season_name(y):
    return f"{y}-{str(y + 1)[2:]}"


def load(ixg_path=None):
    d = M.load_seasons(before_start=2026)
    d['toi'] = d['gp'] * d['toi_per_gp_min']                 # total minutes
    d['nonpp_goals'] = d['goals'] - d['pp_goals']
    d['nonpp_points'] = d['points'] - d['pp_points']
    d['pp_assists'] = d['pp_points'] - d['pp_goals']
    d['nonpp_assists'] = d['assists'] - d['pp_assists']
    if ixg_path is not None and os.path.exists(ixg_path):
        x = pd.read_csv(ixg_path)[['season_start', 'player_id', 'ixg', 'att_unb']]
        d = d.merge(x, on=['season_start', 'player_id'], how='left')
    return d


def population(d, y):
    """Graded rows for target y: gp > 0 in y and in y-1 (Part B's rule). Indexed by player_id."""
    tgt = d[(d['season_start'] == y) & (d['gp'] > 0)].set_index('player_id')
    prev = d.loc[(d['season_start'] == y - 1) & (d['gp'] > 0), 'player_id']
    return tgt[tgt.index.isin(prev)]


_CACHE = {}


def pieces(d, y, num, exp='gp', weights=(5, 4, 3), era=False, idx=None, key=None):
    """Weighted sums for target y. Returns DataFrame (index player_id): wx, we, lg, age_t, age_b."""
    ck = (key, y, num, exp, weights, era)
    if key is not None and ck in _CACHE:
        out = _CACHE[ck]
        return out if idx is None else out.reindex(idx)
    hist = d[d['season_start'] < y]
    g = hist.groupby(['season_start', 'grp'])[[num, exp]].sum()
    lr = (g[num] / g[exp]).to_dict()
    prior = hist[hist['season_start'] >= y - len(weights)].copy()
    prior['w'] = [weights[y - 1 - s] for s in prior['season_start']]
    prior['lg_g'] = [lr[(s, gg)] for s, gg in zip(prior['season_start'], prior['grp'])]
    prior['wx'] = prior['w'] * prior[num].fillna(0)
    if era:
        ref = np.array([lr[(y - 1, gg)] for gg in prior['grp']])
        prior['wx'] = prior['wx'] * ref / prior['lg_g'].values
        prior['lg_g'] = ref
    prior['we'] = prior['w'] * prior[exp].fillna(0)
    prior['wlg'] = prior['we'] * prior['lg_g']
    prior['wgp'] = prior['w'] * prior['gp']
    prior['wage'] = prior['wgp'] * prior['age']
    last = prior.sort_values('season_start').groupby('player_id').last()
    agg = prior.groupby('player_id')[['wx', 'we', 'wlg', 'wgp', 'wage']].sum()
    lg_last = {gg: lr[(y - 1, gg)] for gg in GROUPS}
    agg['grp_last'] = last['grp']
    agg['lg'] = np.where(agg['we'] > 0, agg['wlg'] / agg['we'].where(agg['we'] > 0, 1), agg['grp_last'].map(lg_last))
    agg['age_t'] = last['age'] + (y - last['season_start'])
    agg['age_b'] = (agg['wage'] / agg['wgp'].where(agg['wgp'] > 0)).fillna(last['age'])
    out = agg[['wx', 'we', 'lg', 'age_t', 'age_b']]
    if key is not None:
        _CACHE[ck] = out
    return out if idx is None else out.reindex(idx)


def lg_rate(d, y_season, num, exp, grp):
    s = d[(d['season_start'] == y_season) & (d['grp'] == grp)]
    return s[num].sum() / s[exp].sum()


def shrink(p, K):
    """Marcel ratio for a pieces frame (or dict of arrays) and K (scalar or array). K = inf -> league rate."""
    K = np.asarray(K, dtype=float)
    if np.all(np.isinf(K)):
        return np.asarray(p['lg'], dtype=float)
    return (p['wx'].values + K * p['lg'].values) / (p['we'].values + K)


def tango(age_t):
    return M.age_mult(age_t)


# ------------------------------------------------------------------------------------------------- grading
def wstats(proj, act, w):
    proj, act, w = (np.asarray(a, dtype=float) for a in (proj, act, w))
    e = proj - act
    W = w.sum()
    mae = (w * np.abs(e)).sum() / W
    rmse = np.sqrt((w * e ** 2).sum() / W)
    bias = (w * e).sum() / W
    mp, ma = (w * proj).sum() / W, (w * act).sum() / W
    cov = (w * (proj - mp) * (act - ma)).sum() / W
    r = cov / np.sqrt((w * (proj - mp) ** 2).sum() / W * (w * (act - ma) ** 2).sum() / W)
    return mae, rmse, bias, r


def boot_diff(pid, w, act, pa, pb, reps=2000, seed=7):
    """GP-weighted RMSE and MAE of a minus b; 95% CI by resampling players (seed 7, as Part B).
    Returns dict with point, lo, hi for RMSE and MAE and the relative RMSE change."""
    rng = np.random.default_rng(seed)
    uniq, inv = np.unique(np.asarray(pid), return_inverse=True)
    w = np.asarray(w, float)
    ea, eb = np.asarray(pa, float) - np.asarray(act, float), np.asarray(pb, float) - np.asarray(act, float)
    per = np.vstack([np.bincount(inv, w * np.abs(ea)), np.bincount(inv, w * np.abs(eb)),
                     np.bincount(inv, w * ea ** 2), np.bincount(inv, w * eb ** 2), np.bincount(inv, w)])

    def stat(s_):
        return (s_[0] - s_[1]) / s_[4], np.sqrt(s_[2] / s_[4]) - np.sqrt(s_[3] / s_[4]), \
            np.sqrt(s_[2] / s_[4]) / np.sqrt(s_[3] / s_[4]) - 1
    pt = stat(per.sum(axis=1))
    bs = np.array([stat(per[:, rng.integers(0, len(uniq), len(uniq))].sum(axis=1)) for _ in range(reps)])
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    return {'mae': pt[0], 'mae_lo': lo[0], 'mae_hi': hi[0], 'rmse': pt[1], 'rmse_lo': lo[1], 'rmse_hi': hi[1],
            'rel': pt[2], 'rel_lo': lo[2], 'rel_hi': hi[2], 'n': len(pid), 'players': len(uniq)}


def tune_grid(fr, act, w, fn, grids, passes=2, init=None):
    """Coordinate descent over named parameter grids minimising sum w (fn(fr, p) - act)^2 on the rows of fr.
    Returns (best params dict, rmse)."""
    p = dict(init) if init else {k: g[len(g) // 2] for k, g in grids.items()}
    best = None
    for _ in range(passes if len(grids) > 1 else 1):
        for k, g in grids.items():
            errs = []
            for v in g:
                q = dict(p)
                q[k] = v
                e = fn(fr, q) - act
                errs.append((w * e ** 2).sum())
            p[k] = g[int(np.nanargmin(errs))]
            best = float(np.nanmin(errs))
    return p, float(np.sqrt(best / w.sum()))
