#!/usr/bin/env python3
"""analyze.py -- NHL aging, part 3: how much of the forwards' per-60 scoring decline from 24 to 30 is ROLE / USAGE?
(R&D 2026-12-11). Pre-registration: PREREG.md (read it first).

    ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/analyze.py --synth  > out/synth.txt    # known-truth checks
    ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/analyze.py --counts > out/counts.txt   # pair counts only
    OMP_NUM_THREADS=4 nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/analyze.py > out/analyze.txt

Reuses (imported, not rewritten): the 12/9 aging study's delta-method core (nhl/rnd_nhl_aging_20261209/analyze.py:
_rel, curve, age_range, ci, pct_of_peak) and the 12/11 part-2 helpers (nhl/rnd_nhl_aging_for_against_20261211/analyze.py:
make_pairs (survivor + phantom pairs, carries two covariate columns), wls_beta).
  S   survivors (central line), IMP = S + phantom next seasons for leavers (band). Weights: harmonic mean of 5v5 minutes.
  W1  = cumulative change of the smoothed curve from age 24 to 30, % (100*(exp(C30 - C24) - 1)).
  Role-stable: the same delta method on the survivor pairs whose role tier is the same in both seasons.
  Usage-adjusted: beta from WLS of log(rel_{y+1}/rel_y) on log(TOI_{y+1}/TOI_y) [+ log(QoC_{y+1}/QoC_y)] + one dummy per age
      transition, weights h, over all survivor pairs in the age range, re-estimated in every bootstrap draw;
      rel_{y+1}^adj = rel_{y+1} * exp(-dq @ beta).
  Explained share E = 1 - W1_variant / W1_all.  Player-cluster bootstrap, B = 2000, seed 1 (sensitivities B = 500).
Inputs: cache/role.pkl (build.py; Tier A, 5v5, 2017-26) and ~/sql_practice/nhl/nhl_skaters.csv (Tier B, all situations,
2010-26). Writes out/results.json, out/curves.csv.
"""
import importlib.util
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'out')
CACHE = os.path.join(HERE, 'cache')


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# 12/9 module registered as 'analyze' so the part-2 module's own "import analyze as AG" resolves to it
AG = _load('analyze', os.path.join(REPO, 'nhl', 'rnd_nhl_aging_20261209', 'analyze.py'))
FA = _load('fa_analyze', os.path.join(REPO, 'nhl', 'rnd_nhl_aging_for_against_20261211', 'analyze.py'))

SEASON_FILE = AG.SEASON_FILE
LAST = 2025
QMIN_A, QMIN_B = 250.0, 250.0
B_MAIN, B_SENS, B_RE, B_SYN = 2000, 500, 200, 200
W1 = (24, 30)
W2 = (30, 34)
HOLD = 5.0                      # per-game "holds" band, +/- %
CUTS = (-0.20, 0.20, 0.50)      # explained-share categories
TOP_N = {'F': 6, 'D': 4}


# ------------------------------------------------------------------------------------------------------------ labels
def share_cat(x):
    if not np.isfinite(x):
        return 'n/a'
    if x >= CUTS[2]:
        return 'most'
    if x >= CUTS[1]:
        return 'some'
    if x > CUTS[0]:
        return 'little'
    return 'reverse'


WORDS = {'most': 'role explains most of the decline', 'some': 'role explains some of the decline',
         'little': 'role explains little of the decline', 'reverse': 'holding role fixed makes the decline larger'}


def share_label(pt, c, raw_ci):
    if raw_ci[0] <= 0 <= raw_ci[1]:
        return 'n/a (all-pairs W1 interval includes 0: no decline to explain)'
    cat = share_cat(pt)
    sure = share_cat(c[0]) == cat and share_cat(c[1]) == cat
    return f'{WORDS[cat]} [{"sure" if sure else "leaning"}]'


def pergame_label(c):
    lo, hi = c
    if hi < 0:
        return 'falls'
    if lo > 0:
        return 'rises'
    if lo >= -HOLD and hi <= HOLD:
        return 'holds'
    return 'unclear'


def f(x, d=1):
    return 'nan' if x is None or not np.isfinite(x) else f'{x:+.{d}f}'


def fci(c, d=1):
    return f'[{f(c[0], d)}, {f(c[1], d)}]'


# ------------------------------------------------------------------------------------------------------------ tables
def table_A(R, min5=QMIN_A):
    """Tier A (5v5, shift charts) one row per player-season with every metric needed. R = cache/role.pkl."""
    d = R.copy()
    d['pts60'] = AG._rel(d, 'pts5', 'toi5')
    d['ptsgp'] = AG._rel(d, 'pts5', 'gp')
    d['toi5gp'] = AG._rel(d, 'toi5', 'gp')
    d['toigp'] = AG._rel(d, 'toi_all', 'gp')
    d['qoc'] = d['qoc_toi']
    d['expo'], d['qual'] = d['toi5'], d['toi5'] >= min5
    d['teams'] = d['teams'].astype(str)
    d = d.rename(columns={'pid': 'pid', 'season_start': 'season'})
    return d[['pid', 'season', 'age', 'grp', 'teams', 'expo', 'qual', 'pts60', 'ptsgp', 'toi5gp', 'toigp', 'qoc',
              'tier', 'tier5']].reset_index(drop=True)


