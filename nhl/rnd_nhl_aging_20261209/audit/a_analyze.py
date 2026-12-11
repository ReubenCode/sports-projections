#!/usr/bin/env python3
"""AUDIT analysis (independent of analyze.py): delta-method aging curves S and IMP from primary data rebuilt in a_build/a_fetch.
Usage: a_analyze.py [B]   -> prints peak / decline ages (+ bootstrap CIs if B>0) and curves; writes out/a_curves.csv"""
import os
import sys
import numpy as np, pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = SCRATCH
OUT = 'nhl/rnd_nhl_aging_20261209/audit/out'
B = int(sys.argv[1]) if len(sys.argv) > 1 else 0

api = pd.read_pickle(f'{SCR}/aud_api.pkl')
bd = pd.to_datetime(api['birth'])
ref = pd.to_datetime((api.season + 1).astype(str) + '-02-01')
api['age'] = ref.dt.year - bd.dt.year - ((ref.dt.month < bd.dt.month) | ((ref.dt.month == bd.dt.month) & (ref.dt.day < bd.dt.day))).astype(int)
api['grp'] = np.where(api.pos == 'D', 'D', 'F')
print('api rows', len(api), 'missing birth', int(api.birth.isna().sum()))
api = api[api.birth.notna()]

A = pd.read_pickle(f'{SCR}/aud_tierA.pkl').merge(api[['season', 'pid', 'age', 'grp']], on=['season', 'pid'], how='left')
print('tierA rows', len(A), 'no age', int(A.age.isna().sum()))
A = A[A.age.notna()].copy()


def rel(d, num, den):
    lg = d.groupby(['season', 'grp'])[[num, den]].sum()
    lg = lg[num] / lg[den]
    return (d[num] / d[den]) / d.set_index(['season', 'grp']).index.map(lg).to_numpy()


def tbl(key):
    if key[0] == 'A':
        d = A.copy()
        d['pts'] = d.g + d.a1 + d.a2
        if key == 'A_xgs':
            d['val'] = 100 * d.xf / (d.xf + d.xa)
            d['expo'], d['q'], qmin = d.toi5, d.toi5 >= 250, 250
        elif key == 'A_toi':
            d['val'] = rel(d, 'toi_all', 'gp')
            d['expo'], d['q'], qmin = d.gp.astype(float), d.gp >= 20, 20
        else:
            num = {'A_pts60': 'pts', 'A_sh60': 's', 'A_g60': 'g'}[key]
            d['val'] = rel(d, num, 'toi5')
            d['expo'], d['q'], qmin = d.toi5, d.toi5 >= 250, 250
    else:
        d = api.copy()
        d['toi'] = d.gp * d.toipg
        if key == 'B_toi':
            d['val'] = rel(d, 'toi', 'gp')
            d['expo'], d['q'], qmin = d.gp.astype(float), d.gp >= 20, 20
        else:
            d = d[d.toi > 0].copy()
            num = {'B_pts60': 'pts', 'B_g60': 'g', 'B_sh60': 'sh'}[key]
            d['val'] = rel(d, num, 'toi')
            d['expo'], d['q'], qmin = d.toi, (d.gp >= 20) & (d.toi >= 250), 250
    return d[['pid', 'season', 'age', 'grp', 'val', 'expo', 'q']], qmin


def pairs(t, qmin, last, rpct=10):
    q = t[t.q]
    n = q[['pid', 'season', 'val', 'expo']].copy()
    n['season'] -= 1
    s = q.merge(n, on=['pid', 'season'], suffixes=('1', '2'))
    s['h'] = 2 / (1 / s.expo1 + 1 / s.expo2)
    R = np.percentile(q.val, rpct)
    have = set(zip(s.pid, s.season))
    mask = [(p, y) not in have and y + 1 <= last for p, y in zip(q.pid, q.season)]
    ph = q[mask].copy()
    ph = ph.rename(columns={'val': 'val1', 'expo': 'expo1'})
    ph['val2'] = np.minimum(ph.val1, R)
    ph['h'] = 2 / (1 / ph.expo1 + 1 / qmin)
    return s, ph, R


