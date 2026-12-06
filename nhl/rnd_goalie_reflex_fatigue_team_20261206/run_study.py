#!/usr/bin/env python3
"""run_study.py -- goalie reflexes, fatigue and team change (PREREG.md).

    cd nhl/rnd_goalie_reflex_fatigue_team_20261206
    ~/MLB2026_venv311/bin/python run_study.py --reproduce > out/reproduce.txt      # 12/5 Marcel .01308 (asserted)
    ~/MLB2026_venv311/bin/python run_study.py --derive-only > out/derive_only.txt  # descriptive on <=2022-23, tuning; no test read
    ~/MLB2026_venv311/bin/python run_study.py > out/run_study.txt                  # single test read, then descriptive 2017-26

Inputs: out/shots_rf.pkl (build_reflex_shots.py), ~/sql_practice/nhl/nhl_goalies.csv.
Reuses unchanged: the 12/5 goalie projection code (frame, proj_marcel, wrmse, grades, bootstrap, verdict) and the
handedness study's helpers (load_csv, boot_counts, corr, prior_sums, p_base, ll).
"""
import argparse
import importlib.util
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


gp = _load('goalie_projection_20261205', 'nhl/rnd_goalie_projection_20261205/run_study.py')
hs = _load('goalie_handedness_20261205', 'nhl/rnd_goalie_handedness_20261205/run_study.py')

K0 = 22400.0
W = (5, 4, 3)
DERIVE = [2018, 2019, 2020, 2021, 2022]
TEST = [2023, 2024, 2025]
ALL = list(range(2017, 2026))
B_BOOT, SEED = 2000, 7
N_PERM = int(os.environ.get('N_PERM_DEBUG', 1000))      # 1,000 per PREREG; env override for debugging only
VREL = {'slap': 1.00, 'snap': 0.90, 'wrist': 0.80, 'backhand': 0.65}   # others (wrap-around, other) 0.60
B_GRID = np.round(np.arange(-1.0, 1.0001, 0.1), 2)
KR1_GRID = [0, 1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5]
KR_GRID = hs.KR_GRID
C_GRID_Q = np.round(np.arange(-1.0, 2.0001, 0.05), 2)
C_GRID_T = np.round(np.arange(0.0, 1.5001, 0.05), 2)
KT_GRID = [0, 500, 1000, 2000, 4000, 8000, 16000]
DRYRUN = os.environ.get('DRYRUN_DERIVE') == '1'   # code check only: data cut at 2022-23, 'test' = 2020-22 (never reported)
OUT = os.path.join(HERE, 'out')
LAST = 2025
if DRYRUN:
    TEST = [2020, 2021, 2022]
    gp.TEST = TEST
    ALL = list(range(2017, 2023))
    LAST = 2022
    OUT = os.environ['DRYRUN_OUT']
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 40)


# ================================================================================================== shots
def load_shots():
    sh = pd.read_pickle(os.path.join(HERE, 'out', 'shots_rf.pkl'))
    raw = sh[(sh['unb'] == 1) & sh['goalie'].notna() & (sh['season_start'] <= 2025)].copy()   # for starters
    sh = raw[raw['dist'].notna()].copy()
    for z in (sh, raw):
        z['goalie'] = z['goalie'].astype('int64')
    sh['is_sog'] = sh['type'].isin({'shot-on-goal', 'goal'}).astype(int)
    sc = sh.groupby('season_start').apply(lambda x: x['goal'].sum() / x['xg'].sum(), include_groups=False).to_dict()
    sh['xs'] = sh['xg'] * sh['season_start'].map(sc)
    sh['date'] = pd.to_datetime(sh['game_date'])
    return sh.reset_index(drop=True), raw, sc


def classify(sh):
    """PREREG Part 1 shot classes (types, times, locations only)."""
    sh['tip'] = sh['shot_type'].isin(['tip-in', 'deflected'])
    gap = sh['prev_gap']
    sh['reb'] = (sh['prev_type'] == 'shot-on-goal') & gap.notna() & (gap >= 0) & (gap <= 3) & (sh['prev_break'] == 0)
    th = np.degrees(np.arctan2(sh['yn'].astype(float), 89 - sh['xn'].astype(float)))
    pth = np.degrees(np.arctan2(sh['prev_yn'].astype(float), 89 - sh['prev_xn'].astype(float)))
    sh['dtheta'] = np.abs(th - pth)
    sh['lat'] = sh['reb'] & (sh['dtheta'] > 30)
    sh['reb_nolat'] = sh['reb'] & ~sh['lat']
    sh['close_fast'] = sh['shot_type'].isin(['slap', 'snap']) & (sh['dist'] <= 25) & ~sh['tip'] & ~sh['reb']
    sh['reflex'] = sh['tip'] | sh['reb'] | sh['close_fast']
    sh['rest'] = ~sh['reflex']
    nt = ~sh['tip'] & ~sh['reb']
    v = sh['shot_type'].map(VREL).fillna(0.60)
    sh['tti'] = np.where(nt, sh['dist'] / v, np.nan)
    sh['dto'] = np.where(nt, sh['dist'], np.nan)
    der = sh['season_start'] <= 2022
    cuts = np.nanpercentile(sh.loc[der & nt, 'tti'], [20, 40, 60, 80])
    dcuts = np.nanpercentile(sh.loc[der & nt, 'dto'], [20, 40, 60, 80])
    sh['ttq'] = np.where(nt, np.searchsorted(cuts, sh['tti'], side='right') + 1, 0)
    sh['dq'] = np.where(nt, np.searchsorted(dcuts, sh['dto'], side='right') + 1, 0)
    sh['fast'] = sh['ttq'] == 1
    print('time-to-net quintile cuts (derive, non-TIP non-REB; distance / relative speed):', np.round(cuts, 2),
          '| distance-only cuts (ft):', np.round(dcuts, 2))
    print('share of study shots: ' + ', '.join(f'{c} {sh[c].mean():.4f}' for c in
                                                 ('tip', 'reb', 'lat', 'close_fast', 'reflex', 'fast')))
    print(f"  xG-model rebound flag share {sh['rebound'].mean():.4f}; REB is a subset of it: "
          f"{bool((sh.loc[sh.reb, 'rebound'] == 1).all())}")
    return sh


# ============================================================================================= generic facts
def facts(x, groups, diffs, title, B=B_BOOT):
    """goalie-cluster bootstrap of save % and goals / scaled xG for named boolean groups."""
    gid = np.unique(x['goalie'].values)
    gi = np.searchsorted(gid, x['goalie'].values)
    cnt = hs.boot_counts(len(gid), B)
    st, out = {}, []
    print(f'\n-- {title}: {len(x)} attempts, {int(x.is_sog.sum())} SOG, {len(gid)} goalies')
    for name, m in groups:
        m = np.asarray(m, bool)
        G = np.bincount(gi[m], weights=x['goal'].values[m], minlength=len(gid))
        X = np.bincount(gi[m], weights=x['xs'].values[m], minlength=len(gid))
        S = np.bincount(gi[m], weights=x['is_sog'].values[m], minlength=len(gid))
        st[name] = (G, X, S)
        bg, bx, bs_ = cnt @ G, cnt @ X, cnt @ S
        with np.errstate(invalid='ignore', divide='ignore'):
            r, sv = bg / bx, 1 - bg / bs_
        row = {'part': title, 'group': name, 'goalies': int((S > 0).sum()), 'attempts': int(m.sum()), 'SOG': int(S.sum()),
               'share_SOG': S.sum() / x['is_sog'].sum(), 'goals': int(G.sum()), 'xG': X.sum(),
               'save%': 1 - G.sum() / S.sum(), 'sv_lo': np.nanpercentile(sv, 2.5), 'sv_hi': np.nanpercentile(sv, 97.5),
               'G/xG': G.sum() / X.sum(), 'r_lo': np.nanpercentile(r, 2.5), 'r_hi': np.nanpercentile(r, 97.5)}
        out.append(row)
        print(f"  {name:38s} goalies {row['goalies']:3d} SOG {row['SOG']:7d} ({row['share_SOG']:.3f})  save% {row['save%']:.4f} "
              f"[{row['sv_lo']:.4f}, {row['sv_hi']:.4f}]  goals/xG {row['G/xG']:.3f} [{row['r_lo']:.3f}, {row['r_hi']:.3f}]")
    for a, b in diffs:
        (Ga, Xa, Sa), (Gb, Xb, Sb) = st[a], st[b]
        d_r = (cnt @ Ga) / (cnt @ Xa) - (cnt @ Gb) / (cnt @ Xb)
        d_s = (1 - (cnt @ Ga) / (cnt @ Sa)) - (1 - (cnt @ Gb) / (cnt @ Sb))
        pr = Ga.sum() / Xa.sum() - Gb.sum() / Xb.sum()
        ps = (1 - Ga.sum() / Sa.sum()) - (1 - Gb.sum() / Sb.sum())
        print(f"  {a} - {b}: save% {ps:+.4f} [{np.nanpercentile(d_s, 2.5):+.4f}, {np.nanpercentile(d_s, 97.5):+.4f}]  "
              f"goals/xG {pr:+.3f} [{np.nanpercentile(d_r, 2.5):+.3f}, {np.nanpercentile(d_r, 97.5):+.3f}]")
        out.append({'part': title, 'group': f'{a} - {b}', 'save%': ps, 'sv_lo': np.nanpercentile(d_s, 2.5),
                    'sv_hi': np.nanpercentile(d_s, 97.5), 'G/xG': pr, 'r_lo': np.nanpercentile(d_r, 2.5),
                    'r_hi': np.nanpercentile(d_r, 97.5)})
    return out


