"""MLB hitter Marcel (Tango) + the five preregistered candidates. See PREREG.md.

Everything is per-PA component rates. Pure functions of the CSVs; no target-season data enters a projection."""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
COMPS = ["s1", "d2", "t3", "hr", "ubb", "ibb", "hbp", "so", "sf", "sh", "ci"]
CI_ = {c: i for i, c in enumerate(COMPS)}
W = np.array([5.0, 4.0, 3.0])          # t-1, t-2, t-3
WOBA_W = {"ubb": .696, "hbp": .726, "s1": .883, "d2": 1.244, "t3": 1.569, "hr": 2.004}   # FanGraphs 2023, fixed
STATS = ["woba", "obp", "hr", "so", "bb", "s1", "d2", "t3", "hbp"]
TUNE = list(range(2018, 2024))
TEST = [2024, 2025, 2026]
LAST_FIT_SEASON = 2023                # curves / translation factors use seasons <= this


def add_comps(df):
    df = df.copy()
    df["s1"] = df.h - df.doubles - df.triples - df.hr
    df["d2"] = df.doubles
    df["t3"] = df.triples
    df["ubb"] = df.bb - df.ibb
    df["ci"] = (df.pa - df.ab - df.bb - df.hbp - df.sf - df.sh).clip(lower=0)
    return df


class Data:
    def __init__(self):
        m = pd.read_csv(os.path.join(D, "mlb_hitting.csv"))
        pos = pd.read_csv(os.path.join(HERE, "positions.csv"))
        m = m.merge(pos, on="player_id", how="left")
        maxpa = m.groupby("player_id").pa.max()
        m["pitcher"] = (m.primary_position == "P") & (m.player_id.map(maxpa) < 100)
        self.mlb = add_comps(m)
        mi = pd.read_csv(os.path.join(D, "milb_hitting.csv"))
        self.milb = add_comps(mi)
        self.sav = pd.read_csv(os.path.join(D, "savant_expected.csv")).set_index(["season", "player_id"])
        hit = self.mlb[~self.mlb.pitcher]
        g = hit.groupby("season")[COMPS + ["pa"]].sum()
        self.lg = {s: (g.loc[s, COMPS] / g.loc[s, "pa"]).values.astype(float) for s in g.index}
        gm = self.milb.groupby(["season", "level"])[COMPS + ["pa"]].sum()
        self.lg_milb = {k: (gm.loc[k, COMPS] / gm.loc[k, "pa"]).values.astype(float) for k in gm.index}
        self.hit = hit
        self._mlb_idx = {s: d.set_index("player_id") for s, d in hit.groupby("season")}
        self.T = None
        self.curves = None

    # ---------- history for one target season ----------
    def history(self, t, rookies=False):
        """Arrays for every non-pitcher with MLB PA in t-3..t-1 (or, rookies=True, MiLB PA there and no MLB PA)."""
        seasons = [t - 1, t - 2, t - 3]
        mlb_ids = set()
        for s in seasons:
            if s in self._mlb_idx:
                d = self._mlb_idx[s]
                mlb_ids |= set(d.index[d.pa > 0])
        if rookies:
            mi = self.milb[self.milb.season.isin(seasons) & (self.milb.pa > 0)]
            pitchers = set(self.mlb.player_id[self.mlb.pitcher])
            ids = sorted(set(mi.player_id) - mlb_ids - pitchers)
        else:
            ids = sorted(mlb_ids)
        n, C = len(ids), len(COMPS)
        pos = {p: k for k, p in enumerate(ids)}
        X = np.zeros((n, 3, C)); P = np.zeros((n, 3)); AGE = np.full((n, 3), np.nan)
        for i, s in enumerate(seasons):
            if s not in self._mlb_idx:
                continue
            d = self._mlb_idx[s]
            d = d[d.index.isin(pos)]
            r = d.index.map(pos).values
            X[r, i, :] = d[COMPS].values
            P[r, i] = d.pa.values
            AGE[r, i] = d.age.values
        # MiLB (both levels), raw counts by level
        XM = {L: np.zeros((n, 3, C)) for L in ("AAA", "AA")}
        PM = {L: np.zeros((n, 3)) for L in ("AAA", "AA")}
        AGEM = np.full((n, 3), np.nan)
        mi = self.milb[self.milb.season.isin(seasons) & self.milb.player_id.isin(pos)]
        for (s, L), d in mi.groupby(["season", "level"]):
            i = t - 1 - s
            r = d.player_id.map(pos).values
            XM[L][r, i, :] = d[COMPS].values
            PM[L][r, i] = d.pa.values
            AGEM[r, i] = d.age.values
        # age in target season from latest row (MLB first, else MiLB)
        age_t = np.full(n, np.nan)
        for i in (2, 1, 0):
            a = np.where(~np.isnan(AGE[:, i]), AGE[:, i] + (i + 1), np.where(~np.isnan(AGEM[:, i]), AGEM[:, i] + (i + 1), np.nan))
            age_t = np.where(~np.isnan(a), a, age_t)
        # Savant gaps
        SPA = np.zeros((n, 3)); GW = np.zeros((n, 3)); GB = np.zeros((n, 3)); SAB = np.zeros((n, 3))
        for i, s in enumerate(seasons):
            try:
                sv = self.sav.loc[s]
            except KeyError:
                continue
            sv = sv[sv.index.isin(pos)]
            r = sv.index.map(pos).values
            gw = (sv.xwoba - sv.woba).values
            gb = (sv.xba - sv.ba).values
            okg = np.isfinite(gw) & np.isfinite(gb)       # blank Savant values (no batted balls) = no gap, zero weight
            SPA[r, i] = np.where(okg, sv.pa.values, 0)
            GW[r, i] = np.where(okg, gw, 0.0)
            GB[r, i] = np.where(okg, gb, 0.0)
        return dict(t=t, ids=np.array(ids), X=X, P=P, AGE=AGE, AGEM=AGEM, XM=XM, PM=PM, age_t=age_t, SPA=SPA, GW=GW, GB=GB)

    # ---------- fitted pieces (seasons <= 2023 only) ----------
    def fit_aging(self, last=LAST_FIT_SEASON, min_pa=100):
        h = self.hit[self.hit.pa >= min_pa]
        a = h[h.season < last].copy()
        a["season"] += 1
        p = a.merge(h[h.season <= last], on=["season", "player_id"], suffixes=("_p", "_n"))
        hm = 2.0 / (1.0 / p.pa_p + 1.0 / p.pa_n)
        ages = np.clip(p.age_n.values, 21, 38)
        curves = {}
        for c in COMPS:
            lgp = np.array([self.lg[s - 1][CI_[c]] for s in p.season])
            lgn = np.array([self.lg[s][CI_[c]] for s in p.season])
            rp = (p[c + "_p"] / p.pa_p).values / lgp
            rn = (p[c + "_n"] / p.pa_n).values / lgn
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

    def fit_translation(self, last=LAST_FIT_SEASON):
        mi = self.milb[(self.milb.pa >= 100) & (self.milb.season <= last)]
        ml = self.hit[(self.hit.pa >= 50) & (self.hit.season <= last)]
        T, npairs = {}, {}
        for L in ("AAA", "AA"):
            frames = []
            for lag in (0, 1):
                x = mi[mi.level == L].copy()
                x["season_m"] = x.season + lag
                frames.append(x.merge(ml, left_on=["season_m", "player_id"], right_on=["season", "player_id"], suffixes=("_mi", "_ml")))
            p = pd.concat(frames)
            npairs[L] = len(p)
            hm = 2.0 / (1.0 / p.pa_mi + 1.0 / p.pa_ml)
            T[L] = np.zeros(len(COMPS))
            for c in COMPS:
                lmi = np.array([self.lg_milb[(s, L)][CI_[c]] for s in p.season_mi])
                lml = np.array([self.lg[s][CI_[c]] for s in p.season_ml])
                num = (hm * (p[c + "_ml"] / p.pa_ml) / lml).sum()
                den = (hm * (p[c + "_mi"] / p.pa_mi) / lmi).sum()
                T[L][CI_[c]] = num / den
        self.T = T
        return T, npairs


