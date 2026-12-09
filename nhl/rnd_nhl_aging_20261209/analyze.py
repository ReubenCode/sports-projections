#!/usr/bin/env python3
"""analyze.py -- NHL career aging curves, F and D (R&D 2026-12-09). Pre-registration: PREREG.md (read it first).

    python3 nhl/rnd_nhl_aging_20261209/analyze.py --synth > out/synth.txt   # known-curve checks
    python3 nhl/rnd_nhl_aging_20261209/analyze.py         > out/analyze.txt # the one real run

Methods (PREREG.md):
  S   survivors-only delta method (same player, consecutive seasons, weights = harmonic mean of exposure), deltas smoothed over
      3 ages (weighted by each transition's total weight), cumulated into a curve.
  IMP S plus a phantom next season for every qualified player who does not qualify the next season: value = min(own, R),
      R = 10th percentile of qualified values (pooled), weight = harmonic mean(own exposure, qualifying minimum).
  RE  random-intercept model on all qualified player-seasons: value ~ age (categorical) + player intercept, feasible GLS.
Peak = argmax of the curve; decline start = first age after the peak >= 5% (ratio metrics) / 1.0 pt (xG share) below peak;
clear decline = 10% / 2.0 pt. Player-cluster bootstrap CIs (S, IMP B=1000; RE B=200; eras and sensitivities B=500; seed 1).
Inputs: cache/tierA.pkl (build.py) and ~/sql_practice/nhl/nhl_skaters.csv (Tier B). Writes out/results.json, out/curves.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
CACHE = os.path.join(HERE, 'cache')
SEASON_FILE = os.path.expanduser('~/sql_practice/nhl/nhl_skaters.csv')

A_MIN, A_MAX = 19, 37            # transitions a -> a+1 considered
MIN_PAIRS, MIN_PAIRS_ERA = 30, 15
B_MAIN, B_RE, B_SENS = 1000, 200, 500
LAST = {'A': 2025, 'B': 2025}    # last full season (season_start) per tier
ERAS = {'A': ((2017, 2020), (2021, 2024)), 'B': ((2010, 2016), (2017, 2024))}

# metric: tier, kind (ratio = league-relative rate, share = xG share in points), qualifying rule, weight column
METRICS = [
    ('A_pts60', 'A', 'ratio', '5v5 points/60'),
    ('A_xgs', 'A', 'share', '5v5 on-ice xG share'),
    ('A_toi', 'A', 'ratio', 'TOI/game (all strengths)'),
    ('A_sh60', 'A', 'ratio', '5v5 shots/60'),
    ('A_g60', 'A', 'ratio', '5v5 goals/60'),
    ('B_pts60', 'B', 'ratio', 'points/60 (all situations)'),
    ('B_g60', 'B', 'ratio', 'goals/60 (all situations)'),
    ('B_sh60', 'B', 'ratio', 'shots/60 (all situations)'),
    ('B_toi', 'B', 'ratio', 'TOI/game (all situations)'),
]


# ------------------------------------------------------------------------------------------------------------ tables
def _rel(df, num, den, grpcol='grp'):
    lg = df.groupby(['season_start', grpcol])[[num, den]].sum()
    lg = (lg[num] / lg[den]).rename('lg')
    df = df.join(lg, on=['season_start', grpcol])
    return (df[num] / df[den]) / df['lg']


def make_table(key, A, Bdf, min5=250.0):
    """Columns: pid, season, age, grp, teams, val, expo, qual. All player-seasons (qualified or not)."""
    tier = key[0]
    if tier == 'A':
        d = A.copy()
        d['pts5'] = d['g5'] + d['a1'] + d['a2']
        if key == 'A_xgs':
            tot = d['xgf'] + d['xga']
            d['val'] = np.where(tot > 0, 100.0 * d['xgf'] / tot.where(tot > 0, 1), 50.0)
            d['expo'], d['qual'] = d['toi5'], d['toi5'] >= min5
        elif key == 'A_toi':
            d['val'] = _rel(d, 'toi_all', 'gp')
            d['expo'], d['qual'] = d['gp'].astype(float), d['gp'] >= 20
        else:
            num = {'A_pts60': 'pts5', 'A_sh60': 's5', 'A_g60': 'g5'}[key]
            d['val'] = _rel(d, num, 'toi5')
            d['expo'], d['qual'] = d['toi5'], d['toi5'] >= min5
        d['teams_k'] = d['teams'].astype(str)
    else:
        d = Bdf.copy()
        d['toi'] = d['gp'] * d['toi_per_gp_min']
        if key == 'B_toi':
            d['val'] = _rel(d, 'toi', 'gp')
            d['expo'], d['qual'] = d['gp'].astype(float), d['gp'] >= 20
        else:
            num = {'B_pts60': 'points', 'B_g60': 'goals', 'B_sh60': 'shots'}[key]
            d = d[d['toi'] > 0].copy()
            d['val'] = _rel(d, num, 'toi')
            d['expo'], d['qual'] = d['toi'], (d['gp'] >= 20) & (d['toi'] >= 250)
        d['teams_k'] = d['teams'].astype(str)
    t = d[['player_id', 'season_start', 'age', 'grp', 'teams_k', 'val', 'expo', 'qual']].rename(
        columns={'player_id': 'pid', 'season_start': 'season', 'teams_k': 'teams'})
    t = t[np.isfinite(t['val'])]
    return t.reset_index(drop=True)


def qmin_for(key, min5=250.0):
    return 20.0 if key.endswith('toi') else (min5 if key[0] == 'A' else 250.0)


# ------------------------------------------------------------------------------------------------------------ pairs
def make_pairs(t, last, qmin, rpct=10, era=None):
    """Survivor pairs and phantom pairs from a single group's table. era=(first, last) limits the pair's first season."""
    q = t[t['qual']]
    nxt = q[['pid', 'season', 'val', 'expo', 'teams']].copy()
    nxt['season'] -= 1
    s = q.merge(nxt, on=['pid', 'season'], suffixes=('1', '2'))
    s['h'] = 2.0 / (1.0 / s['expo1'] + 1.0 / s['expo2'])
    s['same'] = (s['teams1'] == s['teams2']) & ~s['teams1'].str.contains(',')
    R = float(np.percentile(q['val'], rpct))
    surv_keys = set(zip(s['pid'], s['season']))
    ph = q[(q['season'] + 1 <= last) & ~pd.Series(list(zip(q['pid'], q['season'])), index=q.index).isin(surv_keys)].copy()
    ph = ph.rename(columns={'val': 'val1', 'expo': 'expo1'})
    ph['val2'] = np.minimum(ph['val1'], R)
    ph['h'] = 2.0 / (1.0 / ph['expo1'] + 1.0 / qmin)
    if era is not None:
        s = s[(s['season'] >= era[0]) & (s['season'] <= era[1])]
        ph = ph[(ph['season'] >= era[0]) & (ph['season'] <= era[1])]
    return s.reset_index(drop=True), ph.reset_index(drop=True), R


def age_range(s):
    n = s.groupby('age').size().reindex(range(A_MIN, A_MAX + 1), fill_value=0)
    ok = n >= MIN_PAIRS
    if not ok.get(24, False):
        return None
    lo = 24
    while lo - 1 >= A_MIN and ok[lo - 1]:
        lo -= 1
    hi = 24
    while hi + 1 <= A_MAX and ok[hi + 1]:
        hi += 1
    return lo, hi


# ------------------------------------------------------------------------------------------------------------ curve core
def curve(ai, v1, v2, h, w, nA, kind, smooth=True, fill=None, fill_mask=None):
    """ai: transition index (age - lo), 0..nA-1. Returns raw deltas, smoothed deltas, cumulative curve (nA+1 ages)."""
    hw = h * w
    H = np.bincount(ai, hw, nA)
    with np.errstate(divide='ignore', invalid='ignore'):
        if kind == 'ratio':
            d = np.log(np.bincount(ai, hw * v2, nA) / np.bincount(ai, hw * v1, nA))
        else:
            d = np.bincount(ai, hw * (v2 - v1), nA) / H
    if fill is not None:
        d = np.where(fill_mask, fill, d)
        H = np.where(fill_mask & ~(H > 0), 1e-9, H)
    bad = ~np.isfinite(d)
    if bad.any():                                  # empty transition in a resample: borrow nothing, treat as 0 change
        d = np.where(bad, 0.0, d)
        H = np.where(bad, 1e-12, H)
    if smooth:
        ds = np.empty(nA)
        for i in range(nA):
            j0, j1 = max(0, i - 1), min(nA, i + 2)
            ds[i] = (H[j0:j1] * d[j0:j1]).sum() / H[j0:j1].sum()
    else:
        ds = d
    C = np.concatenate([[0.0], np.cumsum(ds)])
    return d, ds, C


def peak_decline(C, lo, kind):
    """Returns (peak age, edge flag, decline-5 age, decline-10 age); 'not reached' = last age + 1."""
    ages = lo + np.arange(len(C))
    k = int(np.argmax(C))
    edge = k == 0 or k == len(C) - 1
    th5, th10 = (np.log(0.95), np.log(0.90)) if kind == 'ratio' else (-1.0, -2.0)
    rel = C - C[k]
    out = []
    for th in (th5, th10):
        idx = np.where((np.arange(len(C)) > k) & (rel <= th + 1e-12))[0]
        out.append(int(ages[idx[0]]) if idx.size else int(ages[-1] + 1))
    return int(ages[k]), bool(edge), out[0], out[1]


def pct_of_peak(C, kind):
    return (100.0 * np.exp(C - C.max())) if kind == 'ratio' else (C - C.max())


def ci(x, lo=2.5, hi=97.5):
    x = np.asarray(x, dtype=float)
    return [float(np.percentile(x, lo)), float(np.percentile(x, hi))]


class Run:
    """One (metric, group) delta-method analysis: survivors (S) and survivors + phantoms (IMP)."""

    def __init__(self, s, ph, lo, hi, kind, fill=None, fill_mask=None):
        self.lo, self.hi, self.kind, self.nA = lo, hi, kind, hi - lo + 1
        s = s[(s['age'] >= lo) & (s['age'] <= hi)]
        ph = ph[(ph['age'] >= lo) & (ph['age'] <= hi)]
        self.ns = s.groupby('age').size().reindex(range(lo, hi + 1), fill_value=0).to_numpy()
        self.nph = ph.groupby('age').size().reindex(range(lo, hi + 1), fill_value=0).to_numpy()
        pids = np.unique(np.concatenate([s['pid'].to_numpy(), ph['pid'].to_numpy()]))
        self.nP = len(pids)
        pmap = {p: i for i, p in enumerate(pids)}
        self.S = dict(ai=(s['age'] - lo).to_numpy(), v1=s['val1'].to_numpy(float), v2=s['val2'].to_numpy(float),
                      h=s['h'].to_numpy(float), p=np.array([pmap[x] for x in s['pid']], dtype=int))
        I = {k: np.concatenate([self.S[k], v]) for k, v in (
            ('ai', (ph['age'] - lo).to_numpy()), ('v1', ph['val1'].to_numpy(float)), ('v2', ph['val2'].to_numpy(float)),
            ('h', ph['h'].to_numpy(float)), ('p', np.array([pmap[x] for x in ph['pid']], dtype=int)))}
        self.I = I
        self.fill, self.fill_mask = fill, fill_mask

    def one(self, which, w=None, smooth=True):
        D = self.S if which == 'S' else self.I
        ww = np.ones(len(D['ai'])) if w is None else w[D['p']]
        return curve(D['ai'], D['v1'], D['v2'], D['h'], ww, self.nA, self.kind, smooth, self.fill, self.fill_mask)

    def summarize(self, B, seed=1, smooth=True, which_list=('S', 'IMP')):
        rng = np.random.default_rng(seed)
        res = {}
        pts = {w: self.one(w, smooth=smooth) for w in which_list}
        draws = {w: [] for w in which_list}
        dsd = {w: [] for w in which_list}
        cur = {w: [] for w in which_list}
        for _ in range(B):
            cnt = np.bincount(rng.integers(0, self.nP, self.nP), minlength=self.nP).astype(float)
            for w in which_list:
                _, ds, C = self.one(w, cnt, smooth)
                draws[w].append(peak_decline(C, self.lo, self.kind))
                dsd[w].append(ds)
                cur[w].append(pct_of_peak(C, self.kind))
        for w in which_list:
            d, ds, C = pts[w]
            pk, edge, d5, d10 = peak_decline(C, self.lo, self.kind)
            dr = np.array([x[0] for x in draws[w]]), np.array([x[2] for x in draws[w]]), np.array([x[3] for x in draws[w]])
            dsd_ = np.array(dsd[w])
            cu = np.array(cur[w])
            to_pct = (lambda x: 100 * (np.exp(x) - 1)) if self.kind == 'ratio' else (lambda x: x)
            res[w] = dict(peak=pk, edge=edge, decl5=d5, decl10=d10,
                          peak_ci=ci(dr[0]), decl5_ci=ci(dr[1]), decl10_ci=ci(dr[2]),
                          decl5_not_reached_share=float((dr[1] > self.hi + 1).mean()),
                          peak_edge_share=float(((dr[0] == self.lo) | (dr[0] == self.hi + 1)).mean()),
                          ages=list(range(self.lo, self.hi + 2)), curve=pct_of_peak(C, self.kind).round(2).tolist(),
                          curve_ci=[ci(cu[:, i]) for i in range(cu.shape[1])],
                          step_ages=[f'{a}->{a + 1}' for a in range(self.lo, self.hi + 1)],
                          step=to_pct(ds).round(2).tolist(), step_ci=[[round(to_pct(v), 2) for v in ci(dsd_[:, i])] for i in range(self.nA)],
                          step_raw=to_pct(d).round(2).tolist(),
                          draws_peak=dr[0].tolist(), draws_decl5=dr[1].tolist())
        res['n_pairs'] = self.ns.tolist()
        res['n_phantom'] = self.nph.tolist()
        res['n_players'] = int(self.nP)
        return res


# ------------------------------------------------------------------------------------------------------------ RE model
def re_fit(cl, ai, y, k, force_fe=False):
    """Random-intercept model y = beta[age] + u_player + e, feasible GLS (within/between moments). Returns beta (k)."""
    N = len(y)
    D = np.zeros((N, k))
    D[np.arange(N), ai] = 1.0
    nP = int(cl.max()) + 1
    T = np.bincount(cl, minlength=nP).astype(float)
    ybar = np.bincount(cl, y, nP) / T
    Xbar = np.stack([np.bincount(cl, D[:, j], nP) for j in range(k)], axis=1) / T[:, None]
    yw, Xw = y - ybar[cl], D - Xbar[cl]
    bw = np.linalg.lstsq(Xw, yw, rcond=None)[0]
    rank_w = np.linalg.matrix_rank(Xw)
    s_e2 = float(((yw - Xw @ bw) ** 2).sum() / max(N - nP - rank_w, 1))
    bb = np.linalg.lstsq(Xbar, ybar, rcond=None)[0]
    s_b2 = float(((ybar - Xbar @ bb) ** 2).sum() / max(nP - k, 1))
    s_u2 = max(s_b2 - s_e2 * float(np.mean(1.0 / T)), 0.0)
    theta = 1.0 - np.sqrt(s_e2 / (s_e2 + T * s_u2)) if not force_fe else np.full(nP, 1.0 - 1e-7)
    ys = y - theta[cl] * ybar[cl]
    Xs = D - theta[cl][:, None] * Xbar[cl]
    b = np.linalg.lstsq(Xs, ys, rcond=None)[0]
    return b, bw, s_e2, s_u2


def re_peak(b, lo, kind):
    k = int(np.argmax(b))
    ages = lo + np.arange(len(b))
    edge = k == 0 or k == len(b) - 1
    out = []
    for th in ((0.95, 0.90) if kind == 'ratio' else (-1.0, -2.0)):
        cond = (b <= th * b[k] + 1e-12) if kind == 'ratio' else (b - b[k] <= th + 1e-12)
        idx = np.where((np.arange(len(b)) > k) & cond)[0]
        out.append(int(ages[idx[0]]) if idx.size else int(ages[-1] + 1))
    return int(ages[k]), bool(edge), out[0], out[1]


def re_run(t, lo, hi, kind, B, seed=1):
    """t: qualified rows of one group. Ages clipped to [lo, hi+1]."""
    q = t[t['qual']].copy()
    q['a'] = q['age'].clip(lo, hi + 1) - lo
    k = hi + 2 - lo
    pids, cl = np.unique(q['pid'].to_numpy(), return_inverse=True)
    y = q['val'].to_numpy(float)
    ai = q['a'].to_numpy()
    b, _, se2, su2 = re_fit(cl, ai, y, k)
    pk = re_peak(b, lo, kind)
    curve_ = (100 * b / b.max()) if kind == 'ratio' else (b - b.max())
    rng = np.random.default_rng(seed)
    order = np.argsort(cl, kind='stable')
    starts = np.searchsorted(cl[order], np.arange(len(pids)))
    lens = np.bincount(cl, minlength=len(pids))
    draws = []
    for _ in range(B):
        dr = rng.integers(0, len(pids), len(pids))
        idx = np.concatenate([order[starts[p]:starts[p] + lens[p]] for p in dr])
        ncl = np.repeat(np.arange(len(dr)), lens[dr])
        bb = re_fit(ncl, ai[idx], y[idx], k)[0]
        draws.append(re_peak(bb, lo, kind))
    dr = np.array(draws)
    return dict(peak=pk[0], edge=pk[1], decl5=pk[2], decl10=pk[3], peak_ci=ci(dr[:, 0]), decl5_ci=ci(dr[:, 2]),
                decl10_ci=ci(dr[:, 3]), ages=list(range(lo, hi + 2)), curve=np.round(curve_, 2).tolist(),
                n_rows=int(len(q)), n_players=int(len(pids)), sigma_e=float(np.sqrt(se2)), sigma_u=float(np.sqrt(su2)))


# ------------------------------------------------------------------------------------------------------------ reading
def fmt_age(a, hi):
    return f'>{hi + 1}' if a > hi + 1 else str(int(a))


def fmt_ci(c, hi):
    return f'[{fmt_age(round(c[0]), hi)}, {fmt_age(round(c[1]), hi)}]'


def readable(r, hi):
    pk_ok = (not r['edge']) and (r['peak_ci'][1] - r['peak_ci'][0] <= 4)
    dc_ok = (r['decl5_ci'][1] - r['decl5_ci'][0] <= 4) and (r['decl5_ci'][1] <= hi + 1)
    return pk_ok, dc_ok


def era_verdict(e1, e2):
    def inside(x, c):
        return c[0] <= x <= c[1]
    a = inside(e1['peak'], e2['peak_ci']) and inside(e2['peak'], e1['peak_ci']) and \
        inside(e1['decl5'], e2['decl5_ci']) and inside(e2['decl5'], e1['decl5_ci'])
    if a:
        return 'same'
    dp = not inside(e1['peak'], e2['peak_ci']) and not inside(e2['peak'], e1['peak_ci'])
    dd = not inside(e1['decl5'], e2['decl5_ci']) and not inside(e2['decl5'], e1['decl5_ci'])
    return 'differs' if (dp or dd) else 'unclear'


# ------------------------------------------------------------------------------------------------------------ real run
def load_inputs():
    A = pd.read_pickle(os.path.join(CACHE, 'tierA.pkl'))
    Bdf = pd.read_csv(SEASON_FILE)
    Bdf = Bdf[(Bdf['season_start'] >= 2010) & (Bdf['season_start'] <= LAST['B'])].copy()
    Bdf['grp'] = np.where(Bdf['position'] == 'D', 'D', 'F')
    A = A[(A['season_start'] >= 2017) & (A['season_start'] <= LAST['A'])]
    return A, Bdf


def analyze_one(key, tier, kind, label, A, Bdf, P):
    out = {}
    tab = make_table(key, A, Bdf)
    for g in ('F', 'D'):
        t = tab[tab['grp'] == g]
        qmin = qmin_for(key)
        s, ph, R = make_pairs(t, LAST[tier], qmin)
        rg = age_range(s)
        if rg is None:
            out[g] = {'error': 'no 24->25 transition with enough pairs'}
            continue
        lo, hi = rg
        run = Run(s, ph, lo, hi, kind)
        r = run.summarize(B_MAIN)
        r['range'] = [lo, hi]
        r['R10'] = R
        r['n_qual_seasons'] = int(t['qual'].sum())
        r['RE'] = re_run(t, lo, hi, kind, B_RE)
        # sensitivities
        sens = {}
        sens['unsmoothed'] = {w: {k_: v for k_, v in run.summarize(B_SENS, smooth=False)[w].items()
                                  if k_ in ('peak', 'edge', 'decl5', 'decl10', 'peak_ci', 'decl5_ci')} for w in ('S', 'IMP')}
        s25, ph25, R25 = make_pairs(t, LAST[tier], qmin, rpct=25)
        r25 = Run(s25, ph25, lo, hi, kind).summarize(B_SENS, which_list=('IMP',))['IMP']
        sens['R25'] = {k_: r25[k_] for k_ in ('peak', 'edge', 'decl5', 'decl10', 'peak_ci', 'decl5_ci')}
        sens['R25']['R'] = R25
        st = Run(s[s['same']], ph, lo, hi, kind).summarize(B_SENS)
        sens['same_team'] = {w: {k_: st[w][k_] for k_ in ('peak', 'edge', 'decl5', 'decl10', 'peak_ci', 'decl5_ci')}
                             for w in ('S', 'IMP')}
        sens['same_team']['n_pairs'] = int(s['same'].sum())
        if tier == 'A' and not key.endswith('toi'):
            t5 = make_table(key, A, Bdf, min5=500.0)
            t5 = t5[t5['grp'] == g]
            s5_, ph5, _ = make_pairs(t5, LAST[tier], 500.0)
            rg5 = (max(lo, (age_range(s5_) or (lo, hi))[0]), min(hi, (age_range(s5_) or (lo, hi))[1]))
            r5 = Run(s5_, ph5, rg5[0], rg5[1], kind).summarize(B_SENS)
            sens['min500'] = {w: {k_: r5[w][k_] for k_ in ('peak', 'edge', 'decl5', 'decl10', 'peak_ci', 'decl5_ci')}
                              for w in ('S', 'IMP')}
            sens['min500']['range'] = list(rg5)
        r['sens'] = sens
        # eras
        full_raw = {w: run.one(w)[0] for w in ('S', 'IMP')}
        eras = {}
        for ei, era in enumerate(ERAS[tier]):
            se, phe, _ = make_pairs(t, LAST[tier], qmin, era=era)
            se_r = se[(se['age'] >= lo) & (se['age'] <= hi)]
            n_era = se_r.groupby('age').size().reindex(range(lo, hi + 1), fill_value=0).to_numpy()
            mask = n_era < MIN_PAIRS_ERA
            er = {}
            for w in ('S', 'IMP'):
                rr = Run(se, phe, lo, hi, kind, fill=full_raw[w], fill_mask=mask).summarize(B_SENS, which_list=(w,))[w]
                er[w] = {k_: rr[k_] for k_ in ('peak', 'edge', 'decl5', 'decl10', 'peak_ci', 'decl5_ci', 'curve')}
            er['n_pairs'] = n_era.tolist()
            er['filled'] = [f'{lo + i}->{lo + i + 1}' for i in np.where(mask)[0]]
            er['years'] = [f'{era[0]}-{str(era[0] + 1)[2:]}', f'{era[1]}-{str(era[1] + 1)[2:]}']
            eras[f'era{ei + 1}'] = er
        eras['verdict'] = {w: era_verdict(eras['era1'][w], eras['era2'][w]) for w in ('S', 'IMP')}
        r['eras'] = eras
        out[g] = r
        print_one(key, label, g, r, P)
    # F vs D
    if 'F' in out and 'D' in out and 'error' not in out['F'] and 'error' not in out['D']:
        fd = {}
        for w in ('S', 'IMP'):
            dp = np.array(out['D'][w]['draws_peak']) - np.array(out['F'][w]['draws_peak'])
            dd = np.array(out['D'][w]['draws_decl5']) - np.array(out['F'][w]['draws_decl5'])
            fd[w] = dict(peak_diff=out['D'][w]['peak'] - out['F'][w]['peak'], peak_diff_ci=ci(dp),
                         decl5_diff=out['D'][w]['decl5'] - out['F'][w]['decl5'], decl5_diff_ci=ci(dd))
        out['D_minus_F'] = fd
        P(f"  D minus F ({label}): IMP peak {fd['IMP']['peak_diff']:+d} {np.round(fd['IMP']['peak_diff_ci'], 1).tolist()}, "
          f"decline {fd['IMP']['decl5_diff']:+d} {np.round(fd['IMP']['decl5_diff_ci'], 1).tolist()} | "
          f"S peak {fd['S']['peak_diff']:+d} {np.round(fd['S']['peak_diff_ci'], 1).tolist()}, "
          f"decline {fd['S']['decl5_diff']:+d} {np.round(fd['S']['decl5_diff_ci'], 1).tolist()}")
    return out


def print_one(key, label, g, r, P):
    lo, hi = r['range']
    unit = '%/yr' if key != 'A_xgs' else 'pt/yr'
    P(f'\n=== {key} {label} | {g} | ages {lo}..{hi + 1} | qualified seasons {r["n_qual_seasons"]}, players in pairs {r["n_players"]}, '
      f'R10 = {r["R10"]:.3f}')
    P('  pairs per transition: ' + ' '.join(f'{lo + i}:{n}' for i, n in enumerate(r['n_pairs'])))
    P('  phantoms per transition: ' + ' '.join(f'{lo + i}:{n}' for i, n in enumerate(r['n_phantom'])))
    for w in ('S', 'IMP'):
        x = r[w]
        pk_ok, dc_ok = readable(x, hi)
        P(f'  {w:3s} peak {x["peak"]}{" (EDGE)" if x["edge"] else ""} {fmt_ci(x["peak_ci"], hi)} | decline-5 {fmt_age(x["decl5"], hi)} '
          f'{fmt_ci(x["decl5_ci"], hi)} | clear-10 {fmt_age(x["decl10"], hi)} {fmt_ci(x["decl10_ci"], hi)} | '
          f'peak readable {pk_ok}, decline readable {dc_ok} | not-reached share {x["decl5_not_reached_share"]:.2f}')
        P(f'      curve ({"% of peak" if key != "A_xgs" else "pts below peak"}): ' +
          ' '.join(f'{a}:{v:.1f}' for a, v in zip(x['ages'], x['curve'])))
        P(f'      step {unit} (smoothed): ' + ' '.join(f'{s.split("->")[0]}:{v:+.1f}' for s, v in zip(x['step_ages'], x['step'])))
    re_ = r['RE']
    P(f'  RE  peak {re_["peak"]}{" (EDGE)" if re_["edge"] else ""} {fmt_ci(re_["peak_ci"], hi)} | decline-5 {fmt_age(re_["decl5"], hi)} '
      f'{fmt_ci(re_["decl5_ci"], hi)} | clear-10 {fmt_age(re_["decl10"], hi)} | rows {re_["n_rows"]}, sigma_u {re_["sigma_u"]:.3f}, '
      f'sigma_e {re_["sigma_e"]:.3f}')
    P('      curve: ' + ' '.join(f'{a}:{v:.1f}' for a, v in zip(re_['ages'], re_['curve'])))
    pks = [r['S']['peak'], r['IMP']['peak'], re_['peak']]
    P(f'  correction moves it: peak {r["IMP"]["peak"] - r["S"]["peak"]:+d}, decline-5 {r["IMP"]["decl5"] - r["S"]["decl5"]:+d}'
      f' | method-robust (S/IMP/RE peaks within 2 y): {max(pks) - min(pks) <= 2}')
    for name, sv in r['sens'].items():
        if name == 'R25':
            P(f'  sens R25 (R={sv["R"]:.3f}) IMP: peak {sv["peak"]} {fmt_ci(sv["peak_ci"], hi)}, decline-5 {fmt_age(sv["decl5"], hi)} '
              f'{fmt_ci(sv["decl5_ci"], hi)}')
            continue
        extra = f' (n pairs {sv["n_pairs"]})' if 'n_pairs' in sv else (f' (range {sv["range"]})' if 'range' in sv else '')
        P(f'  sens {name}{extra}: ' + ' | '.join(
            f'{w} peak {sv[w]["peak"]}{"E" if sv[w]["edge"] else ""} {fmt_ci(sv[w]["peak_ci"], hi)} decline-5 {fmt_age(sv[w]["decl5"], hi)} '
            f'{fmt_ci(sv[w]["decl5_ci"], hi)}' for w in ('S', 'IMP')))
    e = r['eras']
    for en in ('era1', 'era2'):
        x = e[en]
        P(f'  {en} {x["years"][0]}..{x["years"][1]} first seasons (filled: {",".join(x["filled"]) or "none"}): ' + ' | '.join(
            f'{w} peak {x[w]["peak"]}{"E" if x[w]["edge"] else ""} {fmt_ci(x[w]["peak_ci"], hi)} decline-5 {fmt_age(x[w]["decl5"], hi)} '
            f'{fmt_ci(x[w]["decl5_ci"], hi)}' for w in ('S', 'IMP')))
    P(f'  era verdict: S {e["verdict"]["S"]}, IMP {e["verdict"]["IMP"]}')


def real():
    os.makedirs(OUT, exist_ok=True)
    A, Bdf = load_inputs()
    lines = []

    def P(s=''):
        print(s, flush=True)
        lines.append(s)
    P(f'Tier A player-seasons {len(A)} ({A["season_start"].min()}-{A["season_start"].max()}); Tier B {len(Bdf)} '
      f'({Bdf["season_start"].min()}-{Bdf["season_start"].max()})')
    res = {}
    rows = []
    for key, tier, kind, label in METRICS:
        res[key] = analyze_one(key, tier, kind, label, A, Bdf, P)
        for g in ('F', 'D'):
            r = res[key].get(g, {})
            if 'error' in r or not r:
                continue
            for w in ('S', 'IMP'):
                for a, v, c in zip(r[w]['ages'], r[w]['curve'], r[w]['curve_ci']):
                    rows.append(dict(metric=key, group=g, method=w, age=a, value=v, lo95=round(c[0], 2), hi95=round(c[1], 2)))
            for a, v in zip(r['RE']['ages'], r['RE']['curve']):
                rows.append(dict(metric=key, group=g, method='RE', age=a, value=v, lo95=np.nan, hi95=np.nan))
    # summary + reading rules
    P('\n=== SUMMARY (IMP headline; S and RE alongside) ===')
    P(f'{"metric":9s} grp | {"IMP peak [CI]":>16s} {"IMP decl5 [CI]":>18s} {"IMP decl10":>10s} | {"S peak":>12s} {"S decl5":>14s} | '
      f'{"RE pk/d5":>9s} | readable pk/dc | robust')
    verdict = {}
    for key, tier, kind, label in METRICS:
        for g in ('F', 'D'):
            r = res[key].get(g, {})
            if not r or 'error' in r:
                continue
            hi = r['range'][1]
            I, S, RE = r['IMP'], r['S'], r['RE']
            pk_ok, dc_ok = readable(I, hi)
            robust = max(I['peak'], S['peak'], RE['peak']) - min(I['peak'], S['peak'], RE['peak']) <= 2
            verdict[(key, g)] = dict(pk_ok=pk_ok, dc_ok=dc_ok, robust=robust,
                                     spread=max(I['peak'], S['peak'], RE['peak']) - min(I['peak'], S['peak'], RE['peak']))
            P(f'{key:9s} {g}   | {I["peak"]:>3d}{"E" if I["edge"] else " "} {fmt_ci(I["peak_ci"], hi):>11s} '
              f'{fmt_age(I["decl5"], hi):>4s} {fmt_ci(I["decl5_ci"], hi):>12s} {fmt_age(I["decl10"], hi):>10s} | '
              f'{S["peak"]:>3d}{"E" if S["edge"] else " "} {fmt_ci(S["peak_ci"], hi):>8s} {fmt_age(S["decl5"], hi):>4s} '
              f'{fmt_ci(S["decl5_ci"], hi):>9s} | {RE["peak"]:>3d}/{fmt_age(RE["decl5"], hi):>4s} | {str(pk_ok):>5s}/{str(dc_ok):5s} | {robust}')
    P('\n=== ANSWER PER GROUP (PREREG reading rule) ===')
    for g in ('F', 'D'):
        a = verdict.get(('A_pts60', g))
        b = verdict.get(('A_xgs', g))
        ok = [m for m, v in (('5v5 points/60', a), ('5v5 xG share', b)) if v and v['pk_ok']]
        cant = (not ok) or (a and b and a['spread'] > 3 and b['spread'] > 3)
        if cant:
            P(f'{g}: CAN\'T TELL (readable primary peaks: {ok or "none"})')
        elif len(ok) == 2:
            P(f'{g}: PASS, answer stated for both primary metrics')
        else:
            P(f'{g}: answer stated for {ok[0]} only')
    with open(os.path.join(OUT, 'results.json'), 'w') as f:
        json.dump(res, f, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    pd.DataFrame(rows).to_csv(os.path.join(OUT, 'curves.csv'), index=False)
    print('wrote out/results.json, out/curves.csv')


# ------------------------------------------------------------------------------------------------------------ synthetic
def true_f(a, flat=False):
    a = np.asarray(a, dtype=float)
    if flat:
        return np.zeros_like(a)
    up = -0.05 * np.clip(25 - a, 0, None)
    dn = -0.02 * np.clip(np.minimum(a, 30) - 27, 0, None) - 0.06 * np.clip(a - 30, 0, None)
    return up + dn


def simulate(scheme, n=1500, seed=11, flat=False):
    """Careers from entry age 18-24 to 38. scheme 'none' (all observed) or 'surv' (survivor mechanism). Returns table."""
    rng = np.random.default_rng(seed)
    rows = []
    base = 2.0
    for p in range(n):
        tau = rng.normal(0, 0.25)
        e = int(rng.integers(18, 25))
        birth = int(rng.integers(1960, 2000))
        for a in range(e, 39):
            m = float(rng.uniform(400, 1200))
            lam = base * np.exp(tau + true_f(a, flat)) * m / 60.0
            obs = rng.poisson(lam) / (m / 60.0) / base
            if scheme == 'surv' and a > e:
                haz = min(0.6, 0.06 * max(0, a - 30))
                if rng.random() < haz:
                    break                                        # random retirement (not observed next season)
                if obs < np.exp(-0.45) and rng.random() < 0.85:
                    rows.append((p, birth + a, a, 'F', 'X', obs, m, False))   # played, did not qualify; career ends
                    break
            rows.append((p, birth + a, a, 'F', 'X', obs, m, True))
    return pd.DataFrame(rows, columns=['pid', 'season', 'age', 'grp', 'teams', 'val', 'expo', 'qual'])


def synth():
    os.makedirs(OUT, exist_ok=True)
    ok_all = True
    ages = np.arange(A_MIN, A_MAX + 2)
    tf = true_f(ages)
    t_pk = (25, 27)
    t_d5 = int(ages[np.where((ages > 27) & (tf <= np.log(0.95)))[0][0]])
    t_d10 = int(ages[np.where((ages > 27) & (tf <= np.log(0.90)))[0][0]])
    print(f'TRUE curve: plateau 25-27, 5%-below-peak age {t_d5}, 10% age {t_d10}')
    print('true % of peak: ' + ' '.join(f'{a}:{100 * np.exp(v):.1f}' for a, v in zip(ages, tf)))
    # RE fitter vs within estimator
    t = simulate('none', n=400, seed=3)
    t = t[(t['age'] >= 19) & (t['age'] <= 38)]
    _, cl = np.unique(t['pid'], return_inverse=True)
    ai = (t['age'] - 19).to_numpy()
    b_fe, bw, _, _ = re_fit(cl, ai, t['val'].to_numpy(float), 20, force_fe=True)
    dif = np.abs((b_fe - b_fe[6]) - (bw - bw[6])).max()
    print(f'RE fitter with theta -> 1 vs within estimator, max |difference of age effects| = {dif:.2e}  '
          f'{"OK" if dif < 1e-3 else "FAIL"}')
    ok_all &= dif < 1e-3
    for scheme, flat in (('none', False), ('surv', False), ('none', True)):
        t = simulate(scheme, flat=flat)
        last = int(t['season'].max())
        s, ph, R = make_pairs(t, last, 250.0)
        rg = age_range(s)
        lo, hi = rg
        run = Run(s, ph, lo, hi, 'ratio')
        B = 200
        r = run.summarize(B)
        re_ = re_run(t, lo, hi, 'ratio', 50)
        name = f'{scheme}{" FLAT" if flat else ""}'
        print(f'\n--- synth {name}: seasons {len(t)}, qualified {int(t["qual"].sum())}, pairs {len(s)}, phantoms {len(ph)}, '
              f'range {lo}..{hi + 1}')
        for w in ('S', 'IMP'):
            x = r[w]
            print(f'  {w:3s} peak {x["peak"]} {x["peak_ci"]} decline-5 {x["decl5"]} {x["decl5_ci"]} clear-10 {x["decl10"]} '
                  f'not-reached share {x["decl5_not_reached_share"]:.2f}')
            print('      curve: ' + ' '.join(f'{a}:{v:.1f}' for a, v in zip(x['ages'], x['curve'])))
        print(f'  RE  peak {re_["peak"]} {re_["peak_ci"]} decline-5 {re_["decl5"]} clear-10 {re_["decl10"]}')
        print('      curve: ' + ' '.join(f'{a}:{v:.1f}' for a, v in zip(re_['ages'], re_['curve'])))
        if flat:
            share = r['S']['decl5_not_reached_share']
            ok = share >= 0.80
            print(f'  CHECK (c) flat: S no 5% decline in {share:.0%} of draws (need >= 80%): {"OK" if ok else "FAIL"}')
            ok_all &= ok
        elif scheme == 'none':
            for w, pk, d5 in (('S', r['S']['peak'], r['S']['decl5']), ('IMP', r['IMP']['peak'], r['IMP']['decl5']),
                              ('RE', re_['peak'], re_['decl5'])):
                ok = (t_pk[0] - 1 <= pk <= t_pk[1] + 1) and abs(d5 - t_d5) <= 1
                print(f'  CHECK (a) {w}: peak {pk} in 24-28 and decline-5 {d5} within 1 of {t_d5}: {"OK" if ok else "FAIL"}')
                ok_all &= ok
        else:
            pk = 26
            def at(x, age):
                return np.log(np.array(x['curve']) / 100.0)[x['ages'].index(age)]
            # curves are relative to their own max; compare decline from age 26 to 31 (peak + 5)
            s_drop = at(r['S'], 31) - at(r['S'], pk)
            true_drop = true_f(31) - true_f(pk)
            ok = s_drop > true_drop
            print(f'  CHECK (b) survivor bias reproduced: S change 26->31 {100 * (np.exp(s_drop) - 1):+.1f}% vs true '
                  f'{100 * (np.exp(true_drop) - 1):+.1f}% (S must decline less): {"OK" if ok else "FAIL"}')
            ok_all &= ok
            print('  reported: change from 26 to each age (S / IMP / RE / true):')
            for age in range(26, hi + 2):
                vals = [100 * (np.exp(at(r[w], age) - at(r[w], pk)) - 1) for w in ('S', 'IMP')]
                rec = np.array(re_['curve'])
                rv = 100 * (rec[re_['ages'].index(age)] / rec[re_['ages'].index(pk)] - 1)
                tv = 100 * (np.exp(true_f(age) - true_f(pk)) - 1)
                between = min(vals) <= tv <= max(vals)
                print(f'    {age}: S {vals[0]:+6.1f}  IMP {vals[1]:+6.1f}  RE {rv:+6.1f}  true {tv:+6.1f}  truth between S and IMP: {between}')
    print(f'\nSYNTH MUST-CHECKS: {"ALL OK" if ok_all else "FAILED"}')


if __name__ == '__main__':
    if '--synth' in sys.argv:
        synth()
    else:
        real()
