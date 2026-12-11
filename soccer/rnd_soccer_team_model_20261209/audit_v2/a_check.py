import sys
import numpy as np
from scipy.optimize import check_grad
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import a_models as A
rng = np.random.default_rng(3)
n = 8; m = 200
hi = rng.integers(0, n, m); ai = (hi + rng.integers(1, n, m)) % n
x = rng.poisson(1.5, m).astype(float); y = rng.poisson(1.2, m).astype(float); w = rng.uniform(.3, 1, m)
pa = rng.normal(0, .1, n); pd_ = rng.normal(0, .1, n)
for level in (False, True):
    p = np.concatenate([rng.normal(0, .2, 2 * n), [0.3, 0.1 if level else 0], [-0.08]])
    f = lambda q: A.nll(q, n, hi, ai, x, y, w, pa, pd_, 0.16, level, 4.0, True)[0]
    g = lambda q: A.nll(q, n, hi, ai, x, y, w, pa, pd_, 0.16, level, 4.0, True)[1]
    num = np.array([(f(p + e) - f(p - e)) / 2e-6 for e in np.eye(len(p)) * 1e-6])
    ana = g(p)
    if not level: num[2 * n + 1] = ana[2 * n + 1] = 0
    print("level", level, "max abs grad diff", np.abs(num - ana).max())