def table_B():
    """Tier B (all situations, NHL stats API season totals 2010-26), with a within-team role tier for single-team seasons."""
    d = pd.read_csv(SEASON_FILE)
    d = d[(d['season_start'] >= 2010) & (d['season_start'] <= LAST)].copy()
    if DRY:
        d['points'] = np.random.default_rng(0).poisson(2.0 * d['gp'] * d['toi_per_gp_min'] / 60.0)
    d['grp'] = np.where(d['position'] == 'D', 'D', 'F')
    d['toi'] = d['gp'] * d['toi_per_gp_min']
    d = d[d['toi'] > 0].copy()
    d['pts60'] = AG._rel(d, 'points', 'toi')
    d['ptsgp'] = AG._rel(d, 'points', 'gp')
    d['toigp'] = AG._rel(d, 'toi', 'gp')
    d['qoc'] = np.nan
    d['toi5gp'] = np.nan
    d['expo'], d['qual'] = d['toi'], (d['gp'] >= 20) & (d['toi'] >= QMIN_B)
    single = ~d['teams'].astype(str).str.contains(',')
    elig = single & (d['gp'] >= 20)
    d['rank'] = np.nan
    e = d[elig]
    d.loc[e.index, 'rank'] = e.groupby(['season_start', 'teams', 'grp'])['toi_per_gp_min'].rank(ascending=False, method='first')
    topn = d['grp'].map(TOP_N)
    d['tier'] = np.where(~elig, 'none', np.where(d['rank'] <= topn, 'top', 'bottom'))
    d['tier5'] = 'none'
    d = d.drop(columns=['season']).rename(columns={'player_id': 'pid', 'season_start': 'season'})   # 'season' = '2010-11' label
    d['teams'] = d['teams'].astype(str)
    return d[['pid', 'season', 'age', 'grp', 'teams', 'expo', 'qual', 'pts60', 'ptsgp', 'toi5gp', 'toigp', 'qoc',
              'tier', 'tier5']].reset_index(drop=True)


def wide_pairs(t, qmin, last=LAST):
    """Survivor pairs (all metrics, tiers, covariates both seasons) + phantom pairs for pts60 / ptsgp (part-2 make_pairs)."""
    out = {}
    for m in ('pts60', 'ptsgp'):
        tt = t.rename(columns={m: 'val'}).copy()
        tt['lq'] = tt['toigp']                       # part-2 make_pairs carries 'lq' and 'qoc' to both seasons
        tt = tt[np.isfinite(tt['val'])]
        s, ph, R = FA.make_pairs(tt, +1, last=last, qmin=qmin)
        out[m] = (s, ph, R)
    s = out['pts60'][0]
    q = t[t['qual']].set_index(['pid', 'season'])
    k1 = pd.MultiIndex.from_arrays([s['pid'], s['season']])
    k2 = pd.MultiIndex.from_arrays([s['pid'], s['season'] + 1])
    for c in ('ptsgp', 'toi5gp', 'toigp', 'qoc', 'tier', 'tier5'):
        s[c + '_1'] = q[c].reindex(k1).to_numpy()
        s[c + '_2'] = q[c].reindex(k2).to_numpy()
    s = s.rename(columns={'val1': 'pts60_1', 'val2': 'pts60_2'})
    return s, out['pts60'][1], out['pts60'][2], out['ptsgp'][1], out['ptsgp'][2]


