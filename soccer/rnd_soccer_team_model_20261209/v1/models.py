"""Models + walk-forward engine for the soccer team-model study (PREREG.md).

(a) baseline: home-field-adjusted league average (window shares)
(b) Elo from goals (World Football Elo margin multiplier) + ordered logit for 1X2
(c) Dixon-Coles attack/defense from goals (time-decay weights, ridge prior, newcomer prior)
(d) the same attack/defense fit to xG (quasi-Poisson), tau uses rho from the same-week (c) fit
(d2) secondary: fit to 0.5*goals + 0.5*xG

Leak rule: each (league, ISO week) refit uses only matches dated strictly before that week's Monday; asserted.
"""
import math

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln, expit

WINDOW_DAYS = 1095
GRID = 11  # goals 0..10


# ------------------------------------------------------------------ helpers
def week_monday(d):
    d = pd.to_datetime(d)
    return (d - pd.to_timedelta(d.dt.weekday, unit="D")).dt.normalize()


def season_order(seasons):
    return sorted(set(seasons))


def outcome(hg, ag):
    return np.where(hg > ag, 0, np.where(hg == ag, 1, 2))


# ------------------------------------------------------------------ Dixon-Coles
def dc_negll(params, n, hi, ai, x, y, w, prior_a, prior_d, inv2s2, use_tau, integer_goals):
    att = params[:n]
    de = params[n:2 * n]
    gamma = params[2 * n]
    rho = params[2 * n + 1] if use_tau else 0.0
    ll_lam = att[hi] + de[ai] + gamma
    ll_mu = att[ai] + de[hi]
    lam = np.exp(ll_lam)
    mu = np.exp(ll_mu)
    # Poisson (quasi-)log-likelihood; the factorial term is constant in the parameters
    ll = x * ll_lam - lam + y * ll_mu - mu
    g_lam = x - lam  # d ll / d log lam
    g_mu = y - mu
    g_rho = 0.0
    if use_tau:
        t = np.ones_like(lam)
        dl = np.zeros_like(lam)  # d tau / d log lam
        dm = np.zeros_like(lam)
        dr = np.zeros_like(lam)
        m00 = (x == 0) & (y == 0)
        m01 = (x == 0) & (y == 1)
        m10 = (x == 1) & (y == 0)
        m11 = (x == 1) & (y == 1)
        t[m00] = 1 - lam[m00] * mu[m00] * rho
        dl[m00] = -lam[m00] * mu[m00] * rho
        dm[m00] = -lam[m00] * mu[m00] * rho
        dr[m00] = -lam[m00] * mu[m00]
        t[m01] = 1 + lam[m01] * rho
        dl[m01] = lam[m01] * rho
        dr[m01] = lam[m01]
        t[m10] = 1 + mu[m10] * rho
        dm[m10] = mu[m10] * rho
        dr[m10] = mu[m10]
        t[m11] = 1 - rho
        dr[m11] = -1.0
        t = np.maximum(t, 1e-10)
        ll = ll + np.log(t)
        g_lam = g_lam + dl / t
        g_mu = g_mu + dm / t
        g_rho = float(np.sum(w * dr / t))
    f = -np.sum(w * ll)
    wl = w * g_lam
    wm = w * g_mu
    g_att = -(np.bincount(hi, wl, n) + np.bincount(ai, wm, n))
    g_def = -(np.bincount(ai, wl, n) + np.bincount(hi, wm, n))
    g_gam = -np.sum(wl)
    # ridge prior + sum-to-zero penalty on att
    f += inv2s2 * (np.sum((att - prior_a) ** 2) + np.sum((de - prior_d) ** 2))
    g_att = g_att + 2 * inv2s2 * (att - prior_a)
    g_def = g_def + 2 * inv2s2 * (de - prior_d)
    s = att.sum()
    f += s * s
    g_att = g_att + 2 * s
    grad = np.concatenate([g_att, g_def, [g_gam], [-g_rho if use_tau else 0.0]])
    return f, grad


def dc_fit(hi, ai, x, y, w, n, prior_a, prior_d, sigma, use_tau, x0=None):
    inv2s2 = 1.0 / (2 * sigma * sigma)
    if x0 is None:
        x0 = np.concatenate([prior_a, prior_d, [0.25], [-0.05 if use_tau else 0.0]])
    bounds = [(-4, 4)] * (2 * n) + [(-1, 1.5), (-0.2, 0.2) if use_tau else (0.0, 0.0)]
    res = minimize(dc_negll, x0, jac=True, method="L-BFGS-B", bounds=bounds,
                   args=(n, hi, ai, x, y, w, prior_a, prior_d, inv2s2, use_tau, True),
                   options={"maxiter": 500, "ftol": 1e-10, "gtol": 1e-6})
    return res.x


