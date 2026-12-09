#!/usr/bin/env python3
"""analyze.py -- NHL game minutes (R&D 2026-12-09). Pre-registration: PREREG.md (hashed, committed first).

    python3 nhl/rnd_nhl_game_minutes_20261209/analyze.py --synth           # sanity check
    python3 nhl/rnd_nhl_game_minutes_20261209/analyze.py --pos F > out/analyze_F.txt
    python3 nhl/rnd_nhl_game_minutes_20261209/analyze.py --pos D > out/analyze_D.txt
    python3 nhl/rnd_nhl_game_minutes_20261209/analyze.py --ot   > out/analyze_ot.txt
    python3 nhl/rnd_nhl_game_minutes_20261209/merge.py            # out/analyze.txt + results.json

Reads cache/cellsM.pkl, cellsH.pkl, ot.pkl (build.py). Poisson log-linear with exposure fitted by weighted iterative proportional
fitting (exact MLE), team-season cluster bootstrap (same draws for paired fits).
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
OUT = os.path.join(HERE, 'out')
CUM = ['0-5', '5-10', '10-15', '15-20', '20-25', '25+']
HP = ['light P1', 'light P2', 'light P3', 'heavy P1', 'heavy P2', 'heavy P3']
REF = 1
OUTC = ['cf', 'ca', 'xf', 'xa']
FACT = ['ps', 'cum', 'age', 'startz', 'score', 'per']
B_MAIN, B_STRATA = 200, 100
SWEEPS_WARM = 5
SEED = 1
MIN_EXPO = 1000.0       # exposure minutes needed for a bin to define a fade
SHARE_MAT, XGA_MAT = 0.01, 0.05


def ipf(F, nl, E, Y, w, factors, x0=None, iters=300, tol=1e-7):
    K = Y.shape[1]
    X = {f: (np.ones((nl[f], K)) if x0 is None else x0[f].copy()) for f in factors}
    Yw = w[:, None] * Y
    num = {f: np.stack([np.bincount(F[f], weights=Yw[:, k], minlength=nl[f]) for k in range(K)], 1) for f in factors}
    mu = E[:, None] * np.ones((1, K))
    for f in factors:
        mu = mu * X[f][F[f]]
    for it in range(iters):
        worst = 0.0
        for f in factors:
            wm = w[:, None] * mu
            den = np.stack([np.bincount(F[f], weights=wm[:, k], minlength=nl[f]) for k in range(K)], 1)
            ratio = np.where(den > 0, num[f] / np.where(den > 0, den, 1), 1.0)
            X[f] = X[f] * ratio
            mu = mu * ratio[F[f]]
            worst = max(worst, np.abs(ratio - 1).max())
        if worst < tol:
            break
    return X, mu, it + 1


def std_rates(F, E, w, X, mu, focus, factors):
    # product of the non-focus effects (not mu / X[focus]: that is 0/0 when a sparse focus level has X = 0)
    nob = np.repeat(E[:, None], X[focus].shape[1], axis=1)
    for f in factors:
        if f != focus:
            nob = nob * X[f][F[f]]
    m = (w[:, None] * nob).sum(0) / (w * E).sum()
    return 3600.0 * X[focus] * m[None, :]


def prep(df, factors, fixed):
    """factorize every factor except those in `fixed` ({name: n_levels}), whose raw codes are kept."""
    F, nl = {}, {}
    for f in factors:
        if f in fixed:
            F[f] = df[f].to_numpy(np.int64)
            nl[f] = fixed[f]
        else:
            codes, uniq = pd.factorize(df[f], sort=True)
            F[f] = codes.astype(np.int64)
            nl[f] = len(uniq)
    return F, nl


def fit_boot(df, ycols, factors, focus, nfocus, B, seed, universe, label=''):
    """rates (K, nfocus) point and (B, K, nfocus) bootstrap; `universe` = sorted cluster ids (same draws for paired fits)."""
    t0 = time.time()
    F, nl = prep(df, factors, {focus: nfocus})
    E = df['E'].to_numpy(float)
    Y = df[ycols].to_numpy(float)
    w1 = np.ones(len(df))
    X, mu, it = ipf(F, nl, E, Y, w1, factors)
    pt = std_rates(F, E, w1, X, mu, focus, factors).T
    boot = np.zeros((B, len(ycols), nfocus))
    if B:
        cl_codes = universe.get_indexer(df['cl'])
        ncl = len(universe)
        rng = np.random.default_rng(seed)
        for b in range(B):
            mult = np.bincount(rng.integers(0, ncl, ncl), minlength=ncl).astype(float)
            w = mult[cl_codes]
            Xb, mub, _ = ipf(F, nl, E, Y, w, factors, x0=X, iters=SWEEPS_WARM, tol=1e-6)
            boot[b] = std_rates(F, E, w, Xb, mub, focus, factors).T
    expo = np.bincount(F[focus], weights=E, minlength=nfocus) / 60.0
    print(f'  [{label}] cells {len(df):,} ipf iters {it} B={B} {time.time() - t0:.0f}s', flush=True)
    return pt, boot, expo


def metrics(rate, ycols):
    ix = {c: i for i, c in enumerate(ycols)}
    out = {}
    if 'xf' in ix and 'xa' in ix:
        out['xGF60'] = rate[..., ix['xf'], :]
        out['xGA60'] = rate[..., ix['xa'], :]
        out['xG_share'] = rate[..., ix['xf'], :] / (rate[..., ix['xf'], :] + rate[..., ix['xa'], :])
    if 'cf' in ix and 'ca' in ix:
        out['CF60'] = rate[..., ix['cf'], :]
        out['CA60'] = rate[..., ix['ca'], :]
        out['CF_share'] = rate[..., ix['cf'], :] / (rate[..., ix['cf'], :] + rate[..., ix['ca'], :])
    return out


GOOD_HIGH = {'xG_share': True, 'CF_share': True, 'xGF60': True, 'CF60': True, 'xGA60': False, 'CA60': False}
LEVELS = {'xG_share': 'share', 'CF_share': 'share', 'xGA60': 'ratio', 'CA60': 'ratio', 'xGF60': 'ratio', 'CF60': 'ratio'}


def contrast(v, name):
    """bin value vs reference: share -> difference; rates -> relative change."""
    if LEVELS[name] == 'share':
        return v - v[..., [REF]]
    return v / v[..., [REF]] - 1.0


def summarize(pt, boot, expo, ycols):
    P = metrics(pt, ycols)
    Bt = metrics(boot, ycols) if boot.shape[0] else None
    n = pt.shape[-1]
    res = {}
    for name, v in P.items():
        d = {'point': [float(x) for x in v], 'diff_point': [float(x) for x in contrast(v, name)]}
        if Bt is not None:
            bd = contrast(Bt[name], name)
            d['diff_lo'] = [float(x) for x in np.nanpercentile(bd, 2.5, axis=0)]
            d['diff_hi'] = [float(x) for x in np.nanpercentile(bd, 97.5, axis=0)]
            bad_high = not GOOD_HIGH[name]
            rel, mat = [], []
            for k in range(n):
                dp = d['diff_point'][k]
                if k == REF or not np.isfinite(dp):
                    rel.append(False)
                    mat.append(False)
                    continue
                rel.append(bool(d['diff_lo'][k] > 0) if bad_high else bool(d['diff_hi'][k] < 0))
                if LEVELS[name] == 'share':
                    mat.append(bool(dp <= -SHARE_MAT) if not bad_high else False)
                else:
                    mat.append(bool(dp >= XGA_MAT) if bad_high else bool(dp <= -XGA_MAT))
            d['reliably_worse'] = rel
            d['material'] = mat
        res[name] = d
    # fade rule (PREREG): first bin >= 15-20 reliably worse AND material on xG share or xGA60, next bin worse in point, exposure ok
    fade = None
    if Bt is not None and 'xG_share' in res:
        for k in range(3, n):
            ok = False
            for name in ('xG_share', 'xGA60'):
                r = res[name]
                nxt = (k == n - 1) or (r['diff_point'][k + 1] < 0 if name == 'xG_share' else r['diff_point'][k + 1] > 0)
                if r['reliably_worse'][k] and r['material'][k] and nxt and expo[k] >= MIN_EXPO:
                    ok = True
            if ok:
                fade = CUM[k]
                break
    res['_fade'] = fade
    res['_expo_min'] = [float(x) for x in expo]
    return res


def show(title, res, names=('xG_share', 'xGA60', 'xGF60'), labels=CUM):
    print(f'\n{title}   (reference bin = {labels[REF]};  share diff in points/100, rates as relative change)')
    print('  exposure min ' + ' '.join(f'{x:>12,.0f}' for x in res['_expo_min']))
    for n in names:
        if n not in res:
            continue
        r = res[n]
        print(f'  {n:9s}    ' + ' '.join(f'{b:>12s}' for b in labels))
        print('    value      ' + ' '.join(f'{r["point"][k]:12.3f}' for k in range(len(labels))))
        if 'diff_lo' in r:
            print('    diff       ' + ' '.join(f'{r["diff_point"][k]:+.3f}({r["diff_lo"][k]:+.2f},{r["diff_hi"][k]:+.2f})'.rjust(12) for k in range(len(labels))))
            print('    rel.worse  ' + ' '.join(('YES' if r['reliably_worse'][k] else '-').rjust(12) for k in range(len(labels))))
            print('    material   ' + ' '.join(('YES' if r['material'][k] else '-').rjust(12) for k in range(len(labels))))
    print(f'  FADE = {res["_fade"]}')


def decode_M(T):
    k = T['kM'].to_numpy(np.int64)
    for name, v in (('b2b', k % 2), ('per', (k // 2) % 3), ('score', (k // 6) % 5), ('startz', (k // 30) % 8), ('age', (k // 240) % 7), ('cum', k // 1680)):
        T[name] = v.astype(np.int8)
    return T.drop(columns='kM')


def decode_H(T):
    k = T['kH'].to_numpy(np.int64)
    for name, v in (('otg', k % 2), ('b2b', (k // 2) % 2), ('age', (k // 4) % 7), ('startz', (k // 28) % 8), ('score', (k // 224) % 5),
                    ('per', (k // 1120) % 3), ('heavy', k // 3360)):
        T[name] = v.astype(np.int8)
    T['hp'] = (T['heavy'].astype(np.int64) * 3 + T['per']).astype(np.int8)
    return T.drop(columns='kH')


def collapse(T, keep):
    T = T.copy()
    T['ps'] = T['season'].astype(np.int64) * 10_000_000 + T['pid'].astype(np.int64)
    T['cl'] = T['season'].astype(np.int64) * 1000 + T['tm'].astype(np.int64)
    return T.groupby(['cl', 'ps'] + keep, sort=False)[['E'] + OUTC].sum().reset_index()


# ------------------------------------------------------------------ heavy-game (Q2) summary
def hp_summary(pt, boot, ycols):
    ix = {c: i for i, c in enumerate(ycols)}
    def stats(rate):
        xf, xa = rate[..., ix['xf'], :], rate[..., ix['xa'], :]
        sh = xf / (xf + xa)
        out = {'share_P3_minus_P1_light': sh[..., 2] - sh[..., 0], 'share_P3_minus_P1_heavy': sh[..., 5] - sh[..., 3]}
        out['share_DiD'] = out['share_P3_minus_P1_heavy'] - out['share_P3_minus_P1_light']
        out['xGA_P3_over_P1_light'] = xa[..., 2] / xa[..., 0]
        out['xGA_P3_over_P1_heavy'] = xa[..., 5] / xa[..., 3]
        out['xGA_DiD_ratio'] = out['xGA_P3_over_P1_heavy'] / out['xGA_P3_over_P1_light']
        out['xGF_P3_over_P1_light'] = xf[..., 2] / xf[..., 0]
        out['xGF_P3_over_P1_heavy'] = xf[..., 5] / xf[..., 3]
        out['xGF_DiD_ratio'] = out['xGF_P3_over_P1_heavy'] / out['xGF_P3_over_P1_light']
        for i, lab in enumerate(HP):
            out[f'share_{lab}'] = sh[..., i]
            out[f'xGA60_{lab}'] = xa[..., i]
            out[f'xGF60_{lab}'] = xf[..., i]
        return out
    P = stats(pt)
    Bt = stats(boot) if boot.shape[0] else None
    res = {}
    for k, v in P.items():
        r = {'point': float(v)}
        if Bt is not None:
            r['lo'], r['hi'] = float(np.nanpercentile(Bt[k], 2.5)), float(np.nanpercentile(Bt[k], 97.5))
        res[k] = r
    return res


def show_hp(title, res, expo):
    print(f'\n{title}   exposure min ' + ' '.join(f'{HP[i]}={expo[i]:,.0f}' for i in range(6)))
    for k in ('share_light P1', 'share_light P3', 'share_heavy P1', 'share_heavy P3', 'share_P3_minus_P1_light', 'share_P3_minus_P1_heavy', 'share_DiD',
              'xGA_P3_over_P1_light', 'xGA_P3_over_P1_heavy', 'xGA_DiD_ratio', 'xGF_P3_over_P1_light', 'xGF_P3_over_P1_heavy', 'xGF_DiD_ratio'):
        r = res[k]
        ci = f'  [{r["lo"]:+.4f}, {r["hi"]:+.4f}]' if 'lo' in r else ''
        print(f'  {k:26s} {r["point"]:+.4f}{ci}')


def heavy_fit(Hp, label, B, universe, seed=SEED):
    """Hp: decoded H rows of one position group (any subset). Keeps player-seasons with >= 20 person-min in both heavy and light."""
    Hp = Hp.copy()
    Hp['ps'] = Hp['season'].astype(np.int64) * 10_000_000 + Hp['pid'].astype(np.int64)
    e = Hp.groupby(['ps', 'heavy'])['E'].sum().unstack(fill_value=0)
    ok = e.index[(e.get(0, 0) >= 1200) & (e.get(1, 0) >= 1200)]
    Hp = Hp[Hp.ps.isin(ok)]
    df = collapse(Hp, ['hp', 'age', 'startz', 'score'])
    n_ps = df.ps.nunique()
    n_pl = len({p % 10_000_000 for p in df.ps.unique()})
    print(f'  [{label}] player-seasons with both heavy and light: {n_ps:,} ({n_pl:,} players)')
    pt, boot, expo = fit_boot(df, ['xf', 'xa'], ['ps', 'hp', 'age', 'startz', 'score'], 'hp', 6, B, seed, universe, label)
    return pt, boot, expo, n_ps


def universe_of(T):
    return pd.Index(np.sort((T['season'].astype(np.int64) * 1000 + T['tm'].astype(np.int64)).unique()))


# ------------------------------------------------------------------ synthetic check
def synth():
    rng = np.random.default_rng(7)
    npl, ncl = 500, 25
    ok = True
    for planted in (0.9, 1.0):
        rows = []
        for p in range(npl):
            a = np.exp(rng.normal(0, 0.25))
            cl = p % ncl
            for cum in range(6):
                for per in range(3):
                    for score in range(5):
                        # confounding: late cum only in period 3 (and mostly trailing); period 3 and trailing raise xGA by 1.2x
                        if cum >= 4 and per < 2:
                            continue
                        for age in range(7):
                            e = 400.0 * rng.uniform(0.5, 1.5)
                            if cum >= 4 and per == 2 and score <= 1:
                                e *= 3
                            if cum < 4 and per == 2:
                                e *= 1.5
                            f_eff = planted if cum >= 4 else 1.0
                            a_eff = (1.0 / planted) if cum >= 4 else 1.0
                            ctx_a = (1.2 if per == 2 else 1.0) * (1.15 if score <= 1 else 1.0)
                            ctx_f = (1.1 if score <= 1 else 1.0)
                            yf = rng.poisson(e * a * 0.9 / 3600 * f_eff * ctx_f)
                            ya = rng.poisson(e * a * 0.9 / 3600 * a_eff * ctx_a)
                            rows.append((cl, p, cum, age, 0, score, per, e, yf, ya))
        D = pd.DataFrame(rows, columns=['cl', 'ps', 'cum', 'age', 'startz', 'score', 'per', 'E', 'xf', 'xa'])
        D['cl'] = D['cl'].astype(np.int64)
        uni = pd.Index(np.sort(D['cl'].unique()))
        pt, boot, expo = fit_boot(D, ['xf', 'xa'], FACT, 'cum', 6, 100, 3, uni, f'synth {planted}')
        s = summarize(pt, boot, expo, ['xf', 'xa'])
        rf, ra = pt[0, 4] / pt[0, 1], pt[1, 4] / pt[1, 1]
        tf, ta = planted, (1 / planted)
        raw = D.groupby('cum')[['E', 'xa']].sum()
        print(f'planted {planted}: fitted 20-25/5-10 xGF {rf:.3f} (target {tf:.3f}), xGA {ra:.3f} (target {ta:.3f}); '
              f'raw unadjusted xGA ratio {(raw.xa[4] / raw.E[4]) / (raw.xa[1] / raw.E[1]):.3f}; fade={s["_fade"]}')
        ok &= abs(rf / tf - 1) < 0.05 and abs(ra / ta - 1) < 0.05
        if planted == 1.0:
            ok &= s['_fade'] is None
        else:
            ok &= s['_fade'] in ('20-25', '25+', '15-20')
    print('SYNTH PASS' if ok else 'SYNTH FAIL')
    return ok


# ------------------------------------------------------------------ overtime (Q4)
def ot_table():
    O = pd.read_pickle(os.path.join(CACHE, 'ot.pkl'))
    O['regmin'] = O['reg'] / 60.0
    O['otmin'] = O['ot'] / 60.0
    O['bin'] = pd.cut(O['regmin'], [-1, 15, 20, 25, 999], labels=['<15', '15-20', '20-25', '25+'], right=False)
    R = {}
    print('OVERTIME exposure (games that went to OT, regular season 2017-18..2026-27, built games only)')
    print('  OT skater-games:', len(O), ' OT games:', O.gid.nunique())
    for pos in ('F', 'D'):
        P = O[O.pos == pos]
        tot_ot = P['ot'].sum()
        g = P.groupby('bin', observed=False).agg(n=('gid', 'size'), mean_reg=('regmin', 'mean'), mean_ot_min=('otmin', 'mean'),
                                                mean_ot_shifts=('ot_shifts', 'mean'), played_ot=('ot', lambda s: float((s > 0).mean())),
                                                ot_sum=('ot', 'sum'))
        g['share_of_pos_OT_time'] = g['ot_sum'] / tot_ot
        g['ot_sec_per_reg_min'] = g['mean_ot_min'] * 60 / g['mean_reg']
        print(f'\n{pos}:')
        print(g.round(3).to_string())
        R[pos] = json.loads(g.round(5).to_json(orient='index'))
        # within-player: same player in OT games, OT minutes by regulation-minutes tercile of his OWN games
        P = P.copy()
        P['ps'] = P['gid'].str[:4] + '_' + P['pid'].astype(str)
        cnt = P.groupby('ps')['gid'].transform('size')
        Pq = P[(cnt >= 10) & (P['ot'] > 0)].copy()
        Pq['own_dev'] = Pq['regmin'] - Pq.groupby('ps')['regmin'].transform('mean')
        Pq['own_ot_dev'] = Pq['otmin'] - Pq.groupby('ps')['otmin'].transform('mean')
        c = float(np.corrcoef(Pq['own_dev'], Pq['own_ot_dev'])[0, 1]) if len(Pq) > 30 else float('nan')
        print(f'  within player-season (>=10 OT games, played OT): corr(reg minutes dev, OT minutes dev) = {c:+.3f}, n={len(Pq):,}')
        R[pos]['within_corr'] = c
    # team-level: share of D with 25+ reg min who played OT
    D25 = O[(O.pos == 'D') & (O.regmin >= 25)]
    print(f'\nD with 25+ regulation minutes in OT games: {len(D25):,}; played any OT: {float((D25.ot > 0).mean()):.3f}; '
          f'mean OT min among them {D25.otmin.mean():.2f} (all D who played OT: {O[(O.pos == "D") & (O.ot > 0)].otmin.mean():.2f})')
    R['D25'] = {'n': int(len(D25)), 'played_ot': float((D25.ot > 0).mean()), 'mean_ot_min': float(D25.otmin.mean())}
    F20 = O[(O.pos == 'F') & (O.regmin >= 20)]
    print(f'F with 20+ regulation minutes in OT games: {len(F20):,}; played any OT: {float((F20.ot > 0).mean()):.3f}; mean OT min {F20.otmin.mean():.2f}')
    R['F20'] = {'n': int(len(F20)), 'played_ot': float((F20.ot > 0).mean()), 'mean_ot_min': float(F20.otmin.mean())}
    json.dump(R, open(os.path.join(OUT, 'results_ot.json'), 'w'))


# ------------------------------------------------------------------ main
def main():
    if '--synth' in sys.argv:
        sys.exit(0 if synth() else 1)
    if '--ot' in sys.argv:
        ot_table()
        return
    t00 = time.time()
    pos = sys.argv[sys.argv.index('--pos') + 1]
    M0 = pd.read_pickle(os.path.join(CACHE, 'cellsM.pkl'))
    Mu = universe_of(M0[M0.pos == pos])
    M = decode_M(M0[M0.pos == pos].copy())
    del M0
    H0 = pd.read_pickle(os.path.join(CACHE, 'cellsH.pkl'))
    H = decode_H(H0[H0.pos == pos].copy())
    del H0
    R = {'config': {'B_main': B_MAIN, 'B_strata': B_STRATA, 'seed': SEED, 'sweeps_warm': SWEEPS_WARM, 'pos': pos}}
    print(f'=== POSITION {pos}: 5v5 person-hours {M.E.sum() / 3600:,.0f}; cells {len(M):,}; seasons {sorted(M.season.unique())}')
    keep = ['cum', 'age', 'startz', 'score', 'per']
    raw = M.groupby('cum')[['E'] + OUTC].sum()
    raw['min'] = raw['E'] / 60
    for c in OUTC:
        raw[c + '60'] = raw[c] / raw['E'] * 3600
    raw['xG_share_raw'] = raw['xf'] / (raw['xf'] + raw['xa'])
    print('\nRAW (unadjusted) by cumulative-minutes bin:')
    print(raw[['min', 'xf60', 'xa60', 'xG_share_raw']].round(3).to_string())
    R['raw'] = {CUM[int(b)]: {k: float(v) for k, v in r.items()} for b, r in raw.iterrows()}

    def run(name, df, yc, fac, B, uni=Mu):
        print(f'\n=== {name} ===', flush=True)
        pt, boot, expo = fit_boot(df, yc, fac, 'cum', 6, B, SEED, uni, name)
        res = summarize(pt, boot, expo, yc)
        show(name, res)
        R.setdefault('q1', {})[name] = {'ycols': yc, 'cells': int(len(df)), 'res': res}
        json.dump(R, open(os.path.join(OUT, f'results_{pos}.json'), 'w'))
        return pt, boot, expo

    # ---- Q1 main + sensitivities
    run('Q1 main', collapse(M, keep), OUTC, FACT, B_MAIN)
    run('S1 fly-start only', collapse(M[M.startz < 4], keep), ['xf', 'xa'], FACT, B_STRATA)
    run('S2 periods 1-2 only', collapse(M[M.per < 2], keep), ['xf', 'xa'], [f for f in FACT if f != 'per'], B_STRATA)
    run('S3 score within +-1', collapse(M[M.score.isin([1, 2, 3])], keep), ['xf', 'xa'], FACT, B_STRATA)
    ps_late = M[M.cum >= 4].assign(ps=lambda x: x.season.astype(np.int64) * 10_000_000 + x.pid.astype(np.int64)).groupby('ps')['E'].sum()
    okps = set(ps_late.index[ps_late >= 100 * 60])
    Ms4 = M[(M.season.astype(np.int64) * 10_000_000 + M.pid.astype(np.int64)).isin(okps)]
    print(f'\nS4 player-seasons with >= 100 person-min in the 20+ bins: {len(okps):,}')
    run('S4 same players at both ends', collapse(Ms4, keep), ['xf', 'xa'], FACT, B_STRATA)
    run('S5 player-season effect only', collapse(M, keep), ['xf', 'xa'], ['ps', 'cum'], 0)
    for p in range(3):
        run(f'Q1 inside period {p + 1}', collapse(M[M.per == p], keep), ['xf', 'xa'], [f for f in FACT if f != 'per'], B_STRATA)

    # ---- Q2 heavy games
    print('\n=== Q2 heavy-minute games (D >= 25, F >= 20 all-strength min incl OT) ===', flush=True)
    Hu = universe_of(H)
    R['q2'] = {}
    pt, boot, expo, nps = heavy_fit(H, 'Q2 main', B_MAIN, Hu)
    res = hp_summary(pt, boot, ['xf', 'xa'])
    show_hp('Q2 main', res, expo)
    R['q2']['main'] = {'res': res, 'expo': [float(x) for x in expo], 'n_ps': int(nps)}
    pt, boot, expo, nps = heavy_fit(H[H.otg == 0], 'Q2 no-OT games', B_STRATA, Hu)
    res = hp_summary(pt, boot, ['xf', 'xa'])
    show_hp('Q2 games without OT', res, expo)
    R['q2']['noOT'] = {'res': res, 'expo': [float(x) for x in expo], 'n_ps': int(nps)}
    json.dump(R, open(os.path.join(OUT, f'results_{pos}.json'), 'w'))

    # ---- Q3 back-to-back (paired draws)
    print('\n=== Q3 second night of a back-to-back vs all other team-games ===', flush=True)
    R['q3'] = {}
    fits = {}
    for flag in (1, 0):
        df = collapse(M[M.b2b == flag], keep)
        pt, boot, expo = fit_boot(df, ['xf', 'xa'], FACT, 'cum', 6, B_STRATA, SEED, Mu, f'Q3 b2b={flag}')
        fits[flag] = (pt, boot, expo)
        res = summarize(pt, boot, expo, ['xf', 'xa'])
        show(f'Q3 b2b={flag}', res)
        R['q3'][f'b2b{flag}'] = res
    ptd, bd = fits[1][0], fits[1][1]
    P1, P0 = metrics(fits[1][0], ['xf', 'xa']), metrics(fits[0][0], ['xf', 'xa'])
    B1, B0 = metrics(fits[1][1], ['xf', 'xa']), metrics(fits[0][1], ['xf', 'xa'])
    dd = {}
    print('\nQ3 difference-of-differences, (b2b minus rested) of (bin - reference) contrast, paired draws:')
    for name in ('xG_share', 'xGA60'):
        pt_d = contrast(P1[name], name) - contrast(P0[name], name)
        bt_d = contrast(B1[name], name) - contrast(B0[name], name)
        lo, hi = np.nanpercentile(bt_d, 2.5, axis=0), np.nanpercentile(bt_d, 97.5, axis=0)
        dd[name] = {'point': [float(x) for x in pt_d], 'lo': [float(x) for x in lo], 'hi': [float(x) for x in hi],
                    'excludes0': [bool(l > 0 or h < 0) for l, h in zip(lo, hi)]}
        print(f'  {name:9s} ' + ' '.join(f'{CUM[k]}:{pt_d[k]:+.3f}({lo[k]:+.2f},{hi[k]:+.2f}){"*" if dd[name]["excludes0"][k] else ""}' for k in range(6) if k != REF))
    R['q3']['dd'] = dd
    hb = {}
    for flag in (1, 0):
        pt, boot, expo, nps = heavy_fit(H[H.b2b == flag], f'Q3 heavy b2b={flag}', B_STRATA, Hu)
        hb[flag] = (pt, boot)
        res = hp_summary(pt, boot, ['xf', 'xa'])
        show_hp(f'Q3 heavy-game fit b2b={flag}', res, expo)
        R['q3'][f'heavy_b2b{flag}'] = {'res': res, 'expo': [float(x) for x in expo], 'n_ps': int(nps)}
    s1, s0 = hp_summary(hb[1][0], np.zeros((0, 2, 6)), ['xf', 'xa']), hp_summary(hb[0][0], np.zeros((0, 2, 6)), ['xf', 'xa'])
    # paired CI for the heavy DiD difference
    ix = {'xf': 0, 'xa': 1}
    def did_share(rate):
        xf, xa = rate[..., 0, :], rate[..., 1, :]
        sh = xf / (xf + xa)
        return (sh[..., 5] - sh[..., 3]) - (sh[..., 2] - sh[..., 0])
    d_pt = did_share(hb[1][0]) - did_share(hb[0][0])
    d_bt = did_share(hb[1][1]) - did_share(hb[0][1])
    R['q3']['heavy_share_DiD_b2b_minus_rest'] = {'point': float(d_pt), 'lo': float(np.nanpercentile(d_bt, 2.5)), 'hi': float(np.nanpercentile(d_bt, 97.5))}
    print(f'  heavy share DiD (P3-P1 heavy minus light), b2b minus rested: {d_pt:+.4f} [{np.nanpercentile(d_bt, 2.5):+.4f}, {np.nanpercentile(d_bt, 97.5):+.4f}]')
    json.dump(R, open(os.path.join(OUT, f'results_{pos}.json'), 'w'))

    # ---- Q5 2026-27 only
    print('\n=== Q5 2026-27 only ===', flush=True)
    M26 = M[M.season == 2026]
    u26 = universe_of(M26)
    pt, boot, expo = fit_boot(collapse(M26, keep), ['xf', 'xa'], FACT, 'cum', 6, B_MAIN, SEED, u26, 'Q5 Q1-model 2026-27')
    res = summarize(pt, boot, expo, ['xf', 'xa'])
    show('Q5 cumulative-minutes curve, 2026-27', res)
    ref = R['q1']['Q1 main']['res']
    inside = {}
    for n in ('xG_share', 'xGA60'):
        inside[n] = [bool(res[n]['diff_lo'][k] <= ref[n]['diff_point'][k] <= res[n]['diff_hi'][k]) for k in range(6)]
        print(f'  {n}: 2017-26 point estimate inside the 2026-27 CI by bin: {inside[n]}')
    R['q5'] = {'q1': res, 'inside': inside, 'fade_2017_26': ref['_fade']}
    H26 = H[H.season == 2026]
    pt, boot, expo, nps = heavy_fit(H26, 'Q5 heavy 2026-27', B_MAIN, universe_of(H26))
    res = hp_summary(pt, boot, ['xf', 'xa'])
    show_hp('Q5 heavy-game fit 2026-27', res, expo)
    R['q5']['q2'] = {'res': res, 'expo': [float(x) for x in expo], 'n_ps': int(nps)}
    json.dump(R, open(os.path.join(OUT, f'results_{pos}.json'), 'w'))
    print(f'\ntotal runtime {time.time() - t00:.0f}s')


if __name__ == '__main__':
    main()