# ------------------------------------------------------------------------------------------------------------ core
class RoleRun:
    """All quantities of one (tier, group) from the same bootstrap draws (paired comparisons)."""

    def __init__(self, s, ph_pts, ph_gp, lo, hi, has_qoc=True, has_toi5=True):
        self.lo, self.hi, self.nA = lo, hi, hi - lo + 1
        s = s[(s['age'] >= lo) & (s['age'] <= hi)].reset_index(drop=True)
        ph_pts = ph_pts[(ph_pts['age'] >= lo) & (ph_pts['age'] <= hi)]
        ph_gp = ph_gp[(ph_gp['age'] >= lo) & (ph_gp['age'] <= hi)]
        pids = np.unique(np.concatenate([s['pid'].to_numpy(), ph_pts['pid'].to_numpy(), ph_gp['pid'].to_numpy()]))
        self.nP = len(pids)
        self.nP_surv = int(s['pid'].nunique())
        pm = {p: i for i, p in enumerate(pids)}
        self.ai = (s['age'] - lo).to_numpy()
        self.h = s['h'].to_numpy(float)
        self.p = np.array([pm[x] for x in s['pid']], dtype=int)
        self.v = {m: (s[f'{m}_1'].to_numpy(float), s[f'{m}_2'].to_numpy(float))
                  for m in ('pts60', 'ptsgp', 'toi5gp', 'toigp', 'qoc') if f'{m}_1' in s}
        self.has_qoc, self.has_toi5 = has_qoc, has_toi5
        self.ph = {}
        for m, ph in (('pts60', ph_pts), ('ptsgp', ph_gp)):
            self.ph[m] = dict(ai=(ph['age'] - lo).to_numpy(), v1=ph['val1'].to_numpy(float), v2=ph['val2'].to_numpy(float),
                              h=ph['h'].to_numpy(float), p=np.array([pm[x] for x in ph['pid']], dtype=int))
        t1, t2 = s['tier_1'].astype(str).to_numpy(), s['tier_2'].astype(str).to_numpy()
        u1, u2 = s['tier5_1'].astype(str).to_numpy(), s['tier5_2'].astype(str).to_numpy()
        defined = (t1 != 'none') & (t2 != 'none') & (t1 != 'nan') & (t2 != 'nan')
        defined5 = (u1 != 'none') & (u2 != 'none') & (u1 != 'nan') & (u2 != 'nan')
        tr = np.log(self.v['toigp'][1] / self.v['toigp'][0])
        self.masks = {
            'all': np.ones(len(s), bool),
            'tier_defined': defined,
            'stable': defined & (t1 == t2),                                 # PRIMARY role-stable set
            'top_top': defined & (t1 == 'top') & (t2 == 'top'),
            'bottom_bottom': defined & (t1 == 'bottom') & (t2 == 'bottom'),
            'changed': defined & (t1 != t2),
            'stable_tier5': defined5 & (u1 == u2),
            'stable_toi10': np.isfinite(tr) & (np.abs(tr) <= np.log(1.10)),
            'stable_same_team': defined & (t1 == t2) & s['same'].to_numpy(bool),
        }
        self.counts = {k: np.bincount(self.ai[m], minlength=self.nA).tolist() for k, m in self.masks.items()}
        self.counts['phantom_pts60'] = np.bincount(self.ph['pts60']['ai'], minlength=self.nA).tolist()
        v1, v2 = self.v['pts60']
        dq = [np.log(self.v['toigp'][1] / self.v['toigp'][0])]
        if has_qoc:
            dq.append(np.log(self.v['qoc'][1] / self.v['qoc'][0]))
        self.dq = np.stack(dq, axis=1)
        self.fitmask = (v1 > 0) & (v2 > 0) & np.all(np.isfinite(self.dq), axis=1)
        self.n_fit_dropped = int((~self.fitmask).sum())

    def _C(self, m, w, mask=None, v2=None, smooth=True):
        v1, vv2 = self.v[m]
        if v2 is not None:
            vv2 = v2
        ww = w if mask is None else w * mask
        return AG.curve(self.ai, v1, vv2, self.h, ww, self.nA, 'ratio', smooth)[2]

    def _Cimp(self, m, w, cnt, mask=None, v2=None, smooth=True):
        v1, vv2 = self.v[m]
        if v2 is not None:
            vv2 = v2
        ph = self.ph[m]
        ww = w if mask is None else w * mask
        return AG.curve(np.concatenate([self.ai, ph['ai']]), np.concatenate([v1, ph['v1']]), np.concatenate([vv2, ph['v2']]),
                        np.concatenate([self.h, ph['h']]), np.concatenate([ww, cnt[ph['p']]]), self.nA, 'ratio', smooth)[2]

    def beta(self, w, cols):
        m = self.fitmask & (w > 0)
        v1, v2 = self.v['pts60']
        y = np.log(v2[m] / v1[m])
        D = np.zeros((m.sum(), self.nA))
        D[np.arange(m.sum()), self.ai[m]] = 1.0
        X = np.concatenate([D, self.dq[m][:, cols]], axis=1)
        return FA.wls_beta(y, X, (self.h * w)[m])[self.nA:]

    def win(self, C, a0, a1):
        a1 = min(a1, self.hi + 1)
        if a0 < self.lo or a0 > self.hi + 1:
            return np.nan
        return 100 * (np.exp(C[a1 - self.lo] - C[a0 - self.lo]) - 1)

    def quantities(self, cnt, smooth=True, curves=False):
        w = cnt[self.p]
        q, cv = {}, {}

        def put(name, C):
            q[name + '_W1'] = self.win(C, *W1)
            q[name + '_W2'] = self.win(C, *W2)
            cv[name] = C
        # per 60: all pairs and role-stable variants (S), IMP
        for k, mk in self.masks.items():
            if k == 'stable_tier5' and not self.has_toi5:
                continue
            put(f'S_{k}', self._C('pts60', w, mk.astype(float), smooth=smooth))
        put('IMP_all', self._Cimp('pts60', w, cnt, smooth=smooth))
        put('IMP_stable', self._Cimp('pts60', w, cnt, self.masks['stable'].astype(float), smooth=smooth))
        # usage-adjusted (model 1: TOI/game; model 2: + TOI-based QoC)
        models = [('U1', [0])] + ([('U2', [0, 1])] if self.has_qoc else [])
        v1, v2 = self.v['pts60']
        for name, cols in models:
            b = self.beta(w, cols)
            dq = np.where(np.isfinite(self.dq[:, cols]), self.dq[:, cols], 0.0)
            v2a = v2 * np.exp(-(dq @ b))
            put(f'S_{name}', self._C('pts60', w, smooth=smooth, v2=v2a))
            put(f'IMP_{name}', self._Cimp('pts60', w, cnt, v2=v2a, smooth=smooth))
            for i, c in enumerate(cols):
                q[f'beta_{name}_{["toi", "qoc"][c]}'] = float(b[i])
        # per game and the role measures themselves (same pairs, same weights)
        put('S_ptsgp', self._C('ptsgp', w, smooth=smooth))
        put('IMP_ptsgp', self._Cimp('ptsgp', w, cnt, smooth=smooth))
        put('S_ptsgp_stable', self._C('ptsgp', w, self.masks['stable'].astype(float), smooth=smooth))
        put('S_toigp', self._C('toigp', w, smooth=smooth))
        put('S_toigp_stable', self._C('toigp', w, self.masks['stable'].astype(float), smooth=smooth))
        if self.has_toi5:
            put('S_toi5gp', self._C('toi5gp', w, smooth=smooth))
        if self.has_qoc:
            put('S_qoc', self._C('qoc', w, smooth=smooth))
        # explained shares
        for a, b_ in (('S_stable', 'S_all'), ('IMP_stable', 'IMP_all'), ('S_U1', 'S_all'), ('IMP_U1', 'IMP_all'),
                      ('S_U2', 'S_all'), ('IMP_U2', 'IMP_all'), ('S_tier_defined', 'S_all'), ('S_stable_tier5', 'S_all'),
                      ('S_stable_toi10', 'S_all'), ('S_stable_same_team', 'S_all'), ('S_top_top', 'S_all'),
                      ('S_bottom_bottom', 'S_all')):
            if a + '_W1' in q:
                q[f'E_{a}'] = 1.0 - q[a + '_W1'] / q[b_ + '_W1']
        return (q, cv) if curves else q

    def summarize(self, B, seed=1, smooth=True):
        rng = np.random.default_rng(seed)
        pt, cv = self.quantities(np.ones(self.nP), smooth, curves=True)
        dr = {k: [] for k in pt}
        for _ in range(B):
            cnt = np.bincount(rng.integers(0, self.nP, self.nP), minlength=self.nP).astype(float)
            q = self.quantities(cnt, smooth)
            for k in dr:
                dr[k].append(q.get(k, np.nan))
        ci = {}
        for k, v in dr.items():
            v = np.array(v, dtype=float)
            ci[k] = AG.ci(v[np.isfinite(v)]) if np.isfinite(v).any() else [np.nan, np.nan]
        ages = list(range(self.lo, self.hi + 2))
        cum = {k: (100 * (np.exp(C - C[24 - self.lo]) - 1)).round(2).tolist() for k, C in cv.items() if self.lo <= 24 <= self.hi + 1}
        return dict(point=pt, ci=ci, ages=ages, cum_from_24=cum, counts=self.counts, n_players=self.nP,
                    n_players_surv=self.nP_surv, n_fit_dropped=self.n_fit_dropped, range=[self.lo, self.hi])


