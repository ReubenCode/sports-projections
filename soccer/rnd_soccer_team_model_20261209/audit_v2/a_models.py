"""Auditor's own implementation of soccer team models (a) v1 DC, (b) +level, (c) +kappa shrink. Written from PREREG.md.
Independent gradient (checked numerically in a_check.py). Walk-forward weekly refit."""
import math
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

WIN = 1095
G = 11


def nll(p, n, hi, ai, x, y, w, pa, pd_, s2, level, kappa, tau):
    att, de = p[:n], p[n:2 * n]
    c_h, c_a, rho = p[2 * n], p[2 * n + 1], p[2 * n + 2]
    if not level:
        c_a = 0.0
    if not tau:
        rho = 0.0
    eta_h = att[hi] + de[ai] + c_h
    eta_a = att[ai] + de[hi] + c_a
    lam, mu = np.exp(eta_h), np.exp(eta_a)
    ll = x * eta_h - lam + y * eta_a - mu
    # DC tau multipliers (log) and derivatives wrt lam, mu, rho
    t = np.ones_like(lam)
    dtl = np.zeros_like(lam); dtm = np.zeros_like(lam); dtr = np.zeros_like(lam)
    m = (x == 0) & (y == 0)
    t[m] = 1 - lam[m] * mu[m] * rho; dtl[m] = -mu[m] * rho; dtm[m] = -lam[m] * rho; dtr[m] = -lam[m] * mu[m]
    m = (x == 0) & (y == 1)
    t[m] = 1 + lam[m] * rho; dtl[m] = rho; dtr[m] = lam[m]
    m = (x == 1) & (y == 0)
    t[m] = 1 + mu[m] * rho; dtm[m] = rho; dtr[m] = mu[m]
    m = (x == 1) & (y == 1)
    t[m] = 1 - rho; dtr[m] = -1.0
    t = np.maximum(t, 1e-10)
    if tau:
        ll = ll + np.log(t)
    gl = x - lam + (lam * dtl / t if tau else 0)   # d ll / d eta_h
    gm = y - mu + (mu * dtm / t if tau else 0)
    gr = float(np.sum(w * dtr / t)) if tau else 0.0
    f = -np.sum(w * ll)
    ga = -(np.bincount(hi, w * gl, n) + np.bincount(ai, w * gm, n))
    gd = -(np.bincount(ai, w * gl, n) + np.bincount(hi, w * gm, n))
    gch = -np.sum(w * gl)
    gca = -np.sum(w * gm) if level else 0.0
    u, v = att - pa, de - pd_
    k = 1.0 / (2 * s2)
    if level:
        f += k * np.sum((u - v) ** 2 / 2 + kappa * (u + v) ** 2 / 2)
        ga = ga + k * ((u - v) + kappa * (u + v))
        gd = gd + k * (-(u - v) + kappa * (u + v))
        f += att.sum() ** 2 + de.sum() ** 2
        ga = ga + 2 * att.sum(); gd = gd + 2 * de.sum()
    else:
        f += k * np.sum(u ** 2 + v ** 2)
        ga = ga + 2 * k * u; gd = gd + 2 * k * v
        f += att.sum() ** 2
        ga = ga + 2 * att.sum()
    return f, np.concatenate([ga, gd, [gch, gca, -gr]])


def fit(hi, ai, x, y, w, n, pa, pd_, sigma, level, kappa, x0=None):
    if x0 is None:
        if level:
            st = [math.log(max(np.average(x, weights=w), .05)), math.log(max(np.average(y, weights=w), .05))]
        else:
            st = [0.25, 0.0]
        x0 = np.concatenate([pa, pd_, st, [-0.05]])
    bnds = [(-4, 4)] * (2 * n) + [(-3, 3) if level else (-1, 1.5), (-3, 3) if level else (0, 0), (-0.2, 0.2)]
    r = minimize(nll, x0, jac=True, method="L-BFGS-B", bounds=bnds,
                 args=(n, hi, ai, x, y, w, pa, pd_, 2 * sigma * sigma / 2, level, kappa, True),
                 options={"maxiter": 500, "ftol": 1e-10, "gtol": 1e-6})
    return r.x


def grid(lam, mu, rho, tot=None):
    k = np.arange(G)
    lf = gammaln(k + 1)
    px = np.exp(k[None] * np.log(lam[:, None]) - lam[:, None] - lf)
    py = np.exp(k[None] * np.log(mu[:, None]) - mu[:, None] - lf)
    J = px[:, :, None] * py[:, None, :]
    J[:, 0, 0] *= 1 - lam * mu * rho
    J[:, 0, 1] *= 1 + lam * rho
    J[:, 1, 0] *= 1 + mu * rho
    J[:, 1, 1] *= 1 - rho
    J = np.maximum(J, 0)
    J /= J.sum((1, 2), keepdims=True)
    i, j = np.meshgrid(k, k, indexing="ij")
    out = dict(pH=(J * (i > j)).sum((1, 2)), pD=(J * (i == j)).sum((1, 2)), pA=(J * (i < j)).sum((1, 2)),
               p3=(J * (i + j >= 3)).sum((1, 2)), eh=(J * i).sum((1, 2)), ea=(J * j).sum((1, 2)))
    if tot is not None:
        tt = np.minimum(tot, 2 * G - 2).astype(int)
        out["tll"] = -np.log(np.maximum(np.array([(J[r] * ((i + j) == tt[r])).sum() for r in range(len(tt))]), 1e-15))
    return out