def part1a(sh, seasons, title):
    x = sh[sh['season_start'].isin(seasons)]
    g = [('TIP (tip-in / deflected)', x.tip), ('REB (0-3 s after a saved shot)', x.reb),
         ('LAT (REB, angle change > 30 deg)', x.lat), ('REB not lateral', x.reb_nolat),
         ('CLOSE-FAST (slap/snap <= 25 ft)', x.close_fast), ('REFLEX (TIP or REB or CLOSE-FAST)', x.reflex),
         ('REST', x.rest)]
    g += [(f'time-to-net Q{q}', x.ttq == q) for q in range(1, 6)]
    g += [(f'distance-only Q{q}', x.dq == q) for q in range(1, 6)]
    out = facts(x, g, [('REFLEX (TIP or REB or CLOSE-FAST)', 'REST'), ('LAT (REB, angle change > 30 deg)', 'REB not lateral'),
                       ('time-to-net Q1', 'time-to-net Q5'), ('distance-only Q1', 'distance-only Q5')],
                f'PART 1A league facts, {title}')
    f5 = x['strength'] == '5v5'
    y = x[f5]
    out += facts(y, [('5v5 REFLEX', y.reflex), ('5v5 REST', y.rest), ('5v5 LAT', y.lat), ('5v5 REB not lateral', y.reb_nolat)],
                 [('5v5 REFLEX', '5v5 REST'), ('5v5 LAT', '5v5 REB not lateral')], f'PART 1A 5v5 only, {title}')
    # rebound mix by angle change (descriptive)
    r = x[x.reb]
    print('  REB angle change (deg) distribution: ' + ', '.join(f'p{q} {np.nanpercentile(r.dtheta, q):.0f}' for q in (25, 50, 75, 90)))
    return out


# ================================================================================================ Part 1B
def gsplit(k, n, ga, xs, sog):
    G = np.bincount(k, weights=ga, minlength=2 * n).reshape(n, 2)
    X = np.bincount(k, weights=xs, minlength=2 * n).reshape(n, 2)
    S = np.bincount(k, weights=sog, minlength=2 * n).reshape(n, 2)
    with np.errstate(invalid='ignore', divide='ignore'):
        g = (X - G) / S
    return g, S


def nvar(a):
    a = a[np.isfinite(a)]
    return float(np.var(a, ddof=1)) if len(a) > 2 else np.nan


def part1b(sh, seasons, title):
    print(f'\n== PART 1B AS WRITTEN ({title}; biased: per-SOG split mixes overall skill, label-shuffle null too narrow; '
          f'PREREG_ADDENDUM A1) permutations {N_PERM} ==')
    x = sh[sh['season_start'].isin(seasons)]
    gsog = x.groupby(['season_start', 'goalie'])['is_sog'].sum()
    res = []
    splits = (('S1 REFLEX - REST', x['reflex'].astype(float)),
              ('S2 FAST - other non-TIP non-REB', pd.Series(np.where(x['ttq'] > 0, (x['ttq'] == 1).astype(float), np.nan), index=x.index)),
              ('S3 LAT - all other', x['lat'].astype(float)))
    for name, labser in splits:
        for mn in (1000, 500):
            elig = set(gsog[gsog >= mn].index)
            keep = np.array([k in elig for k in zip(x['season_start'], x['goalie'])]) & labser.notna().values
            y = x[keep].copy()
            y['lab'] = labser[keep].astype(int).values
            keys = y[['season_start', 'goalie']].drop_duplicates().sort_values(['season_start', 'goalie'])
            keys['gs'] = np.arange(len(keys))
            y = y.merge(keys, on=['season_start', 'goalie']).sort_values(['gs', 'game_date', 'game_id']).reset_index(drop=True)
            gs, lab = y['gs'].values, y['lab'].values
            ga, xs, sog = y['goal'].values.astype(float), y['xs'].values, y['is_sog'].values.astype(float)
            n = len(keys)
            g, S = gsplit(gs * 2 + lab, n, ga, xs, sog)
            D = g[:, 1] - g[:, 0]
            N = S.sum(1)
            v = xs * (1 - xs)
            V = np.bincount(gs * 2 + lab, weights=v, minlength=2 * n).reshape(n, 2)
            with np.errstate(invalid='ignore', divide='ignore'):
                nz = V[:, 1] / S[:, 1] ** 2 + V[:, 0] / S[:, 0] ** 2
                nz1 = V[:, 1] / S[:, 1] ** 2
            gord = y.groupby('gs')['game_id'].transform(lambda s: pd.factorize(s)[0] % 2).values
            kk = keys.set_index(['goalie', 'season_start'])['gs']
            pairs = [(kk[(g_, s_)], kk[(g_, s_ + 1)]) for g_, s_ in kk.index if (g_, s_ + 1) in kk.index]
            pa = np.array([p[0] for p in pairs], int)
            pb = np.array([p[1] for p in pairs], int)

            def stats(lb):
                gg, _ = gsplit(gs * 2 + lb, n, ga, xs, sog)
                go, _ = gsplit((gs * 2 + gord) * 2 + lb, 2 * n, ga, xs, sog)
                go = go.reshape(n, 2, 2)
                Dd = gg[:, 1] - gg[:, 0]
                Do = go[:, :, 1] - go[:, :, 0]
                return (nvar(Dd), hs.corr(Dd[pa], Dd[pb]), hs.corr(Do[:, 0], Do[:, 1]),
                        hs.corr(gg[pa, 1], gg[pb, 1]), hs.corr(go[:, 0, 1], go[:, 1, 1]), nvar(gg[:, 1]))
            obs = stats(lab)
            rng = np.random.default_rng(SEED)
            null = []
            for _ in range(N_PERM):
                perm = np.argsort(gs + rng.random(len(gs)), kind='stable')
                null.append(stats(lab[perm]))
            null = np.array(null, float)
            ok = np.isfinite(D) & np.isfinite(nz)
            vt_perm = obs[0] - np.nanmean(null[:, 0])
            c = np.mean((nz * N)[ok])
            # goalie bootstrap on analytic var_true
            kd = keys[ok]
            gidx = pd.factorize(kd['goalie'])[0]
            cb = hs.boot_counts(gidx.max() + 1)
            wc = cb[:, gidx]
            sw = wc.sum(1)
            Dk, nzk = D[ok], nz[ok]
            mD = (wc @ Dk) / sw
            vtb = (wc @ Dk ** 2 - sw * mD ** 2) / (sw - 1) - (wc @ nzk) / sw
            lo, hi = np.percentile(vtb, [2.5, 97.5])
            # level of g_label1 (reflex GSAx): true var beyond luck (analytic) for the reference
            ok1 = np.isfinite(g[:, 1]) & np.isfinite(nz1)
            vt1 = nvar(g[ok1, 1]) - np.mean(nz1[ok1])

            def pp(i):
                return float(np.nanmean(null[:, i] >= obs[i]))
            r = {'split': name, 'min_sog': mn, 'goalie_seasons': n, 'valid': int(ok.sum()), 'goalies': int(keys.goalie.nunique()),
                 'mean_SOG_label1': float(np.nanmean(S[:, 1])), 'mean_SOG_label0': float(np.nanmean(S[:, 0])),
                 'mean_D': float(np.nanmean(D)), 'sd_obs': obs[0] ** 0.5, 'sd_null': np.nanmean(null[:, 0]) ** 0.5,
                 'p_spread': pp(0), 'sd_noise_analytic': float(np.mean(nz[ok]) ** 0.5),
                 'var_true_perm': vt_perm, 'var_true_an': obs[0] - float(np.mean(nz[ok])), 'var_true_lo': lo, 'var_true_hi': hi,
                 'sd_true': np.sqrt(vt_perm) if vt_perm > 0 else 0.0,
                 'N_sn': c / vt_perm if vt_perm > 0 else np.inf, 'N_sn_lower': c / hi if hi > 0 else np.inf,
                 'pairs': len(pa), 'r_yty': obs[1], 'r_yty_null_lo': np.nanpercentile(null[:, 1], 2.5),
                 'r_yty_null_hi': np.nanpercentile(null[:, 1], 97.5), 'p_yty': pp(1),
                 'r_half': obs[2], 'r_half_null_lo': np.nanpercentile(null[:, 2], 2.5),
                 'r_half_null_hi': np.nanpercentile(null[:, 2], 97.5), 'p_half': pp(2),
                 'lvl_r_yty': obs[3], 'lvl_null_mean': float(np.nanmean(null[:, 3])), 'lvl_null_hi': np.nanpercentile(null[:, 3], 97.5),
                 'lvl_p_yty': pp(3), 'lvl_r_half': obs[4], 'lvl_half_null_mean': float(np.nanmean(null[:, 4])),
                 'lvl_half_null_hi': np.nanpercentile(null[:, 4], 97.5), 'lvl_p_half': pp(4),
                 'lvl_sd_obs': obs[5] ** 0.5, 'lvl_sd_true_an': np.sqrt(vt1) if vt1 > 0 else 0.0,
                 'lvl_N_sn': float(np.mean((nz1 * S[:, 1])[ok1]) / vt1) if vt1 > 0 else np.inf}
            res.append(r)
            print(f"  {name}, {mn}+ SOG: {n} goalie-seasons ({r['goalies']} goalies; {r['valid']} with both groups), "
                  f"mean SOG label1/label0 {r['mean_SOG_label1']:.0f}/{r['mean_SOG_label0']:.0f}, mean D {r['mean_D']:+.4f}")
            print(f"    spread: sd observed {r['sd_obs']:.4f} vs chance {r['sd_null']:.4f} (analytic {r['sd_noise_analytic']:.4f}); "
                  f"p {r['p_spread']:.3f}; true var {vt_perm:.2e} (analytic {r['var_true_an']:.2e}, 95% [{lo:.2e}, {hi:.2e}]) "
                  f"-> sd true {r['sd_true']:.4f}; shots for signal = noise {r['N_sn']:.0f} (lower bound {r['N_sn_lower']:.0f})")
            print(f"    split year to year: {len(pa)} pairs, r {obs[1]:+.3f}, chance 95% [{r['r_yty_null_lo']:+.3f}, "
                  f"{r['r_yty_null_hi']:+.3f}], p {r['p_yty']:.3f}; split half r {obs[2]:+.3f}, chance "
                  f"[{r['r_half_null_lo']:+.3f}, {r['r_half_null_hi']:+.3f}], p {r['p_half']:.3f}")
            print(f"    label-1 GSAx level: year to year r {obs[3]:+.3f} vs chance mean {r['lvl_null_mean']:+.3f} "
                  f"(97.5% {r['lvl_null_hi']:+.3f}), p {r['lvl_p_yty']:.3f}; split half r {obs[4]:+.3f} vs chance mean "
                  f"{r['lvl_half_null_mean']:+.3f}, p {r['lvl_p_half']:.3f}; sd observed {r['lvl_sd_obs']:.4f}, "
                  f"true (analytic) {r['lvl_sd_true_an']:.4f}, shots for signal = noise {r['lvl_N_sn']:.0f}")
    # reference: overall GSAx per SOG
    gg = x.groupby(['season_start', 'goalie']).agg(ga=('goal', 'sum'), xs=('xs', 'sum'), sog=('is_sog', 'sum'),
                                                   v=('xs', lambda s: float(np.sum(s * (1 - s))))).reset_index()
    for mn in (1000, 500):
        g2 = gg[gg['sog'] >= mn].copy()
        g2['g'] = (g2['xs'] - g2['ga']) / g2['sog']
        g2['nz'] = g2['v'] / g2['sog'] ** 2
        vt = g2['g'].var(ddof=1) - g2['nz'].mean()
        pr = g2.merge(g2.assign(season_start=g2['season_start'] - 1), on=['goalie', 'season_start'], suffixes=('', '_n'))
        nsn = np.mean(g2['nz'] * g2['sog']) / vt if vt > 0 else np.inf
        print(f"  reference overall GSAx/SOG, {mn}+: {len(g2)} goalie-seasons, sd observed {g2['g'].std():.4f}, luck "
              f"{g2['nz'].mean() ** 0.5:.4f}, sd true {np.sqrt(max(vt, 0)):.4f}, shots for signal = noise {nsn:.0f}; "
              f"year to year r {pr['g'].corr(pr['g_n']):+.3f} ({len(pr)} pairs)")
        res.append({'split': 'overall GSAx/SOG', 'min_sog': mn, 'goalie_seasons': len(g2), 'sd_obs': g2['g'].std(),
                    'sd_noise_analytic': g2['nz'].mean() ** 0.5, 'sd_true': np.sqrt(max(vt, 0)), 'N_sn': nsn,
                    'pairs': len(pr), 'r_yty': pr['g'].corr(pr['g_n'])})
    return pd.DataFrame(res)