def build_run(t, g, qmin, has_qoc, has_toi5, rng_override=None):
    tg = t[t['grp'] == g]
    s, ph, R, phg, Rg = wide_pairs(tg, qmin)
    rg = rng_override or AG.age_range(s.rename(columns={'pts60_1': 'val1'}))
    if rg is None:
        return None, None
    return RoleRun(s, ph, phg, rg[0], rg[1], has_qoc=has_qoc, has_toi5=has_toi5), dict(R_pts60=R, R_ptsgp=Rg,
                                                                                         n_qual=int(tg['qual'].sum()))


# ------------------------------------------------------------------------------------------------------------ printing
def print_run(tag, r, P, primary=False):
    pt, ci = r['point'], r['ci']
    lo, hi = r['range']
    P(f'\n=== {tag} | ages {lo}..{hi + 1} | qualified seasons {r["meta"]["n_qual"]}, survivor players {r["n_players_surv"]}, '
      f'players incl. phantom-only {r["n_players"]} | R10 pts60 {r["meta"]["R_pts60"]:.3f}')
    for k in ('all', 'tier_defined', 'stable', 'changed', 'top_top', 'bottom_bottom', 'stable_tier5', 'stable_toi10',
              'stable_same_team', 'phantom_pts60'):
        if k in r['counts']:
            c = r['counts'][k]
            P(f'  pairs {k:17s}: total {sum(c):5d} | 24..29: {sum(c[24 - lo:30 - lo]):5d} | ' + ' '.join(f'{lo + i}:{n}' for i, n in enumerate(c)))
    P(f'  survivor pairs left out of the beta fit (zero rate / missing covariate): {r["n_fit_dropped"]}')
    P('  -- per-60 scoring, change 24->30 (W1) and 30->34 (W2), % [95% CI]')
    for k in ('S_all', 'S_tier_defined', 'S_stable', 'S_top_top', 'S_bottom_bottom', 'S_changed', 'S_stable_tier5',
              'S_stable_toi10', 'S_stable_same_team', 'IMP_all', 'IMP_stable', 'S_U1', 'IMP_U1', 'S_U2', 'IMP_U2'):
        if k + '_W1' in pt:
            e = f' | E {pt["E_" + k]:+.2f} [{ci["E_" + k][0]:+.2f}, {ci["E_" + k][1]:+.2f}]' if 'E_' + k in pt else ''
            P(f'  {k:20s} W1 {f(pt[k + "_W1"])} {fci(ci[k + "_W1"])} | W2 {f(pt[k + "_W2"])} {fci(ci[k + "_W2"])}{e}')
    for k in [k for k in pt if k.startswith('beta_')]:
        P(f'  {k:20s} {pt[k]:+.3f} {fci(ci[k], 3)}')
    P('  -- labels (explained share E = 1 - W1_variant / W1_all; cuts -0.20 / 0.20 / 0.50)')
    raw = ci['S_all_W1']
    for k, base in (('S_stable', 'S_all'), ('IMP_stable', 'IMP_all'), ('S_U1', 'S_all'), ('IMP_U1', 'IMP_all'),
                    ('S_U2', 'S_all'), ('IMP_U2', 'IMP_all'), ('S_stable_tier5', 'S_all'), ('S_stable_toi10', 'S_all'),
                    ('S_stable_same_team', 'S_all'), ('S_tier_defined', 'S_all')):
        if 'E_' + k in pt:
            P(f'  {k:20s}: {share_label(pt["E_" + k], ci["E_" + k], ci[base + "_W1"])}')
    P('  -- per game and role measures, W1 % [CI] (same pairs, same weights)')
    for k in ('S_ptsgp', 'IMP_ptsgp', 'S_ptsgp_stable', 'S_toigp', 'S_toigp_stable', 'S_toi5gp', 'S_qoc'):
        if k + '_W1' in pt:
            lab = f' | label {pergame_label(ci[k + "_W1"])}' if 'ptsgp' in k else ''
            P(f'  {k:20s} W1 {f(pt[k + "_W1"])} {fci(ci[k + "_W1"])} | W2 {f(pt[k + "_W2"])} {fci(ci[k + "_W2"])}{lab}')
    if 'RE_ptsgp' in r:
        x = r['RE_ptsgp']
        P(f'  RE ptsgp            W1 {f(x["W1"])} {fci(x["W1_ci"])} | label {pergame_label(x["W1_ci"])}')
    cum = r['cum_from_24']
    for k in ('S_all', 'S_stable', 'S_U1', 'S_ptsgp', 'S_toigp', 'IMP_all', 'IMP_ptsgp'):
        if k in cum:
            P(f'  cumulative from 24, {k:9s}: ' + ' '.join(f'{a}:{v:+.1f}' for a, v in zip(r['ages'], cum[k])))


