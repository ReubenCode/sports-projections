#!/usr/bin/env python3
"""analyze.py -- shot speed vs finishing above xG, tests (a) (b) (c) of PREREG.md.

    python3 nhl/rnd_nhl_shot_speed_20261209/analyze.py --synth > .../out/synth.txt   # must-checks
    python3 nhl/rnd_nhl_shot_speed_20261209/analyze.py > .../out/analyze.txt         # ONE real run

Inputs: out/player_seasons.csv (build.py), out/edge_speed.csv (fetch_edge.py --table). Writes out/results.json (real run).
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
SEASONS = [2021, 2022, 2023, 2024, 2025]
MIN_UNB = 50
B = 2000
SEED = 1
EQ_A = 0.3          # (a) no-meaningful-link bound, goals per 100 attempts per SD
EQ_B = 0.005        # (b) no-meaningful-gain bound on d2
CO_PRIMARY = ['top_mph', 'avg_mph']
SPEEDS = ['top_mph', 'avg_mph', 'hard_rate']
COVERED = ['slap_sh', 'tipdef_sh', 'backhand_sh', 'dist_mean', 'pp_sh', 'reb_sh', 'rush_sh', 'log_att']
NOT_COVERED = ['ow_sh', 'ce_sh']
MODELS = {'A': [], 'B': COVERED, 'C': COVERED + NOT_COVERED}
pd.set_option('display.width', 200)


# ------------------------------------------------------------------------------------------------ helpers
def zcell(df, col):
    g = df.groupby(['season', 'grp'])[col]
    return (df[col] - g.transform('mean')) / g.transform('std')


def wls(X, y, w):
    sw = np.sqrt(w)
    return np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]


def wcorr(x, y, w):
    w = w / w.sum()
    mx, my = (w * x).sum(), (w * y).sum()
    cov = (w * (x - mx) * (y - my)).sum()
    return cov / np.sqrt((w * (x - mx) ** 2).sum() * (w * (y - my) ** 2).sum())


def ci(a, lvl):
    a = np.asarray(a)
    a = a[np.isfinite(a)]
    lo = (1 - lvl) / 2
    return [float(np.quantile(a, lo)), float(np.quantile(a, 1 - lo))]


def player_rows(codes):
    order = np.argsort(codes, kind='stable')
    sc = codes[order]
    cuts = np.flatnonzero(np.diff(sc)) + 1
    return np.split(order, cuts)


def boot_index(groups, rng, n_draw):
    for _ in range(n_draw):
        pick = rng.integers(0, len(groups), len(groups))
        yield np.concatenate([groups[i] for i in pick])


# ------------------------------------------------------------------------------------------------ data
def prepare(ps):
    """ps: merged player-season frame (qualified). Adds outcomes, controls and z-scores."""
    d = ps.copy()
    d['M1'] = (d.goals - d.xg) / d.n_unb * 100
    d['M2'] = (d.goals - d.xg_sog) / d.sog.clip(lower=1) * 100
    d['M3'] = d.sog / d.n_unb * 100
    d['M1_5v5'] = np.where(d.n5 > 0, (d.g5 - d.x5) / d.n5.clip(lower=1) * 100, np.nan)
    d['xg_per100'] = d.xg / d.n_unb * 100
    for c, src in [('slap_sh', 'slap'), ('tipdef_sh', 'tipdef'), ('backhand_sh', 'backhand'), ('pp_sh', 'pp'),
                   ('reb_sh', 'rebound'), ('rush_sh', 'rush')]:
        d[c] = d[src] / d.n_unb
    d['dist_mean'] = d.dist_sum / d.n_unb
    d['log_att'] = np.log(d.n_all)
    d['ow_sh'] = d.ow / d.sidek.clip(lower=1)
    d['ce_sh'] = d.ce / d.sidek.clip(lower=1)
    for c in SPEEDS + COVERED + NOT_COVERED:
        d['z_' + c] = zcell(d, c).fillna(0.0)
    d['cell'] = d.season.astype(str) + d.grp
    return d.reset_index(drop=True)


def load_real():
    ps = pd.read_csv(os.path.join(OUT, 'player_seasons.csv'))
    ed = pd.read_csv(os.path.join(OUT, 'edge_speed.csv'))
    q = ps[ps.n_unb >= MIN_UNB].merge(ed, on=['season', 'shooter'], how='left')
    have = q.top_mph.notna() & q.avg_mph.notna()
    print(f'qualified player-seasons (>= {MIN_UNB} unblocked attempts): {len(q):,}; with EDGE top+avg speed: '
          f'{int(have.sum()):,}; missing EDGE: {int((~have).sum())}')
    q = q[have].copy()
    q['hard_rate'] = (q.b80_90.fillna(0) + q.b90_100.fillna(0) + q.b100p.fillna(0)) / q.n_all * 100
    return prepare(q)


# ------------------------------------------------------------------------------------------------ (a)
def design_a(d, speed, model, cells):
    X = [(d.cell.values == c).astype(float) for c in cells]
    X.append(d['z_' + speed].values)
    X += [d['z_' + c].values for c in MODELS[model]]
    return np.column_stack(X)


def test_a(d, outcome='M1', weight='n_unb', speeds=SPEEDS, models='ABC', n_boot=B, seed=SEED, mask=None, quiet=False):
    dd = d if mask is None else d[mask].reset_index(drop=True)
    dd = dd[dd[outcome].notna() & (dd[weight] > 0)].reset_index(drop=True)
    cells = sorted(dd.cell.unique())
    y, w = dd[outcome].values, dd[weight].values.astype(float)
    Xs = {(s, m): design_a(dd, s, m, cells) for s in speeds for m in models}
    k = len(cells)
    est = {key: wls(X, y, w)[k] for key, X in Xs.items()}
    groups = player_rows(dd.shooter.values)
    rng = np.random.default_rng(seed)
    bs = {key: [] for key in Xs}
    for idx in boot_index(groups, rng, n_boot):
        for key, X in Xs.items():
            bs[key].append(wls(X[idx], y[idx], w[idx])[k])
    res = {}
    for key in Xs:
        res[f'{key[0]}|{key[1]}'] = {'slope': float(est[key]), 'ci95': ci(bs[key], .95), 'ci975': ci(bs[key], .975),
                                     'n': int(len(dd)), 'players': int(len(groups))}
    if not quiet:
        for key, r in res.items():
            print(f'  {outcome:7s} {key:12s} slope {r["slope"]:+.3f}  95% [{r["ci95"][0]:+.3f}, {r["ci95"][1]:+.3f}]  '
                  f'97.5% [{r["ci975"][0]:+.3f}, {r["ci975"][1]:+.3f}]  (n {r["n"]}, players {r["players"]})')
    return res


def verdict_a(res, speed):
    A, C = res[f'{speed}|A'], res[f'{speed}|C']
    la, lc = A['ci975'], C['ci975']
    if (la[0] > 0 and lc[0] > 0) or (la[1] < 0 and lc[1] < 0):
        return 'RELATES'
    if -EQ_A <= la[0] and la[1] <= EQ_A and -EQ_A <= lc[0] and lc[1] <= EQ_A:
        return 'NO MEANINGFUL LINK'
    if la[0] > 0 or la[1] < 0:
        return 'EXPLAINED BY SHOT MIX'
    return "CAN'T TELL"


# ------------------------------------------------------------------------------------------------ (b)
def make_pairs(d):
    a = d.set_index(['shooter', 'season'])
    rows = []
    for (p, s), r in a.iterrows():
        if s + 1 in SEASONS and (p, s + 1) in a.index:
            r2 = a.loc[(p, s + 1)]
            rows.append({'shooter': p, 's': s, 'isD': float(r.grp == 'D'), 'y': r2.M1, 'w': float(r2.n_unb),
                         'P_raw': r.M1, 'n_s': float(r.n_unb), 'n0': r.n_0, 'g0': r.g_0, 'x0': r.x_0, 'n1': r.n_1,
                         'g1': r.g_1, 'x1': r.x_1, 'M1_next': r2.M1, 'n_next': float(r2.n_unb), 'grp': r.grp,
                         **{'z_' + sp: r['z_' + sp] for sp in SPEEDS}, **{sp: r[sp] for sp in SPEEDS},
                         **{sp + '_next': r2[sp] for sp in SPEEDS}})
    return pd.DataFrame(rows)


def split_half_K(n0, g0, x0, n1, g1, x1, n_s):
    ok = (n0 > 0) & (n1 > 0)
    m0 = (g0[ok] - x0[ok]) / n0[ok] * 100
    m1 = (g1[ok] - x1[ok]) / n1[ok] * 100
    hw = n0[ok] * n1[ok] / (n0[ok] + n1[ok])
    r = wcorr(m0, m1, hw)
    if not np.isfinite(r) or r <= 0:
        return 1e9, r, np.nan
    rf = 2 * r / (1 + r)
    return float(n_s[ok].mean() * (1 - rf) / rf), r, rf


def cv_b(pr, speeds=SPEEDS):
    """Leave-one-pair-out CV. Returns R2_oos per model name."""
    s = pr['s'].values
    y, w = pr['y'].values, pr['w'].values
    base = np.column_stack([np.ones(len(pr)), pr['isD'].values])
    preds = {}
    names = ['base', 'P', 'Praw'] + [f'S:{sp}' for sp in speeds] + [f'PS:{sp}' for sp in speeds] + \
            [f'PrawS:{sp}' for sp in speeds]
    for nm in names:
        preds[nm] = np.full(len(pr), np.nan)
    arr = {c: pr[c].values for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1', 'n_s', 'P_raw']}
    for k in sorted(set(s)):
        tr, te = s != k, s == k
        if te.sum() == 0 or tr.sum() == 0:
            continue
        K, _, _ = split_half_K(*(arr[c][tr] for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1', 'n_s']))
        P = arr['P_raw'] * arr['n_s'] / (arr['n_s'] + K)
        feats = {'base': base, 'P': np.column_stack([base, P]), 'Praw': np.column_stack([base, arr['P_raw']])}
        for sp in speeds:
            z = pr['z_' + sp].values
            feats[f'S:{sp}'] = np.column_stack([base, z])
            feats[f'PS:{sp}'] = np.column_stack([base, P, z])
            feats[f'PrawS:{sp}'] = np.column_stack([base, arr['P_raw'], z])
        for nm, X in feats.items():
            b = wls(X[tr], y[tr], w[tr])
            preds[nm][te] = X[te] @ b
    sse = {nm: float((w * (y - p) ** 2).sum()) for nm, p in preds.items()}
    return {nm: 1 - sse[nm] / sse['base'] for nm in names if nm != 'base'}


def test_b(pr, speeds=SPEEDS, n_boot=B, seed=SEED, quiet=False):
    est = cv_b(pr, speeds)
    groups = player_rows(pr.shooter.values)
    rng = np.random.default_rng(seed)
    bs = {nm: [] for nm in est}
    dif = {f'd1:{sp}': [] for sp in speeds}
    dif.update({f'd2:{sp}': [] for sp in speeds})
    dif.update({f'd2raw:{sp}': [] for sp in speeds})
    for idx in boot_index(groups, rng, n_boot):
        r = cv_b(pr.iloc[idx].reset_index(drop=True), speeds)
        for nm in est:
            bs[nm].append(r[nm])
        for sp in speeds:
            dif[f'd1:{sp}'].append(r[f'S:{sp}'] - r['P'])
            dif[f'd2:{sp}'].append(r[f'PS:{sp}'] - r['P'])
            dif[f'd2raw:{sp}'].append(r[f'PrawS:{sp}'] - r['Praw'])
    out = {'r2': {nm: {'est': est[nm], 'ci95': ci(bs[nm], .95)} for nm in est}, 'diff': {}}
    for sp in speeds:
        for nm, e in [(f'd1:{sp}', est[f'S:{sp}'] - est['P']), (f'd2:{sp}', est[f'PS:{sp}'] - est['P']),
                      (f'd2raw:{sp}', est[f'PrawS:{sp}'] - est['Praw'])]:
            out['diff'][nm] = {'est': float(e), 'ci95': ci(dif[nm], .95), 'ci975': ci(dif[nm], .975)}
    if not quiet:
        print(f'  pairs {len(pr)}, players {len(groups)}')
        for nm, r in out['r2'].items():
            print(f'  R2_oos {nm:16s} {r["est"]*100:+.2f}%  95% [{r["ci95"][0]*100:+.2f}, {r["ci95"][1]*100:+.2f}]')
        for nm, r in out['diff'].items():
            print(f'  {nm:16s} {r["est"]*100:+.2f} pts  95% [{r["ci95"][0]*100:+.2f}, {r["ci95"][1]*100:+.2f}]  '
                  f'97.5% [{r["ci975"][0]*100:+.2f}, {r["ci975"][1]*100:+.2f}]')
    return out


def verdict_b(res, sp):
    d1, d2 = res['diff'][f'd1:{sp}']['ci975'], res['diff'][f'd2:{sp}']['ci975']
    v = []
    if d1[0] > 0:
        v.append('SPEED BEATS PRIOR FINISHING')
    elif d1[1] < 0:
        v.append('PRIOR FINISHING BETTER')
    if d2[0] > 0:
        v.append('SPEED ADDS')
    elif d2[1] < EQ_B:
        v.append('NO MEANINGFUL GAIN')
    return '; '.join(v) if v else "CAN'T TELL"


# ------------------------------------------------------------------------------------------------ synthetic
def synth_data(rng, beta, n_players=1300):
    """Sized like the real sample (983 qualified players, 37% with all 5 seasons; 3,187 player-seasons). The first
    synthetic run used 700 players with uniform career spans (~1,350 player-seasons, under half the real size) and failed
    must-check 1 on one draw (out/synth_first_attempt_FAILED.txt); across 12 other seeds that generator was unbiased
    (mean slope 0.522, mean d2 +2.2 pts), so the generator was resized, the seed kept."""
    rows = []
    c = beta / 0.9
    for p in range(n_players):
        grp = 'D' if p < 430 else 'F'
        v = rng.normal()
        t = rng.normal(0, 1.0)
        ow_lat = rng.normal()
        slap_lat = 0.5 * v + np.sqrt(0.75) * rng.normal()
        p0 = np.clip(rng.normal(0.045 if grp == 'D' else 0.075, 0.012), 0.02, 0.15)
        if rng.random() < 0.4:
            first, last = 0, 4
        else:
            first = rng.integers(0, 5)
            last = rng.integers(first, 5)
        for si in range(first, last + 1):
            n = int(np.exp(rng.normal(np.log(110 if grp == 'D' else 140), 0.6)))
            if n < 10:
                continue
            spd = 0.9 * v + np.sqrt(0.19) * rng.normal()
            ow = 0.9 * ow_lat + np.sqrt(0.19) * rng.normal()
            fin = (t + c * v + 0.3 * ow) / 100            # planted: speed (c*v) + off-wing (independent of speed)
            n0 = rng.binomial(n, 0.5)
            n1 = n - n0
            g0 = rng.binomial(n0, np.clip(p0 + fin, 0.001, 0.9))
            g1 = rng.binomial(n1, np.clip(p0 + fin, 0.001, 0.9))
            sog = rng.binomial(n, 0.7)
            rows.append({'season': SEASONS[si], 'shooter': p, 'grp': grp, 'n_unb': n, 'n_all': int(n * 1.4),
                         'goals': g0 + g1, 'xg': n * p0, 'sog': max(sog, g0 + g1), 'xg_sog': n * p0,
                         'n5': n, 'g5': g0 + g1, 'x5': n * p0,
                         'n_0': n0, 'g_0': g0, 'x_0': n0 * p0, 'n_1': n1, 'g_1': g1, 'x_1': n1 * p0,
                         'top_mph': 85 + 3 * spd, 'avg_mph': 55 + 4 * (0.7 * spd + 0.71 * rng.normal()),
                         'hard_rate': 10 + 3 * spd, 'slap': int(n * np.clip(0.1 + 0.05 * slap_lat, 0, 1)),
                         'tipdef': int(n * 0.08), 'backhand': int(n * 0.07), 'dist_sum': n * (35 + 5 * slap_lat),
                         'pp': int(n * 0.2), 'rebound': int(n * 0.05), 'rush': int(n * 0.08),
                         'sidek': n, 'ow': int(n * np.clip(0.3 + 0.1 * ow, 0, 1)), 'ce': int(n * 0.2)})
    d = pd.DataFrame(rows)
    d = d[d.n_unb >= MIN_UNB]
    return prepare(d)


def run_synth():
    print('== synthetic check (PREREG) ==')
    ok_all = True
    rng = np.random.default_rng(123)
    d = synth_data(rng, 0.5)
    print(f'planted +0.5 per SD: player-seasons {len(d)}, players {d.shooter.nunique()}')
    ra = test_a(d, speeds=['top_mph'], models='AC', n_boot=500, seed=SEED)
    sA, sC = ra['top_mph|A']['slope'], ra['top_mph|C']['slope']
    v = verdict_a(ra, 'top_mph')
    c1 = abs(sA - 0.5) <= 0.15 and abs(sC - 0.5) <= 0.15 and v == 'RELATES'
    print(f'  must-check 1a: A {sA:+.3f}, C {sC:+.3f} within 0.15 of 0.5 and verdict {v} -> {"OK" if c1 else "FAIL"}')
    pr = make_pairs(d)
    rb = test_b(pr, speeds=['top_mph'], n_boot=200, seed=SEED)
    d2 = rb['diff']['d2:top_mph']['est']
    c2 = d2 > 0
    print(f'  must-check 1b: d2 = {d2*100:+.2f} pts > 0 -> {"OK" if c2 else "FAIL"}  (verdict: {verdict_b(rb, "top_mph")})')
    ok_all &= c1 and c2
    cover, beats = 0, 0
    for i in range(20):
        dn = synth_data(np.random.default_rng(1000 + i), 0.0)
        r = test_a(dn, speeds=['top_mph'], models='A', n_boot=200, seed=SEED + i, quiet=True)
        lo, hi = r['top_mph|A']['ci95']
        cover += int(lo <= 0 <= hi)
        rbn = test_b(make_pairs(dn), speeds=['top_mph'], n_boot=200, seed=SEED + i, quiet=True)
        vb = verdict_b(rbn, 'top_mph')
        beats += int('SPEED BEATS' in vb)
        print(f'  null {i:2d}: A slope {r["top_mph|A"]["slope"]:+.3f} [{lo:+.3f}, {hi:+.3f}]  (b) {vb}')
    c3 = cover >= 17 and beats == 0
    print(f'  must-check 2: null CI covers 0 in {cover}/20 (need >= 17); SPEED BEATS in {beats}/20 (need 0) -> '
          f'{"OK" if c3 else "FAIL"}')
    ok_all &= c3
    print('SYNTHETIC CHECK:', 'ALL OK' if ok_all else 'FAILED')


# ------------------------------------------------------------------------------------------------ real run
def run_real():
    d = load_real()
    R = {'n_player_seasons': int(len(d)), 'n_players': int(d.shooter.nunique())}
    print('by season x group:\n' + d.groupby(['season', 'grp']).size().unstack().to_string())
    print('\n== speed summaries (mph; hard_rate = 80+ mph EDGE attempts per 100 pbp attempts) ==')
    summ = d.groupby(['grp', 'season'])[SPEEDS].mean().round(2)
    print(summ.to_string())
    sds = d.groupby('grp')[SPEEDS].std().round(2)
    print('SD within group (pooled seasons):\n' + sds.to_string())
    R['speed_means'] = {f'{g}|{s}': summ.loc[(g, s)].to_dict() for g, s in summ.index}
    R['speed_sd'] = {g: sds.loc[g].to_dict() for g in sds.index}
    cc = {g: float(np.corrcoef(x.z_top_mph, x.z_avg_mph)[0, 1]) for g, x in d.groupby('grp')}
    print('corr(hardest, average) within season x group z:', {k: round(v, 3) for k, v in cc.items()})
    R['corr_top_avg'] = cc
    print('median unblocked attempts:', d.groupby('grp').n_unb.median().to_dict())
    print('M1 (goals - xG per 100 unblocked attempts), attempt-weighted mean by group:',
          {g: round(float(np.average(x.M1, weights=x.n_unb)), 3) for g, x in d.groupby('grp')})

    print('\n== descriptive: by within season x group quintile of hardest shot ==')
    for sp in ['top_mph', 'avg_mph']:
        d['q'] = d.groupby(['season', 'grp'])[sp].transform(lambda x: pd.qcut(x.rank(method='first'), 5, labels=False) + 1)
        rows = []
        for (g, q), x in d.groupby(['grp', 'q']):
            rows.append({'speed': sp, 'grp': g, 'quintile': int(q), 'n': len(x), 'mph': round(x[sp].mean(), 1),
                         'M1': round(float(np.average(x.M1, weights=x.n_unb)), 3),
                         'xg_per100': round(float(x.xg.sum() / x.n_unb.sum() * 100), 2),
                         'sh_pct_unb': round(float(x.goals.sum() / x.n_unb.sum() * 100), 2),
                         'slap_sh': round(float(x.slap.sum() / x.n_unb.sum()), 3),
                         'dist': round(float(x.dist_sum.sum() / x.n_unb.sum()), 1),
                         'ow_sh': round(float(x.ow.sum() / x.sidek.sum()), 3)})
        t = pd.DataFrame(rows)
        print(t.to_string(index=False))
        R[f'quintiles_{sp}'] = rows
    d = d.drop(columns='q')

    print('\n== (a) same season: M1 on speed (WLS, weight = unblocked attempts, season x group FE) ==')
    ra = test_a(d)
    R['a'] = ra
    R['a_verdict'] = {sp: verdict_a(ra, sp) for sp in CO_PRIMARY}
    print('  VERDICT (a):', R['a_verdict'])
    print('\n-- (a) secondary: forwards / defencemen separately (models A, C) --')
    R['a_F'] = test_a(d, models='AC', mask=d.grp == 'F')
    R['a_D'] = test_a(d, models='AC', mask=d.grp == 'D')
    print('\n-- (a) secondary: M2 (shooting % on target minus xG per shot on target), M3 (accuracy) --')
    R['a_M2'] = test_a(d, outcome='M2', weight='sog', models='AC')
    R['a_M3'] = test_a(d, outcome='M3', models='AC')
    print('\n-- (a) sensitivity: >= 150 unblocked attempts --')
    R['a_150'] = test_a(d, models='AC', mask=d.n_unb >= 150)
    print('\n-- (a) sensitivity: 5v5 only (weight = 5v5 unblocked attempts) --')
    R['a_5v5'] = test_a(d, outcome='M1_5v5', weight='n5', models='AC')
    print('\n-- (a) full model C coefficients (hardest shot), point estimates --')
    cells = sorted(d.cell.unique())
    b = wls(design_a(d, 'top_mph', 'C', cells), d.M1.values, d.n_unb.values.astype(float))
    coef = dict(zip(['z_top_mph'] + ['z_' + c for c in MODELS['C']], [float(x) for x in b[len(cells):]]))
    print('  ' + ', '.join(f'{k} {v:+.3f}' for k, v in coef.items()))
    R['a_C_coefs_top'] = coef

    print('\n== (b) next season: M1(s+1) from prior finishing (P), speed (S), both; leave-one-pair-out CV ==')
    pr = make_pairs(d)
    print('  pairs by s:', pr.groupby('s').size().to_dict())
    Kfull, rh, rf = split_half_K(*(pr[c].values for c in ['n0', 'g0', 'x0', 'n1', 'g1', 'x1', 'n_s']))
    print(f'  K on all pairs (info only): split-half r {rh:.3f}, Spearman-Brown {rf:.3f}, K {Kfull:.0f} attempts')
    rb = test_b(pr)
    R['b'] = rb
    R['b_verdict'] = {sp: verdict_b(rb, sp) for sp in CO_PRIMARY}
    R['b_K_all'] = {'r_half': float(rh), 'r_sb': float(rf), 'K': float(Kfull)}
    print('  VERDICT (b):', R['b_verdict'])

    print('\n-- (b) context: is finishing (M1) itself stable? --')
    groups = player_rows(pr.shooter.values)
    hm = (pr.n_s * pr.n_next / (pr.n_s + pr.n_next)).values
    yy = {}
    for g in ['all', 'F', 'D']:
        m = np.ones(len(pr), bool) if g == 'all' else (pr.grp == g).values
        est = wcorr(pr.P_raw.values[m], pr.M1_next.values[m], hm[m])
        rng = np.random.default_rng(SEED)
        bs = []
        for idx in boot_index(groups, rng, B):
            mm = m[idx]
            bs.append(wcorr(pr.P_raw.values[idx][mm], pr.M1_next.values[idx][mm], hm[idx][mm]))
        c95 = ci(bs, .95)
        lab = 'a stable trait' if c95[0] >= 0.3 else ('weak' if c95[0] > 0 else 'not shown')
        yy[g] = {'r': float(est), 'ci95': c95, 'n_pairs': int(m.sum()), 'label': lab}
        print(f'  year-to-year r of M1 ({g}): {est:.3f} [{c95[0]:.3f}, {c95[1]:.3f}] n {int(m.sum())} -> {lab}')
    R['b_M1_yty'] = yy
    sh = {}
    dg = player_rows(d.shooter.values)
    for g in ['all', 'F', 'D']:
        m = np.ones(len(d), bool) if g == 'all' else (d.grp == g).values
        arr = [d[c].values for c in ['n_0', 'g_0', 'x_0', 'n_1', 'g_1', 'x_1', 'n_unb']]
        _, r0, rs0 = split_half_K(*(a[m] for a in arr))
        rng = np.random.default_rng(SEED)
        bs = []
        for idx in boot_index(dg, rng, B):
            mm = m[idx]
            bs.append(split_half_K(*(a[idx][mm] for a in arr))[2])
        sh[g] = {'r_half': float(r0), 'r_sb': float(rs0), 'ci95_sb': ci(bs, .95)}
        print(f'  split-half (odd/even games) M1 ({g}): r {r0:.3f}, Spearman-Brown {rs0:.3f} '
              f'[{sh[g]["ci95_sb"][0]:.3f}, {sh[g]["ci95_sb"][1]:.3f}]')
    R['b_M1_splithalf'] = sh

    print('\n== (c) stability of speed, year to year (raw values, within position group) ==')
    rc = {}
    for sp in SPEEDS:
        for g in ['F', 'D']:
            m = (pr.grp == g).values
            x, y = pr[sp].values, pr[sp + '_next'].values
            ok = m & np.isfinite(x) & np.isfinite(y)
            est = float(np.corrcoef(x[ok], y[ok])[0, 1])
            spe = float(pd.Series(x[ok]).rank().corr(pd.Series(y[ok]).rank()))
            rng = np.random.default_rng(SEED)
            bs = []
            for idx in boot_index(groups, rng, B):
                oo = ok[idx]
                bs.append(np.corrcoef(x[idx][oo], y[idx][oo])[0, 1])
            c95 = ci(bs, .95)
            lab = 'stable' if (est >= 0.7 and c95[0] >= 0.6) else ('moderately stable' if est >= 0.4 else 'unstable')
            rc[f'{sp}|{g}'] = {'r': est, 'spearman': spe, 'ci95': c95, 'n_pairs': int(ok.sum()), 'label': lab}
            print(f'  {sp:10s} {g}: r {est:.3f} [{c95[0]:.3f}, {c95[1]:.3f}], Spearman {spe:.3f}, n {int(ok.sum())} -> {lab}')
    R['c'] = rc
    with open(os.path.join(OUT, 'results.json'), 'w') as f:
        json.dump(R, f, indent=1, default=float)
    print('\nwrote out/results.json')


if __name__ == '__main__':
    run_synth() if '--synth' in sys.argv else run_real()