# ---------------------------------------------------------------------- Part 1B, ratio scale (PREREG_ADDENDUM A1)
def split_labels(x):
    return (('S1 REFLEX - REST', x['reflex'].astype(float)),
            ('S2 FAST - other non-TIP non-REB', pd.Series(np.where(x['ttq'] > 0, (x['ttq'] == 1).astype(float), np.nan), index=x.index)),
            ('S3 LAT - all other', x['lat'].astype(float)))


def part1b_ratio(sh, seasons, title):
    """PRIMARY (addendum A1): goals / scaled xG per class; chance = shots simulated at xG x his overall ratio."""
    print(f'\n== PART 1B PRIMARY ({title}): ratio scale, simulated chance null ({N_PERM} draws) ==')
    x = sh[sh['season_start'].isin(seasons)]
    agg = x.groupby(['season_start', 'goalie']).agg(sog=('is_sog', 'sum'), ga=('goal', 'sum'), xs=('xs', 'sum'))
    rgs = (agg['ga'] / agg['xs']).to_dict()
    res = []
    for name, labser in split_labels(x):
        for mn in (1000, 500):
            elig = set(agg.index[agg['sog'] >= mn])
            keep = np.array([k in elig for k in zip(x['season_start'], x['goalie'])]) & labser.notna().values
            y = x[keep].copy()
            y['lab'] = labser[keep].astype(int).values
            keys = y[['season_start', 'goalie']].drop_duplicates().sort_values(['season_start', 'goalie'])
            keys['gs'] = np.arange(len(keys))
            y = y.merge(keys, on=['season_start', 'goalie']).sort_values(['gs', 'game_date', 'game_id']).reset_index(drop=True)
            n = len(keys)
            gs, lab = y['gs'].values, y['lab'].values
            ga, xs, sog = y['goal'].values.astype(float), y['xs'].values, y['is_sog'].values.astype(float)
            r_i = np.array([rgs[k] for k in zip(y['season_start'], y['goalie'])])
            p = np.clip(xs * r_i, 0, 0.99)
            gord = y.groupby('gs')['game_id'].transform(lambda s_: pd.factorize(s_)[0] % 2).values
            k2 = gs * 2 + lab
            k4 = (gs * 2 + gord) * 2 + lab
            X = np.bincount(k2, weights=xs, minlength=2 * n).reshape(n, 2)
            S = np.bincount(k2, weights=sog, minlength=2 * n).reshape(n, 2)
            V = np.bincount(k2, weights=p * (1 - p), minlength=2 * n).reshape(n, 2)
            Xo = np.bincount(k4, weights=xs, minlength=4 * n).reshape(n, 2, 2)
            kk = keys.set_index(['goalie', 'season_start'])['gs']
            pairs = [(kk[(g_, s_)], kk[(g_, s_ + 1)]) for g_, s_ in kk.index if (g_, s_ + 1) in kk.index]
            pa = np.array([q[0] for q in pairs], int)
            pb = np.array([q[1] for q in pairs], int)

            def rstats(goal):
                G = np.bincount(k2, weights=goal, minlength=2 * n).reshape(n, 2)
                Go = np.bincount(k4, weights=goal, minlength=4 * n).reshape(n, 2, 2)
                with np.errstate(invalid='ignore', divide='ignore'):
                    R, Ro = G / X, Go / Xo
                Dr, Dro = R[:, 1] - R[:, 0], Ro[:, :, 1] - Ro[:, :, 0]
                return (nvar(Dr), hs.corr(Dr[pa], Dr[pb]), hs.corr(Dro[:, 0], Dro[:, 1]),
                        hs.corr(R[pa, 1], R[pb, 1]), hs.corr(Ro[:, 0, 1], Ro[:, 1, 1]), nvar(R[:, 1]), Dr, R)
            ob = rstats(ga)
            obs, Dr, R = ob[:6], ob[6], ob[7]
            rng = np.random.default_rng(SEED)
            null = np.array([rstats((rng.random(len(p)) < p).astype(float))[:6] for _ in range(N_PERM)], float)
            with np.errstate(invalid='ignore', divide='ignore'):
                nz = V[:, 1] / X[:, 1] ** 2 + V[:, 0] / X[:, 0] ** 2
                nz1 = V[:, 1] / X[:, 1] ** 2
            ok = np.isfinite(Dr) & np.isfinite(nz)
            N = S.sum(1)
            vt = obs[0] - np.nanmean(null[:, 0])
            c = np.mean((nz * N)[ok])
            gidx = pd.factorize(keys['goalie'].values[ok])[0]
            cb = hs.boot_counts(gidx.max() + 1)
            wc = cb[:, gidx]
            sw = wc.sum(1)
            Dk, nzk = Dr[ok], nz[ok]
            mD = (wc @ Dk) / sw
            vtb = (wc @ Dk ** 2 - sw * mD ** 2) / (sw - 1) - (wc @ nzk) / sw
            lo, hi = np.percentile(vtb, [2.5, 97.5])
            ok1 = np.isfinite(R[:, 1]) & np.isfinite(nz1)
            vt1 = obs[5] - float(np.mean(nz1[ok1]))          # level: analytic luck only (addendum A1b)

            def pp(i):
                return float(np.nanmean(null[:, i] >= obs[i]))
            r = {'split': name, 'scale': 'goals/xG (primary)', 'min_sog': mn, 'goalie_seasons': n, 'valid': int(ok.sum()),
                 'goalies': int(keys.goalie.nunique()), 'mean_SOG_label1': float(S[:, 1].mean()), 'mean_SOG_label0': float(S[:, 0].mean()),
                 'mean_D': float(np.nanmean(Dr)), 'sd_obs': obs[0] ** 0.5, 'sd_null': np.nanmean(null[:, 0]) ** 0.5,
                 'p_spread': pp(0), 'sd_noise_analytic': float(np.mean(nz[ok]) ** 0.5), 'var_true': vt,
                 'var_true_an': obs[0] - float(np.mean(nz[ok])), 'var_true_lo': lo, 'var_true_hi': hi,
                 'sd_true': np.sqrt(vt) if vt > 0 else 0.0, 'N_sn': c / vt if vt > 0 else np.inf,
                 'N_sn_label1_SOG': float(np.mean((nz * S[:, 1])[ok])) / vt if vt > 0 else np.inf,
                 'N_sn_lower': c / hi if hi > 0 else np.inf, 'pairs': len(pa),
                 'r_yty': obs[1], 'r_yty_null_lo': np.nanpercentile(null[:, 1], 2.5), 'r_yty_null_hi': np.nanpercentile(null[:, 1], 97.5),
                 'p_yty': pp(1), 'r_half': obs[2], 'r_half_null_lo': np.nanpercentile(null[:, 2], 2.5),
                 'r_half_null_hi': np.nanpercentile(null[:, 2], 97.5), 'p_half': pp(2),
                 'lvl_r_yty': obs[3], 'lvl_null_mean': float(np.nanmean(null[:, 3])), 'lvl_null_hi': np.nanpercentile(null[:, 3], 97.5),
                 'lvl_p_yty': pp(3), 'lvl_r_half_raw': obs[4], 'lvl_sd_obs': obs[5] ** 0.5,
                 'lvl_sd_luck_analytic': float(np.mean(nz1[ok1])) ** 0.5, 'lvl_sd_true': np.sqrt(vt1) if vt1 > 0 else 0.0,
                 'lvl_N_sn': float(np.mean((nz1 * S[:, 1])[ok1]) / vt1) if vt1 > 0 else np.inf}
            res.append(r)
            print(f"  {name}, {mn}+ SOG: {n} goalie-seasons ({r['goalies']} goalies; {r['valid']} valid), mean SOG label1/label0 "
                  f"{r['mean_SOG_label1']:.0f}/{r['mean_SOG_label0']:.0f}, mean split (goals/xG) {r['mean_D']:+.3f}")
            print(f"    spread: sd observed {r['sd_obs']:.4f} vs chance {r['sd_null']:.4f} (analytic {r['sd_noise_analytic']:.4f}); "
                  f"p {r['p_spread']:.3f}; true var {vt:.2e} (analytic {r['var_true_an']:.2e}, goalie-bootstrap 95% [{lo:.2e}, {hi:.2e}]) "
                  f"-> sd true {r['sd_true']:.4f}; shots for signal = noise {r['N_sn']:.0f} all SOG in split "
                  f"(lower bound {r['N_sn_lower']:.0f}) = {r['N_sn_label1_SOG']:.0f} SOG of the label-1 class")
            print(f"    split year to year: {len(pa)} pairs, r {obs[1]:+.3f}, chance 95% [{r['r_yty_null_lo']:+.3f}, "
                  f"{r['r_yty_null_hi']:+.3f}], p {r['p_yty']:.3f}; split half r {obs[2]:+.3f}, chance "
                  f"[{r['r_half_null_lo']:+.3f}, {r['r_half_null_hi']:+.3f}], p {r['p_half']:.3f}")
            print(f"    label-1 goals/xG level: year to year r {obs[3]:+.3f} vs chance given his overall level each season: mean "
                  f"{r['lvl_null_mean']:+.3f} (97.5% {r['lvl_null_hi']:+.3f}), p {r['lvl_p_yty']:.3f}; sd observed "
                  f"{r['lvl_sd_obs']:.4f}, luck (analytic) {r['lvl_sd_luck_analytic']:.4f}, sd true {r['lvl_sd_true']:.4f}, "
                  f"shots for signal = noise {r['lvl_N_sn']:.0f}; split half r (raw) {obs[4]:+.3f}")
    # team / rink check (addendum A2): same team-season tandems, S1 ratio split per goalie x team
    t = x.groupby(['season_start', 'def_team', 'goalie', 'reflex']).agg(ga=('goal', 'sum'), xs=('xs', 'sum')).unstack('reflex').fillna(0.0)
    tg = x.groupby(['season_start', 'def_team', 'goalie'])['is_sog'].sum()
    t = t[tg.reindex(t.index).values >= 500]
    t['D'] = t[('ga', True)] / t[('xs', True)] - t[('ga', False)] / t[('xs', False)]
    t['sog'] = tg.reindex(t.index).values
    t = t.reset_index().sort_values('sog', ascending=False)
    t.columns = ['_'.join(str(c) for c in col if str(c)) if isinstance(col, tuple) else col for col in t.columns]
    top = t.groupby(['season_start', 'def_team']).head(2)
    cnt = top.groupby(['season_start', 'def_team']).size()
    top = top[top.set_index(['season_start', 'def_team']).index.isin(cnt[cnt == 2].index)]
    A = top.groupby(['season_start', 'def_team']).nth(0).sort_values(['season_start', 'def_team']).reset_index(drop=True)
    B = top.groupby(['season_start', 'def_team']).nth(1).sort_values(['season_start', 'def_team']).reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    rr = float(np.corrcoef(A['D'], B['D'])[0, 1])
    rb = [np.corrcoef(A['D'].values[i], B['D'].values[i])[0, 1] for i in rng.integers(0, len(A), size=(B_BOOT, len(A)))]
    nul = []
    for _ in range(1000):
        bb = B['D'].values.copy()
        for s_ in A['season_start'].unique():
            m = (A['season_start'] == s_).values
            bb[m] = rng.permutation(bb[m])
        nul.append(np.corrcoef(A['D'].values, bb)[0, 1])
    print(f"  team/rink check: S1 split (goals/xG) of the two goalies of a team-season (500+ SOG each for that team): "
          f"{len(A)} pairs, r {rr:+.3f} [{np.percentile(rb, 2.5):+.3f}, {np.percentile(rb, 97.5):+.3f}], chance 95% "
          f"[{np.percentile(nul, 2.5):+.3f}, {np.percentile(nul, 97.5):+.3f}], p {np.mean(np.array(nul) >= rr):.3f}")
    res.append({'split': 'S1 tandem (same team-season) r', 'scale': 'goals/xG (primary)', 'min_sog': 500, 'pairs': len(A),
                'r_yty': rr, 'r_yty_null_lo': np.percentile(rb, 2.5), 'r_yty_null_hi': np.percentile(rb, 97.5),
                'p_yty': float(np.mean(np.array(nul) >= rr))})
    v = x.assign(v=x['xs'] * (1 - x['xs'])).groupby(['season_start', 'goalie'])['v'].sum()
    for mn in (1000, 500):
        g2 = agg[agg['sog'] >= mn].reset_index()
        g2['R'] = g2['ga'] / g2['xs']
        g2['nz'] = np.array([v[k] for k in zip(g2['season_start'], g2['goalie'])]) / g2['xs'] ** 2
        vt = g2['R'].var(ddof=1) - g2['nz'].mean()
        prr = g2.merge(g2.assign(season_start=g2['season_start'] - 1), on=['goalie', 'season_start'], suffixes=('', '_n'))
        nsn = np.mean(g2['nz'] * g2['sog']) / vt if vt > 0 else np.inf
        print(f"  reference overall goals/xG, {mn}+: {len(g2)} goalie-seasons, sd observed {g2['R'].std():.4f}, luck "
              f"{g2['nz'].mean() ** 0.5:.4f}, sd true {np.sqrt(max(vt, 0)):.4f}, shots for signal = noise {nsn:.0f}; year to year r "
              f"{prr['R'].corr(prr['R_n']):+.3f} ({len(prr)} pairs)")
        res.append({'split': 'overall goals/xG', 'scale': 'goals/xG (primary)', 'min_sog': mn, 'goalie_seasons': len(g2),
                    'sd_obs': g2['R'].std(), 'sd_noise_analytic': g2['nz'].mean() ** 0.5, 'sd_true': np.sqrt(max(vt, 0)),
                    'N_sn': nsn, 'pairs': len(prr), 'r_yty': prr['R'].corr(prr['R_n'])})
    return pd.DataFrame(res)