# ------------------------------------------------------------------------------------------------------------ real run
DRY = '--dry' in sys.argv     # code-path test: scoring outcomes replaced by Poisson noise (no real outcome read), B = 20


def load_A():
    R = pd.read_pickle(os.path.join(CACHE, 'role.pkl'))
    R = R[(R['season_start'] >= 2017) & (R['season_start'] <= LAST)].copy()
    if DRY:
        R['pts5'] = np.random.default_rng(0).poisson(1.8 * R['toi5'] / 60.0)
    return R


def strip(r):
    return {k: v for k, v in r.items() if k not in ('cum_from_24',)}


def real():
    os.makedirs(OUT, exist_ok=True)
    lines = []

    def P(s=''):
        print(s, flush=True)
        lines.append(s)
    RA = load_A()
    tA = table_A(RA)
    tB = table_B()
    P(f'Tier A player-seasons {len(tA)} (2017-25 starts); Tier B {len(tB)} (2010-25 starts)')
    res, rows = {}, []
    for tier, t, qmin, hq, ht in (('A', tA, QMIN_A, True, True), ('B', tB, QMIN_B, False, False)):
        for g in ('F', 'D'):
            run, meta = build_run(t, g, qmin, hq, ht)
            if run is None:
                P(f'\n=== {tier} {g}: no range')
                continue
            r = run.summarize(B_MAIN)
            r['meta'] = meta
            tg = t[t['grp'] == g].rename(columns={'ptsgp': 'val'})
            r['RE_ptsgp'] = FA.re_window(tg[np.isfinite(tg['val'])], run.lo, run.hi, 'ratio', B_RE)
            tag = f'Tier {tier} ({"5v5, 2017-26" if tier == "A" else "all situations, 2010-26"}) {g}'
            print_run(tag, r, P, primary=(tier == 'A' and g == 'F'))
            res[f'{tier}_{g}'] = r
            for k, cv in r['cum_from_24'].items():
                for a, v in zip(r['ages'], cv):
                    rows.append(dict(tier=tier, group=g, curve=k, age=a, pct_change_from_24=v))
            # sensitivities (B_SENS): unsmoothed; 500-minute minimum (Tier A)
            sens = {}
            r_u = run.summarize(B_SENS, smooth=False)
            sens['unsmoothed'] = r_u
            if tier == 'A':
                tA5 = table_A(RA, min5=500.0)
                run5, meta5 = build_run(tA5, g, 500.0, True, True)
                if run5 is not None:
                    r5 = run5.summarize(B_SENS)
                    r5['meta'] = meta5
                    sens['min500'] = r5
            for name, x in sens.items():
                pt, ci = x['point'], x['ci']
                P(f'  sens {name}: ' + ' | '.join(
                    f'{k} {f(pt[k + "_W1"])} {fci(ci[k + "_W1"])}' for k in ('S_all', 'S_stable', 'S_U1', 'S_ptsgp') if k + '_W1' in pt)
                  + f' | E stable {pt["E_S_stable"]:+.2f} [{ci["E_S_stable"][0]:+.2f}, {ci["E_S_stable"][1]:+.2f}]'
                  + f' | E U1 {pt["E_S_U1"]:+.2f} [{ci["E_S_U1"][0]:+.2f}, {ci["E_S_U1"][1]:+.2f}]'
                  + (f' (range {x["range"]})' if name == 'min500' else ''))
            r['sens'] = {k: strip(v) for k, v in sens.items()}

    # pre-registered answer
    P('\n=== ANSWER (PREREG rules) ===')
    for key in ('A_F', 'A_D', 'B_F', 'B_D'):
        if key not in res:
            continue
        r = res[key]
        pt, ci = r['point'], r['ci']
        st = share_label(pt['E_S_stable'], ci['E_S_stable'], ci['S_all_W1'])
        u1 = share_label(pt['E_S_U1'], ci['E_S_U1'], ci['S_all_W1'])
        u2 = share_label(pt['E_S_U2'], ci['E_S_U2'], ci['S_all_W1']) if 'E_S_U2' in pt else 'n/a'
        sti = share_label(pt['E_IMP_stable'], ci['E_IMP_stable'], ci['IMP_all_W1'])
        no_decl = ci['S_all_W1'][0] <= 0 <= ci['S_all_W1'][1]
        same = share_cat(pt['E_S_stable']) == share_cat(pt['E_S_U1'])
        P(f'{key}: role-stable (S): {st} | usage-adjusted TOI (S): {u1} | TOI + QoC (S): {u2} | role-stable (IMP): {sti}')
        verdict = ('no decline to explain (all-pairs S W1 interval includes 0)' if no_decl else
                   (f'AGREE -> answer: {WORDS[share_cat(pt["E_S_stable"])]}' if same else
                    'DIFFER -> answer: depends on how role is measured'))
        P(f'      role-stable vs usage-adjusted: {verdict}'
          f' | per game (S): {pergame_label(ci["S_ptsgp_W1"])} {f(pt["S_ptsgp_W1"])}% {fci(ci["S_ptsgp_W1"])}'
          f' | per game (IMP): {pergame_label(ci["IMP_ptsgp_W1"])} | per game (RE): {pergame_label(r["RE_ptsgp"]["W1_ci"])}')
    with open(os.path.join(OUT, 'results.json'), 'w') as fh:
        json.dump({k: strip(v) for k, v in res.items()}, fh, indent=1,
                  default=lambda o: o.tolist() if hasattr(o, 'tolist') else (float(o) if isinstance(o, np.floating) else str(o)))
    pd.DataFrame(rows).to_csv(os.path.join(OUT, 'curves.csv'), index=False)
    print('wrote out/results.json, out/curves.csv')


