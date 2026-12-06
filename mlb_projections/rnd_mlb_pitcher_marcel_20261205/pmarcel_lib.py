"""MLB pitcher Marcel (Tango) + the five preregistered candidates. See PREREG.md.

Components are counted per OUT (Marcel's IP denominator); per-BF rates are ratios of projected per-out rates.
Pure functions of the CSVs; no target-season data enters a projection."""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.expanduser(os.environ.get("PMARCEL_DATA", "~/sql_practice/mlb"))
COMPS = ["bf", "so", "bb", "ibb", "hbp", "hr", "h", "d2", "t3", "er", "r", "sf", "sh", "ci"]
CI_ = {c: i for i, c in enumerate(COMPS)}
GOOD = {"so"}                                                   # age factor multiplies these
BAD = {"bb", "ibb", "hbp", "hr", "h", "d2", "t3", "er", "r"}    # age factor divides these; bf, sf, sh, ci unaged
W = np.array([3.0, 2.0, 1.0])                                   # t-1, t-2, t-3
K_TANGO_IP = 268.0                                              # weighted IP of league average (backed out of 2012 Marcels)
STATS = ["era", "fip", "k", "bb", "hr", "hbp", "hbf", "babip"]
TUNE = list(range(2018, 2024))
TEST = [2024, 2025, 2026]
LAST_FIT_SEASON = 2023


def add_comps(df):
    df = df.copy()
    df["d2"] = df.doubles
    df["t3"] = df.triples
    return df


def bsr_runs(r):
    """BaseRuns per out from per-out component rates (dict of arrays). Homogeneous of degree 1, so per-out in = per-out out."""
    tb = r["h"] + r["d2"] + 2 * r["t3"] + 3 * r["hr"]
    A = r["h"] + r["bb"] + r["hbp"] - r["hr"]
    B = (1.4 * tb - .6 * r["h"] - 3 * r["hr"] + .1 * (r["bb"] + r["hbp"])) * 1.02
    return A * B / (B + 1.0) + r["hr"]