def curve(age, v1, v2, h, lo, hi, kind):
    nA = hi - lo + 1
    ai = age - lo
    H = np.bincount(ai, h, nA)
    if kind == 'ratio':
        d = np.log(np.bincount(ai, h * v2, nA) / np.bincount(ai, h * v1, nA))
    else:
        d = np.bincount(ai, h * (v2 - v1), nA) / H
    ds = np.array([(H[max(0, i - 1):i + 2] * d[max(0, i - 1):i + 2]).sum() / H[max(0, i - 1):i + 2].sum() for i in range(nA)])
    C = np.r_[0, np.cumsum(ds)]
    return d, ds, C


def pk(C, lo, kind):
    k = int(np.argmax(C))
    ages = lo + np.arange(len(C))
    t5, t10 = (np.log(.95), np.log(.9)) if kind == 'ratio' else (-1, -2)
    out = []
    for th in (t5, t10):
        i = np.where((np.arange(len(C)) > k) & (C - C[k] <= th + 1e-12))[0]
        out.append(int(ages[i[0]]) if len(i) else int(ages[-1] + 1))
    return int(ages[k]), out[0], out[1]


def run(key, grp, B=0, last=2025, rpct=10, smooth_seed=1):
    t, qmin = tbl(key)
    t = t[t.grp == grp]
    kind = 'share' if key == 'A_xgs' else 'ratio'
    s, ph, R = pairs(t, qmin, last, rpct)
    n = s.groupby('age').size().reindex(range(19, 38), fill_value=0)
    ok = n >= 30
    lo = hi = 24
    while lo - 1 >= 19 and ok[lo - 1]:
        lo -= 1
    while hi + 1 <= 37 and ok[hi + 1]:
        hi += 1
    s = s[s.age.between(lo, hi)]
    ph = ph[ph.age.between(lo, hi)]
    res = {}
    cols = ['age', 'val1', 'val2', 'h']
    D = {'S': s[cols + ['pid']], 'IMP': pd.concat([s[cols + ['pid']], ph[cols + ['pid']]])}
    for w, d in D.items():
        age, v1, v2, h = (d[c].to_numpy() for c in cols)
        _, ds, C = curve(age.astype(int), v1, v2, h, lo, hi, kind)
        p = pk(C, lo, kind)
        cur = 100 * np.exp(C - C.max()) if kind == 'ratio' else C - C.max()
        r = dict(peak=p[0], d5=p[1], d10=p[2], lo=lo, hi=hi, curve=cur, step=ds, npairs=len(s), nph=len(ph) if w == 'IMP' else 0)
        if B:
            rng = np.random.default_rng(7)
            pids, inv = np.unique(d.pid.to_numpy(), return_inverse=True)
            P = []
            for _ in range(B):
                c = np.bincount(rng.integers(0, len(pids), len(pids)), minlength=len(pids))[inv].astype(float)
                m = c > 0
                _, _, Cb = curve(age[m].astype(int), v1[m], v2[m], h[m] * c[m], lo, hi, kind)
                P.append(pk(Cb, lo, kind))
            P = np.array(P)
            r['peak_ci'] = np.percentile(P[:, 0], [2.5, 97.5])
            r['d5_ci'] = np.percentile(P[:, 1], [2.5, 97.5])
        res[w] = r
    return res


if __name__ == '__main__':
    rows = []
    keys = ['A_pts60', 'A_xgs', 'A_toi', 'B_pts60', 'B_toi'] + (['A_sh60', 'A_g60', 'B_g60', 'B_sh60'] if '--all' in sys.argv else [])
    for key in keys:
        for grp in ('F', 'D'):
            r = run(key, grp, B)
            for w in ('S', 'IMP'):
                x = r[w]
                ci = f" peakCI {x['peak_ci'].round(0).tolist()} d5CI {x['d5_ci'].round(0).tolist()}" if B else ''
                print(f"{key:8s} {grp} {w:3s} peak {x['peak']} d5 {x['d5']} d10 {x['d10']} range {x['lo']}-{x['hi']+1} pairs {x['npairs']} ph {x['nph']}{ci}", flush=True)
                for a, c in zip(range(x['lo'], x['hi'] + 2), x['curve']):
                    rows.append((key, grp, w, a, round(float(c), 2)))
    pd.DataFrame(rows, columns=['metric', 'grp', 'method', 'age', 'value']).to_csv(f'{OUT}/a_curves.csv', index=False)