# ------------------------------------------------------------------------------------------------------------ counts
def counts():
    """Pair counts by role status (no scoring outcome is read: only ages, minutes, GP and role tiers)."""
    RA = load_A()
    tA = table_A(RA)
    tB = table_B()
    for tier, t, qmin in (('A', tA, QMIN_A), ('B', tB, QMIN_B)):
        for g in ('F', 'D'):
            tg = t[t['grp'] == g]
            s, ph, _, _, _ = wide_pairs(tg, qmin)
            s = s[(s['age'] >= 19) & (s['age'] <= 37)]
            t1, t2 = s['tier_1'].astype(str), s['tier_2'].astype(str)
            dfn = (t1 != 'none') & (t2 != 'none')
            sel = (s['age'] >= 24) & (s['age'] <= 29)
            print(f'\nTier {tier} {g}: qualified seasons {int(tg["qual"].sum())}, survivor pairs {len(s)} '
                  f'(players {s["pid"].nunique()}), phantoms {len(ph)}')
            print(f'  pairs with first-season age 24..29: {int(sel.sum())}; tier defined both seasons: {int((sel & dfn).sum())}; '
                  f'same tier: {int((sel & dfn & (t1 == t2)).sum())} (top-top {int((sel & (t1 == "top") & (t2 == "top")).sum())}, '
                  f'bottom-bottom {int((sel & (t1 == "bottom") & (t2 == "bottom")).sum())}); changed: '
                  f'{int((sel & dfn & (t1 != t2)).sum())} (top->bottom {int((sel & (t1 == "top") & (t2 == "bottom")).sum())}, '
                  f'bottom->top {int((sel & (t1 == "bottom") & (t2 == "top")).sum())})')
            n = s.groupby('age').size()
            ns = s[dfn & (t1 == t2)].groupby('age').size()
            print('  survivor pairs by age (all / same tier): ' + ' '.join(f'{a}:{int(n.get(a, 0))}/{int(ns.get(a, 0))}'
                                                                     for a in range(19, 38)))
            print(f'  players with a same-tier pair at 24..29: {s[sel & dfn & (t1 == t2)]["pid"].nunique()}')