class Data:
    def __init__(self):
        p = pd.read_csv(os.path.join(D, "mlb_pitching.csv"))
        p = add_comps(p)
        self.all = p
        self.pit = p[p.primary_position.isin(["P", "TWP"])].copy()
        g = self.pit.groupby("season")[COMPS + ["outs"]].sum()
        self.lg = {s: (g.loc[s, COMPS] / g.loc[s, "outs"]).values.astype(float) for s in g.index}
        self.lgsum = g
        # role pools: starter = GS/G >= .5 that season
        sp = self.pit.gs / self.pit.g.where(self.pit.g > 0) >= .5
        self.lg_role = {}
        for s in g.index:
            d = self.pit[self.pit.season == s]
            m = sp[d.index]
            a = d[m][COMPS + ["outs"]].sum(); b = d[~m][COMPS + ["outs"]].sum()
            self.lg_role[s] = ((a[COMPS] / a.outs).values.astype(float), (b[COMPS] / b.outs).values.astype(float))
        # ER per BaseRuns run, per season (component ERA scaling)
        self.er_per_bsr = {}
        for s in g.index:
            r = {c: np.array([self.lg[s][CI_[c]]]) for c in COMPS}
            self.er_per_bsr[s] = self.lg[s][CI_["er"]] / bsr_runs(r)[0]
        # fixed FIP constant: league ERA - league raw FIP, pooled 2015-2023
        t = g.loc[[s for s in g.index if 2015 <= s <= 2023] or list(g.index)].sum()
        ip = t.outs / 3
        self.cfip = 9 * t.er / ip - (13 * t.hr + 3 * (t.bb + t.hbp) - 2 * t.so) / ip
        sp = os.path.join(D, "savant_expected_pitching.csv")
        sv = pd.read_csv(sp) if os.path.exists(sp) else pd.DataFrame(columns=["season", "player_id", "pa", "woba", "xwoba"])
        self.sav = sv.set_index(["season", "player_id"])
        self._idx = {s: d.set_index("player_id") for s, d in self.pit.groupby("season")}
        self.curves = None

    def history(self, t):
        seasons = [t - 1, t - 2, t - 3]
        ids = set()
        for s in seasons:
            if s in self._idx:
                d = self._idx[s]
                ids |= set(d.index[d.bf > 0])
        ids = sorted(ids)
        n, C = len(ids), len(COMPS)
        pos = {p: k for k, p in enumerate(ids)}
        X = np.zeros((n, 3, C)); O = np.zeros((n, 3)); AGE = np.full((n, 3), np.nan); G = np.zeros((n, 3)); GS = np.zeros((n, 3))
        for i, s in enumerate(seasons):
            if s not in self._idx:
                continue
            d = self._idx[s]
            d = d[d.index.isin(pos)]
            r = d.index.map(pos).values
            X[r, i, :] = d[COMPS].values
            O[r, i] = d.outs.values
            AGE[r, i] = d.age.values
            G[r, i] = d.g.values
            GS[r, i] = d.gs.values
        age_t = np.full(n, np.nan)
        for i in (2, 1, 0):
            age_t = np.where(~np.isnan(AGE[:, i]), AGE[:, i] + (i + 1), age_t)
        SPA = np.zeros((n, 3)); GW = np.zeros((n, 3))
        for i, s in enumerate(seasons):
            try:
                sv = self.sav.loc[s]
            except KeyError:
                continue
            sv = sv[sv.index.isin(pos)]
            r = sv.index.map(pos).values
            gw = (sv.xwoba - sv.woba).values
            ok = np.isfinite(gw)
            SPA[r, i] = np.where(ok, sv.pa.values, 0)
            GW[r, i] = np.where(ok, gw, 0.0)
        gsum = G.sum(1)
        gs_share = np.where(gsum > 0, GS.sum(1) / np.where(gsum > 0, gsum, 1), 0.0)
        return dict(t=t, ids=np.array(ids), X=X, O=O, AGE=AGE, G=G, GS=GS, age_t=age_t, SPA=SPA, GW=GW, gs_share=gs_share)

    def fit_aging(self, last=LAST_FIT_SEASON, min_bf=100):
        h = self.pit[self.pit.bf >= min_bf]
        h = h[h.outs > 0]
        a = h[h.season < last].copy()
        a["season"] += 1
        p = a.merge(h[h.season <= last], on=["season", "player_id"], suffixes=("_p", "_n"))
        hm = 2.0 / (1.0 / p.outs_p + 1.0 / p.outs_n)
        ages = np.clip(p.age_n.values, 21, 38)
        curves = {}
        for c in COMPS:
            lgp = np.array([self.lg[s - 1][CI_[c]] for s in p.season])
            lgn = np.array([self.lg[s][CI_[c]] for s in p.season])
            rp = (p[c + "_p"] / p.outs_p).values / lgp
            rn = (p[c + "_n"] / p.outs_n).values / lgn
            ld, wt = {}, {}
            for ag in range(22, 39):
                k = ages == ag
                num, den = (hm[k] * rn[k]).sum(), (hm[k] * rp[k]).sum()
                ld[ag] = np.log(num / den) if num > 0 and den > 0 else 0.0
                wt[ag] = hm[k].sum()
            sm = {}
            for ag in range(22, 39):
                nb = [x for x in (ag - 1, ag, ag + 1) if x in ld]
                sw = sum(wt[x] for x in nb)
                sm[ag] = sum(wt[x] * ld[x] for x in nb) / sw if sw > 0 else 0.0
            logC = {21: 0.0}
            for ag in range(22, 39):
                logC[ag] = logC[ag - 1] + sm[ag]
            curves[c] = logC
        self.curves = curves
        return curves


def tango_age(age):
    return np.where(age < 29, 1 + (29 - age) * .006, 1 + (29 - age) * .003)


