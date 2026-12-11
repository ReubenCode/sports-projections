"""Walk-forward for one league with the auditor's models. usage: a_walk.py LEAGUE OUTCSV [first_test_date] [permute_from]
Reads the study's cached matches.csv.gz (read-only)."""
import os
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import a_models as A

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v2", "cache") + "/"
SET = {"LaLiga": (730, 0.4, 8, []), "Bundesliga": (730, 0.4, 8, []), "SerieA": (730, 0.4, 8, []), "Ligue1": (730, 0.4, 8, []), "EPL": (730, 0.4, 8, [f"{y}-{(y+1)%100:02d}" for y in range(2016, 2026)] + ["2026-27"]),
       "MLS": (365, 0.2, 2, [str(y) for y in range(2019, 2027)])}


def run(lg, permute_from=None, seed=0, variants=("a", "b", "c"), hl_override=None, kappa_override=None, tests_override=None, with_hist=False):
    df = pd.read_csv(CACHE + "matches.csv.gz", parse_dates=["date"], dtype={"season": str})
    df = df[df.league == lg]
    if lg == "MLS":
        df = df[df.season >= "2013"]
    df = df.sort_values(["date", "home"], kind="stable").reset_index(drop=True)
    if permute_from is not None:
        m = (df.date >= pd.Timestamp(permute_from)).to_numpy()
        rng = np.random.default_rng(seed)
        idx = np.where(m)[0]
        pi = rng.permutation(idx)
        for c in ("hg", "ag"):
            v = df[c].to_numpy().copy(); v[idx] = v[pi]; df[c] = v
    hl, sg, kap, tests = SET[lg]
    hl = hl_override or hl; kap = kappa_override or kap; tests = tests_override or tests
    teams = sorted(set(df.home_id) | set(df.away_id)); tid = {t: i for i, t in enumerate(teams)}
    H = df.home_id.map(tid).to_numpy(); Aw = df.away_id.map(tid).to_numpy()
    hg = df.hg.to_numpy(float); ag = df.ag.to_numpy(float)
    date = df.date.to_numpy("datetime64[D]")
    wk = (df.date - pd.to_timedelta(df.date.dt.weekday, unit="D")).dt.normalize().to_numpy("datetime64[D]")
    season = df.season.to_numpy()
    seasons = sorted(set(season))
    mem = {s: set(H[season == s]) | set(Aw[season == s]) for s in seasons}
    score = np.isin(season, tests)
    N = len(df)
    out = {v: {k: np.full(N, np.nan) for k in ("pH", "pD", "pA", "p3", "eh", "ea", "tll")} for v in variants}
    nc = {}
    last = {}
    hist = {}
    warm = {}
    for w0 in np.unique(wk[score]):
        idx = np.where((wk == w0) & score)[0]
        s = season[idx[0]]
        tr = np.where((date < w0) & (date >= w0 - np.timedelta64(A.WIN, "D")))[0]
        assert date[tr].max() < w0
        days = (w0 - date[tr]).astype(int)
        w = 0.5 ** (days / hl)
        tl = sorted(set(H[tr]) | set(Aw[tr]) | set(H[idx]) | set(Aw[idx]))
        loc = {t: i for i, t in enumerate(tl)}; n = len(tl)
        hi = np.array([loc[t] for t in H[tr]]); ai = np.array([loc[t] for t in Aw[tr]])
        i_s = seasons.index(s)
        prev = seasons[i_s - 1] if i_s else None
        newc = (mem[s] - mem[prev]) if prev else set()
        leav = (mem[prev] - mem[s]) if prev else set()
        for v in variants:
            lev = v != "a"
            kp = kap if v == "c" else 1.0
            if (v, s) not in nc:
                z = np.zeros(n)
                xp = A.fit(hi, ai, hg[tr], ag[tr], w, n, z, z, sg, lev, kp)
                att, de = xp[:n], xp[n:2 * n]
                lv = [loc[t] for t in leav if t in loc]
                if lv:
                    nc[(v, s)] = (att[lv].mean(), de[lv].mean())
                else:
                    pm = [loc[t] for t in (mem[prev] if prev else []) if t in loc]
                    if pm:
                        b3 = [pm[i] for i in np.argsort(att[pm] - de[pm])[:3]]
                        nc[(v, s)] = (att[b3].mean(), de[b3].mean())
                    else:
                        nc[(v, s)] = (0.0, 0.0)
            pa = np.zeros(n); pdd = np.zeros(n)
            for t in newc:
                if t in loc:
                    pa[loc[t]], pdd[loc[t]] = nc[(v, s)]
            x0 = None
            if v in warm:
                wl, wx = warm[v]
                x0 = np.concatenate([pa, pdd, wx[-3:]])
                for t, i in loc.items():
                    if t in wl:
                        x0[i] = wx[wl[t]]; x0[n + i] = wx[len(wl) + wl[t]]
            xp = A.fit(hi, ai, hg[tr], ag[tr], w, n, pa, pdd, sg, lev, kp, x0)
            warm[v] = (loc, xp)
            att, de = xp[:n], xp[n:2 * n]
            ch, ca, rho = xp[2 * n], xp[2 * n + 1], xp[2 * n + 2]
            if not lev:
                ca = 0.0
            ih = np.array([loc[t] for t in H[idx]]); ia = np.array([loc[t] for t in Aw[idx]])
            g = A.grid(np.exp(att[ih] + de[ia] + ch), np.exp(att[ia] + de[ih] + ca), rho, tot=(hg[idx] + ag[idx]))
            for k, a in g.items():
                out[v][k][idx] = a
            last[v] = dict(week=str(w0), teams=[teams[t] for t in tl], att=att.copy(), de=de.copy(), ch=ch, ca=ca, rho=rho)
            cur = [loc[t] for t in mem[s] if t in loc]
            hist.setdefault(v, []).append((str(w0), s, len(cur), float(np.corrcoef(att[cur], de[cur])[0, 1]),
                                           float(att[cur].std()), float(de[cur].std()),
                                           float(((att[cur] + de[cur])).std()), float(((att[cur] - de[cur])).std()), ch, ca))
    res = df[["league", "season", "date", "fixture_id", "home", "away", "home_id", "away_id", "hg", "ag"]].copy()
    for v in variants:
        for k, a in out[v].items():
            res[f"{v}_{k}"] = a
    res = res[score].reset_index(drop=True)
    return (res, last, hist) if with_hist else (res, last)


if __name__ == "__main__":
    lg, o = sys.argv[1], sys.argv[2]
    pf = sys.argv[3] if len(sys.argv) > 3 else None
    r, last = run(lg, pf)
    r.to_csv(o, index=False)
    import pickle
    pickle.dump(last, open(o + ".ratings.pkl", "wb"))
    print(lg, len(r))