# ------------------------------------------------------------------------------------------------------------ synthetic
def true_skill(a):
    a = np.asarray(a, dtype=float)
    return -0.04 * np.clip(23 - a, 0, None) - 0.02 * np.clip(a - 24, 0, None) - 0.04 * np.clip(a - 30, 0, None)


def simulate(roles, gamma, n=1500, seed=5, drift=0.0):
    """9-season window. roles: 'random' (coach score independent of skill, plus an age drift), 'skill' (coach score = true
    skill + noise) or 'perf' (coach score = true skill + this season's scoring luck + noise: minutes follow results). gamma = effect of log(TOI/game rel) on log per-60 (Harstad: negative). Teams of 12 forwards; ranks 1-6 =
    top. Returns a table shaped like table_A (pts60 relative to the season's league rate)."""
    rng = np.random.default_rng(seed)
    P_ = []
    for p in range(n):
        tau = rng.normal(0, 0.25)
        e = int(rng.integers(19, 24))
        x = int(rng.integers(29, 38))
        first = int(rng.integers(-(x - e), 9))
        P_.append((p, tau, e, x, first, rng.normal(0, 0.25)))
    rows = []
    for season in range(9):
        act = [(p, tau, e + season - first, cs) for p, tau, e, x, first, cs in P_ if 0 <= season - first <= x - e]
        if not act:
            continue
        idx = rng.permutation(len(act))
        nteam = int(np.ceil(len(act) / 12))
        for tmi in range(nteam):
            mem = [act[i] for i in idx[tmi::nteam]]
            ages = np.array([m[2] for m in mem])
            skill = np.array([m[1] for m in mem]) + true_skill(ages)
            luck = rng.normal(0, 0.10, len(mem))                 # season-level scoring luck (in the rate, every case)
            if roles == 'skill':
                c = skill + rng.normal(0, 0.15, len(mem))
            elif roles == 'perf':                                # coach rewards this season's results, luck included
                c = skill + luck + rng.normal(0, 0.10, len(mem))
            else:
                c = np.array([m[3] for m in mem]) + rng.normal(0, 0.15, len(mem)) + drift * (ages - 24)
            rank = np.empty(len(mem))
            rank[np.argsort(-c)] = np.arange(1, len(mem) + 1)
            toi = 20.0 - 0.8 * (rank - 1) + rng.normal(0, 0.5, len(mem))
            gp = rng.integers(60, 83, len(mem))
            for j, m in enumerate(mem):
                rows.append((m[0], season, int(ages[j]), skill[j], toi[j], int(gp[j]), 'top' if rank[j] <= 6 else 'bottom',
                             f'T{tmi}', luck[j]))
    d = pd.DataFrame(rows, columns=['pid', 'season', 'age', 'skill', 'toi', 'gp', 'tier', 'teams', 'luck'])
    lg_toi = d.groupby('season')['toi'].transform('mean')
    d['toigp'] = d['toi'] / lg_toi
    m5 = 0.75 * d['toi'] * d['gp']
    lam = 2.0 * np.exp(d['skill'] + d['luck'] + gamma * np.log(d['toigp'])) * m5 / 60.0
    d['pts'] = rng.poisson(lam)
    d['m5'] = m5
    d['pts60'] = (d['pts'] / d['m5']) / d.groupby('season')['pts'].transform('sum').div(d.groupby('season')['m5'].transform('sum'))
    d['ptsgp'] = (d['pts'] / d['gp']) / d.groupby('season')['pts'].transform('sum').div(d.groupby('season')['gp'].transform('sum'))
    d['toi5gp'] = np.nan
    d['qoc'] = np.nan
    d['tier5'] = 'none'
    d['grp'] = 'F'
    d['expo'] = m5
    d['qual'] = m5 >= QMIN_A
    return d[['pid', 'season', 'age', 'grp', 'teams', 'expo', 'qual', 'pts60', 'ptsgp', 'toi5gp', 'toigp', 'qoc', 'tier', 'tier5']]


