#!/usr/bin/env python3
"""run_study.py -- goalie handedness / shot side study (PREREG.md).

    cd nhl/rnd_goalie_handedness_20261205
    ~/MLB2026_venv311/bin/python run_study.py --reproduce              # 12/5 Marcel baseline only (asserts .01308)
    ~/MLB2026_venv311/bin/python run_study.py --derive-only            # orientation, A/B on 2017-22, tune C; no test read
    ~/MLB2026_venv311/bin/python run_study.py > out/run_study.txt      # the single test read, then A/B on 2017-26

Inputs: out/shots.pkl (build_shots.py), cache/handedness.csv (fetch_handedness.py), ~/sql_practice/nhl/nhl_goalies.csv.
Reuses the 12/5 study's Marcel code (frame, proj_marcel, wrmse, grades, bootstrap, verdict) unchanged.
"""
import argparse
import importlib.util
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
_spec = importlib.util.spec_from_file_location(
    'goalie_projection_20261205', os.path.join(REPO, 'nhl', 'rnd_goalie_projection_20261205', 'run_study.py'))
gp = importlib.util.module_from_spec(_spec)          # the 12/5 goalie projection study's code, unchanged
_spec.loader.exec_module(gp)

CSV = os.path.expanduser('~/sql_practice/nhl/nhl_goalies.csv')
K0 = 22400.0                                   # 12/5 Marcel K (weighted shots)
W = (5, 4, 3)
DERIVE = [2018, 2019, 2020, 2021, 2022]        # Part C tuning targets
TEST = [2023, 2024, 2025]
ALL = list(range(2017, 2026))
CENTER = 3.0
MU_GRID = np.round(np.arange(-0.010, 0.01001, 0.0005), 4)
KD_GRID = [0, 1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5, 2e5, 5e5, 1e6, np.inf]
KR_GRID = [0, 10, 20, 40, 80, 160, 320, 640, 1280, np.inf]
KS_GRID = [5, 10, 20, 40, 80, 160, 320, 640, 1280, np.inf]
B_BOOT, SEED = 2000, 7
N_PERM = int(os.environ.get('N_PERM_DEBUG', 1000))   # 1,000 per PREREG; the env override is for debugging only
pd.set_option('display.width', 220)


# ----------------------------------------------------------------------------------------------------- shots
def load_shots():
    sh = pd.read_pickle(os.path.join(HERE, 'out', 'shots.pkl'))
    sh = sh[(sh['unb'] == 1) & sh['dist'].notna() & sh['goalie'].notna() & (sh['season_start'] <= 2025)].copy()
    sh['goalie'] = sh['goalie'].astype('int64')
    sh['is_sog'] = sh['type'].isin({'shot-on-goal', 'goal'}).astype(int)
    hd = pd.read_csv(os.path.join(HERE, 'cache', 'handedness.csv'))
    hand = hd.set_index('player_id')['shoots_catches'].to_dict()
    pos = hd.set_index('player_id')['position'].to_dict()
    sh['catch'] = sh['goalie'].map(hand)
    sh['shand'] = sh['shooter'].astype('float').map(hand)
    sh['spos'] = sh['shooter'].astype('float').map(pos)
    sc = sh.groupby('season_start').apply(lambda x: x['goal'].sum() / x['xg'].sum(), include_groups=False).to_dict()
    sh['scale'] = sh['season_start'].map(sc)
    sh['xs'] = sh['xg'] * sh['scale']
    return sh.reset_index(drop=True), sc, hand


def orientation(sh):
    """Attacker's-left y-sign from defensemen point-shot locations (no outcomes). PREREG Geometry."""
    d = sh[(sh['spos'] == 'D') & (sh['xn'] < 55) & (sh['yn'] != 0) & sh['shand'].isin(['L', 'R'])]
    print('\n== orientation: share of defensemen point shots (x_norm < 55) with y_norm > 0 ==')
    der = d[d['season_start'] <= 2022]
    sL = float((der.loc[der.shand == 'L', 'yn'] > 0).mean())
    sR = float((der.loc[der.shand == 'R', 'yn'] > 0).mean())
    print(f'  derive 2017-22: left-shot D {sL:.3f} (n {int((der.shand == "L").sum())}), right-shot D {sR:.3f} '
          f'(n {int((der.shand == "R").sum())})')
    if sL >= 0.6 and sR <= 0.4:
        AL = 1
    elif sL <= 0.4 and sR >= 0.6:
        AL = -1
    else:
        raise SystemExit('orientation check failed: study stops (PREREG)')
    ok = []
    for s, x in d.groupby('season_start'):
        a = float((x.loc[x.shand == 'L', 'yn'] * AL > 0).mean())
        b = float((x.loc[x.shand == 'R', 'yn'] * AL > 0).mean())
        good = a >= 0.6 and b <= 0.4
        print(f'  {s}: left-shot D on attacker-left {a:.3f}, right-shot D {b:.3f} -> {"ok" if good else "FAIL"}')
        if good:
            ok.append(s)
    ov = sh[sh['shooter'] == 8471214]
    print(f'  AL = {AL:+d}. Ovechkin (right shot): share of unblocked attempts from attacker-left (y_al > 3) '
          f'{float((ov.yn * AL > CENTER).mean()):.3f}, attacker-right {float((ov.yn * AL < -CENTER).mean()):.3f} '
          f'(n {len(ov)})')
    return AL, ok