# ================================================================================================ Part 1C
def class_sums(sh):
    t = sh.groupby(['season_start', 'goalie', 'reflex']).agg(sog=('is_sog', 'sum'), ga=('goal', 'sum'), xs=('xs', 'sum'))
    t = t.unstack('reflex').fillna(0.0)
    t.columns = [f'{a}_{"R" if b else "O"}' for a, b in t.columns]
    return t.reset_index()


def reflex_inputs(f, cs):
    rows = []
    for Y in sorted(f['season_start'].unique()):
        pr = cs[(cs['season_start'] >= Y - 3) & (cs['season_start'] < Y)].copy()
        pr['w'] = [W[Y - 1 - s] for s in pr['season_start']]
        for c in ('R', 'O'):
            pr[f'wn_{c}'] = pr['w'] * pr[f'sog_{c}']
            pr[f'wg_{c}'] = pr['w'] * (pr[f'xs_{c}'] - pr[f'ga_{c}'])
        a = pr.groupby('goalie')[['wn_R', 'wn_O', 'wg_R', 'wg_O']].sum()
        a['season_start'] = Y
        rows.append(a.reset_index().rename(columns={'goalie': 'player_id'}))
    a = pd.concat(rows, ignore_index=True)
    return f.merge(a, on=['season_start', 'player_id'], how='left').fillna({'wn_R': 0.0, 'wn_O': 0.0, 'wg_R': 0.0, 'wg_O': 0.0})