def synth():
    ok_all = True
    truth = 100 * (np.exp(true_skill(30) - true_skill(24)) - 1)
    print(f'TRUE skill change 24->30: {truth:+.2f}% (log per-60 at fixed role)')
    cases = [('A random roles, age drift 0.04, gamma -1.0 (role effect present)', 'random', -1.0, 0.04, 'must_a'),
             ('B random roles, age drift 0.04, gamma 0 (no role effect)', 'random', 0.0, 0.04, 'must_b'),
             ('C roles follow skill, gamma 0 (selection artefact only)', 'skill', 0.0, 0.0, 'report'),
             ('D roles follow skill, gamma -1.0', 'skill', -1.0, 0.0, 'report'),
             ('E roles follow skill, gamma -0.3', 'skill', -0.3, 0.0, 'report'),
             ('F minutes follow this season\'s results (luck included), gamma 0 (feedback artefact only)', 'perf', 0.0, 0.0, 'report'),
             ('G minutes follow this season\'s results, gamma -0.5', 'perf', -0.5, 0.0, 'report')]
    for name, roles, gamma, drift, kind in cases:
        t = simulate(roles, gamma, drift=drift)
        s, ph, R, phg, Rg = wide_pairs(t, QMIN_A, last=8)
        rg = AG.age_range(s.rename(columns={'pts60_1': 'val1'}))
        run = RoleRun(s, ph, phg, rg[0], rg[1], has_qoc=False, has_toi5=False)
        r = run.summarize(B_SYN)
        pt, ci = r['point'], r['ci']
        print(f'\n--- synth {name}: rows {len(t)}, survivor pairs {len(s)} (24..29: {sum(r["counts"]["all"][24 - rg[0]:30 - rg[0]])}, '
              f'same tier {sum(r["counts"]["stable"][24 - rg[0]:30 - rg[0]])}), players {r["n_players_surv"]}, range {rg[0]}..{rg[1] + 1}')
        for k in ('S_all', 'S_stable', 'S_top_top', 'S_bottom_bottom', 'S_stable_toi10', 'S_U1', 'S_toigp', 'S_ptsgp'):
            e = f' | E {pt["E_" + k]:+.2f} [{ci["E_" + k][0]:+.2f}, {ci["E_" + k][1]:+.2f}]' if 'E_' + k in pt else ''
            print(f'  {k:16s} W1 {f(pt[k + "_W1"], 2)} {fci(ci[k + "_W1"])}{e}')
        print(f'  beta_U1_toi {pt["beta_U1_toi"]:+.3f} {fci(ci["beta_U1_toi"], 3)} (true gamma {gamma})')
        print(f'  labels: stable {share_label(pt["E_S_stable"], ci["E_S_stable"], ci["S_all_W1"])} | usage '
              f'{share_label(pt["E_S_U1"], ci["E_S_U1"], ci["S_all_W1"])}')
        if kind == 'must_a':
            c1 = abs(pt['beta_U1_toi'] - gamma) <= 0.15
            c2 = abs(pt['S_U1_W1'] - truth) <= 2.0
            c3 = abs(pt['S_stable_W1'] - truth) < abs(pt['S_all_W1'] - truth)
            c4 = abs(pt['S_all_W1'] - truth) >= 2.0
            print(f'  CHECK (a1) beta within 0.15 of gamma: {"OK" if c1 else "FAIL"}; (a2) usage-adjusted W1 within 2 pts of truth: '
                  f'{"OK" if c2 else "FAIL"}; (a3) role-stable closer to truth than all pairs: {"OK" if c3 else "FAIL"}; '
                  f'(a4) the planted role effect moves the all-pairs W1 >= 2 pts from truth: {"OK" if c4 else "FAIL"}')
            ok_all &= c1 and c2 and c3 and c4
        elif kind == 'must_b':
            c1 = abs(pt['E_S_stable']) < 0.15
            c2 = abs(pt['E_S_U1']) < 0.10
            c3 = abs(pt['S_all_W1'] - truth) <= 2.0
            print(f'  CHECK (b1) |E role-stable| < 0.15: {"OK" if c1 else "FAIL"}; (b2) |E usage| < 0.10: {"OK" if c2 else "FAIL"}; '
                  f'(b3) all-pairs W1 within 2 pts of truth: {"OK" if c3 else "FAIL"}')
            ok_all &= c1 and c2 and c3
        else:
            print(f'  reported: artefact / bias vs truth: all-pairs {pt["S_all_W1"] - truth:+.2f}, role-stable '
                  f'{pt["S_stable_W1"] - truth:+.2f}, usage-adjusted {pt["S_U1_W1"] - truth:+.2f} pts')
    print(f'\nSYNTH MUST-CHECKS: {"ALL OK" if ok_all else "FAILED"}')


if __name__ == '__main__':
    if '--synth' in sys.argv:
        synth()
    elif '--counts' in sys.argv:
        counts()
    else:
        if DRY:
            B_MAIN = B_SENS = B_RE = 20
            OUT = sys.argv[sys.argv.index('--dry') + 1]
        real()