def label(sh, AL):
    yal = sh['yn'] * AL
    att = np.where(yal > CENTER, 'L', np.where(yal < -CENTER, 'R', 'C'))
    sh['att_side'] = att
    gl = ((sh['catch'] == 'L') & (att == 'R')) | ((sh['catch'] == 'R') & (att == 'L'))
    bl = ((sh['catch'] == 'L') & (att == 'L')) | ((sh['catch'] == 'R') & (att == 'R'))
    sh['gside'] = np.where(att == 'C', 'center', np.where(gl, 'glove', np.where(bl, 'blocker', None)))
    kn = sh['shand'].isin(['L', 'R']) & sh['catch'].isin(['L', 'R'])
    sh['hmatch'] = np.where(kn, np.where(sh['shand'] == sh['catch'], 'same', 'opposite'), None)
    ow = ((sh['shand'] == 'L') & (att == 'R')) | ((sh['shand'] == 'R') & (att == 'L'))
    ss = ((sh['shand'] == 'L') & (att == 'L')) | ((sh['shand'] == 'R') & (att == 'R'))
    sh['wing'] = np.where(att == 'C', 'center', np.where(ow, 'off-wing', np.where(ss, 'strong', None)))
    return sh


# ---------------------------------------------------------------------------------------------- Part A
def boot_counts(n, B=B_BOOT, seed=SEED):
    rng = np.random.default_rng(seed)
    return rng.multinomial(n, np.full(n, 1 / n), size=B)


def part_a(sh, seasons, title):
    x = sh[sh['season_start'].isin(seasons)]
    gid, gi = np.unique(x['goalie'].values, return_inverse=True)
    cnt = boot_counts(len(gid))
    print(f'\n== PART A ({title}): {len(x)} unblocked attempts, {int(x.is_sog.sum())} SOG, {len(gid)} goalies ==')
    print('   goals/xG = goals / season-scaled xG (1.00 = league); 95% CI goalie-cluster bootstrap (2,000, seed 7)')
    out = []

    def table(col, cats, name, mask=None, base=None):
        y = x if mask is None else x[mask(x)]
        gidx = np.searchsorted(gid, y['goalie'].values)
        st = {}
        for c in cats:
            m = (y[col] == c).values
            G = np.bincount(gidx[m], weights=y['goal'].values[m], minlength=len(gid))
            X = np.bincount(gidx[m], weights=y['xs'].values[m], minlength=len(gid))
            S = np.bincount(gidx[m], weights=y['is_sog'].values[m], minlength=len(gid))
            st[c] = (G, X, S)
            bg, bx, bs = cnt @ G, cnt @ X, cnt @ S
            r, sv = bg / bx, 1 - bg / bs
            row = {'split': name, 'group': c, 'goalies': int((S > 0).sum()), 'attempts': int(m.sum()),
                   'SOG': int(S.sum()), 'goals': int(G.sum()), 'xG': X.sum(), 'save%': 1 - G.sum() / S.sum(),
                   'sv_lo': np.percentile(sv, 2.5), 'sv_hi': np.percentile(sv, 97.5),
                   'G/xG': G.sum() / X.sum(), 'r_lo': np.percentile(r, 2.5), 'r_hi': np.percentile(r, 97.5)}
            out.append(row)
            print(f"  {name:34s} {c:9s} goalies {row['goalies']:3d}  SOG {row['SOG']:7d}  save% {row['save%']:.4f} "
                  f"[{row['sv_lo']:.4f}, {row['sv_hi']:.4f}]  goals/xG {row['G/xG']:.3f} [{row['r_lo']:.3f}, {row['r_hi']:.3f}]")
        if base is not None:
            a, b = base
            (Ga, Xa, Sa), (Gb, Xb, Sb) = st[a], st[b]
            d_r = (cnt @ Ga) / (cnt @ Xa) - (cnt @ Gb) / (cnt @ Xb)
            d_s = (1 - (cnt @ Ga) / (cnt @ Sa)) - (1 - (cnt @ Gb) / (cnt @ Sb))
            pr = Ga.sum() / Xa.sum() - Gb.sum() / Xb.sum()
            ps = (1 - Ga.sum() / Sa.sum()) - (1 - Gb.sum() / Sb.sum())
            print(f"  {'':34s} {a} - {b}: save% {ps:+.4f} [{np.percentile(d_s, 2.5):+.4f}, {np.percentile(d_s, 97.5):+.4f}]"
                  f"  goals/xG {pr:+.3f} [{np.percentile(d_r, 2.5):+.3f}, {np.percentile(d_r, 97.5):+.3f}]")
            out.append({'split': name, 'group': f'{a} - {b}', 'save%': ps, 'sv_lo': np.percentile(d_s, 2.5),
                        'sv_hi': np.percentile(d_s, 97.5), 'G/xG': pr, 'r_lo': np.percentile(d_r, 2.5),
                        'r_hi': np.percentile(d_r, 97.5)})

    print('  share of SOG by goalie catch hand:', (x.groupby('catch')['is_sog'].sum() / x['is_sog'].sum()).round(3).to_dict(),
          '| goalie-seasons (100+ SOG) by catch hand:',
          x.groupby(['catch', 'season_start', 'goalie'])['is_sog'].sum().pipe(lambda v: v[v >= 100]).groupby(level=0).size().to_dict())
    print('  share of attempts by shooter hand:', (x['shand'].value_counts(normalize=True)).round(3).to_dict())
    table('catch', ['L', 'R'], 'A1 goalie catch hand', base=('R', 'L'))
    table('hmatch', ['same', 'opposite'], 'A2 shooter vs goalie hand', base=('same', 'opposite'))
    for ch in ('L', 'R'):
        table('shand', ['L', 'R'], f'A2 shooter hand, catch-{ch} goalies', mask=lambda v, ch=ch: v['catch'] == ch,
              base=('L', 'R'))
    table('gside', ['glove', 'center', 'blocker'], 'A3 origin vs goalie glove', base=('glove', 'blocker'))
    for ch in ('L', 'R'):
        table('gside', ['glove', 'center', 'blocker'], f'A3 origin vs glove, catch-{ch}',
              mask=lambda v, ch=ch: v['catch'] == ch, base=('glove', 'blocker'))
    table('wing', ['off-wing', 'strong'], 'A4 off-wing vs strong side', base=('off-wing', 'strong'))
    table('wing', ['off-wing', 'strong'], 'A4 forwards', mask=lambda v: v['spos'].isin(['C', 'L', 'R']),
          base=('off-wing', 'strong'))
    table('wing', ['off-wing', 'strong'], 'A4 defensemen', mask=lambda v: v['spos'] == 'D', base=('off-wing', 'strong'))
    for hm in ('same', 'opposite'):
        table('wing', ['off-wing', 'strong'], f'A4 off-wing, {hm}-hand', mask=lambda v, hm=hm: v['hmatch'] == hm,
              base=('off-wing', 'strong'))
    five = lambda v: v['strength'] == '5v5'  # noqa: E731
    table('hmatch', ['same', 'opposite'], 'A5 5v5 shooter vs goalie hand', mask=five, base=('same', 'opposite'))
    table('gside', ['glove', 'center', 'blocker'], 'A5 5v5 origin vs glove', mask=five, base=('glove', 'blocker'))
    table('wing', ['off-wing', 'strong'], 'A5 5v5 off-wing vs strong', mask=five, base=('off-wing', 'strong'))
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------------------------- Part B
def split_stats(gs, lab, ga, xs, sog, n_gs):
    """per goalie-season g for label 0 and 1 -> D = g1 - g0 (label 1 = glove / same), sums per label."""
    k = gs * 2 + lab
    G = np.bincount(k, weights=ga, minlength=2 * n_gs).reshape(n_gs, 2)
    X = np.bincount(k, weights=xs, minlength=2 * n_gs).reshape(n_gs, 2)
    S = np.bincount(k, weights=sog, minlength=2 * n_gs).reshape(n_gs, 2)
    with np.errstate(invalid='ignore', divide='ignore'):
        g = (X - G) / S
    return g[:, 1] - g[:, 0], S


