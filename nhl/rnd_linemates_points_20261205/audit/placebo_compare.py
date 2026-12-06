import numpy as np, pandas as pd
Z = '/tmp/audit_scratch/'
real = pd.read_csv(Z + 'audit_test_rows.csv')
TEST = [2023, 2024, 2025]


def rm(h, c):
    e = (h[c] - h['act_points']).values
    w = h['gp'].values
    return np.sqrt((w * e ** 2).sum() / w.sum())


def boot(h, a, b, reps=2000, seed=7):
    rng = np.random.default_rng(seed)
    u, inv = np.unique(h['player_id'].values, return_inverse=True)
    w = h['gp'].values.astype(float)
    ea, eb = (h[a] - h['act_points']).values, (h[b] - h['act_points']).values
    per = np.vstack([np.bincount(inv, w * ea ** 2), np.bincount(inv, w * eb ** 2), np.bincount(inv, w)])
    f = lambda s: np.sqrt(s[0] / s[2]) / np.sqrt(s[1] / s[2]) - 1
    bs = [f(per[:, rng.integers(0, len(u), len(u))].sum(axis=1)) for _ in range(reps)]
    return f(per.sum(axis=1)), *np.percentile(bs, [2.5, 97.5])


for mode in ('const', 'shuffle', 'team'):
    p = pd.read_csv(Z + f'audit_test_rows{mode}.csv')
    h = real.merge(p[['y', 'player_id', 'L2', 'L3', 'L2_0']], on=['y', 'player_id'], suffixes=('', '_p'))
    for g, hh in (('All', h), ('F', h[h.grp == 'F']), ('D', h[h.grp == 'D'])):
        for c in ('L2', 'L3'):
            r, lo, hi = boot(hh, c, c + '_p')
            ps = ' / '.join(f"{100 * (rm(hh[hh.y == y], c) / rm(hh[hh.y == y], c + '_p') - 1):+.1f}" for y in TEST)
            print(f'{g:3s} real-q {c} vs {mode}-q {c}: {100 * r:+.2f}% [{100 * lo:+.2f}, {100 * hi:+.2f}] ({ps})')
