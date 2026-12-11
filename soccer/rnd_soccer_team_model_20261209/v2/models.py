"""Models + walk-forward engine for the v2 soccer team-model study (PREREG.md).

(base) home-field-adjusted league average (window means), reported only
(a) v1 Dixon-Coles, unchanged (reference): log lam = att_h + def_a + gamma, log mu = att_a + def_h; ridge on att, def
    toward the prior mean (0 / newcomer prior); sum-to-zero penalty on att; no league scoring level
(b) (a) + unpenalized league scoring level: log lam = alpha_h + att_h + def_a, log mu = alpha_a + att_a + def_h; alpha_h,
    alpha_a unpenalized; sum-to-zero penalty on att AND def (ratings are deviations from the league mean)
(c) (b) + a separate, stronger prior on each team's "total" direction (att + def): with u = att - prior_a,
    v = def - prior_d the penalty is (1/(2 s^2)) * [ (u - v)^2 / 2 + kappa * (u + v)^2 / 2 ]  (kappa = 1 gives (b))
(d) (c) fitted to xG (quasi-Poisson, no tau) on matches with xG; prediction uses the xG ratings with alpha_h, alpha_a and
    rho from the same-week (c) goals fit

Leak rule: each (league, ISO week) refit uses only matches dated strictly before that week's Monday; asserted.
"""
import math

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

WINDOW_DAYS = 1095
GRID = 11  # goals 0..10


def week_monday(d):
    d = pd.to_datetime(d)
    return (d - pd.to_timedelta(d.dt.weekday, unit="D")).dt.normalize()


def outcome(hg, ag):
    return np.where(hg > ag, 0, np.where(hg == ag, 1, 2))


# ------------------------------------------------------------------ likelihood (shared by all variants)
def _tau_terms(x, y, lam, mu, rho):
    t = np.ones_like(lam)
    dl = np.zeros_like(lam)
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
    return np.maximum(t, 1e-10), dl, dm, dr


def negll(params, n, hi, ai, x, y, w, prior_a, prior_d, inv2s2, use_tau, level, kappa):
    """params = [att (n), def (n), alpha_h (or gamma), alpha_a (0 if not level), rho].
    level=False: v1 model (a): log lam = att_h + def_a + gamma, log mu = att_a + def_h; sum-to-zero on att only.
    level=True : (b)/(c): log lam = alpha_h + att_h + def_a, log mu = alpha_a + att_a + def_h; sum-to-zero on att and def;
                 prior on (u-v)/2-direction and kappa-weighted (u+v)-direction."""
    att = params[:n]
    de = params[n:2 * n]
    ah = params[2 * n]
    aa = params[2 * n + 1] if level else 0.0
    rho = params[2 * n + 2] if use_tau else 0.0
    ll_lam = att[hi] + de[ai] + ah
    ll_mu = att[ai] + de[hi] + aa
    lam = np.exp(ll_lam)
    mu = np.exp(ll_mu)
    ll = x * ll_lam - lam + y * ll_mu - mu
    g_lam = x - lam
    g_mu = y - mu
    g_rho = 0.0
    if use_tau:
        t, dl, dm, dr = _tau_terms(x, y, lam, mu, rho)
        ll = ll + np.log(t)
        g_lam = g_lam + dl / t
        g_mu = g_mu + dm / t
        g_rho = float(np.sum(w * dr / t))
    f = -np.sum(w * ll)
    wl = w * g_lam
    wm = w * g_mu
    g_att = -(np.bincount(hi, wl, n) + np.bincount(ai, wm, n))
    g_def = -(np.bincount(ai, wl, n) + np.bincount(hi, wm, n))
    g_ah = -np.sum(wl)
    g_aa = -np.sum(wm) if level else 0.0
    u = att - prior_a
    v = de - prior_d
    if level:
        # (u - v)^2/2 + kappa (u + v)^2/2 ; kappa = 1 -> u^2 + v^2 (same ridge as v1)
        s_ = u - v
        t_ = u + v
        f += inv2s2 * (0.5 * s_ * s_ + 0.5 * kappa * t_ * t_).sum()
        g_att = g_att + inv2s2 * (s_ + kappa * t_)
        g_def = g_def + inv2s2 * (-s_ + kappa * t_)
        sa = att.sum()
        sd = de.sum()
        f += sa * sa + sd * sd
        g_att = g_att + 2 * sa
        g_def = g_def + 2 * sd
    else:
        f += inv2s2 * (np.sum(u * u) + np.sum(v * v))
        g_att = g_att + 2 * inv2s2 * u
        g_def = g_def + 2 * inv2s2 * v
        sa = att.sum()
        f += sa * sa
        g_att = g_att + 2 * sa
    grad = np.concatenate([g_att, g_def, [g_ah], [g_aa], [-g_rho if use_tau else 0.0]])
    return f, grad