def corr(a, b):
    m = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[m], b[m])[0, 1]) if m.sum() > 2 else np.nan


def part_b(sh, seasons, title):
    print(f'\n== PART B ({title}): is a goalie\'s split a lasting skill? ==')
    x = sh[sh['season_start'].isin(seasons)]
    gsog = x.groupby(['season_start', 'goalie'])['is_sog'].sum()
    res = {}
    for split, col, one, zero in (('side', 'gside', 'glove', 'blocker'), ('hand', 'hmatch', 'same', 'opposite')):
        for mn in (1000, 500):
            elig = gsog[gsog >= mn].index
            y = x.set_index(['season_start', 'goalie']).loc[lambda v: v.index.isin(elig)].reset_index()
            y = y[y[col].isin([one, zero])].copy()
            keys = y[['season_start', 'goalie']].drop_duplicates().sort_values(['season_start', 'goalie'])
            keys['gs'] = np.arange(len(keys))
            y = y.merge(keys, on=['season_start', 'goalie'])
            y = y.sort_values(['gs', 'game_date', 'game_id']).reset_index(drop=True)
            gs = y['gs'].values
            lab = (y[col] == one).values.astype(int)
            ga, xs, sog = y['goal'].values.astype(float), y['xs'].values, y['is_sog'].values.astype(float)
            n = len(keys)
            D, S = split_stats(gs, lab, ga, xs, sog, n)
            N = S.sum(1)
            # analytic noise var of D
            v = xs * (1 - xs)
            V = np.bincount(gs * 2 + lab, weights=v, minlength=2 * n).reshape(n, 2)
            nz = V[:, 1] / S[:, 1] ** 2 + V[:, 0] / S[:, 0] ** 2
            # odd / even games
            gord = y.groupby('gs')['game_id'].transform(lambda s: pd.factorize(s)[0] % 2).values
            Do, _ = split_stats(gs * 2 + gord, lab, ga, xs, sog, 2 * n)
            Do = Do.reshape(n, 2)
            # consecutive-season pairs
            kk = keys.set_index(['goalie', 'season_start'])['gs']
            pairs = [(kk[(g_, s_)], kk[(g_, s_ + 1)]) for g_, s_ in kk.index if (g_, s_ + 1) in kk.index]
            pa, pb = (np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])) if pairs else (np.array([], int),) * 2
            obs = {'var': np.var(D, ddof=1), 'r_yty': corr(D[pa], D[pb]) if len(pa) > 2 else np.nan,
                   'r_half': corr(Do[:, 0], Do[:, 1])}
            # permutation null: shuffle labels within goalie-season
            rng = np.random.default_rng(SEED)
            pv, pyty, phalf = [], [], []
            for _ in range(N_PERM):
                perm = np.argsort(gs + rng.random(len(gs)), kind='stable')
                lp = lab[perm]
                Dp, _ = split_stats(gs, lp, ga, xs, sog, n)
                Dop, _ = split_stats(gs * 2 + gord, lp, ga, xs, sog, 2 * n)
                Dop = Dop.reshape(n, 2)
                pv.append(np.var(Dp, ddof=1))
                pyty.append(corr(Dp[pa], Dp[pb]) if len(pa) > 2 else np.nan)
                phalf.append(corr(Dop[:, 0], Dop[:, 1]))
            pv, pyty, phalf = map(np.array, (pv, pyty, phalf))
            vt_perm = obs['var'] - pv.mean()
            vt_an = obs['var'] - nz.mean()
            c = np.mean(nz * N)
            # goalie bootstrap on the analytic var_true
            gidx = pd.factorize(keys['goalie'])[0]
            ng = gidx.max() + 1
            cb = boot_counts(ng)
            wcnt = cb[:, gidx]                                      # B x n weights per goalie-season
            sw = wcnt.sum(1)
            mD = (wcnt @ D) / sw
            vD = (wcnt @ D ** 2 - sw * mD ** 2) / (sw - 1)
            vtb = vD - (wcnt @ nz) / sw
            lo, hi = np.percentile(vtb, [2.5, 97.5])
            sb = (2 * obs['r_half']) / (1 + obs['r_half'])
            r = {'split': split, 'min_sog': mn, 'goalie_seasons': n, 'goalies': ng, 'mean_N': N.mean(),
                 'sd_obs': obs['var'] ** 0.5, 'sd_noise_perm': pv.mean() ** 0.5, 'perm_var_p95': np.percentile(pv, 95),
                 'p_var': float((pv >= obs['var']).mean()), 'sd_noise_analytic': nz.mean() ** 0.5,
                 'var_true_perm': vt_perm, 'var_true_an': vt_an, 'var_true_lo': lo, 'var_true_hi': hi,
                 'sd_true': np.sqrt(vt_perm) if vt_perm > 0 else 0.0,
                 'N_sn': c / vt_perm if vt_perm > 0 else np.inf, 'N_sn_lower': c / hi if hi > 0 else np.inf,
                 'pairs': len(pa), 'r_yty': obs['r_yty'], 'r_yty_null_lo': np.nanpercentile(pyty, 2.5),
                 'r_yty_null_hi': np.nanpercentile(pyty, 97.5), 'p_yty': float(np.nanmean(pyty >= obs['r_yty'])),
                 'r_half': obs['r_half'], 'sb_rel': sb, 'r_half_null_lo': np.percentile(phalf, 2.5),
                 'r_half_null_hi': np.percentile(phalf, 97.5), 'p_half': float((phalf >= obs['r_half']).mean()),
                 'mean_D': D.mean()}
            res[(split, mn)] = r
            print(f"  {split} split ({one} - {zero}), {mn}+ SOG: {n} goalie-seasons ({ng} goalies), mean SOG in split "
                  f"{N.mean():.0f}, mean D {D.mean():+.4f}")
            print(f"    spread: sd observed {r['sd_obs']:.4f} vs chance (permutation) {r['sd_noise_perm']:.4f} "
                  f"(analytic {r['sd_noise_analytic']:.4f}); p(chance >= observed) {r['p_var']:.3f}")
            print(f"    true-talent var {vt_perm:.2e} (analytic {vt_an:.2e}, goalie-bootstrap 95% [{lo:.2e}, {hi:.2e}]) -> "
                  f"sd true {r['sd_true']:.4f}; shots for signal = noise {r['N_sn']:.0f} (lower bound {r['N_sn_lower']:.0f})")
            print(f"    year to year: {len(pa)} pairs, r {r['r_yty']:+.3f}, chance 95% [{r['r_yty_null_lo']:+.3f}, "
                  f"{r['r_yty_null_hi']:+.3f}], p {r['p_yty']:.3f}")
            print(f"    split half (odd/even games): r {r['r_half']:+.3f} (full-season reliability {sb:+.3f}), chance 95% "
                  f"[{r['r_half_null_lo']:+.3f}, {r['r_half_null_hi']:+.3f}], p {r['p_half']:.3f}")
    # reference: overall GSAx per SOG
    for mn in (1000,):
        gg = x.groupby(['season_start', 'goalie']).agg(ga=('goal', 'sum'), xs=('xs', 'sum'), sog=('is_sog', 'sum'),
                                                       v=('xs', lambda s: float(np.sum(s * (1 - s))))).reset_index()
        gg = gg[gg['sog'] >= mn]
        gg['g'] = (gg['xs'] - gg['ga']) / gg['sog']
        gg['nz'] = gg['v'] / gg['sog'] ** 2
        vt = gg['g'].var(ddof=1) - gg['nz'].mean()
        nxt = gg.assign(season_start=gg['season_start'] - 1)
        pr = gg.merge(nxt, on=['goalie', 'season_start'], suffixes=('', '_n'))
        print(f"  reference overall GSAx/SOG, {mn}+ SOG: {len(gg)} goalie-seasons, sd observed {gg['g'].std():.4f}, "
              f"luck {gg['nz'].mean() ** 0.5:.4f}, sd true {np.sqrt(max(vt, 0)):.4f}, shots for signal = noise "
              f"{np.mean(gg['nz'] * gg['sog']) / vt if vt > 0 else np.inf:.0f}; year to year r {pr['g'].corr(pr['g_n']):+.3f} "
              f"({len(pr)} pairs)")
        res[('overall', mn)] = {'split': 'overall', 'min_sog': mn, 'goalie_seasons': len(gg), 'sd_obs': gg['g'].std(),
                                'sd_noise_analytic': gg['nz'].mean() ** 0.5, 'var_true_an': vt,
                                'sd_true': np.sqrt(max(vt, 0)), 'N_sn': np.mean(gg['nz'] * gg['sog']) / vt if vt > 0 else np.inf,
                                'pairs': len(pr), 'r_yty': pr['g'].corr(pr['g_n'])}
    return pd.DataFrame(res.values())