def proj_r1(f, b, K):
    ok = (f['wn_R'] > 0) & (f['wn_O'] > 0)
    nR, nO = f['wn_R'].where(ok, 1), f['wn_O'].where(ok, 1)
    Draw = f['wg_R'] / nR - f['wg_O'] / nO
    neff = 4 / (1 / nR + 1 / nO)
    Dh = np.where(ok, Draw * neff / (neff + K), 0.0)
    return np.asarray(gp.proj_marcel(f, K0), float) + b * Dh


def proj_r2(f, b, K):
    gh = np.where(f['wn_R'] > 0, f['wg_R'] / (f['wn_R'] + K).where(f['wn_R'] + K > 0, 1), 0.0)
    return np.asarray(gp.proj_marcel(f, K0), float) + b * gh


def tune2(f, fn, g1, g2):
    best = (np.inf, None, None)
    for a in g1:
        for k in g2:
            e = gp.wrmse(f['sv'], fn(f, a, k), f['shots_against'])
            if e < best[0] - 1e-12:
                best = (e, a, k)
    return best


# ================================================================================================= Part 2
def starts_table(sh, raw):
    """one row per (game, defending team) start; fatigue states from the same goalie's starts that season."""
    # raw is in play order within a game: the first unblocked attempt against each team gives its starter
    first = raw.groupby(['game_id', 'def_team'], sort=False).head(1)
    st = first[['season_start', 'game_id', 'game_date', 'def_team', 'goalie']].rename(columns={'goalie': 'starter'}).copy()
    st['date'] = pd.to_datetime(st['game_date'])
    sog = sh.groupby(['game_id', 'goalie', 'def_team'])['is_sog'].sum()
    st['sog'] = [sog.get((g, p, t), 0) for g, p, t in zip(st['game_id'], st['starter'], st['def_team'])]
    # team schedule (every game of the team that season)
    games = raw[['season_start', 'game_id', 'game_date', 'home', 'away']].drop_duplicates('game_id')
    tg = pd.concat([games.rename(columns={'home': 'team'})[['season_start', 'game_id', 'game_date', 'team']],
                    games.rename(columns={'away': 'team'})[['season_start', 'game_id', 'game_date', 'team']]])
    tg['date'] = pd.to_datetime(tg['game_date'])
    tg = tg.sort_values(['team', 'season_start', 'date', 'game_id'])
    tg['prev_team_game'] = tg.groupby(['team', 'season_start'])['game_id'].shift(1)
    tg['prev_team_date'] = tg.groupby(['team', 'season_start'])['date'].shift(1)
    st = st.merge(tg[['game_id', 'team', 'prev_team_game', 'prev_team_date']].rename(columns={'team': 'def_team'}),
                  on=['game_id', 'def_team'], how='left')
    starter_of = st.set_index(['game_id', 'def_team'])['starter'].to_dict()
    st['prev_team_starter'] = [starter_of.get((g, t)) if pd.notna(g) else None for g, t in zip(st['prev_team_game'], st['def_team'])]
    # own previous start (same season, any team)
    st = st.sort_values(['starter', 'season_start', 'date', 'game_id']).reset_index(drop=True)
    grp = st.groupby(['starter', 'season_start'])
    st['prev_date'] = grp['date'].shift(1)
    st['prev_sog'] = grp['sog'].shift(1)
    st['days'] = (st['date'] - st['prev_date']).dt.days
    st['b2b'] = st['days'] == 1
    st['team_b2b'] = (st['date'] - st['prev_team_date']).dt.days == 1
    st['team_b2b_fresh'] = st['team_b2b'] & (st['prev_team_starter'] != st['starter'])
    # consecutive starts for this team
    run = np.ones(len(st), int)
    key = {}
    order = st.sort_values(['date', 'game_id']).index
    for i in order:
        r = st.loc[i]
        prev = key.get((r['prev_team_game'], r['def_team'])) if pd.notna(r['prev_team_game']) else None
        if prev is not None and prev[0] == r['starter']:
            run[i] = prev[1] + 1
        key[(r['game_id'], r['def_team'])] = (r['starter'], run[i])
    st['run'] = run
    st['b_b2b'] = np.where(st['b2b'], 'goalie b2b', 'not b2b')
    st['b_run'] = pd.cut(st['run'], [0, 1, 3, 6, 10, 999], labels=['1', '2-3', '4-6', '7-10', '11+']).astype(str)
    st['b_load'] = np.where(st['prev_sog'].isna(), 'none',
                            pd.cut(st['prev_sog'], [-1, 24, 29, 34, 39, 999], labels=['<25', '25-29', '30-34', '35-39', '40+']).astype(str))
    st['b_rest'] = np.where(st['days'].isna(), 'none',
                            pd.cut(st['days'], [0, 1, 2, 3, 6, 13, 9999], labels=['1', '2', '3', '4-6', '7-13', '14+']).astype(str))
    return st


BUCKETS = {'F1 goalie back-to-back': ('b_b2b', ['goalie b2b', 'not b2b'], 'not b2b'),
           'F2 consecutive starts': ('b_run', ['1', '2-3', '4-6', '7-10', '11+'], '1'),
           'F3 previous start SOG': ('b_load', ['none', '<25', '25-29', '30-34', '35-39', '40+'], '25-29'),
           'F4 days since last start': ('b_rest', ['none', '1', '2', '3', '4-6', '7-13', '14+'], '2')}


def attach_start(sh, st):
    s = st.set_index(['game_id', 'def_team'])
    key = list(zip(sh['game_id'], sh['def_team']))
    starter = s['starter'].reindex(key).values
    is_start = (sh['goalie'].values == starter)
    sh['is_start'] = is_start
    for col in ('b_b2b', 'b_run', 'b_load', 'b_rest', 'team_b2b_fresh', 'team_b2b'):
        v = s[col].reindex(key).values
        sh[col] = np.where(is_start, v, None)
    return sh


def part2a(sh, seasons, title, expcol=None):
    x = sh[sh['season_start'].isin(seasons) & sh['is_start']].copy()
    gs = x.groupby(['season_start', 'goalie']).apply(lambda z: z['goal'].sum() / z['xs'].sum(), include_groups=False)
    x['xs_own'] = x['xs'] * pd.Series(list(zip(x['season_start'], x['goalie']))).map(gs.to_dict()).values
    out = []
    for nm, (col, cats, ref) in BUCKETS.items():
        for lab, ecol in (('goals / scaled xG', 'xs'), ('goals / own-season level', 'xs_own')) + \
                ((('goals / baseline B', expcol),) if expcol else ()):
            y = x if ecol != expcol else x[x[expcol].notna()]
            y = y.assign(xs=y[ecol])
            groups = [(f'{nm}: {c}', (y[col] == c).values) for c in cats]
            diffs = [(f'{nm}: {c}', f'{nm}: {ref}') for c in cats if c != ref]
            o = facts(y, groups, diffs, f'PART 2A {lab}, {title}')
            out += o
    # team b2b, fresh goalie vs goalie b2b vs not b2b (descriptive)
    y = x.copy()
    lab3 = np.where(y['b_b2b'] == 'goalie b2b', 'goalie b2b', np.where(y['team_b2b_fresh'] == True, 'team b2b, fresh goalie', 'no b2b'))  # noqa: E712
    for lab, ecol in (('goals / scaled xG', 'xs'), ('goals / own-season level', 'xs_own')):
        z = y.assign(xs=y[ecol])
        out += facts(z, [(c, lab3 == c) for c in ('goalie b2b', 'team b2b, fresh goalie', 'no b2b')],
                     [('goalie b2b', 'no b2b'), ('team b2b, fresh goalie', 'no b2b')], f'PART 2A team b2b split, {lab}, {title}')
    return out


def shot_frame2(sh, sc, seasons, tot):
    out = []
    for Y in seasons:
        y = sh[sh['season_start'] == Y].copy()
        y['xp'] = y['xg'] * sc[Y - 1]
        p0 = hs.prior_sums(tot, Y, ['ga', 'xs'])
        y['A'] = y['goalie'].map(p0['ga']).fillna(0.0)
        y['E'] = y['goalie'].map(p0['xs']).fillna(0.0)
        out.append(y)
    return pd.concat(out, ignore_index=True)


def fit_factors(z, pb):
    F = {}
    for nm, (col, cats, _) in BUCKETS.items():
        F[nm] = {}
        for c in cats:
            m = (z[col] == c).values
            F[nm][c] = float((z['goal'].values[m].sum() + 50) / (pb[m].sum() + 50))
    return F