def project(data, H, K=K_TANGO_IP, aging="tango", lam=None, rho=0.0):
    """Per-out component rates (n, C) for target H['t'].
    K: weighted IP of league average, scalar or per component. aging: 'tango' | 'fit' | 'none' | per-component list.
    lam: per-component lambda for fitted curves. rho: weight on the role-mixed regression target (candidate e)."""
    t = H["t"]; C = len(COMPS)
    Ko = 3.0 * np.broadcast_to(np.asarray(K, float), (C,))          # in weighted outs
    lg_i = np.array([data.lg.get(t - 1 - i, np.full(C, np.nan)) for i in range(3)])
    X, O = H["X"], H["O"]
    wO = W[None, :] * O
    num = np.einsum("ni,nic->nc", W[None, :] * np.ones_like(O), X * (O[:, :, None] > 0))
    den = wO.sum(1)
    lgw = np.einsum("ni,ic->nc", wO, np.nan_to_num(lg_i))
    if rho > 0:
        sp = np.array([data.lg_role.get(t - 1 - i, (np.full(C, np.nan),) * 2)[0] for i in range(3)])
        rp = np.array([data.lg_role.get(t - 1 - i, (np.full(C, np.nan),) * 2)[1] for i in range(3)])
        with np.errstate(invalid="ignore", divide="ignore"):
            share = np.where(H["G"] > 0, H["GS"] / np.where(H["G"] > 0, H["G"], 1), 0.0)      # n,3 per season
        role = np.einsum("ni,ic->nc", wO * share, np.nan_to_num(sp)) + np.einsum("ni,ic->nc", wO * (1 - share), np.nan_to_num(rp))
        lgw = rho * role + (1 - rho) * lgw
    lg_last = data.lg[t - 1]
    with np.errstate(invalid="ignore", divide="ignore"):
        lgrate = lgw / den[:, None]
    lgrate = np.where(np.isfinite(lgrate), lgrate, lg_last[None, :])
    rate = (num + Ko[None, :] * lgrate) / (den[:, None] + Ko[None, :])
    age_t = H["age_t"]
    age_t = np.where(np.isnan(age_t), 29, age_t)
    modes = [aging] * C if isinstance(aging, str) else list(aging)
    with np.errstate(invalid="ignore", divide="ignore"):
        age_b = np.nansum(wO * np.nan_to_num(H["AGE"]), 1) / wO.sum(1)
    age_b = np.where(np.isfinite(age_b), age_b, age_t - 2)
    f_t = tango_age(age_t)
    for j, c in enumerate(COMPS):
        if modes[j] == "tango":
            if c in GOOD:
                rate[:, j] *= f_t
            elif c in BAD:
                rate[:, j] /= f_t
        elif modes[j] == "fit":
            lc = data.curves[c]
            f = lambda a: np.array([lc[int(round(x))] for x in np.clip(a, 21, 38)])
            rate[:, j] *= np.exp(lam[j] * (f(age_t) - f(age_b)))
    return rate


def derive(data, rate, t, H=None, era_mode="marcel", lam_b=0.0, sc=None):
    """Stats from per-out component rates (n, C). t = target season (component ERA uses league ER/BsR of t-1).
    era_mode: 'marcel' (50/50 ER rate and BaseRuns), 'raw' (ER rate only; naive baselines), 'fip' or 'bsr' (candidate b:
    lam_b x that + (1 - lam_b) x Marcel ERA). sc = dict(beta, Ka) adds the Statcast gap to ERA."""
    r = {c: rate[:, j] for j, c in enumerate(COMPS)}
    bf = r["bf"]
    with np.errstate(invalid="ignore", divide="ignore"):
        bip = bf - r["so"] - r["bb"] - r["hbp"] - r["hr"] - r["sh"] - r["ci"]
        out = {"k": r["so"] / bf, "bb": r["bb"] / bf, "hr": r["hr"] / bf, "hbp": r["hbp"] / bf, "hbf": r["h"] / bf,
               "babip": (r["h"] - r["hr"]) / bip,
               "fip": 3 * (13 * r["hr"] + 3 * (r["bb"] + r["hbp"]) - 2 * r["so"]) + data.cfip}
    era_er = 27 * r["er"]
    era_bsr = 27 * bsr_runs(r) * data.er_per_bsr[t - 1]
    marcel = .5 * era_er + .5 * era_bsr
    if era_mode == "raw":
        era = era_er
    elif era_mode == "marcel":
        era = marcel
    elif era_mode == "fip":
        era = lam_b * out["fip"] + (1 - lam_b) * marcel
    elif era_mode == "bsr":
        era = lam_b * era_bsr + (1 - lam_b) * marcel
    if sc is not None and H is not None and sc.get("beta", 0):
        wP = W[None, :] * H["SPA"]
        G = (wP * H["GW"]).sum(1) / (wP.sum(1) + sc["Ka"])
        era = era + sc["beta"] * G
    out["era"] = era
    out["bip"] = bip
    return out