# --------------------------------------------------------------------------------------- Part C, season level
def load_csv():
    d = pd.read_csv(CSV)
    d = d[d['season_start'] <= 2025].copy()
    d['sv'] = d['saves'] / d['shots_against'].where(d['shots_against'] > 0)
    lg = d.groupby('season_start')[['saves', 'shots_against']].sum()
    lgsv = (lg['saves'] / lg['shots_against']).to_dict()
    d['dev'] = d['sv'] - d['season_start'].map(lgsv)
    d['age'] = np.nan                     # the 12/5 frame() carries age; Marcel does not use it
    return d, lgsv


def goalie_group_sums(sh, col, cats):
    """per goalie-season x group: SOG, GA, scaled xGA."""
    y = sh[sh[col].isin(cats)]
    t = y.groupby(['season_start', 'goalie', col]).agg(sog=('is_sog', 'sum'), ga=('goal', 'sum'), xs=('xs', 'sum'))
    t = t.unstack(col).fillna(0.0)
    t.columns = [f'{a}_{b}' for a, b in t.columns]
    return t.reset_index()


def season_adj_inputs(sh, f, col, one, zero, cats, hand):
    """D_raw, N_eff, Delta_past (from prior pbp seasons, 5/4/3 x SOG), Delta_next (league, his catch hand, Y-1)."""
    gsum = goalie_group_sums(sh, col, cats)
    gsum['tot'] = sum(gsum[f'sog_{c}'] for c in cats)
    lgd = {}
    for (s, ch), x in gsum.assign(catch=gsum['goalie'].map(hand)).groupby(['season_start', 'catch']):
        lgd[(s, ch)] = (x[f'sog_{one}'].sum() - x[f'sog_{zero}'].sum()) / x['tot'].sum()
    rows = []
    for Y in sorted(f['season_start'].unique()):
        pr = gsum[(gsum['season_start'] >= Y - 3) & (gsum['season_start'] < Y)].copy()
        pr['w'] = [W[Y - 1 - s] for s in pr['season_start']]
        agg = {}
        for c in (one, zero):
            pr[f'wsog_{c}'] = pr['w'] * pr[f'sog_{c}']
            pr[f'wg_{c}'] = pr['w'] * (pr[f'xs_{c}'] - pr[f'ga_{c}'])
        pr['wtot'] = pr['w'] * pr['tot']
        a = pr.groupby('goalie')[[f'wsog_{one}', f'wsog_{zero}', f'wg_{one}', f'wg_{zero}', 'wtot']].sum()
        for pid in f.loc[f['season_start'] == Y, 'player_id']:
            ch = hand.get(pid)
            if pid not in a.index or ch not in ('L', 'R') or (Y - 1, ch) not in lgd:
                rows.append((Y, pid, 0.0, 0.0, 0.0, 0.0))
                continue
            r = a.loc[pid]
            n1, n0 = r[f'wsog_{one}'], r[f'wsog_{zero}']
            if n1 <= 0 or n0 <= 0:
                rows.append((Y, pid, 0.0, 0.0, 0.0, 0.0))
                continue
            Draw = r[f'wg_{one}'] / n1 - r[f'wg_{zero}'] / n0
            neff = 4 / (1 / n1 + 1 / n0)
            dpast = (n1 - n0) / r['wtot']
            rows.append((Y, pid, Draw, neff, dpast, lgd[(Y - 1, ch)]))
    a = pd.DataFrame(rows, columns=['season_start', 'player_id', 'Draw', 'neff', 'dpast', 'dnext'])
    return f.merge(a, on=['season_start', 'player_id'], how='left').fillna({'Draw': 0, 'neff': 0, 'dpast': 0, 'dnext': 0})


