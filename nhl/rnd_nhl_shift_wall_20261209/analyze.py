#!/usr/bin/env python3
"""analyze.py -- NHL shift wall (R&D 2026-12-09). Pre-registration: PREREG.md (hashed, committed first).

    python3 nhl/rnd_nhl_shift_wall_20261209/analyze.py --synth      # sanity check
    python3 nhl/rnd_nhl_shift_wall_20261209/analyze.py > out/analyze.txt   # real run

Reads cache/cellsA.pkl, cellsB.pkl, shiftsum.pkl (build.py). Writes out/results.json.
Model: Poisson log-linear with exposure, fitted by weighted iterative proportional fitting (exact MLE);
factors player-season, age bin, start zone, score state, opponent age, period. Team-season cluster bootstrap.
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
BINS = ['0-15', '15-30', '30-45', '45-60', '60-75', '75-90', '90+']
REF = 1
OUTC = ['cf', 'ca', 'xf', 'xa']
FACT = ['ps', 'bin', 'zone', 'score', 'opp', 'per']
B_MAIN, B_STRATA, B_2627 = 200, 100, 200
SWEEPS_WARM = 5
rng_seed = 1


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


def std_rates(F, nl, E, w, X, mu):
    """standardised per-60 rate by bin: 3600 * b_k * weighted mean of exp(other effects)."""
    nob = mu / X['bin'][F['bin']]
    m = (w[:, None] * nob).sum(0) / (w * E).sum()
    return 3600.0 * X['bin'] * m[None, :]


def prep(df, factors):
    F, nl = {}, {}
    for f in factors:
        codes, uniq = pd.factorize(df[f], sort=True)
        F[f] = codes.astype(np.int64)
        nl[f] = len(uniq)
    return F, nl


def fit_boot(df, ycols, factors, B, seed, label=''):
    """returns point rates (K, 7) and bootstrap rates (B, K, 7)."""
    t0 = time.time()
    F, nl = prep(df, factors)
    E = df['E'].to_numpy(float)
    Y = df[ycols].to_numpy(float)
    w1 = np.ones(len(df))
    X, mu, it = ipf(F, nl, E, Y, w1, factors)
    pt = std_rates(F, nl, E, w1, X, mu).T
    boot = np.zeros((B, len(ycols), 7))
    if B:
        cl_codes, cl_u = pd.factorize(df['cl'])
        ncl = len(cl_u)
        rng = np.random.default_rng(seed)
        for b in range(B):
            mult = np.bincount(rng.integers(0, ncl, ncl), minlength=ncl).astype(float)
            w = mult[cl_codes]
            Xb, mub, _ = ipf(F, nl, E, Y, w, factors, x0=X, iters=SWEEPS_WARM, tol=1e-6)
            boot[b] = std_rates(F, nl, E, w, Xb, mub).T
    print(f'  [{label}] cells {len(df):,} ipf iters {it} B={B} {time.time() - t0:.0f}s', flush=True)
    return pt, boot


def metrics(rate, ycols):
    """rate (..., K, 7) -> dict metric -> (..., 7)."""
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


def summarize(pt, boot, ycols, wallm=('xG_share', 'xGA60')):
    P, Bt = metrics(pt, ycols), (metrics(boot, ycols) if boot.shape[0] else None)
    res = {}
    for name, v in P.items():
        d = {'point': [float(x) for x in v], 'diff_point': [float(x - v[REF]) for x in v]}
        if Bt is not None:
            bd = Bt[name] - Bt[name][:, [REF]]
            d['lo'] = [float(x) for x in np.percentile(Bt[name], 2.5, axis=0)]
            d['hi'] = [float(x) for x in np.percentile(Bt[name], 97.5, axis=0)]
            d['diff_lo'] = [float(x) for x in np.percentile(bd, 2.5, axis=0)]
            d['diff_hi'] = [float(x) for x in np.percentile(bd, 97.5, axis=0)]
            bad_high = not GOOD_HIGH[name]
            rel = []
            for k in range(7):
                if k == REF:
                    rel.append(False)
                else:
                    rel.append(bool(d['diff_lo'][k] > 0) if bad_high else bool(d['diff_hi'][k] < 0))
            d['reliably_worse'] = rel
            if name in wallm:
                wall = None
                for k in range(2, 7):
                    nxt_bad = (k == 6) or ((d['diff_point'][k + 1] > 0) if bad_high else (d['diff_point'][k + 1] < 0))
                    if rel[k] and nxt_bad:
                        wall = k
                        break
                d['wall'] = BINS[wall] if wall is not None else None
        res[name] = d
    return res


def show(title, res, names=('xG_share', 'xGA60', 'xGF60', 'CF_share', 'CA60', 'CF60')):
    print(f'\n{title}')
    for n in names:
        if n not in res:
            continue
        r = res[n]
        print(f'  {n:9s} ' + ' '.join(f'{BINS[k]:>13s}' for k in range(7)))
        sc = 1 if 'share' in n else 1
        print('    value   ' + ' '.join(f'{r["point"][k]:13.3f}' for k in range(7)))
        if 'diff_lo' in r:
            print('    diff    ' + ' '.join(f'{r["diff_point"][k]:+6.3f}[{r["diff_lo"][k]:+.3f},{r["diff_hi"][k]:+.3f}]'.replace(' ', '')[:13].rjust(13)
                                            if False else f'{r["diff_point"][k]:+.3f}({r["diff_lo"][k]:+.2f},{r["diff_hi"][k]:+.2f})'.rjust(13) for k in range(7)))
            print('    worse?  ' + ' '.join(('YES' if r['reliably_worse'][k] else '-').rjust(13) for k in range(7)))
        if 'wall' in r:
            print(f'    WALL = {r["wall"]}')


def decode_A(T):
    k = T['kA'].to_numpy(np.int64)
    for name, v in (('tail', k % 2), ('long', (k // 2) % 2), ('per', (k // 4) % 3), ('opp', (k // 12) % 3),
                    ('score', (k // 36) % 5), ('zone', (k // 180) % 4), ('start', (k // 720) % 2), ('bin', k // 1440)):
        T[name] = v.astype(np.int8)
    return T.drop(columns='kA')


def decode_B(T):
    k = T['kB'].to_numpy(np.int64)
    for name, v in (('cum', k % 3), ('opp', (k // 3) % 3), ('score', (k // 9) % 5), ('zone', (k // 45) % 4), ('bin', k // 180)):
        T[name] = v.astype(np.int8)
    return T.drop(columns='kB')


def collapse(T, keep):
    T = T.copy()
    T['ps'] = T['season'].astype(np.int64) * 10_000_000 + T['pid'].astype(np.int64)
    T['cl'] = T['season'].astype(np.int64) * 1000 + T['tm'].astype(np.int64)
    g = T.groupby(['cl', 'ps'] + keep, sort=False)[['E'] + OUTC].sum().reset_index()
    if 'per' not in g:
        g['per'] = 0
    return g


def synth():
    """planted fall-off check: confounded start zone (late-bin exposure concentrated after D-zone starts)."""
    rng = np.random.default_rng(7)
    npl, ncl = 600, 30
    rows = []
    for planted in (0.8, 1.0):
        for p in range(npl):
            a = np.exp(rng.normal(0, 0.25))
            cl = p % ncl
            for bn in range(7):
                for z in range(4):
                    # more late-bin exposure in zone 2 (pinned), zone 2 also raises xA 1.5x
                    expo = 600.0 * (1 + (1.5 if (z == 2 and bn >= 4) else 0.0)) * (0.5 if bn == 6 else 1)
                    for sc in range(5):
                        e = 20 * expo / 5 * rng.uniform(0.5, 1.5)
                        eff = planted if bn >= 4 else 1.0
                        zf_f, zf_a = (1.0, 1.5 if z == 2 else 1.0)
                        yf = rng.poisson(e * a * 0.9 / 3600 * eff * zf_f)
                        ya = rng.poisson(e * a * 0.9 / 3600 * (1 / eff if planted < 1 else 1.0) * zf_a)
                        rows.append((planted, cl, p, bn, z, sc, 0, 0, e, yf, ya))
    D = pd.DataFrame(rows, columns=['planted', 'cl', 'ps', 'bin', 'zone', 'score', 'opp', 'per', 'E', 'xf', 'xa'])
    ok = True
    for planted in (0.8, 1.0):
        d = D[D.planted == planted].copy()
        pt, boot = fit_boot(d, ['xf', 'xa'], FACT, 100, 3, f'synth {planted}')
        s = summarize(pt, boot, ['xf', 'xa'])
        ratio_f = pt[0, 5] / pt[0, 1]
        ratio_a = pt[1, 5] / pt[1, 1]
        raw = d.groupby('bin')[['E', 'xf', 'xa']].sum()
        print(f'planted xGF ratio {planted}: fitted late/ref xGF {ratio_f:.3f} (target {planted}), xGA {ratio_a:.3f} (target {1/planted if planted<1 else 1:.3f}); '
              f'raw (unadjusted) xGA late/ref {(raw.xa[5]/raw.E[5])/(raw.xa[1]/raw.E[1]):.3f}')
        print('  xG_share wall:', s['xG_share'].get('wall'), ' xGA60 wall:', s['xGA60'].get('wall'))
        tgt_f, tgt_a = planted, (1 / planted if planted < 1 else 1.0)
        ok &= abs(ratio_f / tgt_f - 1) < 0.05 and abs(ratio_a / tgt_a - 1) < 0.05
        if planted == 1.0:
            ok &= s['xG_share'].get('wall') is None and s['xGA60'].get('wall') is None
        else:
            ok &= s['xG_share'].get('wall') in ('60-75', '45-60', '30-45')
    print('SYNTH PASS' if ok else 'SYNTH FAIL')
    return ok


def main():
    if '--synth' in sys.argv:
        sys.exit(0 if synth() else 1)
    t00 = time.time()
    POSL = [sys.argv[sys.argv.index('--pos') + 1]] if '--pos' in sys.argv else ['F', 'D']
    tag = ''.join(POSL)
    A0 = pd.read_pickle(os.path.join(CACHE, 'cellsA.pkl'))
    A = decode_A(A0[A0.pos.isin(POSL)].copy())
    del A0
    B0 = pd.read_pickle(os.path.join(CACHE, 'cellsB.pkl'))
    Bt = decode_B(B0[B0.pos.isin(POSL)].copy())
    del B0
    SS = pd.read_pickle(os.path.join(CACHE, 'shiftsum.pkl'))
    prev_f = os.path.join(OUT, f'results_{tag}.json')
    PREV = json.load(open(prev_f)) if ('--resume' in sys.argv and os.path.exists(prev_f)) else {}
    R = {'config': {'B_main': B_MAIN, 'B_strata': B_STRATA, 'B_2627': B_2627, 'seed': rng_seed, 'sweeps_warm': SWEEPS_WARM}}
    tot = A.groupby('pos')['E'].sum() / 3600
    print('5v5 person-hours by position (all cells):', tot.round(0).to_dict(), ' seasons:', sorted(A.season.unique()))
    print('games contributing: see out/build.txt')
    # descriptive shift facts (all-strength merged shifts)
    s = SS.groupby(['pos', 'fo'])[['size', 'sum']].sum()
    s['mean_dur_s'] = s['sum'] / s['size']
    print('\nShift facts (all strengths, merged shifts, periods 1-3):')
    print(s.to_string())
    R['shift_facts'] = {f'{p}_{"fo" if f else "fly"}': {'n': int(r['size']), 'mean_dur': float(r['mean_dur_s'])} for (p, f), r in s.iterrows()}
    # raw exposure by bin, fly starts, tail dropped
    fly = A[(A.start == 0) & (A['tail'] == 0)]
    raw = fly.groupby(['pos', 'bin'])[['E'] + OUTC].sum()
    raw['min'] = raw['E'] / 60
    for c in OUTC:
        raw[c + '60'] = raw[c] / raw['E'] * 3600
    raw['xG_share_raw'] = raw['xf'] / (raw['xf'] + raw['xa'])
    raw['CF_share_raw'] = raw['cf'] / (raw['cf'] + raw['ca'])
    print('\nRAW (unadjusted) fly-start, last 5 s dropped:')
    print(raw[['min', 'cf60', 'ca60', 'xf60', 'xa60', 'CF_share_raw', 'xG_share_raw']].round(3).to_string())
    R['raw_fly'] = {f'{p}_{BINS[b]}': {k: float(v) for k, v in r.items()} for (p, b), r in raw.iterrows()}

    keep = ['bin', 'zone', 'score', 'opp', 'per']
    variants = {}
    for pos in POSL:
        Ap = A[A.pos == pos]
        variants[f'{pos}_main'] = (collapse(Ap[(Ap.start == 0) & (Ap['tail'] == 0)], keep), OUTC, FACT, B_MAIN)
        variants[f'{pos}_S1_long'] = (collapse(Ap[(Ap.start == 0) & (Ap['tail'] == 0) & (Ap.long == 1)], keep), ['xf', 'xa'], FACT, B_MAIN)
        variants[f'{pos}_S2_tail'] = (collapse(Ap[(Ap.start == 0)], keep), ['xf', 'xa'], FACT, B_MAIN)
        variants[f'{pos}_S3_psonly'] = (collapse(Ap[(Ap.start == 0) & (Ap['tail'] == 0)], keep), OUTC, ['ps', 'bin'], 0)
        variants[f'{pos}_FO'] = (collapse(Ap[(Ap.start == 1) & (Ap['tail'] == 0)], keep), ['xf', 'xa'], FACT, B_STRATA)
    R['variants'] = PREV.get('variants', {})
    for name, (df, yc, fac, B) in variants.items():
        if name in R['variants']:
            print(f'\n=== {name}: loaded from the earlier run (same seed/code) ===', flush=True)
            continue
        print(f'\n=== {name} ===', flush=True)
        pt, boot = fit_boot(df, yc, fac, B, rng_seed, name)
        res = summarize(pt, boot, yc)
        show(name, res)
        R['variants'][name] = {'ycols': yc, 'cells': int(len(df)), 'exposure_min': [float(df[df.bin == k]['E'].sum() / 60) for k in range(7)], 'res': res}
        json.dump(R, open(os.path.join(OUT, f'results_{tag}.json'), 'w'))

    # ---- E: period strata (fly, tail dropped)
    print('\n=== E1: period strata ===', flush=True)
    R['period_strata'] = PREV.get('period_strata', {})
    for pos in POSL:
        Ap = A[(A.pos == pos) & (A.start == 0) & (A['tail'] == 0)]
        for p in range(3):
            if f'{pos}_p{p + 1}' in R['period_strata']:
                continue
            df = collapse(Ap[Ap.per == p], keep)
            pt, boot = fit_boot(df, ['xf', 'xa'], ['ps', 'bin', 'zone', 'score', 'opp'], B_STRATA, rng_seed, f'{pos} period {p+1}')
            res = summarize(pt, boot, ['xf', 'xa'])
            show(f'{pos} period {p + 1}', res, names=('xG_share', 'xGA60'))
            R['period_strata'][f'{pos}_p{p + 1}'] = res
    print('\n=== E2: cumulative-TOI strata (player all-strength TOI before the shift) ===', flush=True)
    R['cum_strata'] = {}
    kb = ['bin', 'zone', 'score', 'opp']
    for pos in POSL:
        Bp = Bt[Bt.pos == pos]
        for c, lab in enumerate(['<15min', '15-30min', '>=30min']):
            df = collapse(Bp[Bp.cum == c], kb)
            df['per'] = 0
            if len(df) < 20000:
                print(f'  {pos} cumTOI {lab}: only {len(df)} cells -> not fitted (too few shifts that late in a game)')
                R['cum_strata'][f'{pos}_{lab}'] = None
                continue
            pt, boot = fit_boot(df, ['xf', 'xa'], ['ps', 'bin', 'zone', 'score', 'opp'], B_STRATA, rng_seed, f'{pos} cum {lab}')
            res = summarize(pt, boot, ['xf', 'xa'])
            show(f'{pos} cumTOI {lab}', res, names=('xG_share', 'xGA60'))
            R['cum_strata'][f'{pos}_{lab}'] = res
    json.dump(R, open(os.path.join(OUT, f'results_{tag}.json'), 'w'))

    # ---- E3: 2026-27 alone
    print('\n=== E3: 2026-27 only vs 2017-26 ===', flush=True)
    R['s2026'] = {}
    for pos in POSL:
        Ap = A[(A.pos == pos) & (A.start == 0) & (A['tail'] == 0)]
        a26 = Ap[Ap.season == 2026]
        df = collapse(a26, keep)
        pt, boot = fit_boot(df, ['xf', 'xa'], FACT, B_2627, rng_seed, f'{pos} 2026-27')
        res = summarize(pt, boot, ['xf', 'xa'])
        show(f'{pos} 2026-27', res, names=('xG_share', 'xGA60'))
        ref = R['variants'][f'{pos}_main']['res']
        cmp = {}
        for n in ('xG_share', 'xGA60'):
            cmp[n] = {'ref_diff_point': ref[n]['diff_point'], 'diff_2627': res[n]['diff_point'], 'diff_2627_lo': res[n]['diff_lo'], 'diff_2627_hi': res[n]['diff_hi'],
                      'ref_inside_ci': [bool(res[n]['diff_lo'][k] <= ref[n]['diff_point'][k] <= res[n]['diff_hi'][k]) for k in range(7)]}
            print(f'  {pos} {n}: 2017-26 diff inside the 2026-27 CI by bin:', cmp[n]['ref_inside_ci'])
        R['s2026'][pos] = {'res': res, 'cmp': cmp, 'exposure_min': [float(df[df.bin == k]['E'].sum() / 60) for k in range(7)]}

    # ---- E4: individual players
    print('\n=== E4: individual late-shift differences (fly, tail dropped, CF share, raw counts) ===', flush=True)
    R['individual'] = {}
    f = A[(A.start == 0) & (A['tail'] == 0)].copy()
    f['late'] = (f.bin >= 3).astype(int)
    f['early'] = f.bin.isin([1, 2]).astype(int)
    for pos in POSL:
        fp = f[f.pos == pos]
        def agg(sub):
            e = sub[sub.early == 1].groupby('pid')[['E', 'cf', 'ca']].sum().add_suffix('_e')
            l = sub[sub.late == 1].groupby('pid')[['E', 'cf', 'ca']].sum().add_suffix('_l')
            return e.join(l, how='inner')
        P = agg(fp)
        P = P[(P.E_e >= 600 * 60) & (P.E_l >= 600 * 60)].copy()
        n = len(P)
        if n < 100:
            print(f'{pos}: only {n} players qualify -> not enough data')
            R['individual'][pos] = {'n': n, 'result': 'not enough data'}
            continue
        pe = P.cf_e / (P.cf_e + P.ca_e)
        pl = P.cf_l / (P.cf_l + P.ca_l)
        d = pl - pe
        var_noise = pe * (1 - pe) / (P.cf_e + P.ca_e) + pl * (1 - pl) / (P.cf_l + P.ca_l)
        sd_obs, sd_noise = d.std(), np.sqrt(var_noise.mean())
        talent = np.sqrt(max(d.var() - var_noise.mean(), 0))
        odd = agg(fp[fp.season % 2 == 1]).reindex(P.index)
        even = agg(fp[fp.season % 2 == 0]).reindex(P.index)
        ok = (odd.E_e >= 200 * 60) & (odd.E_l >= 200 * 60) & (even.E_e >= 200 * 60) & (even.E_l >= 200 * 60)
        dd = lambda X: X.cf_l / (X.cf_l + X.ca_l) - X.cf_e / (X.cf_e + X.ca_e)
        corr = float(np.corrcoef(dd(odd[ok]), dd(even[ok]))[0, 1]) if ok.sum() > 20 else float('nan')
        print(f'{pos}: players {n}, mean late-early CF share diff {d.mean():+.4f}, observed SD {sd_obs:.4f}, noise SD {sd_noise:.4f}, '
              f'implied talent SD {talent:.4f}; odd/even-season corr {corr:.3f} on {int(ok.sum())} players')
        R['individual'][pos] = {'n': n, 'mean_diff': float(d.mean()), 'sd_obs': float(sd_obs), 'sd_noise': float(sd_noise),
                                'talent_sd': float(talent), 'odd_even_corr': corr, 'n_corr': int(ok.sum())}
    json.dump(R, open(os.path.join(OUT, f'results_{tag}.json'), 'w'))
    print(f'\ntotal runtime {time.time() - t00:.0f}s')


if __name__ == '__main__':
    main()
