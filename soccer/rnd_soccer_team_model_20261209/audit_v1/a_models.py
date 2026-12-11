"""Audit: independent implementation of baseline / Elo / Dixon-Coles walk-forward (written from PREREG.md only)."""
import math
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import poisson

WIN = 1095


def monday(d):
    return (d - pd.to_timedelta(d.dt.weekday, unit="D")).dt.normalize()


class Lg:
    def __init__(self, df):
        df = df.sort_values(["date", "home"], kind="stable").reset_index(drop=True)
        self.df = df
        self.teams = sorted(set(df.home) | set(df.away))
        ix = {t: i for i, t in enumerate(self.teams)}
        self.h = df.home.map(ix).to_numpy()
        self.a = df.away.map(ix).to_numpy()
        self.hg = df.hg.to_numpy(int)
        self.ag = df.ag.to_numpy(int)
        self.hxg = df.hxg.to_numpy(float)
        self.axg = df.axg.to_numpy(float)
        self.date = df.date.to_numpy("datetime64[D]")
        self.wk = monday(df.date).to_numpy("datetime64[D]")
        self.season = df.season.to_numpy()
        self.seasons = sorted(set(self.season))
        self.mem = {s: set(self.h[self.season == s]) | set(self.a[self.season == s]) for s in self.seasons}
        self.out = np.where(self.hg > self.ag, 0, np.where(self.hg == self.ag, 1, 2))

    def prev(self, s):
        i = self.seasons.index(s)
        return self.seasons[i - 1] if i else None


# ----------------------------------------------------------- Elo
def ologit_fit(d, o):
    d = d / 100.0

    def nll(p):
        b, c1, g = p
        c2 = c1 + math.exp(g)
        pa = expit(c1 - b * d)
        pad = expit(c2 - b * d)
        pr = np.where(o == 2, pa, np.where(o == 1, pad - pa, 1 - pad))
        return -np.log(np.clip(pr, 1e-12, None)).sum()
    return minimize(nll, [0.5, -1.0, 0.0], method="BFGS").x


def ologit_pred(p, d):
    b, c1, g = p
    d = d / 100.0
    pa = expit(c1 - b * d)
    pad = expit(c1 + math.exp(g) - b * d)
    return np.c_[1 - pad, pad - pa, pa]


def elo(L, K, HFA, r, o_from):
    n = len(L.teams)
    R = np.full(n, 1500.0)
    N = len(L.df)
    dpre = np.full(N, np.nan)
    P = np.full((N, 3), np.nan)
    cur = None
    par = None
    oi = L.seasons.index(o_from)
    for wk in np.unique(L.wk):
        idx = np.where(L.wk == wk)[0]
        s = L.season[idx[0]]
        if s != cur:
            cur = s
            pv = L.prev(s)
            if pv is not None:
                prevm = sorted(L.mem[pv])
                mu = R[prevm].mean()
                R[prevm] = mu + (1 - r) * (R[prevm] - mu)
                left = sorted(L.mem[pv] - L.mem[s])
                new = sorted(L.mem[s] - L.mem[pv])
                val = R[left].mean() if left else np.sort(R[prevm])[:3].mean()
                for t in new:
                    R[t] = val
            if L.seasons.index(s) > oi:
                m = (L.date < wk) & ~np.isnan(dpre) & np.isin(L.season, L.seasons[oi:])
                par = ologit_fit(dpre[m], L.out[m])
        dpre[idx] = R[L.h[idx]] + HFA - R[L.a[idx]]
        if par is not None:
            P[idx] = ologit_pred(par, dpre[idx])
        for i in idx:
            e = 1 / (1 + 10 ** (-(R[L.h[i]] + HFA - R[L.a[i]]) / 400))
            sc = 1.0 if L.hg[i] > L.ag[i] else 0.5 if L.hg[i] == L.ag[i] else 0.0
            m_ = abs(L.hg[i] - L.ag[i])
            g = 1.0 if m_ <= 1 else 1.5 if m_ == 2 else (11 + m_) / 8
            dl = K * g * (sc - e)
            R[L.h[i]] += dl
            R[L.a[i]] -= dl
    return P


# ----------------------------------------------------------- Dixon-Coles
def tau_terms(x, y, lam, mu, rho):
    t = np.ones_like(lam)
    t = np.where((x == 0) & (y == 0), 1 - lam * mu * rho, t)
    t = np.where((x == 0) & (y == 1), 1 + lam * rho, t)
    t = np.where((x == 1) & (y == 0), 1 + mu * rho, t)
    t = np.where((x == 1) & (y == 1), 1 - rho, t)
    return np.maximum(t, 1e-10)


def objective(p, n, hi, ai, x, y, w, pa, pd_, sig, tau):
    att, de, gam = p[:n], p[n:2 * n], p[2 * n]
    rho = p[2 * n + 1] if tau else 0.0
    ll_ = att[hi] + de[ai] + gam
    lm_ = att[ai] + de[hi]
    lam, mu = np.exp(ll_), np.exp(lm_)
    f = -(w * (x * ll_ - lam + y * lm_ - mu)).sum()
    gl = w * (x - lam)
    gm = w * (y - mu)
    gr = 0.0
    if tau:
        t = tau_terms(x, y, lam, mu, rho)
        f -= (w * np.log(t)).sum()
        # d tau / d loglam, d tau / d logmu, d tau / d rho
        dl = np.where((x == 0) & (y == 0), -lam * mu * rho, np.where((x == 0) & (y == 1), lam * rho, 0.0))
        dm = np.where((x == 0) & (y == 0), -lam * mu * rho, np.where((x == 1) & (y == 0), mu * rho, 0.0))
        dr = np.where((x == 0) & (y == 0), -lam * mu, np.where((x == 0) & (y == 1), lam,
                      np.where((x == 1) & (y == 0), mu, np.where((x == 1) & (y == 1), -1.0, 0.0))))
        gl = gl + w * dl / t
        gm = gm + w * dm / t
        gr = (w * dr / t).sum()
    ga = -(np.bincount(hi, gl, n) + np.bincount(ai, gm, n))
    gd = -(np.bincount(ai, gl, n) + np.bincount(hi, gm, n))
    gg = -gl.sum()
    k = 1 / (2 * sig * sig)
    f += k * (((att - pa) ** 2).sum() + ((de - pd_) ** 2).sum()) + att.sum() ** 2
    ga = ga + 2 * k * (att - pa) + 2 * att.sum()
    gd = gd + 2 * k * (de - pd_)
    return f, np.concatenate([ga, gd, [gg], [-gr] if tau else [0.0]])


