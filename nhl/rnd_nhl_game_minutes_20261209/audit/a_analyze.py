#!/usr/bin/env python3
"""Audit analysis from audit/cells_audit.pkl (a_build.py). Own Poisson-FE IPF + team-season cluster bootstrap (B=BOOT, default 60).
    python3 nhl/rnd_nhl_game_minutes_20261209/audit/a_analyze.py > audit/a_analyze.out
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CUM = ['0-5', '5-10', '10-15', '15-20', '20-25', '25+']
BOOT = int(os.environ.get('BOOT', 60))
RES = {}


def fit(df, factors, focus, nfocus, B=0, seed=11, label=''):
    t0 = time.time()
    codes = {}
    nl = {}
    for f in factors:
        if f == focus:
            codes[f] = df[f].to_numpy(np.int64)
            nl[f] = nfocus
        else:
            c, u = pd.factorize(df[f], sort=True)
            codes[f] = c.astype(np.int64)
            nl[f] = len(u)
    E = df['E'].to_numpy(float)
    Y = df[['xf', 'xa']].to_numpy(float)
    cl = pd.factorize(df['cl'], sort=True)[0]
    ncl = cl.max() + 1

    def ipf(w, x0, iters, tol):
        X = {f: (np.ones((nl[f], 2)) if x0 is None else x0[f].copy()) for f in factors}
        num = {f: np.stack([np.bincount(codes[f], weights=w * Y[:, k], minlength=nl[f]) for k in range(2)], 1) for f in factors}
        mu = E[:, None] * np.ones((1, 2))
        for f in factors:
            mu = mu * X[f][codes[f]]
        for it in range(iters):
            worst = 0
            for f in factors:
                wm = w[:, None] * mu
                den = np.stack([np.bincount(codes[f], weights=wm[:, k], minlength=nl[f]) for k in range(2)], 1)
                r = np.where(den > 0, num[f] / np.where(den > 0, den, 1), 1.0)
                X[f] = X[f] * r
                mu = mu * r[codes[f]]
                worst = max(worst, np.abs(r - 1).max())
            if worst < tol:
                break
        return X

    def rates(w, X):
        other = E.copy()[:, None] * np.ones((1, 2))
        for f in factors:
            if f != focus:
                other = other * X[f][codes[f]]
        m = (w[:, None] * other).sum(0) / (w * E).sum()
        return 3600 * X[focus] * m[None, :]          # (nfocus, 2) -> [xf, xa]
    w1 = np.ones(len(df))
    X = ipf(w1, None, 300, 1e-7)
    pt = rates(w1, X)
    bt = []
    rng = np.random.default_rng(seed)
    for b in range(B):
        mult = np.bincount(rng.integers(0, ncl, ncl), minlength=ncl).astype(float)
        w = mult[cl]
        Xb = ipf(w, X, 5, 1e-6)
        bt.append(rates(w, Xb))
    print(f'  [{label}] cells {len(df):,} B={B} {time.time() - t0:.0f}s', flush=True)
    return pt, (np.array(bt) if B else None)


def share(r):
    return r[..., 0] / (r[..., 0] + r[..., 1])


def collapse(T, keep):
    T = T.copy()
    T['ps'] = T['season'].astype(np.int64) * 10_000_000 + T['pid'].astype(np.int64)
    T['cl'] = T['season'].astype(np.int64) * 1000 + T['tm'].astype(np.int64)
    return T.groupby(['cl', 'ps'] + keep, sort=False)[['E', 'xf', 'xa']].sum().reset_index()


def report_cum(name, pt, bt, expo):
    s = share(pt)
    d = s - s[1]
    print(f'\n{name}: share  ' + '  '.join(f'{CUM[k]}={s[k]*100:.1f}' for k in range(6)))
    xa = pt[:, 1] / pt[1, 1] - 1
    xf = pt[:, 0] / pt[1, 0] - 1
    print('   xGA/60 ' + '  '.join(f'{pt[k,1]:.3f}' for k in range(6)) + '   rel ' + ' '.join(f'{x*100:+.1f}%' for x in xa))
    print('   xGF/60 rel ' + ' '.join(f'{x*100:+.1f}%' for x in xf))
    out = {'share': s.tolist(), 'diff_pts': (d * 100).tolist(), 'xga60': pt[:, 1].tolist(), 'xga_rel': xa.tolist(), 'xgf_rel': xf.tolist(), 'expo_min': expo.tolist()}
    if bt is not None:
        sb = share(bt)
        db = sb - sb[:, [1]]
        lo, hi = np.percentile(db, 2.5, axis=0) * 100, np.percentile(db, 97.5, axis=0) * 100
        xab = bt[:, :, 1] / bt[:, [1], 1] - 1
        alo, ahi = np.percentile(xab, 2.5, axis=0) * 100, np.percentile(xab, 97.5, axis=0) * 100
        print('   diff pts (CI) ' + ' '.join(f'{d[k]*100:+.2f}({lo[k]:+.1f},{hi[k]:+.1f})' for k in range(6)))
        print('   xGA rel CI    ' + ' '.join(f'({alo[k]:+.1f},{ahi[k]:+.1f})' for k in range(6)))
        out.update(lo=lo.tolist(), hi=hi.tolist(), xga_lo=alo.tolist(), xga_hi=ahi.tolist())
    print('   exposure min  ' + ' '.join(f'{x:,.0f}' for x in expo))
    RES[name] = out


def cumfit(T, name, factors, B=0, keep=None):
    keep = keep or [f for f in factors if f not in ('ps',)]
    df = collapse(T, keep)
    pt, bt = fit(df, factors, 'cum', 6, B, label=name)
    expo = np.bincount(df['cum'], weights=df['E'], minlength=6) / 60
    report_cum(name, pt, bt, expo)
    return pt, bt


def heavy_fit(Tp, name, B):
    Tp = Tp.copy()
    Tp['ps'] = Tp['season'].astype(np.int64) * 10_000_000 + Tp['pid'].astype(np.int64)
    e = Tp.groupby(['ps', 'heavy'])['E'].sum().unstack(fill_value=0)
    ok = e.index[(e[0] >= 1200) & (e[1] >= 1200)]
    Tp = Tp[Tp.ps.isin(ok)].copy()
    Tp['hp'] = Tp['heavy'].astype(np.int64) * 3 + Tp['per']
    df = collapse(Tp, ['hp', 'age', 'sz', 'score'])
    pt, bt = fit(df, ['ps', 'hp', 'age', 'sz', 'score'], 'hp', 6, B, label=name)

    def stats(r):
        sh = share(r)
        return {'light_P1': sh[..., 0], 'light_P3': sh[..., 2], 'heavy_P1': sh[..., 3], 'heavy_P3': sh[..., 5],
                'P3P1_heavy': sh[..., 5] - sh[..., 3], 'P3P1_light': sh[..., 2] - sh[..., 0],
                'DiD': (sh[..., 5] - sh[..., 3]) - (sh[..., 2] - sh[..., 0]),
                'xGA_DiD_ratio': (r[..., 5, 1] / r[..., 3, 1]) / (r[..., 2, 1] / r[..., 0, 1])}
    P = stats(pt)
    Bt = stats(bt) if bt is not None else None
    n_pl = len({p % 10_000_000 for p in Tp.ps.unique()})
    print(f'\n{name}: player-seasons {Tp.ps.nunique():,} players {n_pl:,}')
    o = {'n_ps': int(Tp.ps.nunique()), 'n_players': n_pl}
    for k, v in P.items():
        sc = 100 if k != 'xGA_DiD_ratio' else 1
        if Bt is not None:
            lo, hi = np.percentile(Bt[k], [2.5, 97.5])
            print(f'   {k:15s} {v*sc:+8.3f}  [{lo*sc:+.3f}, {hi*sc:+.3f}]')
            o[k] = [float(v * sc), float(lo * sc), float(hi * sc)]
        else:
            print(f'   {k:15s} {v*sc:+8.3f}')
            o[k] = [float(v * sc)]
    RES[name] = o


def main():
    T = pd.read_pickle(os.path.join(HERE, 'cells_audit.pkl'))
    T['E'] = T['E'].astype(np.float64)
    print('cells', len(T), 'person-seconds', int(T.E.sum()))
    which = sys.argv[1:] or ['F', 'D']
    for grp in which:
        P = T[T.isD == (grp == 'D')].drop(columns='isD')
        print(f'\n################ {grp}   person-hours {P.E.sum()/3600:,.0f}')
        raw = P.groupby('cum')[['E', 'xf', 'xa']].sum()
        raw['min'] = raw.E / 60
        raw['xf60'] = raw.xf / raw.E * 3600
        raw['xa60'] = raw.xa / raw.E * 3600
        raw['share'] = raw.xf / (raw.xf + raw.xa)
        print(raw[['min', 'xf60', 'xa60', 'share']].round(3).to_string())
        RES[f'{grp} raw'] = json.loads(raw[['min', 'xf60', 'xa60', 'share']].round(5).to_json(orient='index'))
        # raw by period x cum (what the late bins look like)
        print('\nperson-minutes by cum bin x period, and share of 20+ minutes by period / score<=-1 / clock bin:')
        print((P.groupby(['cum', 'per']).E.sum().unstack() / 60).round(0).to_string())
        late = P[P.cum >= 4]
        print('  20+ bins: per', (late.groupby('per').E.sum() / late.E.sum()).round(3).to_dict(),
              ' clk', (late.groupby('clk').E.sum() / late.E.sum()).round(3).to_dict(),
              ' score', (late.groupby('score').E.sum() / late.E.sum()).round(3).to_dict())
        allp3 = P[P.per == 2]
        print('  all P3: clk', (allp3.groupby('clk').E.sum() / allp3.E.sum()).round(3).to_dict(), ' score', (allp3.groupby('score').E.sum() / allp3.E.sum()).round(3).to_dict())
        # main fit, with and without the study's controls
        cumfit(P, f'{grp} S5 ps+cum only', ['ps', 'cum'], 0)
        cumfit(P, f'{grp} main (ps,cum,age,sz,score,per)', ['ps', 'cum', 'age', 'sz', 'score', 'per'], BOOT)
        cumfit(P, f'{grp} main + period-clock (adds clk 5-min bin of period)', ['ps', 'cum', 'age', 'sz', 'score', 'per', 'clk'], BOOT)
        P3 = P[P.per == 2]
        cumfit(P3, f'{grp} inside P3 only, +clk', ['ps', 'cum', 'age', 'sz', 'score', 'clk'], BOOT)
        # Q2
        heavy_fit(P, f'{grp} Q2 heavy', BOOT)
        heavy_fit(P[P.ot == 0], f'{grp} Q2 heavy no-OT games', BOOT // 2)
        json.dump(RES, open(os.path.join(HERE, f'a_results_{grp}.json'), 'w'), indent=1)
        RES.clear()


if __name__ == '__main__':
    main()