def fit(hi, ai, x, y, w, n, prior_a, prior_d, sigma, use_tau, level, kappa=1.0, x0=None):
    inv2s2 = 1.0 / (2 * sigma * sigma)
    if x0 is None:
        mx = max(float(np.average(x, weights=w)), 0.05)
        my = max(float(np.average(y, weights=w)), 0.05)
        if level:
            st = [math.log(mx), math.log(my)]
        else:
            st = [0.25, 0.0]
        x0 = np.concatenate([prior_a, prior_d, st, [-0.05 if use_tau else 0.0]])
    bounds = [(-4, 4)] * (2 * n) + [(-1, 1.5) if not level else (-3, 3), (-3, 3) if level else (0.0, 0.0),
                                    (-0.2, 0.2) if use_tau else (0.0, 0.0)]
    res = minimize(negll, x0, jac=True, method="L-BFGS-B", bounds=bounds,
                   args=(n, hi, ai, x, y, w, prior_a, prior_d, inv2s2, use_tau, level, kappa),
                   options={"maxiter": 500, "ftol": 1e-10, "gtol": 1e-6})  # v1 settings
    return res.x


def grid_probs(lam, mu, rho):
    """-> dict of arrays: pH pD pA p3 (P total >= 3) eh ea et, and the total-goals pmf (m, 2*GRID-1)."""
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
    tot = ii + jj
    out = {"pH": (J * (ii > jj)).sum(axis=(1, 2)), "pD": (J * (ii == jj)).sum(axis=(1, 2)),
           "pA": (J * (ii < jj)).sum(axis=(1, 2)), "p3": (J * (tot >= 3)).sum(axis=(1, 2)),
           "eh": (J * ii).sum(axis=(1, 2)), "ea": (J * jj).sum(axis=(1, 2))}
    out["et"] = out["eh"] + out["ea"]
    pmf = np.zeros((len(lam), 2 * GRID - 1))
    for s in range(2 * GRID - 1):
        pmf[:, s] = (J * (tot == s)).sum(axis=(1, 2))
    out["tpmf"] = pmf
    return out


# ------------------------------------------------------------------ league prep
class League:
    def __init__(self, df):
        df = df.sort_values(["date", "home"], kind="stable").reset_index(drop=True)
        self.df = df
        self.name = df["league"].iloc[0]
        key_h = df["home_id"] if "home_id" in df else df["home"]
        key_a = df["away_id"] if "away_id" in df else df["away"]
        self.teams = sorted(set(key_h) | set(key_a))
        self.tid = {t: i for i, t in enumerate(self.teams)}
        nm = {}
        for k, s in zip(list(key_h) + list(key_a), list(df["home"]) + list(df["away"])):
            nm[k] = s  # last name used (data sorted by date)
        self.tname = [nm[t] for t in self.teams]
        self.h = key_h.map(self.tid).to_numpy()
        self.a = key_a.map(self.tid).to_numpy()
        self.hg = df["hg"].to_numpy(int)
        self.ag = df["ag"].to_numpy(int)
        self.hxg = df["hxg"].to_numpy(float) if "hxg" in df else np.full(len(df), np.nan)
        self.axg = df["axg"].to_numpy(float) if "axg" in df else np.full(len(df), np.nan)
        self.date = df["date"].to_numpy("datetime64[D]")
        self.week = week_monday(df["date"]).to_numpy("datetime64[D]")
        self.season = df["season"].to_numpy()
        self.seasons = sorted(set(self.season))
        self.members = {s: set(self.h[self.season == s]) | set(self.a[self.season == s]) for s in self.seasons}
        self.out = outcome(self.hg, self.ag)

    def prev_season(self, s):
        i = self.seasons.index(s)
        return self.seasons[i - 1] if i > 0 else None

    def newcomers(self, s):
        p = self.prev_season(s)
        return set() if p is None else self.members[s] - self.members[p]

    def leavers(self, s):
        p = self.prev_season(s)
        return set() if p is None else self.members[p] - self.members[s]