def dc_grid_probs(lam, mu, rho):
    """lam, mu arrays (m,), rho scalar -> (pH, pD, pA, pOver25, eh, ea) arrays."""
    k = np.arange(GRID)
    lf = gammaln(k + 1)
    px = np.exp(k[None, :] * np.log(lam[:, None]) - lam[:, None] - lf[None, :])
    py = np.exp(k[None, :] * np.log(mu[:, None]) - mu[:, None] - lf[None, :])
    J = px[:, :, None] * py[:, None, :]
    J[:, 0, 0] *= 1 - lam * mu * rho
    J[:, 0, 1] *= 1 + lam * rho
    J[:, 1, 0] *= 1 + mu * rho
    J[:, 1, 1] *= 1 - rho
    J = np.maximum(J, 0)
    J /= J.sum(axis=(1, 2), keepdims=True)
    ii, jj = np.meshgrid(k, k, indexing="ij")
    pH = (J * (ii > jj)).sum(axis=(1, 2))
    pD = (J * (ii == jj)).sum(axis=(1, 2))
    pA = (J * (ii < jj)).sum(axis=(1, 2))
    pO = (J * ((ii + jj) > 2.5)).sum(axis=(1, 2))
    eh = (J * ii).sum(axis=(1, 2))
    ea = (J * jj).sum(axis=(1, 2))
    return pH, pD, pA, pO, eh, ea


# ------------------------------------------------------------------ ordered logit (Elo -> 1X2)
def ologit_fit(d, o):
    """outcome o: 0 home, 1 draw, 2 away. P(away)=s(c1-b d), P(away or draw)=s(c2-b d)."""
    d = np.asarray(d, float) / 100.0
    o = np.asarray(o)

    def nll(p):
        b, c1, g = p
        c2 = c1 + math.exp(g)
        pa = expit(c1 - b * d)
        pad = expit(c2 - b * d)
        pr = np.where(o == 2, pa, np.where(o == 1, pad - pa, 1 - pad))
        return -np.sum(np.log(np.maximum(pr, 1e-12)))

    r = minimize(nll, [0.5, -1.0, 0.0], method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-8, "maxiter": 4000})
    return r.x


def ologit_probs(p, d):
    b, c1, g = p
    d = np.asarray(d, float) / 100.0
    c2 = c1 + math.exp(g)
    pa = expit(c1 - b * d)
    pad = expit(c2 - b * d)
    return 1 - pad, pad - pa, pa


# ------------------------------------------------------------------ league prep
class League:
    def __init__(self, df):
        df = df.sort_values(["date", "home"]).reset_index(drop=True)
        self.df = df
        self.name = df["league"].iloc[0]
        self.teams = sorted(set(df["home"]) | set(df["away"]))
        self.tid = {t: i for i, t in enumerate(self.teams)}
        self.h = df["home"].map(self.tid).to_numpy()
        self.a = df["away"].map(self.tid).to_numpy()
        self.hg = df["hg"].to_numpy(int)
        self.ag = df["ag"].to_numpy(int)
        self.hxg = df["hxg"].to_numpy(float) if "hxg" in df else np.full(len(df), np.nan)
        self.axg = df["axg"].to_numpy(float) if "axg" in df else np.full(len(df), np.nan)
        self.date = df["date"].to_numpy("datetime64[D]")
        self.week = week_monday(df["date"]).to_numpy("datetime64[D]")
        self.season = df["season"].to_numpy()
        self.seasons = season_order(self.season)
        self.members = {s: set(df.loc[df["season"] == s, "home"]) | set(df.loc[df["season"] == s, "away"])
                        for s in self.seasons}
        self.out = outcome(self.hg, self.ag)

    def prev_season(self, s):
        i = self.seasons.index(s)
        return self.seasons[i - 1] if i > 0 else None

    def newcomers(self, s):
        p = self.prev_season(s)
        if p is None:
            return set()
        return self.members[s] - self.members[p]

    def leavers(self, s):
        p = self.prev_season(s)
        if p is None:
            return set()
        return self.members[p] - self.members[s]