def apply_factor(z, pb, F, nm):
    col = BUCKETS[nm][0]
    f = z[col].map(F[nm]).fillna(1.0).astype(float).values
    return np.clip(pb * f, 1e-4, 0.99)


# ================================================================================================= Part 3
def team_tables(sh):
    gt = sh.groupby(['season_start', 'goalie', 'def_team']).agg(sog=('is_sog', 'sum'), ga=('goal', 'sum'), xs=('xs', 'sum')).reset_index()
    tt = gt.groupby(['season_start', 'def_team'])[['sog', 'ga', 'xs']].sum()
    lg = sh.groupby('season_start').agg(sog=('is_sog', 'sum'), ga=('goal', 'sum'))
    lgsv = (1 - lg['ga'] / lg['sog']).to_dict()
    lgr = (lg['ga'] / lg['sog']).to_dict()
    first = sh.sort_values(['date', 'game_id']).groupby(['season_start', 'goalie']).head(1).set_index(['season_start', 'goalie'])['def_team']
    gtot = gt.groupby(['season_start', 'goalie'])[['sog', 'ga', 'xs']].sum()
    told = gt.sort_values('sog', ascending=False).groupby(['season_start', 'goalie']).head(1).set_index(['season_start', 'goalie'])['def_team']
    return gt, tt, lgsv, lgr, first, gtot, told


def team_measures(Y, pid, team, gt, tt, lgsv, lgr):
    """team's Y-1 numbers: other-goalie dev, g, n (excluding pid) and q_team (all goalies)."""
    s = Y - 1
    if (s, team) not in tt.index:
        return np.nan, np.nan, 0.0, np.nan
    T = tt.loc[(s, team)]
    me = gt[(gt.season_start == s) & (gt.goalie == pid) & (gt.def_team == team)]
    ms, mg, mx = (float(me[c].sum()) for c in ('sog', 'ga', 'xs'))
    n = T['sog'] - ms
    q = lgr[s] - T['xs'] / T['sog']
    if n <= 0:
        return np.nan, np.nan, 0.0, q
    return (1 - (T['ga'] - mg) / n) - lgsv[s], ((T['xs'] - mx) - (T['ga'] - mg)) / n, n, q


def team_inputs(f, T):
    gt, tt, lgsv, lgr, first, gtot, told = T
    rows = []
    for pid, Y in zip(f['player_id'], f['season_start']):
        tn, to = first.get((Y, pid)), told.get((Y - 1, pid))
        if tn is None or to is None or pd.isna(tn) or pd.isna(to):
            rows.append((0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0))
            continue
        dn, _, nn, qn = team_measures(Y, pid, tn, gt, tt, lgsv, lgr)
        do, _, no, qo = team_measures(Y, pid, to, gt, tt, lgsv, lgr)
        rows.append((int(tn != to), 0.0 if np.isnan(dn) else dn, nn, 0.0 if np.isnan(do) else do, no,
                     0.0 if np.isnan(qn) else qn, 0.0 if np.isnan(qo) else qo, 1.0))
    a = pd.DataFrame(rows, columns=['mover', 'dn', 'nn', 'do', 'no', 'qn', 'qo', 'has_pbp'], index=f.index)
    return pd.concat([f, a], axis=1)


def shr(d, n, K):
    return d * n / (n + K) if K > 0 else np.where(n > 0, d, 0.0)


def proj_t(f, which, c, K=None):
    m = np.asarray(gp.proj_marcel(f, K0), float)
    if which == 'T1':
        return m + c * f['qn'].values
    if which == 'T2':
        return m + c * f['mover'].values * (f['qn'].values - f['qo'].values)
    if which == 'T3':
        return m + c * shr(f['dn'].values, f['nn'].values, K)
    if which == 'T4':
        return m + c * f['mover'].values * (shr(f['dn'].values, f['nn'].values, K) - shr(f['do'].values, f['no'].values, K))
    raise ValueError(which)


def wcorr(a, b, w):
    m = np.isfinite(a) & np.isfinite(b) & np.isfinite(w)
    a, b, w = a[m], b[m], w[m]
    ma, mb = np.sum(w * a) / w.sum(), np.sum(w * b) / w.sum()
    return np.sum(w * (a - ma) * (b - mb)) / np.sqrt(np.sum(w * (a - ma) ** 2) * np.sum(w * (b - mb) ** 2))


def part3a(sh, d, lgsv_csv, T, targets, title):
    gt, tt, lgsv, lgr, first, gtot, told = T
    print(f'\n== PART 3A ({title}) ==')
    out = []
    # tandems
    seasons = sorted(set(t - 1 for t in targets) | set(targets))
    g5 = gt[(gt['sog'] >= 500) & gt['season_start'].isin(seasons)].copy()
    g5['dev'] = 1 - g5['ga'] / g5['sog'] - g5['season_start'].map(lgsv)
    g5['g'] = (g5['xs'] - g5['ga']) / g5['sog']
    g5 = g5.sort_values('sog', ascending=False)
    pr = g5.groupby(['season_start', 'def_team']).head(2)
    cnt = pr.groupby(['season_start', 'def_team']).size()
    pr = pr[pr.set_index(['season_start', 'def_team']).index.isin(cnt[cnt == 2].index)]
    A = pr.groupby(['season_start', 'def_team']).nth(0).reset_index(drop=True)
    B = pr.groupby(['season_start', 'def_team']).nth(1).reset_index(drop=True)
    A = A.sort_values(['season_start', 'def_team']).reset_index(drop=True)
    B = B.sort_values(['season_start', 'def_team']).reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    for col in ('dev', 'g'):
        r = float(np.corrcoef(A[col], B[col])[0, 1])
        idx = rng.integers(0, len(A), size=(B_BOOT, len(A)))
        rb = [np.corrcoef(A[col].values[i], B[col].values[i])[0, 1] for i in idx]
        nul = []
        for _ in range(1000):
            bb = B[col].values.copy()
            for s in A['season_start'].unique():
                m = (A['season_start'] == s).values
                bb[m] = rng.permutation(bb[m])
            nul.append(np.corrcoef(A[col].values, bb)[0, 1])
        p = float(np.mean(np.array(nul) >= r))
        print(f'  tandems (two goalies 500+ SOG, same team-season): {len(A)} pairs; r({col}) {r:+.3f} '
              f'[{np.percentile(rb, 2.5):+.3f}, {np.percentile(rb, 97.5):+.3f}], chance 95% [{np.percentile(nul, 2.5):+.3f}, '
              f'{np.percentile(nul, 97.5):+.3f}], p {p:.3f}')
        out.append({'what': f'tandem r({col})', 'n': len(A), 'r': r, 'lo': np.percentile(rb, 2.5), 'hi': np.percentile(rb, 97.5),
                    'p_null': p})
    # movers vs stayers
    rows = []
    fr = gp.frame(d, lgsv_csv, targets)
    marc = dict(zip(zip(fr['player_id'], fr['season_start']), np.asarray(gp.proj_marcel(fr, K0), float) - fr['lg1'].values))
    for (Y, pid), r in gtot.iterrows():
        if Y not in targets or (Y - 1, pid) not in gtot.index:
            continue
        rp = gtot.loc[(Y - 1, pid)]
        if r['sog'] < 500 or rp['sog'] < 500:
            continue
        tn, to = first.get((Y, pid)), told.get((Y - 1, pid))
        dn, gn, nn, qn = team_measures(Y, pid, tn, gt, tt, lgsv, lgr)
        do, go, no, qo = team_measures(Y, pid, to, gt, tt, lgsv, lgr)
        rows.append({'season_start': Y, 'goalie': pid, 'mover': tn != to, 'w': r['sog'],
                     'dev_Y': 1 - r['ga'] / r['sog'] - lgsv[Y], 'g_Y': (r['xs'] - r['ga']) / r['sog'],
                     'marcel': marc.get((pid, Y), np.nan),
                     'own_dev': 1 - rp['ga'] / rp['sog'] - lgsv[Y - 1], 'own_g': (rp['xs'] - rp['ga']) / rp['sog'],
                     'new_oth_dev': dn, 'new_oth_g': gn, 'new_oth_n': nn, 'old_oth_dev': do, 'old_oth_g': go, 'old_oth_n': no,
                     'new_q': qn, 'old_q': qo})
    mv = pd.DataFrame(rows)
    preds = ['marcel', 'own_dev', 'own_g', 'new_oth_dev', 'new_oth_g', 'old_oth_dev', 'old_oth_g', 'new_q', 'old_q']
    for grp, z in (('movers', mv[mv.mover]), ('stayers', mv[~mv.mover])):
        z = z.reset_index(drop=True)
        gidx = pd.factorize(z['goalie'])[0]
        cb = hs.boot_counts(gidx.max() + 1)
        print(f'  {grp}: {len(z)} goalie-seasons ({z.goalie.nunique()} goalies), 500+ SOG both seasons; '
              f'shot-weighted r with next season (CI: goalie bootstrap)')
        for out_col in ('dev_Y', 'g_Y'):
            for pcol in preds:
                r = wcorr(z[pcol].values, z[out_col].values, z['w'].values)
                bs_ = []
                for c in cb[:200 if grp == 'stayers' else B_BOOT]:
                    wt = z['w'].values * c[gidx]
                    bs_.append(wcorr(z[pcol].values, z[out_col].values, wt))
                lo, hi = np.nanpercentile(bs_, [2.5, 97.5])
                nok = int(np.isfinite(z[pcol]).sum())
                print(f'    {out_col} vs {pcol:12s} r {r:+.3f} [{lo:+.3f}, {hi:+.3f}] (n {nok})')
                out.append({'what': f'{grp}: {out_col} vs {pcol}', 'n': nok, 'r': r, 'lo': lo, 'hi': hi})
        # joint WLS: dev_Y ~ marcel + new_oth_dev + old_oth_dev (rows with all finite)
        cols = ['marcel', 'new_oth_dev', 'old_oth_dev'] if grp == 'movers' else ['marcel', 'new_oth_dev']
        names = ['const', 'Marcel', 'new-team others', 'old-team others'] if grp == 'movers' else ['const', 'Marcel', 'team others']
        zz = z[np.isfinite(z[cols]).all(axis=1)].reset_index(drop=True)
        if len(zz) > 10:
            Xm = np.column_stack([np.ones(len(zz))] + [zz[c_] for c_ in cols])
            gidx = pd.factorize(zz['goalie'])[0]
            cb = hs.boot_counts(gidx.max() + 1)

            def wls(wt):
                sw = np.sqrt(wt)
                return np.linalg.lstsq(Xm * sw[:, None], zz['dev_Y'].values * sw, rcond=None)[0]
            b = wls(zz['w'].values)
            bb = np.array([wls(zz['w'].values * c[gidx]) for c in cb[:B_BOOT if grp == 'movers' else 500]])
            lo, hi = np.percentile(bb, [2.5, 97.5], axis=0)
            print(f'    joint WLS dev_Y (n {len(zz)}): ' + ', '.join(
                f'{nm} {b[i]:+.3f} [{lo[i]:+.3f}, {hi[i]:+.3f}]' for i, nm in enumerate(names)))
            for i, nm in enumerate(names):
                out.append({'what': f'{grp}: joint WLS coef {nm}', 'n': len(zz), 'r': b[i], 'lo': lo[i], 'hi': hi[i]})
    return out, mv