def proj_c1(f, mu, hand):
    m = np.where(f['player_id'].map(hand) == 'R', mu, 0.0)
    return f['lg1'] + m + (f['wnd'] - m * f['wn']) / (f['wn'] + K0)


def proj_c2(f, KD):
    if np.isinf(KD):
        return gp.proj_marcel(f, K0)
    dh = f['Draw'] * f['neff'] / (f['neff'] + KD).where(f['neff'] + KD > 0, 1)
    return gp.proj_marcel(f, K0) + (f['dnext'] - f['dpast']) * dh / 2


# ----------------------------------------------------------------------------------------- Part C, shot level
def shot_level_inputs(sh, sc, AL_ok):
    """per goalie-season sums overall, by side and by hand (season-scaled xG) for the R_g / phi priors."""
    tot = sh.groupby(['season_start', 'goalie']).agg(ga=('goal', 'sum'), xs=('xs', 'sum'))
    side = goalie_group_sums(sh[sh['season_start'].isin(AL_ok)], 'gside', ['glove', 'center', 'blocker'])
    hnd = goalie_group_sums(sh, 'hmatch', ['same', 'opposite'])
    return tot.reset_index(), side, hnd


def prior_sums(tbl, Y, cols):
    pr = tbl[(tbl['season_start'] >= Y - 3) & (tbl['season_start'] < Y)].copy()
    w = np.array([W[Y - 1 - s] for s in pr['season_start']])
    for c in cols:
        pr[c] = pr[c] * w
    return pr.groupby('goalie')[cols].sum()