# ------------------------------------------------------------------ Elo walk
def elo_walk(L, K, HFA, r, ologit_from_season):
    """Returns pre-match d (Monday ratings, incl. HFA) for every match, plus ordered-logit probs for every match whose
    season > ologit_from_season's first season (refit at each season's first week on matches from ologit_from_season on)."""
    n = len(L.teams)
    R = np.full(n, 1500.0)
    d_pre = np.full(len(L.df), np.nan)
    pH = np.full(len(L.df), np.nan)
    pD = pH.copy()
    pA = pH.copy()
    weeks = np.unique(L.week)
    cur_season = None
    olp = None
    o_start = L.seasons.index(ologit_from_season)
    for wk in weeks:
        idx = np.where(L.week == wk)[0]
        s = L.season[idx[0]]
        if s != cur_season:
            # season boundary: regression to the mean, newcomers, ordered-logit refit
            prev = L.prev_season(s)
            if prev is not None:
                mem_prev = [L.tid[t] for t in L.members[prev]]
                mean_prev = R[mem_prev].mean()
                R[mem_prev] = mean_prev + (1 - r) * (R[mem_prev] - mean_prev)
                lv = [L.tid[t] for t in L.leavers(s)]
                if lv:
                    nc_val = R[lv].mean()
                else:
                    nc_val = np.sort(R[mem_prev])[:3].mean()
                for t in L.newcomers(s):
                    R[L.tid[t]] = nc_val
            cur_season = s
            if L.seasons.index(s) > o_start:
                m = (np.arange(len(L.df)) < idx[0]) & ~np.isnan(d_pre) & \
                    np.isin(L.season, L.seasons[o_start:])
                assert L.date[m].max() < wk
                olp = ologit_fit(d_pre[m], L.out[m])
        d = R[L.h[idx]] + HFA - R[L.a[idx]]
        d_pre[idx] = d
        if olp is not None:
            pH[idx], pD[idx], pA[idx] = ologit_probs(olp, d)
        for i in idx:  # update in date order (idx is date-sorted)
            dd = R[L.h[i]] + HFA - R[L.a[i]]
            E = 1 / (1 + 10 ** (-dd / 400))
            S = 1.0 if L.hg[i] > L.ag[i] else (0.5 if L.hg[i] == L.ag[i] else 0.0)
            mg = abs(L.hg[i] - L.ag[i])
            G = 1.0 if mg <= 1 else (1.5 if mg == 2 else (11 + mg) / 8)
            delta = K * G * (S - E)
            R[L.h[i]] += delta
            R[L.a[i]] -= delta
    return d_pre, pH, pD, pA