# ================================================================================================= grading
def grade_rows(name, ft, p, pm, mover_mask):
    g = gp.grades(ft, p)
    v = gp.verdict(ft, p, pm) if name != 'Marcel' else ('', '', '', [0, 0, 0], 'baseline')
    by = [gp.wrmse(ft['sv'][ft.season_start == Y], p[(ft.season_start == Y).values], ft['shots_against'][ft.season_start == Y]) for Y in TEST]
    r = {'method': name, 'RMSE': g['RMSE'], 'change': v[0], 'lo': v[1], 'hi': v[2],
         'by_season_change': ' / '.join(f'{x:+.2%}' for x in v[3]) if name != 'Marcel' else '',
         'RMSE_by_season': ' / '.join(f'{x:.5f}' for x in by), 'bias': g['bias'], 'RMSE_nobias': g['RMSE_nobias'],
         'max_abs_shift': float(np.max(np.abs(p - pm))), 'verdict': v[4]}
    if name != 'Marcel' and v[4] == 'PASS' and g['RMSE_nobias'] >= gp.grades(ft, pm)['RMSE_nobias']:
        r['verdict'] = 'PASS (level only)'
    m = np.asarray(mover_mask, bool)
    if m.sum() > 0:
        fm = ft[m]
        pmm, pcm = pm[m], p[m]
        e_c, e_b = gp.wrmse(fm['sv'], pcm, fm['shots_against']), gp.wrmse(fm['sv'], pmm, fm['shots_against'])
        r['movers_RMSE'] = e_c
        if name != 'Marcel':
            lo, hi = gp.bootstrap(fm, pcm, pmm)
            bys = []
            for Y in TEST:
                k = (fm['season_start'] == Y).values
                bys.append(gp.wrmse(fm['sv'][k], pcm[k], fm['shots_against'][k]) / gp.wrmse(fm['sv'][k], pmm[k], fm['shots_against'][k]) - 1
                           if k.sum() else np.nan)
            r.update({'movers_change': e_c / e_b - 1, 'movers_lo': lo, 'movers_hi': hi,
                      'movers_by_season': ' / '.join(f'{x:+.2%}' for x in bys),
                      'movers_verdict': 'PASS' if (hi < 0 and sum(x < 0 for x in bys) >= 2) else
                      ('FAIL (worse or tied)' if e_c >= e_b else 'FAIL (no clear gain)')})
    return r


