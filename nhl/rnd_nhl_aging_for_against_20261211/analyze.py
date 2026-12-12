#!/usr/bin/env python3
"""analyze.py -- NHL aging part 2: chances FOR vs AGAINST by age, and linemate-adjusted age curves (R&D 2026-12-11).
Pre-registration: PREREG.md (read it first).

    ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/analyze.py --synth > out/synth.txt
    ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/analyze.py --check > out/check.txt  # build check
    OMP_NUM_THREADS=4 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/analyze.py > out/analyze.txt

Reuses the aging study's delta-method core (nhl/rnd_nhl_aging_20261209/analyze.py: curve, peak_decline, age_range,
re_fit). S = survivors (central line), IMP = S + phantom next seasons for leavers (band), RE = random-intercept check.
W1 = cumulative change of the smoothed curve from age 24 to 30, W2 = 30 to 34 (or the range end).
Q2: beta from weighted LS of log(rel_{y+1}/rel_y) on log(LQ_{y+1}/LQ_y) + age-transition dummies (re-estimated in every
bootstrap draw); adjusted rel_{y+1} = rel_{y+1} * (LQ_y/LQ_{y+1})^beta; same delta method on the adjusted pairs.
Input: cache/tier.pkl (build.py). Writes out/results.json, out/curves.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'nhl', 'rnd_nhl_aging_20261209'))
import analyze as AG  # noqa: E402  (aging study: curve, peak_decline, age_range, re_fit, ci)

OUT = os.path.join(HERE, 'out')
CACHE = os.path.join(HERE, 'cache')
LAST = 2025
QMIN = 250.0
B_MAIN, B_SENS, B_RE = 1000, 500, 200
W1 = (24, 30)
W2 = (30, 34)
MARGIN = 3.0          # Q1 "holds" band, +/- % (ratio metrics)

# key: (numerator column, kind, orient (+1 higher is better), LQ column stem, QoC column stem, label)
METRICS = {
    'PTS': ('pts5', 'ratio', +1, 'PTS', 'FA', '5v5 points/60'),
    'FF': ('FF', 'ratio', +1, 'FF', 'FA', 'on-ice Fenwick for/60'),
    'FA': ('FA', 'ratio', -1, 'FA', 'FF', 'on-ice Fenwick against/60'),
    'CF': ('CF', 'ratio', +1, 'CF', 'CA', 'on-ice Corsi for/60'),
    'CA': ('CA', 'ratio', -1, 'CA', 'CF', 'on-ice Corsi against/60'),
    'FFPCT': (None, 'share', +1, None, None, 'on-ice Fenwick share (points)'),
    'XGF': ('xgf', 'ratio', +1, None, None, 'EXPLORATORY on-ice xG for/60'),
    'XGA': ('xga', 'ratio', -1, None, None, 'EXPLORATORY on-ice xG against/60'),
    'XGS': (None, 'share', +1, None, None, 'EXPLORATORY on-ice xG share (points)'),
}


# ------------------------------------------------------------------------------------------------------------ tables
def make_table(T, key, min5=QMIN, lq='K250'):
    num, kind, orient, lqs, qcs, _ = METRICS[key]
    d = T.copy()
    if key == 'FFPCT':
        tot = d['FF'] + d['FA']
        d['val'] = np.where(tot > 0, 100.0 * d['FF'] / tot.where(tot > 0, 1), 50.0)
    elif key == 'XGS':
        tot = d['xgf'] + d['xga']
        d['val'] = np.where(tot > 0, 100.0 * d['xgf'] / tot.where(tot > 0, 1), 50.0)
    else:
        d['val'] = AG._rel(d, num, 'toi5')
    d['expo'], d['qual'] = d['toi5'], d['toi5'] >= min5
    if lqs is not None:
        d['lq'] = d[f'LQ_{lqs}_{lq}'] if lq != 'prev' else d[f'LQ_prev_{lqs}']
        d['qoc'] = d[f'QOC_{qcs}_K250'] if lq != 'prev' else np.nan
    else:
        d['lq'] = np.nan
        d['qoc'] = np.nan
    t = d[['player_id', 'season_start', 'age', 'grp', 'teams', 'val', 'expo', 'qual', 'lq', 'qoc']].rename(
        columns={'player_id': 'pid', 'season_start': 'season'})
    t['teams'] = t['teams'].astype(str)
    return t[np.isfinite(t['val'])].reset_index(drop=True)


def make_pairs(t, orient, last=LAST, qmin=QMIN, rpct=10):
    """Survivor pairs (with lq/qoc both seasons) and phantom pairs. Lower-is-better metrics: phantom = max(own, R90)."""
    q = t[t['qual']]
    nxt = q[['pid', 'season', 'val', 'expo', 'teams', 'lq', 'qoc']].copy()
    nxt['season'] -= 1
    s = q.merge(nxt, on=['pid', 'season'], suffixes=('1', '2'))
    s['h'] = 2.0 / (1.0 / s['expo1'] + 1.0 / s['expo2'])
    s['same'] = (s['teams1'] == s['teams2']) & ~s['teams1'].str.contains(',')
    R = float(np.percentile(q['val'], rpct if orient > 0 else 100 - rpct))
    keys = set(zip(s['pid'], s['season']))
    ph = q[(q['season'] + 1 <= last) & ~pd.Series(list(zip(q['pid'], q['season'])), index=q.index).isin(keys)].copy()
    ph = ph.rename(columns={'val': 'val1', 'expo': 'expo1'})
    ph['val2'] = np.minimum(ph['val1'], R) if orient > 0 else np.maximum(ph['val1'], R)
    ph['h'] = 2.0 / (1.0 / ph['expo1'] + 1.0 / qmin)
    return s.reset_index(drop=True), ph.reset_index(drop=True), R


# ------------------------------------------------------------------------------------------------------------ core
def wls_beta(y, X, w):
    sw = np.sqrt(w)
    b = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
    return b


class Q2Run:
    """Survivor + phantom pairs of one (metric, group) over the age range; raw and adjusted S / IMP curves per draw."""

    def __init__(self, s, ph, lo, hi, kind, adjust=('lq',), need_lq=True, orient=+1):
        self.lo, self.hi, self.kind, self.nA = lo, hi, kind, hi - lo + 1
        self.orient = orient
        s = s[(s['age'] >= lo) & (s['age'] <= hi)].copy()
        ph = ph[(ph['age'] >= lo) & (ph['age'] <= hi)]
        self.adjust = tuple(adjust) if need_lq else ()
        if self.adjust:
            ok = np.ones(len(s), bool)
            for c in self.adjust:
                ok &= np.isfinite(s[c + '1']) & np.isfinite(s[c + '2']) & (s[c + '1'] > 0) & (s[c + '2'] > 0)
            self.n_dropped_lq = int((~ok).sum())
            s = s[ok]
        else:
            self.n_dropped_lq = 0
        self.ns = s.groupby('age').size().reindex(range(lo, hi + 1), fill_value=0).to_numpy()
        self.nph = ph.groupby('age').size().reindex(range(lo, hi + 1), fill_value=0).to_numpy()
        pids = np.unique(np.concatenate([s['pid'].to_numpy(), ph['pid'].to_numpy()]))
        self.nP = len(pids)
        self.nP_surv = int(s['pid'].nunique())
        pm = {p: i for i, p in enumerate(pids)}
        self.ai = (s['age'] - lo).to_numpy()
        self.v1, self.v2, self.h = (s[c].to_numpy(float) for c in ('val1', 'val2', 'h'))
        self.p = np.array([pm[x] for x in s['pid']], dtype=int)
        self.dq = np.stack([np.log(s[c + '2'].to_numpy(float) / s[c + '1'].to_numpy(float)) for c in self.adjust], axis=1) \
            if self.adjust else np.zeros((len(s), 0))
        self.ph_ai = (ph['age'] - lo).to_numpy()
        self.ph_v1, self.ph_v2, self.ph_h = (ph[c].to_numpy(float) for c in ('val1', 'val2', 'h'))
        self.ph_p = np.array([pm[x] for x in ph['pid']], dtype=int)
        self.fitmask = (self.v1 > 0) & (self.v2 > 0)
        self.n_zero = int((~self.fitmask).sum())

    def beta(self, w):
        m = self.fitmask & (w > 0)
        y = (np.log(self.v2[m] / self.v1[m]) if self.kind == 'ratio' else (self.v2[m] - self.v1[m]))
        D = np.zeros((m.sum(), self.nA))
        D[np.arange(m.sum()), self.ai[m]] = 1.0
        X = np.concatenate([D, self.dq[m]], axis=1)
        b = wls_beta(y, X, (self.h * w)[m])
        return b[self.nA:]

    def curves(self, cnt, smooth=True):
        """Returns dict: C for S_raw, S_adj, IMP_raw, IMP_adj, and beta."""
        w = cnt[self.p]
        wph = cnt[self.ph_p]
        out = {}
        _, _, out['S_raw'] = AG.curve(self.ai, self.v1, self.v2, self.h, w, self.nA, self.kind, smooth)
        ai_i = np.concatenate([self.ai, self.ph_ai])
        v1_i = np.concatenate([self.v1, self.ph_v1])
        h_i = np.concatenate([self.h, self.ph_h])
        w_i = np.concatenate([w, wph])
        _, _, out['IMP_raw'] = AG.curve(ai_i, v1_i, np.concatenate([self.v2, self.ph_v2]), h_i, w_i, self.nA, self.kind, smooth)
        if self.adjust:
            b = self.beta(w)
            if self.kind == 'ratio':
                v2a = self.v2 * np.exp(-(self.dq @ b))
            else:
                v2a = self.v2 - self.dq @ b
            _, _, out['S_adj'] = AG.curve(self.ai, self.v1, v2a, self.h, w, self.nA, self.kind, smooth)
            _, _, out['IMP_adj'] = AG.curve(ai_i, v1_i, np.concatenate([v2a, self.ph_v2]), h_i, w_i, self.nA, self.kind, smooth)
            out['beta'] = b
        return out

    def window(self, C, a0, a1):
        a1 = min(a1, self.hi + 1)
        if a0 < self.lo or a0 > self.hi + 1:
            return np.nan
        x = C[a1 - self.lo] - C[a0 - self.lo]
        return 100 * (np.exp(x) - 1) if self.kind == 'ratio' else x

    def summarize(self, B, seed=1, smooth=True):
        rng = np.random.default_rng(seed)
        pt = self.curves(np.ones(self.nP), smooth)
        names = [k for k in pt if k != 'beta']
        res = {'point': {}, 'draws': {}}

        def quantities(cv):
            q = {}
            for k in names:
                q[f'{k}_W1'] = self.window(cv[k], *W1)
                q[f'{k}_W2'] = self.window(cv[k], *W2)
                pk, edge, d5, d10 = AG.peak_decline(cv[k] * self.orient, self.lo, self.kind)   # best age (lowest for 'against')
                q[f'{k}_peak'], q[f'{k}_decl5'] = pk, d5
            if 'beta' in cv:
                for i, c in enumerate(self.adjust):
                    q[f'beta_{c}'] = float(cv['beta'][i])
            return q
        res['point'] = quantities(pt)
        res['curve'] = {k: (AG.pct_of_peak(pt[k], self.kind)).round(2).tolist() for k in names}
        res['cum'] = {k: ((100 * (np.exp(pt[k]) - 1)) if self.kind == 'ratio' else pt[k]).round(2).tolist() for k in names}
        dr = {k: [] for k in res['point']}
        for _ in range(B):
            cnt = np.bincount(rng.integers(0, self.nP, self.nP), minlength=self.nP).astype(float)
            q = quantities(self.curves(cnt, smooth))
            for k, v in q.items():
                dr[k].append(v)
        res['draws'] = {k: np.array(v) for k, v in dr.items()}
        res['ci'] = {k: AG.ci(v[np.isfinite(v)]) if np.isfinite(v).any() else [np.nan, np.nan] for k, v in res['draws'].items()}
        if self.adjust:
            for m in ('S', 'IMP'):
                d = res['draws'][f'{m}_adj_W1'] - res['draws'][f'{m}_raw_W1']
                res['point'][f'{m}_diff_W1'] = res['point'][f'{m}_adj_W1'] - res['point'][f'{m}_raw_W1']
                res['ci'][f'{m}_diff_W1'] = AG.ci(d)
                with np.errstate(divide='ignore', invalid='ignore'):
                    sh = res['draws'][f'{m}_adj_W1'] / res['draws'][f'{m}_raw_W1']
                res['point'][f'{m}_share_W1'] = res['point'][f'{m}_adj_W1'] / res['point'][f'{m}_raw_W1']
                res['ci'][f'{m}_share_W1'] = AG.ci(sh[np.isfinite(sh)])
        res['ages'] = list(range(self.lo, self.hi + 2))
        res['n_pairs'] = self.ns.tolist()
        res['n_phantom'] = self.nph.tolist()
        res['n_players'] = self.nP
        res['n_players_surv'] = self.nP_surv
        res['n_dropped_lq'] = self.n_dropped_lq
        res['n_zero_rate'] = self.n_zero
        del res['draws']
        return res


def re_window(t, lo, hi, kind, B, seed=1):
    """RE (aging study's re_fit) W1/W2 with a player bootstrap."""
    q = t[t['qual']].copy()
    q['a'] = q['age'].clip(lo, hi + 1) - lo
    k = hi + 2 - lo
    pids, cl = np.unique(q['pid'].to_numpy(), return_inverse=True)
    y = q['val'].to_numpy(float)
    ai = q['a'].to_numpy()

    def wins(b):
        out = []
        for a0, a1 in (W1, W2):
            a1 = min(a1, hi + 1)
            if kind == 'ratio':
                out.append(100 * (b[a1 - lo] / b[a0 - lo] - 1))
            else:
                out.append(b[a1 - lo] - b[a0 - lo])
        return out
    b = AG.re_fit(cl, ai, y, k)[0]
    pt = wins(b)
    rng = np.random.default_rng(seed)
    order = np.argsort(cl, kind='stable')
    starts = np.searchsorted(cl[order], np.arange(len(pids)))
    lens = np.bincount(cl, minlength=len(pids))
    draws = []
    for _ in range(B):
        dr = rng.integers(0, len(pids), len(pids))
        idx = np.concatenate([order[starts[p]:starts[p] + lens[p]] for p in dr])
        ncl = np.repeat(np.arange(len(dr)), lens[dr])
        draws.append(wins(AG.re_fit(ncl, ai[idx], y[idx], k)[0]))
    dr = np.array(draws)
    return dict(W1=pt[0], W2=pt[1], W1_ci=AG.ci(dr[:, 0]), W2_ci=AG.ci(dr[:, 1]),
                curve=(100 * b / b.max() if kind == 'ratio' else b - b.max()).round(2).tolist())


# ------------------------------------------------------------------------------------------------------------ rules
def q1_label(c, kind='ratio', orient=+1):
    lo, hi = c
    if hi < 0:
        return 'improves' if orient < 0 else 'falls'
    if lo > 0:
        return 'gets worse' if orient < 0 else 'rises'
    if kind == 'ratio' and lo >= -MARGIN and hi <= MARGIN:
        return 'holds'
    return 'unclear'


def share_cat(x):
    if not np.isfinite(x):
        return 'n/a'
    return 'survives' if x >= 0.75 else ('part explained' if x >= 0.25 else 'mostly explained')


def q2_label(pt_share, ci_share, raw_ci, adj_ci, kind, orient):
    if raw_ci[0] <= 0 <= raw_ci[1]:
        return f'no raw curve to explain (raw CI includes 0); adjusted W1 labelled: {q1_label(adj_ci, kind, orient)}'
    cat = share_cat(pt_share)
    sure = share_cat(ci_share[0]) == cat and share_cat(ci_share[1]) == cat
    words = {'survives': 'the age curve survives (teammates explain little of it)',
             'part explained': 'teammates explain part of it', 'mostly explained': 'teammates explain most of it'}
    return f'{words[cat]} [{"sure" if sure else "leaning"}]'


def f(x, d=1):
    return 'nan' if x is None or not np.isfinite(x) else f'{x:+.{d}f}'


def fci(c, d=1):
    return f'[{f(c[0], d)}, {f(c[1], d)}]'


# ------------------------------------------------------------------------------------------------------------ real
def load():
    T = pd.read_pickle(os.path.join(CACHE, 'tier.pkl'))
    return T[(T['season_start'] >= 2017) & (T['season_start'] <= LAST)].copy()


def run_metric(T, key, g, B, adjust=('lq',), lq='K250', min5=QMIN, smooth=True, same_only=False, rng_override=None):
    num, kind, orient, lqs, _, _ = METRICS[key]
    t = make_table(T, key, min5=min5, lq=lq)
    t = t[t['grp'] == g]
    qmin = min5
    s, ph, R = make_pairs(t, orient, qmin=qmin)
    rg = rng_override or AG.age_range(s)
    if rg is None:
        return None, t, None
    if same_only:
        s = s[s['same']]
    run = Q2Run(s, ph, rg[0], rg[1], kind, adjust=adjust, need_lq=lqs is not None and bool(adjust), orient=orient)
    r = run.summarize(B, smooth=smooth)
    r['range'] = list(rg)
    r['R'] = R
    r['n_qual'] = int(t['qual'].sum())
    return r, t, rg


def print_main(key, g, r, re_, P):
    num, kind, orient, lqs, _, label = METRICS[key]
    lo, hi = r['range']
    pt, ci = r['point'], r['ci']
    unit = '%' if kind == 'ratio' else 'pt'
    P(f'\n=== {key} {label} | {g} | ages {lo}..{hi + 1} | qualified seasons {r["n_qual"]}, survivor players {r["n_players_surv"]}, '
      f'players incl. phantom-only {r["n_players"]} | R = {r["R"]:.3f}')
    P('  pairs per transition: ' + ' '.join(f'{lo + i}:{n}' for i, n in enumerate(r['n_pairs'])))
    P('  phantoms per transition: ' + ' '.join(f'{lo + i}:{n}' for i, n in enumerate(r['n_phantom'])))
    if r['n_dropped_lq'] or r['n_zero_rate']:
        P(f'  survivor pairs dropped for missing quality: {r["n_dropped_lq"]}; pairs with a zero rate (left out of the beta fit): {r["n_zero_rate"]}')
    for m in ('S_raw', 'IMP_raw', 'S_adj', 'IMP_adj'):
        if f'{m}_W1' not in pt:
            continue
        P(f'  {m:7s} W1 24->30 {f(pt[m + "_W1"])}{unit} {fci(ci[m + "_W1"])} | W2 30->{min(W2[1], hi + 1)} {f(pt[m + "_W2"])}{unit} '
          f'{fci(ci[m + "_W2"])} | best/peak {pt[m + "_peak"]} [{ci[m + "_peak"][0]:.0f}, {ci[m + "_peak"][1]:.0f}]'
          + (f' | 5%-below {pt[m + "_decl5"]}' if kind == 'ratio' and orient > 0 else ''))
        P(f'          cumulative from {lo} ({unit}): ' + ' '.join(f'{a}:{v:.1f}' for a, v in zip(r['ages'], r['cum'][m])))
    if re_ is not None:
        P(f'  RE      W1 {f(re_["W1"])}{unit} {fci(re_["W1_ci"])} | W2 {f(re_["W2"])}{unit} {fci(re_["W2_ci"])}')
    if kind == 'ratio':
        lab = {m: q1_label(ci[f'{m}_raw_W1'], kind, orient) for m in ('S', 'IMP')}
        P(f'  Q1 label (W1 raw): S {lab["S"]} | IMP {lab["IMP"]}' + (f' | RE {q1_label(re_["W1_ci"], kind, orient)}' if re_ else ''))
    if 'S_adj_W1' in pt:
        for i, c in enumerate([k for k in pt if k.startswith('beta_')]):
            P(f'  {c} = {pt[c]:.3f} {fci(ci[c], 3)}')
        for m in ('S', 'IMP'):
            P(f'  Q2 {m}: adjusted - raw W1 {f(pt[m + "_diff_W1"])}{unit} {fci(ci[m + "_diff_W1"])} | survival share '
              f'{pt[m + "_share_W1"]:.2f} [{ci[m + "_share_W1"][0]:.2f}, {ci[m + "_share_W1"][1]:.2f}] | label: '
              f'{q2_label(pt[m + "_share_W1"], ci[m + "_share_W1"], ci[m + "_raw_W1"], ci[m + "_adj_W1"], kind, orient)}')


def compact(r, keys=('S_raw', 'S_adj', 'IMP_raw', 'IMP_adj')):
    pt, ci = r['point'], r['ci']
    out = []
    for m in keys:
        if f'{m}_W1' in pt:
            out.append(f'{m} W1 {f(pt[m + "_W1"])} {fci(ci[m + "_W1"])}')
    for b in [k for k in pt if k.startswith('beta_')]:
        out.append(f'{b} {pt[b]:.3f} {fci(ci[b], 3)}')
    if 'S_share_W1' in pt:
        out.append(f'S share {pt["S_share_W1"]:.2f} [{ci["S_share_W1"][0]:.2f}, {ci["S_share_W1"][1]:.2f}]')
    return ' | '.join(out)


def real():
    os.makedirs(OUT, exist_ok=True)
    T = load()
    lines = []

    def P(s=''):
        print(s, flush=True)
        lines.append(s)
    P(f'player-seasons {len(T)} ({T["season_start"].min()}-{T["season_start"].max()}); qualified by group: '
      f'{T[T["toi5"] >= QMIN].groupby("grp").size().to_dict()}')
    res = {}
    rows = []
    main_keys = ['PTS', 'FF', 'FA', 'FFPCT', 'CF', 'CA', 'XGF', 'XGA', 'XGS']
    for g in ('F', 'D'):
        for key in main_keys:
            kind = METRICS[key][1]
            B = B_MAIN if key in ('PTS', 'FF', 'FA', 'FFPCT') else B_SENS
            r, t, rg = run_metric(T, key, g, B)
            if r is None:
                P(f'\n=== {key} {g}: no 24->25 transition with enough pairs')
                continue
            re_ = re_window(t, rg[0], rg[1], kind, B_RE) if key in ('PTS', 'FF', 'FA', 'FFPCT', 'CF', 'CA') else None
            r['RE'] = re_
            # secondary: teammates + opponents
            if METRICS[key][3] is not None:
                r2, _, _ = run_metric(T, key, g, B, adjust=('lq', 'qoc'))
                r['LQ_QOC'] = {k: r2[k] for k in ('point', 'ci')}
            print_main(key, g, r, re_, P)
            if 'LQ_QOC' in r:
                P(f'  secondary (teammates + opponents): {compact(r["LQ_QOC"])}')
            res[f'{key}_{g}'] = r
            for m, cv in r['cum'].items():
                for a, v in zip(r['ages'], cv):
                    rows.append(dict(metric=key, group=g, method=m, age=a, cum_from_start=v))
    # sensitivities (B_SENS)
    P('\n=== SENSITIVITIES (B = 500) ===')
    sens = {}
    for g in ('F', 'D'):
        for key in ('PTS', 'FF', 'FA'):
            base_rg = tuple(res[f'{key}_{g}']['range'])
            for name, kw in (('unsmoothed', dict(smooth=False)), ('K1000', dict(lq='K1000')),
                             ('prev_season_LQ', dict(lq='prev')), ('same_team', dict(same_only=True)),
                             ('min500', dict(min5=500.0))):
                kw = dict(kw)
                if name != 'min500':
                    kw['rng_override'] = base_rg
                r, _, rg = run_metric(T, key, g, B_SENS, **kw)
                if r is None:
                    P(f'  {g} {key} {name}: no range')
                    continue
                extra = f' (range {rg[0]}..{rg[1] + 1}, dropped for missing LQ {r["n_dropped_lq"]})'
                P(f'  {g} {key:3s} {name:15s}{extra}: {compact(r)}')
                sens[f'{key}_{g}_{name}'] = {k: r[k] for k in ('point', 'ci', 'range', 'n_dropped_lq')}
    res['sens'] = sens
    # verdicts
    P('\n=== Q1 VERDICT (forwards primary; S central, IMP and RE alongside) ===')
    for g in ('F', 'D'):
        parts = []
        for key in ('PTS', 'FF', 'FA'):
            r = res[f'{key}_{g}']
            orient = METRICS[key][2]
            parts.append(f'{key}: S {f(r["point"]["S_raw_W1"])}% {fci(r["ci"]["S_raw_W1"])} = '
                         f'{q1_label(r["ci"]["S_raw_W1"], "ratio", orient)} (IMP {q1_label(r["ci"]["IMP_raw_W1"], "ratio", orient)}, '
                         f'RE {q1_label(r["RE"]["W1_ci"], "ratio", orient)})')
        P(f'{g}: ' + ' | '.join(parts))
        cr = res[f'CA_{g}']
        P(f'   Corsi check CA: S {f(cr["point"]["S_raw_W1"])}% {fci(cr["ci"]["S_raw_W1"])} = {q1_label(cr["ci"]["S_raw_W1"], "ratio", -1)}')
    P('\n=== Q2 VERDICT (S; teammates only = primary) ===')
    for g in ('F', 'D'):
        for key in ('PTS', 'FF', 'FA'):
            r = res[f'{key}_{g}']
            pt, ci = r['point'], r['ci']
            P(f'{g} {key}: raw {f(pt["S_raw_W1"])}% {fci(ci["S_raw_W1"])} -> adjusted {f(pt["S_adj_W1"])}% {fci(ci["S_adj_W1"])}, '
              f'beta {pt["beta_lq"]:.2f} {fci(ci["beta_lq"], 2)}, share {pt["S_share_W1"]:.2f} | '
              f'{q2_label(pt["S_share_W1"], ci["S_share_W1"], ci["S_raw_W1"], ci["S_adj_W1"], "ratio", METRICS[key][2])}')
    with open(os.path.join(OUT, 'results.json'), 'w') as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    pd.DataFrame(rows).to_csv(os.path.join(OUT, 'curves.csv'), index=False)
    print('wrote out/results.json, out/curves.csv')


# ------------------------------------------------------------------------------------------------------------ build check
def check():
    """Reproduce the aging study's F/D S curves of 5v5 points/60 and xG share (aging out/curves.csv) from this build."""
    T = load()
    ref = pd.read_csv(os.path.join(REPO, 'nhl', 'rnd_nhl_aging_20261209', 'out', 'curves.csv'))
    print('5v5 person-minutes by season:', T.groupby('season_start')['toi5'].sum().round(0).astype(int).to_dict())
    print('(aging out/build.txt prints the same line; compared by hand in RESULTS)')
    worst = 0.0
    for key, akey in (('PTS', 'A_pts60'), ('XGS', 'A_xgs')):
        kind = METRICS[key][1]
        for g in ('F', 'D'):
            t = make_table(T, key)
            t = t[t['grp'] == g]
            s, ph, _ = make_pairs(t, +1)
            lo, hi = AG.age_range(s)
            run = Q2Run(s, ph, lo, hi, kind, adjust=())
            cv = run.curves(np.ones(run.nP))
            for m in ('S', 'IMP'):
                mine = AG.pct_of_peak(cv[f'{m}_raw'], kind)
                rr = ref[(ref['metric'] == akey) & (ref['group'] == g) & (ref['method'] == m)].sort_values('age')
                d = np.abs(mine - rr['value'].to_numpy()).max() if len(rr) == len(mine) else np.inf
                worst = max(worst, d)
                print(f'  {akey} {g} {m}: ages {lo}..{hi + 1} vs ref {int(rr["age"].min())}..{int(rr["age"].max())}, '
                      f'max |difference| {d:.4f}')
    print(f'BUILD CHECK: {"OK" if worst <= 0.1 else "DIFFERS"} (max {worst:.4f}, tolerance 0.1)')


# ------------------------------------------------------------------------------------------------------------ synthetic
def f_age(a, flat=False):
    a = np.asarray(a, dtype=float)
    return np.zeros_like(a) if flat else -0.02 * np.clip(a - 26, 0, None)


def lq_age(a):
    return -0.015 * np.clip(np.asarray(a, dtype=float) - 26, 0, None)


def simulate(beta, endo=False, n=1500, seed=21, base=2.0, flat=False):
    """Careers 19-23 .. 36, all observed (no dropout). Observed rel = talent * age curve * LQ^beta (Poisson noise).
    endo: each player ages at his own rate (slope ~ N(2%, 1.5%) a year after 26), his linemates follow his own decline
    (log LQ moves 0.75 x his own aging: demotion follows decline) and beta = 0 (LQ has no effect)."""
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(n):
        tau = rng.normal(0, 0.25)
        u = rng.normal(0, 0.08)                       # persistent linemate level
        e = int(rng.integers(19, 24))
        slope = rng.normal(0.02, 0.015) if endo else 0.02
        for a in range(e, 37):
            m = float(rng.uniform(400, 1200))
            fa = 0.0 if flat else -slope * max(a - 26, 0)
            loglq = u + (0.75 * fa if endo else lq_age(a)) + rng.normal(0, 0.06)
            lam = base * np.exp(tau + fa + beta * loglq) * m / 60.0
            obs = rng.poisson(lam) / (m / 60.0) / base
            rows.append((p, 2000 + a - e + p % 7, a, 'F', 'X', obs, m, True, float(np.exp(loglq)), np.nan))
    t = pd.DataFrame(rows, columns=['pid', 'season', 'age', 'grp', 'teams', 'val', 'expo', 'qual', 'lq', 'qoc'])
    return t


def synth():
    ok_all = True
    true_w1 = 100 * (np.exp(f_age(30) - f_age(24)) - 1)
    print(f'TRUE W1 (24->30) for the declining metric: {true_w1:+.2f}%; LQ falls {100 * (np.exp(lq_age(30) - lq_age(24)) - 1):+.2f}% over the same window')
    for name, beta, endo, base, flat in (('(a) beta 0.6', 0.6, False, 2.0, False), ('(b) beta 0', 0.0, False, 2.0, False),
                                         ('(c) flat FA', 0.0, False, 40.0, True), ('(d) endogenous, beta 0 (reported)', 0.0, True, 2.0, False)):
        t = simulate(beta, endo, base=base, flat=flat)
        s, ph, _ = make_pairs(t, +1 if not flat else -1, last=int(t['season'].max()))
        lo, hi = AG.age_range(s)
        run = Q2Run(s, ph, lo, hi, 'ratio', adjust=('lq',), orient=+1 if not flat else -1)
        r = run.summarize(200)
        pt, ci = r['point'], r['ci']
        print(f'\n--- {name}: pairs {len(s)}, range {lo}..{hi + 1}')
        print(f'  beta_hat {pt["beta_lq"]:.3f} {fci(ci["beta_lq"], 3)} | raw W1 {f(pt["S_raw_W1"], 2)} {fci(ci["S_raw_W1"], 2)} | '
              f'adjusted W1 {f(pt["S_adj_W1"], 2)} {fci(ci["S_adj_W1"], 2)} | true {"0.00" if flat else f(true_w1, 2)}')
        if name.startswith('(a)'):
            c1 = abs(pt['beta_lq'] - 0.6) <= 0.1
            c2 = abs(pt['S_adj_W1'] - true_w1) <= 1.5
            c3 = abs(pt['S_raw_W1'] - true_w1) > abs(pt['S_adj_W1'] - true_w1)
            print(f'  CHECK beta within 0.1: {"OK" if c1 else "FAIL"}; adjusted within 1.5 of truth: {"OK" if c2 else "FAIL"}; '
                  f'raw further from truth than adjusted: {"OK" if c3 else "FAIL"}')
            ok_all &= c1 and c2 and c3
        elif name.startswith('(b)'):
            c = abs(pt['S_adj_W1'] - pt['S_raw_W1']) <= 1.0
            print(f'  CHECK adjusted within 1.0 of raw: {"OK" if c else "FAIL"}')
            ok_all &= c
        elif name.startswith('(c)'):
            lab = q1_label(ci['S_raw_W1'], 'ratio', -1)
            print(f'  CHECK Q1 label on flat FA = holds: {lab} {"OK" if lab == "holds" else "FAIL"}')
            ok_all &= lab == 'holds'
        else:
            print(f'  reported: the adjustment moves W1 from {f(pt["S_raw_W1"], 2)} to {f(pt["S_adj_W1"], 2)} although linemates '
                  f'have no effect (true {f(true_w1, 2)}): over-correction {f(pt["S_adj_W1"] - true_w1, 2)} points')
    print(f'\nSYNTH MUST-CHECKS: {"ALL OK" if ok_all else "FAILED"}')


if __name__ == '__main__':
    if '--synth' in sys.argv:
        synth()
    elif '--check' in sys.argv:
        check()
    else:
        real()