# ------------------------------------------------------------------ DC / baseline walk
def dc_walk(L, half_life, sigma, score_mask, variants=("c",), check=True):
    """Weekly refits for every week containing a scored match. Returns dict of prediction arrays.
    variants: subset of {"a","c","d","d2"}. "d"/"d2" need "c" (rho)."""
    N = len(L.df)
    res = {}
    for v in variants:
        res[v] = {k: np.full(N, np.nan) for k in ("pH", "pD", "pA", "pO", "eh", "ea")}
    res["meta"] = {"n_fits": 0}
    ratings = {}  # (variant, week) -> (team list, att, def, gamma, rho) for reporting
    weeks = np.unique(L.week[score_mask])
    nc_prior = {}  # (variant, season) -> (a0, d0)
    warm = {}
    for wk in weeks:
        idx = np.where((L.week == wk) & score_mask)[0]
        s = L.season[idx[0]]
        lo = wk - np.timedelta64(WINDOW_DAYS, "D")
        tr = np.where((L.date < wk) & (L.date >= lo))[0]
        if check and len(tr):
            assert L.date[tr].max() < L.date[idx].min(), "leak: training match not before predicted week"
        if "a" in variants:
            o = L.out[tr]
            ph, pdr, pa = (o == 0).mean(), (o == 1).mean(), (o == 2).mean()
            po = ((L.hg[tr] + L.ag[tr]) > 2.5).mean()
            for k, v in (("pH", ph), ("pD", pdr), ("pA", pa), ("pO", po),
                         ("eh", L.hg[tr].mean()), ("ea", L.ag[tr].mean())):
                res["a"][k][idx] = v
        rho_c = None
        for v in [x for x in ("c", "d", "d2") if x in variants]:
            if v == "c":
                sel = tr
                x = L.hg[sel].astype(float)
                y = L.ag[sel].astype(float)
            else:
                sel = tr[~np.isnan(L.hxg[tr]) & ~np.isnan(L.axg[tr])]
                if v == "d":
                    x, y = L.hxg[sel], L.axg[sel]
                else:
                    x = 0.5 * L.hg[sel] + 0.5 * L.hxg[sel]
                    y = 0.5 * L.ag[sel] + 0.5 * L.axg[sel]
            if len(sel) < 50:
                continue
            days = (wk - L.date[sel]).astype(int)
            w = 0.5 ** (days / half_life)
            teams = sorted(set(L.h[sel]) | set(L.a[sel]) | set(L.h[idx]) | set(L.a[idx]))
            loc = {t: i for i, t in enumerate(teams)}
            n = len(teams)
            hi = np.array([loc[t] for t in L.h[sel]])
            ai = np.array([loc[t] for t in L.a[sel]])
            newc = {L.tid[t] for t in L.newcomers(s)}
            pa0 = np.zeros(n)
            pd0 = np.zeros(n)
            use_tau = v == "c"
            key = (v, s)
            if key not in nc_prior:
                # first refit of the season: preliminary fit, then mean of the teams that left (or bottom 3)
                xp = dc_fit(hi, ai, x, y, w, n, pa0, pd0, sigma, use_tau)
                att, de = xp[:n], xp[n:2 * n]
                lv = [loc[L.tid[t]] for t in L.leavers(s) if L.tid[t] in loc]
                if lv:
                    nc_prior[key] = (att[lv].mean(), de[lv].mean())
                else:
                    prev = L.prev_season(s)
                    mem = [loc[L.tid[t]] for t in (L.members[prev] if prev else []) if L.tid[t] in loc]
                    if mem:
                        ov = att[mem] - de[mem]
                        b3 = [mem[i] for i in np.argsort(ov)[:3]]
                        nc_prior[key] = (att[b3].mean(), de[b3].mean())
                    else:
                        nc_prior[key] = (0.0, 0.0)
            a0, d0 = nc_prior[key]
            for t in newc:
                if t in loc:
                    pa0[loc[t]] = a0
                    pd0[loc[t]] = d0
            x0 = None
            if v in warm:
                wt, wx = warm[v]
                x0 = np.concatenate([pa0, pd0, wx[-2:]])
                for t, i in loc.items():
                    if t in wt:
                        x0[i] = wx[wt[t]]
                        x0[n + i] = wx[len(wt) + wt[t]]
                if not use_tau:
                    x0[-1] = 0.0
            xp = dc_fit(hi, ai, x, y, w, n, pa0, pd0, sigma, use_tau, x0)
            res["meta"]["n_fits"] += 1
            warm[v] = (loc, xp)
            att, de, gam = xp[:n], xp[n:2 * n], xp[2 * n]
            rho = xp[2 * n + 1] if use_tau else rho_c
            if v == "c":
                rho_c = rho
            if rho is None:
                rho = 0.0
            ih = np.array([loc[t] for t in L.h[idx]])
            ia = np.array([loc[t] for t in L.a[idx]])
            lam = np.exp(att[ih] + de[ia] + gam)
            mu = np.exp(att[ia] + de[ih])
            out = dc_grid_probs(lam, mu, rho)
            for k, arr in zip(("pH", "pD", "pA", "pO", "eh", "ea"), out):
                res[v][k][idx] = arr
            ratings[(v, str(wk))] = ([L.teams[t] for t in teams], att.copy(), de.copy(), float(gam), float(rho))
    res["ratings"] = ratings
    return res


# ------------------------------------------------------------------ metrics
def logloss3(pH, pD, pA, o):
    p = np.where(o == 0, pH, np.where(o == 1, pD, pA))
    return -np.log(np.maximum(p, 1e-15))


def brier3(pH, pD, pA, o):
    return (pH - (o == 0)) ** 2 + (pD - (o == 1)) ** 2 + (pA - (o == 2)) ** 2


def cluster_boot(diff, clusters, B=2000, seed=1):
    """Percentile CI of the mean of diff, resampling clusters."""
    u, inv = np.unique(clusters, return_inverse=True)
    sums = np.bincount(inv, diff, len(u))
    cnts = np.bincount(inv, None, len(u))
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(u), size=(B, len(u)))
    m = sums[draws].sum(1) / cnts[draws].sum(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


BANDS = [0, .1, .2, .3, .4, .5, .6, .7, .8, 1.0001]


def band_calib(p, y, min_n=100):
    """p predicted probs, y 0/1 outcomes -> list of dict rows + all-judged-pass flag."""
    rows = []
    ok = True
    for lo, hi in zip(BANDS[:-1], BANDS[1:]):
        m = (p >= lo) & (p < hi)
        n = int(m.sum())
        if n == 0:
            continue
        pm = float(p[m].mean())
        ob = float(y[m].mean())
        tol = max(0.03, 2 * math.sqrt(pm * (1 - pm) / n))
        judged = n >= min_n
        passed = abs(ob - pm) <= tol
        if judged and not passed:
            ok = False
        rows.append({"band": f"{lo:.1f}-{min(hi, 1):.1f}", "n": n, "pred": pm, "obs": ob, "tol": tol,
                     "judged": judged, "pass": passed})
    return rows, ok