# =================================================================================================== main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--derive-only', action='store_true')
    ap.add_argument('--reproduce', action='store_true')
    a = ap.parse_args()
    d, lgsv_csv = hs.load_csv()
    if a.reproduce:
        fd = gp.frame(d, lgsv_csv, list(range(2013, 2023)))
        e = gp.wrmse(fd['sv'], gp.proj_marcel(fd, K0), fd['shots_against'])
        ft = gp.frame(d, lgsv_csv, TEST)
        et = gp.wrmse(ft['sv'], gp.proj_marcel(ft, K0), ft['shots_against'])
        print(f'reproduce 12/5 Marcel (K {K0:.0f}): derive 2013-22 RMSE {e:.5f} ({len(fd)} rows); TEST RMSE {et:.5f} '
              f'({len(ft)} rows, {int(ft.shots_against.sum())} shots)')
        assert round(et, 5) == 0.01308 and len(ft) == 246 and int(ft.shots_against.sum()) == 215538
        print('reproduced: matches the published .01308 on the same 246 goalie-seasons')
        return

    sh, raw, sc = load_shots()
    if DRYRUN:
        sh, raw = sh[sh.season_start <= 2022].reset_index(drop=True), raw[raw.season_start <= 2022]
        d = d[d.season_start <= 2022]
        lgsv_csv = {k: v for k, v in lgsv_csv.items() if k <= 2022}
        print('DRY RUN (code check): data cut at 2022-23; "test" = 2020-22; nothing here is a result')
    print(f'study shots 2017-26: {len(sh)} ({int(sh.is_sog.sum())} SOG); season xG scales derive:',
          {k: round(v, 3) for k, v in sc.items() if k <= 2022})
    sh = classify(sh)
    st = starts_table(sh, raw)
    sh = attach_start(sh, st)
    print(f'starts: {len(st)} ({st.starter.nunique()} goalies); share of study shots faced by the starter {sh.is_start.mean():.3f}')
    print('  start-level state counts (all seasons, no outcomes):')
    for nm, (col, cats, _) in BUCKETS.items():
        print(f'    {nm}: ' + ', '.join(f'{c} {int((st[col] == c).sum())}' for c in cats))
    print(f"    team b2b with a fresh goalie: {int(st.team_b2b_fresh.sum())}; team b2b total {int(st.team_b2b.sum())}")
    derive_seasons = [s for s in ALL if s <= 2022]
    shd = sh[sh['season_start'] <= 2022]
    T_d = team_tables(shd)
    T_all = team_tables(sh)

    # ------------------------------------------------------------------ tuning (derive targets only)
    print('\n================ TUNING (targets 2018-19..2022-23) ================')
    fd = gp.frame(d, lgsv_csv, DERIVE)
    pm_d = np.asarray(gp.proj_marcel(fd, K0), float)
    e0 = gp.wrmse(fd['sv'], pm_d, fd['shots_against'])
    print(f'  Marcel K {K0:.0f}: derive RMSE {e0:.5f} ({len(fd)} goalie-seasons)')
    cs_d = class_sums(shd)
    fr_d = reflex_inputs(fd, cs_d)
    e1, b1, k1 = tune2(fr_d, proj_r1, B_GRID, KR1_GRID)
    e2, b2, k2 = tune2(fr_d, proj_r2, B_GRID, KR1_GRID)
    print(f'  R1 reflex split: b {b1}, K {k1:g}: RMSE {e1:.5f}; R2 reflex GSAx: b {b2}, K {k2:g}: RMSE {e2:.5f}')
    ftd = team_inputs(fd, T_d)
    print(f"  team inputs: movers among derive rows {int(ftd.mover.sum())} of {len(ftd)}; rows with pbp {int(ftd.has_pbp.sum())}")
    tp = {}
    for which, grid, kg in (('T1', C_GRID_Q, [None]), ('T2', C_GRID_Q, [None]), ('T3', C_GRID_T, KT_GRID), ('T4', C_GRID_T, KT_GRID)):
        best = (np.inf, None, None)
        for c in grid:
            for K in kg:
                e = gp.wrmse(ftd['sv'], proj_t(ftd, which, c, K), ftd['shots_against'])
                if e < best[0] - 1e-12:
                    best = (e, c, K)
        tp[which] = best
        print(f'  {which}: c {best[1]}, K_t {best[2]}: RMSE {best[0]:.5f} (Marcel {e0:.5f})')
    # shot level (Part 2)
    tot = sh[sh['season_start'] <= 2022].groupby(['season_start', 'goalie']).agg(ga=('goal', 'sum'), xs=('xs', 'sum')).reset_index()
    zd = shot_frame2(shd, sc, DERIVE, tot)
    yd = zd['goal'].values
    llr = [hs.ll(yd, hs.p_base(zd, k)).mean() for k in KR_GRID]
    KR = KR_GRID[int(np.argmin(llr))]
    print(f'  Part 2 baseline B: log loss by K_R ' + ', '.join(f'{k:g}: {x:.6f}' for k, x in zip(KR_GRID, llr)) + f' -> K_R {KR:g}')
    pbd = np.asarray(hs.p_base(zd, KR), float)
    F = fit_factors(zd, pbd)
    for nm in BUCKETS:
        l = hs.ll(yd, apply_factor(zd, pbd, F, nm)).mean()
        print(f"  {nm}: factors " + ', '.join(f'{c} {v:.3f}' for c, v in F[nm].items()) + f'; derive log loss {l:.6f} (B {min(llr):.6f})')
    params = {'R1': [b1, k1], 'R2': [b2, k2], 'T': {k: [v[1], v[2]] for k, v in tp.items()}, 'K_R': KR, 'F': F}
    json.dump(params, open(os.path.join(OUT, 'params.json'), 'w'), indent=1, default=str)

    if a.derive_only:
        o1 = part1a(sh, derive_seasons, 'derive 2017-18..2022-23')
        part1b_ratio(sh, derive_seasons, 'derive 2017-18..2022-23')
        part1b(sh, derive_seasons, 'derive 2017-18..2022-23')
        part2a(sh[sh.season_start <= 2022], derive_seasons, 'derive 2017-18..2022-23')
        part3a(shd, d, lgsv_csv, T_d, DERIVE, 'derive targets 2018-19..2022-23')
        print('\n--derive-only: stopping before any test-season outcome is read.')
        return

    # ================================================================ TEST (read once)
    print('\n================ TEST 2023-24..2025-26 (single read) ================')
    ft = gp.frame(d, lgsv_csv, TEST)
    pm = np.asarray(gp.proj_marcel(ft, K0), float)
    print(f'  Marcel test RMSE {gp.wrmse(ft["sv"], pm, ft["shots_against"]):.5f} ({len(ft)} goalie-seasons, '
          f'{int(ft.shots_against.sum())} shots)')
    cs = class_sums(sh)
    frt = reflex_inputs(ft, cs)
    ftt = team_inputs(ft, T_all)
    assert (frt['player_id'].values == ft['player_id'].values).all() and (ftt['player_id'].values == ft['player_id'].values).all()
    mov = ftt['mover'].values.astype(bool)
    print(f'  movers among test rows: {int(mov.sum())} ({int(ft.shots_against[mov].sum())} shots); by season',
          ftt.groupby('season_start')['mover'].sum().to_dict())
    P = {'Marcel': pm, 'R1 reflex split': proj_r1(frt, b1, k1), 'R2 reflex GSAx': proj_r2(frt, b2, k2)}
    for w_, lab in (('T1', 'T1 new-team shot quality (all)'), ('T2', 'T2 switch, shot quality (movers)'),
                    ('T3', 'T3 new-team other goalies (all)'), ('T4', 'T4 switch, other goalies (movers)')):
        P[lab] = np.asarray(proj_t(ftt, w_, tp[w_][1], tp[w_][2]), float)
    rows = [grade_rows(m, ft, np.asarray(p, float), pm, mov) for m, p in P.items()]
    tc = pd.DataFrame(rows)
    print(tc.to_string(index=False))
    tc.to_csv(os.path.join(OUT, 'test_season.csv'), index=False)
    big = (ft['shots_against'] >= 1000).values
    print('  1,000+ shot rows (', int(big.sum()), '):', {m: round(gp.wrmse(ft['sv'][big], p[big], ft['shots_against'][big]), 5) for m, p in P.items()})
    print('  movers per season: Marcel RMSE ' + ' / '.join(
        f"{gp.wrmse(ft['sv'][mov & (ft.season_start == Y).values], pm[mov & (ft.season_start == Y).values], ft['shots_against'][mov & (ft.season_start == Y).values]):.5f} (n {int((mov & (ft.season_start == Y).values).sum())})" for Y in TEST))

    # Part 2 shot level
    tot_all = sh.groupby(['season_start', 'goalie']).agg(ga=('goal', 'sum'), xs=('xs', 'sum')).reset_index()
    zt = shot_frame2(sh, sc, TEST, tot_all)
    yt = zt['goal'].values
    pb = np.asarray(hs.p_base(zt, KR), float)
    lb = hs.ll(yt, pb)
    gid, gi = np.unique(zt['goalie'].values, return_inverse=True)
    cnt = hs.boot_counts(len(gid))
    Ng = np.bincount(gi, minlength=len(gid)).astype(float)
    print(f'\n  shot level: {len(zt)} test shots, {int(yt.sum())} goals, {len(gid)} goalies; baseline log loss {lb.mean():.6f}')
    srows = []
    stz = zt['is_start'].values
    for m, p in [('B baseline', pb)] + [(nm, apply_factor(zt, pb, F, nm)) for nm in BUCKETS]:
        lc = hs.ll(yt, p)
        dl = lc - lb
        Dg = np.bincount(gi, weights=dl, minlength=len(gid))
        bd = (cnt @ Dg) / (cnt @ Ng)
        dbys = [float(dl[(zt.season_start == Y).values].mean()) for Y in TEST]
        bys = [float(lc[(zt.season_start == Y).values].mean()) for Y in TEST]
        gm = zt.assign(p=p, y=yt)[stz].groupby(['game_id', 'goalie']).agg(p=('p', 'sum'), y=('y', 'sum'))
        dev = 2 * np.sum(np.where(gm.y > 0, gm.y * np.log(np.where(gm.y > 0, gm.y, 1) / gm.p), 0) - (gm.y - gm.p)) / len(gm)
        ok = (np.percentile(bd, 97.5) < 0) and max(dbys) <= 0
        srows.append({'method': m, 'logloss': lc.mean(), 'diff': dl.mean(), 'lo': np.percentile(bd, 2.5), 'hi': np.percentile(bd, 97.5),
                      'diff_by_season': ' / '.join(f'{x:+.2e}' for x in dbys), 'logloss_by_season': ' / '.join(f'{x:.6f}' for x in bys),
                      'start_GA_MAE': float(np.mean(np.abs(gm.p - gm.y))), 'start_poisson_dev': float(dev),
                      'mean_p_over_goals': float(p.sum() / yt.sum()),
                      'verdict': 'baseline' if m.startswith('B ') else ('PASS' if ok else ('FAIL (worse or tied)' if dl.mean() >= 0 else 'FAIL (no clear gain)'))})
    stt = pd.DataFrame(srows)
    print(stt.to_string(index=False))
    stt.to_csv(os.path.join(OUT, 'test_shot.csv'), index=False)
    # factor buckets on test, observed vs baseline (descriptive)
    for nm, (col, cats, _) in BUCKETS.items():
        print(f'  test {nm}: goals / baseline B by bucket: ' + ', '.join(
            f"{c} {yt[(zt[col] == c).values].sum() / pb[(zt[col] == c).values].sum():.3f} (n starts "
            f"{zt[(zt[col] == c).values][['game_id', 'goalie']].drop_duplicates().shape[0]})" for c in cats))

    # ---- descriptive parts on all complete seasons (after the test read)
    out = part1a(sh, ALL, 'all seasons 2017-18..2025-26')
    pd.DataFrame(out).to_csv(os.path.join(OUT, 'part1a.csv'), index=False)
    p1r = part1b_ratio(sh, ALL, 'all seasons 2017-18..2025-26')
    p1b = part1b(sh, ALL, 'all seasons 2017-18..2025-26')
    pd.concat([p1r, p1b.assign(scale='per-SOG, label shuffle (as written, biased)')]).to_csv(
        os.path.join(OUT, 'part1b.csv'), index=False)
    # baseline-B expected for 2018+ (prospective per season, K_R tuned on derive)
    zz = shot_frame2(sh, sc, list(range(2018, LAST + 1)), tot_all)
    zz['xb'] = np.asarray(hs.p_base(zz, KR), float)
    assert len(zz) == int((sh.season_start >= 2018).sum()) and (zz['game_id'].values == sh.loc[sh.season_start >= 2018, 'game_id'].values).all()
    o2 = part2a(sh, ALL, 'all seasons 2017-18..2025-26')
    xb = sh.copy()
    xb['xb'] = np.nan
    xb.loc[xb.season_start >= 2018, 'xb'] = zz['xb'].values
    o2b = []
    for nm, (col, cats, ref) in BUCKETS.items():
        y = xb[(xb.season_start >= 2018) & xb['is_start']]
        y = y.assign(xs=y['xb'])
        o2b += facts(y, [(f'{nm}: {c}', (y[col] == c).values) for c in cats],
                     [(f'{nm}: {c}', f'{nm}: {ref}') for c in cats if c != ref], 'PART 2A goals / baseline B (his prior level), 2018-26')
    pd.DataFrame(o2 + o2b).to_csv(os.path.join(OUT, 'part2a.csv'), index=False)
    o3, mv = part3a(sh, d, lgsv_csv, T_all, list(range(2018, LAST + 1)), f'targets 2018-19..{LAST}-{LAST - 1999}')
    pd.DataFrame(o3).to_csv(os.path.join(OUT, 'part3a.csv'), index=False)
    mv.to_csv(os.path.join(OUT, 'movers.csv'), index=False)


if __name__ == '__main__':
    main()
