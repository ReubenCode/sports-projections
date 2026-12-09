"""AUDIT synthetic: does the S-to-IMP bracket hold when dropout is NOT value-driven (injury / sent down / random retirement)?
Own simulator (not the study's). Truth: log-talent curve rises 5%/yr to a plateau 25-27, -2%/yr to 30, -6%/yr after."""
import sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0]]
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from a_analyze import pairs, curve, pk  # noqa

AGES = np.arange(15, 45)
tl = np.zeros(len(AGES))
for i, a in enumerate(AGES):
    if a < 25:
        tl[i] = -0.05 * (25 - a)
    elif a <= 27:
        tl[i] = 0
    elif a <= 30:
        tl[i] = -0.02 * (a - 27)
    else:
        tl[i] = -0.06 - 0.06 * (a - 30)
TRUE = lambda a: tl[a - 15]


def sim(scheme, N=5000, seed=1):
    rg = np.random.default_rng(seed)
    rows = []
    base = 2.0  # pts/60
    for p in range(N):
        a0 = int(rg.integers(18, 25))
        y0 = int(rg.integers(2000, 2016))
        u = rg.normal(0, 0.2)
        a, y = a0, y0
        while y <= 2025 and a < 42:
            m = float(np.clip(rg.normal(900, 250), 100, 1500))
            if scheme == 'PI' and rg.random() < 0.10:       # injured / sent down: short season, career goes on
                m = float(rg.uniform(40, 240))
            lam = base * m / 60 * np.exp(u + TRUE(a))
            ev = rg.poisson(lam)
            val = (ev / (m / 60)) / base
            rows.append((p, y, a, val, m, m >= 250))
            if scheme == 'PI':
                if a >= 31 and rg.random() < 0.07 * (a - 30):   # retirement hazard rises with age, independent of talent
                    break
            else:                                              # VD: bad observed season mostly ends career + age hazard
                if val < 0.75 * np.exp(0.0) * 0.85 and rg.random() < 0.7:
                    break
                if a >= 31 and rg.random() < 0.06 * (a - 30):
                    break
            a += 1
            y += 1
    return pd.DataFrame(rows, columns=['pid', 'season', 'age', 'val', 'expo', 'q'])


def analyze(t, last=2025, lo=19, hi=37):
    s, ph, R = pairs(t, 250, last)
    ok = s.groupby('age').size().reindex(range(19, 38), fill_value=0) >= 30
    l = h = 24
    while l - 1 >= 19 and ok[l - 1]: l -= 1
    while h + 1 <= 37 and ok[h + 1]: h += 1
    s = s[s.age.between(l, h)]
    ph = ph[ph.age.between(l, h)]
    out = {}
    for w, d in (('S', s), ('IMP', pd.concat([s, ph]))):
        _, ds, C = curve(d.age.to_numpy().astype(int), d.val1.to_numpy(), d.val2.to_numpy(), d.h.to_numpy(), l, h, 'ratio')
        out[w] = (l, np.exp(C - C.max()) * 100, pk(C, l, 'ratio'))
    return out, l, h


tr = 100 * np.exp(tl - tl.max())
print('TRUE peak 25-27 plateau; 5%-below age', int(AGES[(tl - tl.max() <= np.log(.95)) & (AGES > 27)][0]), '10%-below', int(AGES[(tl - tl.max() <= np.log(.9)) & (AGES > 27)][0]))
for scheme in ('PI', 'VD'):
    t = sim(scheme)
    out, l, h = analyze(t)
    print(f'\n--- scheme {scheme}: seasons {len(t)}, qualified {int(t.q.sum())}, range {l}-{h+1}')
    for w in ('S', 'IMP'):
        l0, c, p = out[w]
        print(f'  {w:3s} peak {p[0]} d5 {p[1]} d10 {p[2]}')
    print('  age: true(% of true peak) / S / IMP (each % of own peak)')
    for a in range(20, 37):
        i = a - l
        tv = 100 * np.exp(TRUE(a) - tl.max())
        print(f'   {a}: {tv:5.1f} / {out["S"][1][i]:5.1f} / {out["IMP"][1][i]:5.1f}')
    # true curve for the peak window of simulated survivors