def fit(n, hi, ai, x, y, w, pa, pd_, sig, tau):
    x0 = np.concatenate([pa, pd_, [0.25], [-0.05 if tau else 0.0]])
    b = [(-4, 4)] * (2 * n) + [(-1, 1.5), (-0.2, 0.2) if tau else (0, 0)]
    return minimize(objective, x0, jac=True, method="L-BFGS-B", bounds=b, args=(n, hi, ai, x, y, w, pa, pd_, sig, tau),
                    options={"maxiter": 1000, "ftol": 1e-12, "gtol": 1e-7}).x


KK = np.arange(11)


def grid(lam, mu, rho):
    px = poisson.pmf(KK[None, :], lam[:, None])
    py = poisson.pmf(KK[None, :], mu[:, None])
    J = px[:, :, None] * py[:, None, :]
    J[:, 0, 0] *= 1 - lam * mu * rho
    J[:, 0, 1] *= 1 + lam * rho
    J[:, 1, 0] *= 1 + mu * rho
    J[:, 1, 1] *= 1 - rho
    J /= J.sum((1, 2), keepdims=True)
    I, Jj = np.meshgrid(KK, KK, indexing="ij")
    return (np.c_[(J * (I > Jj)).sum((1, 2)), (J * (I == Jj)).sum((1, 2)), (J * (I < Jj)).sum((1, 2))],
            (J * ((I + Jj) >= 3)).sum((1, 2)), (J * I).sum((1, 2)), (J * Jj).sum((1, 2)))


def dc_walk(L, hl, sig, mask, use_xg=False, centre=False):
    N = len(L.df)
    P = np.full((N, 3), np.nan)
    O3 = np.full(N, np.nan)
    EH = np.full(N, np.nan)
    EA = np.full(N, np.nan)
    B = np.full((N, 6), np.nan)  # baseline: pH pD pA p3+ eh ea
    prior = {}
    for wk in np.unique(L.wk[mask]):
        idx = np.where((L.wk == wk) & mask)[0]
        s = L.season[idx[0]]
        tr = np.where((L.date < wk) & (L.date >= wk - np.timedelta64(WIN, "D")))[0]
        assert L.date[tr].max() < L.date[idx].min()
        o = L.out[tr]
        B[idx] = [(o == 0).mean(), (o == 1).mean(), (o == 2).mean(), ((L.hg[tr] + L.ag[tr]) >= 3).mean(), L.hg[tr].mean(), L.ag[tr].mean()]
        ts = sorted(set(L.h[tr]) | set(L.a[tr]) | set(L.h[idx]) | set(L.a[idx]))
        loc = {t: i for i, t in enumerate(ts)}
        n = len(ts)
        hi = np.array([loc[t] for t in L.h[tr]])
        ai = np.array([loc[t] for t in L.a[tr]])
        w = 0.5 ** ((wk - L.date[tr]).astype(int) / hl)
        x, y = (L.hxg[tr], L.axg[tr]) if use_xg else (L.hg[tr].astype(float), L.ag[tr].astype(float))
        z = np.zeros(n)
        zc = z + (np.log((w * y).sum() / w.sum()) if centre else 0.0)  # centre: defence prior mean = log league away rate
        if s not in prior:
            p0 = fit(n, hi, ai, x, y, w, z, zc, sig, not use_xg)
            pv = L.prev(s)
            left = [loc[t] for t in (L.mem[pv] - L.mem[s]) if t in loc] if pv else []
            if left:
                prior[s] = (p0[:n][left].mean(), p0[n:2 * n][left].mean())
            elif pv:
                mm = [loc[t] for t in L.mem[pv] if t in loc]
                b3 = [mm[i] for i in np.argsort(p0[:n][mm] - p0[n:2 * n][mm])[:3]]
                prior[s] = (p0[:n][b3].mean(), p0[n:2 * n][b3].mean())
            else:
                prior[s] = (0.0, 0.0)
        pv = L.prev(s)
        pa, pd_ = z.copy(), zc.copy()
        if pv:
            for t in L.mem[s] - L.mem[pv]:
                if t in loc:
                    pa[loc[t]], pd_[loc[t]] = prior[s]
        p = fit(n, hi, ai, x, y, w, pa, pd_, sig, not use_xg)
        rho = p[2 * n + 1] if not use_xg else RHO_C.get((s, wk), 0.0)
        ih = np.array([loc[t] for t in L.h[idx]])
        ia = np.array([loc[t] for t in L.a[idx]])
        lam = np.exp(p[:n][ih] + p[n:2 * n][ia] + p[2 * n])
        mu = np.exp(p[:n][ia] + p[n:2 * n][ih])
        pr, o3, eh, ea = grid(lam, mu, rho)
        P[idx], O3[idx], EH[idx], EA[idx] = pr, o3, eh, ea
        if not use_xg:
            RHO_C[(s, wk)] = rho
    return P, O3, EH, EA, B


RHO_C = {}