def tango_age(age):
    return np.where(age < 29, 1 + (29 - age) * .006, 1 + (29 - age) * .003)


def project(data, H, K=1200.0, era=(), aging="tango", lam=None, milb_m=0.0, sc=None):
    """Component rates (n, C) for target H['t'].
    K: scalar or per-component array. era: components rescaled to lg(t-1). aging: 'tango' | 'fit' | 'none' |
    per-component list of 'tango'/'fit'. lam: per-component lambda for fitted curves. milb_m: MiLB weight.
    sc: Statcast dict(beta, Ka, beta_ba) - applied later in derive()."""
    t = H["t"]; C = len(COMPS)
    K = np.broadcast_to(np.asarray(K, float), (C,))
    lg_i = np.array([data.lg.get(t - 1 - i, np.full(C, np.nan)) for i in range(3)])
    lg_last = data.lg[t - 1]
    scale = np.ones((3, C))
    for c in era:
        j = CI_[c]
        scale[:, j] = np.where(np.isnan(lg_i[:, j]), 1.0, lg_last[j] / lg_i[:, j])
    X, P = H["X"], H["P"]
    wP = W[None, :] * P                                    # n,3
    num = np.einsum("ni,nic,ic->nc", wP / np.where(P > 0, P, 1), X, scale)  # sum w X scale
    den = wP.sum(1)
    lgw = np.einsum("ni,ic->nc", wP, np.nan_to_num(lg_i))
    agew = np.nansum(wP * np.nan_to_num(H["AGE"]), 1)
    agewt = wP.sum(1).copy()
    if milb_m > 0:
        for L in ("AAA", "AA"):
            PM, XM = H["PM"][L], H["XM"][L]
            lgL = np.array([data.lg_milb.get((t - 1 - i, L), np.full(C, np.nan)) for i in range(3)])
            # translated MLB-equivalent counts: T * (count / lgLevel) * lgMLB
            tr = np.nan_to_num(data.T[L][None, None, :] * XM / lgL[None] * lg_i[None])
            wm = milb_m * W[None, :] * PM
            num += np.einsum("ni,nic,ic->nc", wm / np.where(PM > 0, PM, 1), tr, scale)
            den = den + wm.sum(1)
            lgw += np.einsum("ni,ic->nc", wm, np.nan_to_num(lg_i))
            agew += np.nansum(wm * np.nan_to_num(H["AGEM"]), 1)
            agewt += wm.sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        lgrate = lgw / den[:, None]
    for c in era:
        lgrate[:, CI_[c]] = lg_last[CI_[c]]
    lgrate = np.where(np.isnan(lgrate), lg_last[None, :], lgrate)
    rate = (num + K[None, :] * lgrate) / (den[:, None] + K[None, :])
    # aging
    age_t = H["age_t"]
    modes = [aging] * C if isinstance(aging, str) else list(aging)
    with np.errstate(invalid="ignore", divide="ignore"):
        age_b = agew / agewt
    age_b = np.where(np.isnan(age_b), age_t - 2, age_b)
    for j, c in enumerate(COMPS):
        if modes[j] == "tango":
            rate[:, j] *= tango_age(age_t)
        elif modes[j] == "fit":
            lc = data.curves[c]
            f = lambda a: np.array([lc[int(round(x))] for x in np.clip(a, 21, 38)])
            rate[:, j] *= np.exp(lam[j] * (f(age_t) - f(age_b)))
    return rate