def shot_frame(sh, sc, seasons, tot, side, hnd, AL_ok):
    """test/derive shots with both hands known; columns needed for B and G1-G3."""
    out = []
    for Y in seasons:
        y = sh[(sh['season_start'] == Y) & sh['hmatch'].notna() & sh['gside'].notna()].copy()
        y['xp'] = y['xg'] * sc[Y - 1] if (Y - 1) in sc else y['xg'] * sc[Y]   # 2017 targets never graded
        p0 = prior_sums(tot, Y, ['ga', 'xs'])
        y['A'] = y['goalie'].map(p0['ga']).fillna(0.0)
        y['E'] = y['goalie'].map(p0['xs']).fillna(0.0)
        ps = prior_sums(side, Y, [f'{a}_{c}' for a in ('ga', 'xs') for c in ('glove', 'center', 'blocker')])
        for c in ('glove', 'center', 'blocker'):
            m = y['gside'] == c
            y.loc[m, 'As'] = y.loc[m, 'goalie'].map(ps[f'ga_{c}']).fillna(0.0)
            y.loc[m, 'Es'] = y.loc[m, 'goalie'].map(ps[f'xs_{c}']).fillna(0.0)
        ph = prior_sums(hnd, Y, [f'{a}_{c}' for a in ('ga', 'xs') for c in ('same', 'opposite')])
        for c in ('same', 'opposite'):
            m = y['hmatch'] == c
            y.loc[m, 'Ah'] = y.loc[m, 'goalie'].map(ph[f'ga_{c}']).fillna(0.0)
            y.loc[m, 'Eh'] = y.loc[m, 'goalie'].map(ph[f'xs_{c}']).fillna(0.0)
        # G1 league cells from 2017..Y-1 (expanding), seasons that passed the orientation check
        past = sh[(sh['season_start'] < Y) & sh['season_start'].isin(AL_ok) & sh['hmatch'].notna() & sh['gside'].notna()]
        cell = past.groupby(['catch', 'gside', 'hmatch']).agg(g=('goal', 'sum'), x=('xs', 'sum'))
        F = ((cell['g'] + 50) / (cell['x'] + 50)).to_dict()
        y['F'] = [F.get(k, 1.0) for k in zip(y['catch'], y['gside'], y['hmatch'])]
        if Y not in AL_ok:
            y['F'] = 1.0
            y['As'] = y['Es'] = 0.0
        out.append(y)
    return pd.concat(out, ignore_index=True)


def p_base(z, KR):
    R = 1.0 if np.isinf(KR) else ((z['A'] + KR) / (z['E'] + KR).where(z['E'] + KR > 0, 1)).where(z['E'] > 0, 1.0)
    return np.clip(z['xp'] * R, 1e-4, 0.99)


def phi(A_s, E_s, A, E, K):
    if np.isinf(K):
        return np.ones(len(A_s))
    r = (A / E.where(E > 0, 1)).where(E > 0, 1.0)
    ph = ((A_s + K * r) / (E_s + K)) / r.where(r > 0, 1)
    return np.where((E > 0) & (A > 0), ph, 1.0)      # r = 0 (no prior goals) leaves phi undefined -> 1


def p_cand(z, KR, which, K=None):
    b = p_base(z, KR)
    if which == 'B':
        return b
    if which == 'G1':
        return np.clip(b * z['F'], 1e-4, 0.99)
    if which == 'G2':
        return np.clip(b * phi(z['As'], z['Es'], z['A'], z['E'], K), 1e-4, 0.99)
    if which == 'G3':
        return np.clip(b * phi(z['Ah'], z['Eh'], z['A'], z['E'], K), 1e-4, 0.99)
    raise ValueError(which)


def ll(y, p):
    p = np.asarray(p)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