def baseline_rates(H, kind):
    X, O = H["X"], H["O"]
    if kind == "three":
        with np.errstate(invalid="ignore", divide="ignore"):
            return X.sum(1) / O.sum(1)[:, None]
    out = np.full((X.shape[0], X.shape[2]), np.nan)
    for i in (2, 1, 0):
        ok = O[:, i] > 0
        out[ok] = X[ok, i, :] / O[ok, i][:, None]
    return out


def ip_forecast(H):
    O = H["O"] / 3.0
    return 0.5 * O[:, 0] + 0.1 * O[:, 1] + 25 + 35 * H["gs_share"]


def actuals(data, H):
    """Target-season actuals for graded rows (BF >= 1). Returns dict with mask over H rows, stats and weights."""
    t = H["t"]
    d = data._idx.get(t)
    d = d[d.bf >= 1]
    ok = np.isin(H["ids"], d.index)
    dd = d.loc[H["ids"][ok]]
    outs = dd.outs.values.astype(float)
    cnt = dd[COMPS].values.astype(float)
    r = {c: cnt[:, j] for j, c in enumerate(COMPS)}
    bf = r["bf"]
    bip = bf - r["so"] - r["bb"] - r["hbp"] - r["hr"] - r["sh"] - r["ci"]
    ip = outs / 3
    with np.errstate(invalid="ignore", divide="ignore"):
        st = {"k": r["so"] / bf, "bb": r["bb"] / bf, "hr": r["hr"] / bf, "hbp": r["hbp"] / bf, "hbf": r["h"] / bf,
              "babip": np.where(bip > 0, (r["h"] - r["hr"]) / np.where(bip > 0, bip, 1), 0.0),
              "era": np.where(ip > 0, 9 * r["er"] / np.where(ip > 0, ip, 1), 0.0),
              "fip": np.where(ip > 0, (13 * r["hr"] + 3 * (r["bb"] + r["hbp"]) - 2 * r["so"]) / np.where(ip > 0, ip, 1) + data.cfip, 0.0)}
    wts = {"k": bf, "bb": bf, "hr": bf, "hbp": bf, "hbf": bf, "babip": np.clip(bip, 0, None), "era": ip, "fip": ip}
    return dict(ok=ok, st=st, w=wts, ids=H["ids"][ok], age=H["age_t"][ok], ip=ip, bf=bf, outs=outs,
                cnt=cnt, gs=dd.gs.values, g=dd.g.values)


def wstats(p, a, w):
    m = w > 0
    p, a, w = p[m], a[m], w[m]
    e = p - a
    sw = w.sum()
    mp, ma = (w * p).sum() / sw, (w * a).sum() / sw
    cov = (w * (p - mp) * (a - ma)).sum()
    corr = cov / np.sqrt((w * (p - mp) ** 2).sum() * (w * (a - ma) ** 2).sum())
    return dict(mae=(w * np.abs(e)).sum() / sw, rmse=np.sqrt((w * e * e).sum() / sw), bias=(w * e).sum() / sw, corr=corr)