def derive(rate, H=None, sc=None):
    """Stats from component rates (n, C). sc = dict(beta, Ka, beta_ba[, Ka_ba]) adds the Statcast gap."""
    r = {c: rate[:, j] for j, c in enumerate(COMPS)}
    h = r["s1"] + r["d2"] + r["t3"] + r["hr"]
    bb = r["ubb"] + r["ibb"]
    ab = 1 - bb - r["hbp"] - r["sf"] - r["sh"] - r["ci"]
    obp_den = ab + bb + r["hbp"] + r["sf"]
    woba_den = ab + r["ubb"] + r["sf"] + r["hbp"]
    out = {"obp": (h + bb + r["hbp"]) / obp_den,
           "woba": sum(WOBA_W[c] * r[c] for c in WOBA_W) / woba_den,
           "hr": r["hr"], "so": r["so"], "bb": bb, "s1": r["s1"], "d2": r["d2"], "t3": r["t3"], "hbp": r["hbp"]}
    if sc is not None and H is not None:
        wP = W[None, :] * H["SPA"]
        if sc.get("beta", 0):
            G = (wP * H["GW"]).sum(1) / (wP.sum(1) + sc["Ka"])
            out["woba"] = out["woba"] + sc["beta"] * G
        if sc.get("beta_ba", 0):
            Gb = (wP * H["GB"]).sum(1) / (wP.sum(1) + sc.get("Ka_ba", sc["Ka"]))
            out["obp"] = out["obp"] + sc["beta_ba"] * Gb * ab / obp_den
    return out


def baseline_rates(H, kind):
    X, P = H["X"], H["P"]
    if kind == "three":
        return X.sum(1) / P.sum(1)[:, None]
    out = np.full((X.shape[0], X.shape[2]), np.nan)
    for i in (2, 1, 0):
        ok = P[:, i] > 0
        out[ok] = X[ok, i, :] / P[ok, i][:, None]
    return out


def actuals(data, H):
    """Target-season actual stats for graded rows. Returns (mask over H rows, stats dict, pa)."""
    t = H["t"]
    d = data._mlb_idx.get(t)
    if d is None:
        return None
    d = d[d.pa >= 1]
    ok = np.isin(H["ids"], d.index)
    dd = d.loc[H["ids"][ok]]
    rate = dd[COMPS].values / dd.pa.values[:, None]
    return ok, derive(rate), dd.pa.values.astype(float)


# ---------- grading ----------
def wstats(p, a, w):
    e = p - a
    sw = w.sum()
    bias = (w * e).sum() / sw
    mp, ma = (w * p).sum() / sw, (w * a).sum() / sw
    cov = (w * (p - mp) * (a - ma)).sum()
    corr = cov / np.sqrt((w * (p - mp) ** 2).sum() * (w * (a - ma) ** 2).sum())
    return dict(mae=(w * np.abs(e)).sum() / sw, rmse=np.sqrt((w * e * e).sum() / sw), bias=bias, corr=corr)