SPEC = {  # variant -> (target, use_tau, level, uses kappa)
    "a": ("goals", True, False, False),
    "b": ("goals", True, True, False),
    "c": ("goals", True, True, True),
    "d": ("xg", False, True, True),
}
KEYS = ("pH", "pD", "pA", "p3", "eh", "ea", "et")


def walk(L, half_life, sigma, score_mask, variants=("base", "a", "b", "c"), kappa=1.0, check=True, keep_ratings=False):
    """Weekly walk-forward. Returns {variant: {key: array}} plus 'tpmf' per variant, 'ratings' (last refit per variant
    if keep_ratings) and 'meta'. (d) needs (c) in the same call (alpha, rho)."""
    N = len(L.df)
    res = {v: {k: np.full(N, np.nan) for k in KEYS} for v in variants}
    for v in variants:
        res[v]["tpmf"] = np.full((N, 2 * GRID - 1), np.nan)
    meta = {"n_fits": 0, "max_train_lt_min_pred": True}
    ratings = {}
    weeks = np.unique(L.week[score_mask])
    nc_prior = {}
    warm = {}
    for wk in weeks:
        idx = np.where((L.week == wk) & score_mask)[0]
        s = L.season[idx[0]]
        lo = wk - np.timedelta64(WINDOW_DAYS, "D")
        tr = np.where((L.date < wk) & (L.date >= lo))[0]
        if check and len(tr):
            assert L.date[tr].max() < L.date[idx].min(), "leak: training match not before predicted week"
            assert L.date[tr].max() < wk
        if "base" in variants:
            o = L.out[tr]
            mh, ma = L.hg[tr].mean(), L.ag[tr].mean()
            vals = {"pH": (o == 0).mean(), "pD": (o == 1).mean(), "pA": (o == 2).mean(),
                    "p3": ((L.hg[tr] + L.ag[tr]) >= 3).mean(), "eh": mh, "ea": ma, "et": mh + ma}
            for k, val in vals.items():
                res["base"][k][idx] = val
            tt = np.minimum(L.hg[tr] + L.ag[tr], 2 * GRID - 2)
            pm = np.bincount(tt, minlength=2 * GRID - 1) / len(tt)
            res["base"]["tpmf"][idx] = pm
        goals_fit = None  # (alpha_h, alpha_a, rho) from (c) this week, for (d)
        for v in [x for x in ("a", "b", "c", "d") if x in variants]:
            target, use_tau, level, use_k = SPEC[v]
            if target == "goals":
                sel = tr
                x = L.hg[sel].astype(float)
                y = L.ag[sel].astype(float)
            else:
                sel = tr[~np.isnan(L.hxg[tr]) & ~np.isnan(L.axg[tr])]
                x, y = L.hxg[sel], L.axg[sel]
            if len(sel) < 50 or (v == "d" and goals_fit is None):
                continue
            days = (wk - L.date[sel]).astype(int)
            w = 0.5 ** (days / half_life)
            teams = sorted(set(L.h[sel]) | set(L.a[sel]) | set(L.h[idx]) | set(L.a[idx]))
            loc = {t: i for i, t in enumerate(teams)}
            n = len(teams)
            hi = np.array([loc[t] for t in L.h[sel]])
            ai = np.array([loc[t] for t in L.a[sel]])
            k_ = kappa if use_k else 1.0
            pa0 = np.zeros(n)
            pd0 = np.zeros(n)
            key = (v, s)
            if key not in nc_prior:
                xp = fit(hi, ai, x, y, w, n, pa0, pd0, sigma, use_tau, level, k_)
                att, de = xp[:n], xp[n:2 * n]
                lv = [loc[t] for t in L.leavers(s) if t in loc]
                if lv:
                    nc_prior[key] = (att[lv].mean(), de[lv].mean())
                else:
                    prev = L.prev_season(s)
                    mem = [loc[t] for t in (L.members[prev] if prev else []) if t in loc]
                    if mem:
                        ov = att[mem] - de[mem]
                        b3 = [mem[i] for i in np.argsort(ov)[:3]]
                        nc_prior[key] = (att[b3].mean(), de[b3].mean())
                    else:
                        nc_prior[key] = (0.0, 0.0)
            a0, d0 = nc_prior[key]
            for t in L.newcomers(s):
                if t in loc:
                    pa0[loc[t]] = a0
                    pd0[loc[t]] = d0
            x0 = None
            if v in warm:
                wt, wx = warm[v]
                x0 = np.concatenate([pa0, pd0, wx[-3:]])
                for t, i in loc.items():
                    if t in wt:
                        x0[i] = wx[wt[t]]
                        x0[n + i] = wx[len(wt) + wt[t]]
            xp = fit(hi, ai, x, y, w, n, pa0, pd0, sigma, use_tau, level, k_, x0)
            meta["n_fits"] += 1
            warm[v] = (loc, xp)
            att, de = xp[:n], xp[n:2 * n]
            ah, aa, rho = xp[2 * n], xp[2 * n + 1], xp[2 * n + 2]
            if v == "c":
                goals_fit = (ah, aa, rho)
            if v == "d":
                ah, aa, rho = goals_fit
            ih = np.array([loc[t] for t in L.h[idx]])
            ia = np.array([loc[t] for t in L.a[idx]])
            lam = np.exp(att[ih] + de[ia] + ah)
            mu = np.exp(att[ia] + de[ih] + aa)
            out = grid_probs(lam, mu, rho)
            for k in KEYS:
                res[v][k][idx] = out[k]
            res[v]["tpmf"][idx] = out["tpmf"]
            if keep_ratings:
                ratings[v] = {"week": str(wk), "teams": [L.teams[t] for t in teams], "names": [L.tname[t] for t in teams],
                              "att": att.copy(), "def": de.copy(), "alpha_h": float(ah), "alpha_a": float(aa),
                              "rho": float(rho), "season": s}
    res["ratings"] = ratings
    res["meta"] = meta
    return res


