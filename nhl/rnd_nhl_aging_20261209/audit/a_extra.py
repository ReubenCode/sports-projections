"""AUDIT extras: (1) era trend with finer splits + bootstrap diff, (2) synthetic checks of IMP/S bias under performance-independent
dropout, (3) card table (Tier B forwards, S and IMP), (4) flatness of xG-share curve."""
import sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0]]
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from a_analyze import tbl, pairs, curve, pk, run  # noqa

# ---------- (3) card table + (4) flatness
print('\n=== CARD TABLE: Tier B (all situations, 2010-26) forwards, % of peak by age (S / IMP)')
for key in ('B_pts60', 'B_toi'):
    r = run(key, 'F')
    lo = r['S']['lo']
    print(key, 'ages', lo, '..', r['S']['hi'] + 1)
    for a in range(20, 37):
        i = a - lo
        print(f"  {a}: S {r['S']['curve'][i]:.1f}  IMP {r['IMP']['curve'][i]:.1f}")
r = run('A_xgs', 'F')
print('xG share F S curve', dict(zip(range(r['S']['lo'], r['S']['hi'] + 2), r['S']['curve'].round(2))))
print('xG share F IMP curve', dict(zip(range(r['IMP']['lo'], r['IMP']['hi'] + 2), r['IMP']['curve'].round(2))))
print('A_pts60 F step S', r and '')
for key in ('A_pts60', 'B_pts60'):
    r = run(key, 'F')
    print(key, 'F smoothed %/yr S', {f'{a}>{a+1}': round(100 * (np.exp(v) - 1), 1) for a, v in zip(range(r['S']['lo'], r['S']['hi'] + 1), r['S']['step'])})
    print(key, 'F smoothed %/yr IMP', {f'{a}>{a+1}': round(100 * (np.exp(v) - 1), 1) for a, v in zip(range(r['IMP']['lo'], r['IMP']['hi'] + 1), r['IMP']['step'])})


# ---------- (1) era trend, Tier B forwards points/60 and TOI
def era_curve(key, grp, e0, e1, rng=None, B=0, rpct=10):
    t, qmin = tbl(key)
    t = t[t.grp == grp]
    s, ph, R = pairs(t, qmin, 2025, rpct)
    full = run(key, grp)
    lo, hi = full['S']['lo'], full['S']['hi']
    out = {}
    for w in ('S', 'IMP'):
        d = s if w == 'S' else pd.concat([s, ph.drop(columns=['q'], errors='ignore')])
        d = d[d.age.between(lo, hi) & d.season.between(e0, e1)]
        age, v1, v2, h = (d[c].to_numpy() for c in ('age', 'val1', 'val2', 'h'))
        n = np.bincount(age.astype(int) - lo, minlength=hi - lo + 1)
        _, ds, C = curve(age.astype(int), v1, v2, h, lo, hi, 'ratio')
        # fill thin transitions (<15 pairs of that kind) with the full-sample step
        fs = full[w]['step']
        ds2 = np.where(n >= 15, ds, fs)
        C = np.r_[0, np.cumsum(ds2)]
        p = pk(C, lo, 'ratio')
        res = dict(peak=p[0], d5=p[1], n=int(len(d)))
        if B:
            rg = np.random.default_rng(11)
            pids, inv = np.unique(d.pid.to_numpy(), return_inverse=True)
            P = []
            for _ in range(B):
                c = np.bincount(rg.integers(0, len(pids), len(pids)), minlength=len(pids))[inv].astype(float)
                m = c > 0
                a2 = age[m].astype(int)
                _, dsb, _ = curve(a2, v1[m], v2[m], h[m] * c[m], lo, hi, 'ratio')
                nb = np.bincount(a2 - lo, minlength=hi - lo + 1)
                Cb = np.r_[0, np.cumsum(np.where(nb >= 15, dsb, fs))]
                P.append(pk(Cb, lo, 'ratio'))
            P = np.array(P)
            res['peak_ci'] = np.percentile(P[:, 0], [2.5, 97.5]).tolist()
            res['d5_ci'] = np.percentile(P[:, 1], [2.5, 97.5]).tolist()
            res['P'] = P
        out[w] = res
    return out


print('\n=== ERA SPLITS (Tier B first-season ranges), forwards')
for key in ('B_pts60', 'B_toi'):
    for (a, b) in [(2010, 2016), (2017, 2024), (2010, 2013), (2014, 2017), (2018, 2021), (2022, 2024), (2010, 2012), (2013, 2015), (2016, 2018), (2019, 2021), (2022, 2024)]:
        e = era_curve(key, 'F', a, b)
        print(key, f'{a}-{b}', 'S peak', e['S']['peak'], 'd5', e['S']['d5'], '| IMP peak', e['IMP']['peak'], 'd5', e['IMP']['d5'], 'n', e['S']['n'])
print('\nBootstrap two-era (B=300): forwards B_pts60')
e1 = era_curve('B_pts60', 'F', 2010, 2016, B=300)
e2 = era_curve('B_pts60', 'F', 2017, 2024, B=300)
for w in ('S', 'IMP'):
    print(w, 'era1', e1[w]['peak'], e1[w]['peak_ci'], e1[w]['d5'], e1[w]['d5_ci'], '| era2', e2[w]['peak'], e2[w]['peak_ci'], e2[w]['d5'], e2[w]['d5_ci'])
    n = min(len(e1[w]['P']), len(e2[w]['P']))
    df = e2[w]['P'][:n] - e1[w]['P'][:n]
    print('   peak diff (era2-era1) CI', np.percentile(df[:, 0], [2.5, 97.5]), 'd5 diff CI', np.percentile(df[:, 1], [2.5, 97.5]))
print('Same split with 5v5 Tier A: not testable (only 4+4 pairs; their result also unclear).')
print('Tier B TOI two-era', era_curve('B_toi', 'F', 2010, 2016)['S'], era_curve('B_toi', 'F', 2017, 2024)['S'])
# era on points_per_60 with age composition: share of forward pair weight at ages >=30 by era
t, qmin = tbl('B_pts60')
t = t[t.grp == 'F']
s, ph, R = pairs(t, qmin, 2025)
s['era'] = np.where(s.season <= 2016, 'e1', 'e2')
print('mean age of pairs by era', s.groupby('era').age.mean().round(2).to_dict(), 'share age>=31', s.assign(o=s.age >= 31).groupby('era').o.mean().round(3).to_dict())
q = t[t.q]
print('qualified seasons per year (F):', q.groupby('season').size().to_dict())
print('mean qualified age by season (F):', q.groupby('season').age.mean().round(2).to_dict())