# ------------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--derive-only', action='store_true')
    ap.add_argument('--reproduce', action='store_true')
    a = ap.parse_args()

    d, lgsv = load_csv()
    if a.reproduce:
        fd = gp.frame(d, lgsv, list(range(2013, 2023)))
        e = gp.wrmse(fd['sv'], gp.proj_marcel(fd, K0), fd['shots_against'])
        ft = gp.frame(d, lgsv, TEST)
        et = gp.wrmse(ft['sv'], gp.proj_marcel(ft, K0), ft['shots_against'])
        print(f'reproduce 12/5 Marcel (K {K0:.0f}): derive 2013-22 RMSE {e:.5f} ({len(fd)} rows); TEST RMSE {et:.5f} '
              f'({len(ft)} rows, {int(ft.shots_against.sum())} shots)')
        assert round(et, 5) == 0.01308 and len(ft) == 246 and int(ft.shots_against.sum()) == 215538
        print('reproduced: matches the published .01308 on the same 246 goalie-seasons')
        return

    sh, sc, hand = load_shots()
    nh = sh['shand'].isna().sum()
    print(f'study shots 2017-26: {len(sh)}; goalie hand missing {int(sh["catch"].isna().sum())}, '
          f'shooter hand missing {int(nh)}')
    print('season xG scale (goals / xG), derive seasons:', {k: round(v, 3) for k, v in sc.items() if k <= 2022})
    AL, AL_ok = orientation(sh)
    sh = label(sh, AL)
    bad = ~sh['season_start'].isin(AL_ok)
    sh.loc[bad, ['att_side', 'gside', 'wing']] = None      # seasons failing the orientation check: no side analyses
    print('  seasons passing the orientation check:', AL_ok)
    derive_seasons = [s for s in ALL if s <= 2022]

    # ---- Part C tuning (derive targets only)
    hand_g = {k: v for k, v in hand.items()}
    fdc = gp.frame(d, lgsv, DERIVE)
    e0 = gp.wrmse(fdc['sv'], gp.proj_marcel(fdc, K0), fdc['shots_against'])
    print(f'\n== PART C tuning, season level (targets 2018-19..2022-23, {len(fdc)} goalie-seasons) ==')
    print(f'  Marcel K {K0:.0f}: RMSE {e0:.5f}')
    print('  catch-R goalies among graded rows:', int((fdc['player_id'].map(hand_g) == 'R').sum()),
          '; hand missing:', int(fdc['player_id'].map(hand_g).isna().sum()))
    e1 = [gp.wrmse(fdc['sv'], proj_c1(fdc, mu, hand_g), fdc['shots_against']) for mu in MU_GRID]
    mu = float(MU_GRID[int(np.argmin(e1))])
    print(f'  C1 catch-hand prior: mu_R {mu:+.4f}, RMSE {min(e1):.5f}')
    shd = sh[sh['season_start'] <= 2022]
    sh_side = shd[shd['season_start'].isin(AL_ok)]
    fs = season_adj_inputs(sh_side, fdc, 'gside', 'glove', 'blocker', ['glove', 'center', 'blocker'], hand_g)
    fh = season_adj_inputs(shd, fdc, 'hmatch', 'same', 'opposite', ['same', 'opposite'], hand_g)
    es = [gp.wrmse(fs['sv'], proj_c2(fs, k), fs['shots_against']) for k in KD_GRID]
    eh = [gp.wrmse(fh['sv'], proj_c2(fh, k), fh['shots_against']) for k in KD_GRID]
    KDs, KDh = KD_GRID[int(np.argmin(es))], KD_GRID[int(np.argmin(eh))]
    print(f'  C2s side adjustment: K_D {KDs}, RMSE {min(es):.5f}; adj sd at that K '
          f'{np.std(proj_c2(fs, KDs) - gp.proj_marcel(fs, K0)):.5f}; |Delta_next - Delta_past| mean '
          f'{np.mean(np.abs(fs.dnext - fs.dpast)):.3f}')
    print(f'  C2h hand adjustment: K_D {KDh}, RMSE {min(eh):.5f}; adj sd {np.std(proj_c2(fh, KDh) - gp.proj_marcel(fh, K0)):.5f}; '
          f'|Delta_next - Delta_past| mean {np.mean(np.abs(fh.dnext - fh.dpast)):.3f}')
    print('  C2 RMSE by K_D (side / hand):', ', '.join(f'{k:g}: {x:.5f}/{y:.5f}' for k, x, y in zip(KD_GRID, es, eh)))

    tot, side, hnd = shot_level_inputs(sh, sc, AL_ok)
    zd = shot_frame(shd, sc, DERIVE, tot[tot.season_start <= 2022], side[side.season_start <= 2022],
                    hnd[hnd.season_start <= 2022], AL_ok)
    yd = zd['goal'].values
    llr = [ll(yd, p_base(zd, k)).mean() for k in KR_GRID]
    KR = KR_GRID[int(np.argmin(llr))]
    print(f'\n== PART C tuning, shot level (targets 2018-19..2022-23, {len(zd)} shots) ==')
    print('  baseline log loss by K_R:', ', '.join(f'{k:g}: {x:.6f}' for k, x in zip(KR_GRID, llr)), f'-> K_R {KR:g}')
    l_g1 = ll(yd, p_cand(zd, KR, 'G1')).mean()
    l2 = [ll(yd, p_cand(zd, KR, 'G2', k)).mean() for k in KS_GRID]
    l3 = [ll(yd, p_cand(zd, KR, 'G3', k)).mean() for k in KS_GRID]
    KS2, KS3 = KS_GRID[int(np.argmin(l2))], KS_GRID[int(np.argmin(l3))]
    print(f'  G1 league cells: log loss {l_g1:.6f} (baseline {min(llr):.6f})')
    print('  G2 side K_S:', ', '.join(f'{k:g}: {x:.6f}' for k, x in zip(KS_GRID, l2)), f'-> {KS2:g}')
    print('  G3 hand K_S:', ', '.join(f'{k:g}: {x:.6f}' for k, x in zip(KS_GRID, l3)), f'-> {KS3:g}')
    params = {'AL': AL, 'AL_ok': AL_ok, 'mu_R': mu, 'KD_side': KDs, 'KD_hand': KDh, 'K_R': KR, 'KS_side': KS2,
              'KS_hand': KS3}
    json.dump(params, open(os.path.join(HERE, 'out', 'params.json'), 'w'), indent=1, default=str)
    print('  params:', params)

    if a.derive_only:
        part_a(sh, derive_seasons, 'derive seasons 2017-18..2022-23')
        part_b(sh, derive_seasons, 'derive seasons 2017-18..2022-23')
        print('\n--derive-only: stopping before any test-season outcome is read.')
        return

    # ================================================================ TEST (read once)
    print('\n================ TEST 2023-24..2025-26 (single read) ================')
    print('  season xG scale (goals / xG), test seasons:', {k: round(v, 3) for k, v in sc.items() if k >= 2023})
    ft = gp.frame(d, lgsv, TEST)
    pm = np.asarray(gp.proj_marcel(ft, K0), float)
    print(f'  Marcel test RMSE {gp.wrmse(ft["sv"], pm, ft["shots_against"]):.5f} ({len(ft)} goalie-seasons)')
    fts = season_adj_inputs(sh[sh['season_start'].isin(AL_ok)], ft, 'gside', 'glove', 'blocker',
                            ['glove', 'center', 'blocker'], hand_g)
    fth = season_adj_inputs(sh, ft, 'hmatch', 'same', 'opposite', ['same', 'opposite'], hand_g)
    assert (fts['player_id'].values == ft['player_id'].values).all() and (fth['season_start'].values == ft['season_start'].values).all()
    P = {'Marcel': pm, 'C1 catch-hand prior': np.asarray(proj_c1(ft, mu, hand_g), float),
         'C2s side adjustment': np.asarray(proj_c2(fts, KDs), float),
         'C2h hand adjustment': np.asarray(proj_c2(fth, KDh), float)}
    rows = []
    for m, p in P.items():
        g = gp.grades(ft, p)
        if m == 'Marcel':
            v = ('', '', '', '', 'baseline')
        else:
            v = gp.verdict(ft, p, pm)
        by = [gp.wrmse(ft['sv'][ft.season_start == Y], p[(ft.season_start == Y).values],
                       ft['shots_against'][ft.season_start == Y]) for Y in TEST]
        rows.append({'method': m, 'RMSE': g['RMSE'], 'change': v[0], 'lo': v[1], 'hi': v[2],
                     'by_season_change': ' / '.join(f'{x:+.2%}' for x in v[3]) if m != 'Marcel' else '',
                     'RMSE_by_season': ' / '.join(f'{x:.5f}' for x in by), 'bias': g['bias'],
                     'RMSE_nobias': g['RMSE_nobias'], 'max_abs_shift_vs_Marcel': float(np.max(np.abs(p - pm))),
                     'verdict': v[4]})
    tc = pd.DataFrame(rows)
    print(tc.to_string(index=False))
    tc.to_csv(os.path.join(HERE, 'out', 'test_season.csv'), index=False)
    big = (ft['shots_against'] >= 1000).values
    print('  1,000+ shot goalie-seasons (', int(big.sum()), '):',
          {m: round(gp.wrmse(ft['sv'][big], p[big], ft['shots_against'][big]), 5) for m, p in P.items()})

    zt = shot_frame(sh, sc, TEST, tot, side, hnd, AL_ok)
    yt = zt['goal'].values
    pb = np.asarray(p_base(zt, KR), float)
    C = {'G1 league matchup cells': np.asarray(p_cand(zt, KR, 'G1'), float),
         'G2 goalie side split': np.asarray(p_cand(zt, KR, 'G2', KS2), float),
         'G3 goalie hand split': np.asarray(p_cand(zt, KR, 'G3', KS3), float)}
    lb = ll(yt, pb)
    gid, gi = np.unique(zt['goalie'].values, return_inverse=True)
    cnt = boot_counts(len(gid))
    Ng = np.bincount(gi, minlength=len(gid)).astype(float)
    print(f'\n  shot level: {len(zt)} test shots, {int(yt.sum())} goals, {len(gid)} goalies; baseline log loss {lb.mean():.6f}')
    srows = []
    gg = zt[['game_id', 'goalie', 'season_start']].copy()
    for m, p in [('B baseline', pb)] + list(C.items()):
        lc = ll(yt, p)
        dl = lc - lb
        Dg = np.bincount(gi, weights=dl, minlength=len(gid))
        bd = (cnt @ Dg) / (cnt @ Ng)
        bys = [float(lc[(zt.season_start == Y).values].mean()) for Y in TEST]
        dbys = [float(dl[(zt.season_start == Y).values].mean()) for Y in TEST]
        gm = gg.assign(p=p, y=yt).groupby(['game_id', 'goalie']).agg(p=('p', 'sum'), y=('y', 'sum'))
        ok = (np.percentile(bd, 97.5) < 0) and max(dbys) <= 0
        srows.append({'method': m, 'logloss': lc.mean(), 'diff': dl.mean(), 'lo': np.percentile(bd, 2.5),
                      'hi': np.percentile(bd, 97.5), 'diff_by_season': ' / '.join(f'{x:+.2e}' for x in dbys),
                      'logloss_by_season': ' / '.join(f'{x:.6f}' for x in bys),
                      'game_MAE': float(np.mean(np.abs(gm.p - gm.y))), 'game_RMSE': float(np.sqrt(np.mean((gm.p - gm.y) ** 2))),
                      'mean_p_over_goals': float(p.sum() / yt.sum()),
                      'verdict': 'baseline' if m.startswith('B ') else ('PASS' if ok else
                                                                        ('FAIL (worse or tied)' if dl.mean() >= 0 else 'FAIL (no clear gain)'))})
    st = pd.DataFrame(srows)
    print(st.to_string(index=False))
    st.to_csv(os.path.join(HERE, 'out', 'test_shot.csv'), index=False)

    # ---- descriptive parts on all complete seasons (after the test read)
    pa = part_a(sh, ALL, 'all seasons 2017-18..2025-26')
    pa.to_csv(os.path.join(HERE, 'out', 'part_a.csv'), index=False)
    side_seasons = [s for s in ALL if s in AL_ok]
    if side_seasons != ALL:
        print('  NOTE: side splits restricted to seasons passing the orientation check:', side_seasons)
    pbb = part_b(sh, ALL, 'all seasons 2017-18..2025-26')
    pbb.to_csv(os.path.join(HERE, 'out', 'part_b.csv'), index=False)


if __name__ == '__main__':
    main()