# ------------------------------------------------------------------ metrics
def logloss3(pH, pD, pA, o):
    p = np.where(o == 0, pH, np.where(o == 1, pD, pA))
    return -np.log(np.maximum(p, 1e-15))


def cluster_boot(diff, clusters, B=2000, seed=1, stat=None):
    """Percentile CI of the mean of diff (or of stat(index array)) resampling clusters."""
    u, inv = np.unique(clusters, return_inverse=True)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(u), size=(B, len(u)))
    if stat is None:
        sums = np.bincount(inv, diff, len(u))
        cnts = np.bincount(inv, None, len(u))
        m = sums[draws].sum(1) / cnts[draws].sum(1)
    else:
        members = [np.where(inv == i)[0] for i in range(len(u))]
        m = np.array([stat(np.concatenate([members[j] for j in d])) for d in draws])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


BANDS = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001]


def band_calib(p, y, min_n=100):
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


GOAL_BANDS = [0, .8, 1.0, 1.2, 1.4, 1.6, 1.9, 2.3, 99]


def goal_band_calib(pred, act, min_n=100):
    rows = []
    ok = True
    for lo, hi in zip(GOAL_BANDS[:-1], GOAL_BANDS[1:]):
        m = (pred >= lo) & (pred < hi)
        n = int(m.sum())
        if n == 0:
            continue
        pm = float(pred[m].mean())
        ob = float(act[m].mean())
        sd = float(act[m].std(ddof=1)) if n > 1 else float("nan")
        tol = max(0.10, 2 * sd / math.sqrt(n)) if n > 1 else float("nan")
        judged = n >= min_n
        passed = abs(ob - pm) <= tol if n > 1 else True
        if judged and not passed:
            ok = False
        rows.append({"band": f"{lo:.1f}-{hi if hi < 99 else 'up'}", "n": n, "pred": pm, "obs": ob, "tol": tol,
                     "judged": judged, "pass": passed})
    return rows, ok


def slope(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    xm = x - x.mean()
    return float((xm * (y - y.mean())).sum() / (xm * xm).sum())
