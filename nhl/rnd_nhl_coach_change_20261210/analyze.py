#!/usr/bin/env python3
"""NHL "new coach bounce" study (R&D 2026-12-10): the one run of the preregistered analysis (PREREG.md).

    python nhl/rnd_nhl_coach_change_20261210/analyze.py

Inputs: cache/team_games.csv.gz and out/changes.csv (build.py), out/coach_history.csv (build.py).
Outputs: out/analyze.txt (full printout), out/results.json (every number in REPORT.md), out/events.csv (one row per
change: windows, matched controls' change, beyond-control difference, descriptive labels).
"""
import csv
import gzip
import json
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('COACH_OUT', os.path.join(HERE, 'out'))          # overridden only by synth.py
CACHE = os.environ.get('COACH_CACHE', os.path.join(HERE, 'cache'))

N_PRIMARY = 20
K_PRIMARY = 5
GN_TOL = 5
B = 10000
B_SUB = 2000
SEED = 1
OUTCOMES = ('pts', 'gd', 'sat')
LABEL = {'pts': 'points %', 'gd': 'goal diff / game', 'sat': '5v5 shot-attempt share %'}
SCALE = {'pts': 100.0, 'gd': 1.0, 'sat': 100.0}   # print points % and shot share in percentage points

LOG = []


def p(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


# ----------------------------------------------------------------------------------------------- data
def load():
    ts = defaultdict(list)
    with gzip.open(os.path.join(CACHE, 'team_games.csv.gz'), 'rt') as fh:
        for r in csv.DictReader(fh):
            ts[(r['season'], r['teamId'])].append(r)
    seasons = {}
    for k, rows in ts.items():
        rows.sort(key=lambda r: int(r['gn']))
        n = len(rows)
        sat_ok = np.array([r['satF'] != '' for r in rows])
        seasons[k] = {
            'team': rows[0]['team'], 'n': n,
            'pts': np.array([float(r['pts']) for r in rows]),
            'gf': np.array([float(r['gf']) for r in rows]), 'ga': np.array([float(r['ga']) for r in rows]),
            'satF': np.array([float(r['satF']) if r['satF'] != '' else np.nan for r in rows]),
            'satA': np.array([float(r['satA']) if r['satA'] != '' else np.nan for r in rows]),
            'sat_ok': sat_ok,
            'cn': [r['cn'] or None for r in rows], 'date': [r['date'] for r in rows],
        }
    changes = list(csv.DictReader(open(os.path.join(OUT, 'changes.csv'))))
    hist = list(csv.DictReader(open(os.path.join(OUT, 'coach_history.csv'))))
    return seasons, changes, hist


def window(S, a, b):
    """Outcomes over games with 1-based numbers a..b inclusive. sat is NaN unless every game has shot attempts."""
    sl = slice(a - 1, b)
    g = b - a + 1
    pts = S['pts'][sl].sum() / (2 * g)
    gd = (S['gf'][sl].sum() - S['ga'][sl].sum()) / g
    if S['sat_ok'][sl].all():
        f, x = S['satF'][sl].sum(), S['satA'][sl].sum()
        sat = f / (f + x)
    else:
        sat = np.nan
    return {'pts': pts, 'gd': gd, 'sat': sat}


def position(S, k, N):
    """Team position after game k: pre window k-N+1..k, post k+1..k+N, season to date 1..k."""
    pre, post = window(S, k - N + 1, k), window(S, k + 1, k + N)
    std = window(S, 1, k)
    return {'pre': pre, 'post': post, 'std_pts': std['pts'], 'std_gd': std['gd']}


def build_pool(seasons, N, strict):
    """Every team position k with N <= k <= n-N whose coach did not change at that point:
    primary (strict=False): one listed coach (non-missing) for games k-N+1 .. k+1;
    strict: one listed coach for games k-N+1 .. k+N (no change anywhere in either window)."""
    pool = []
    for key, S in seasons.items():
        n, cn = S['n'], S['cn']
        for k in range(N, n - N + 1):
            end = k + N if strict else k + 1
            w = cn[k - N:end]
            if w[0] is None or any(c != w[0] for c in w):
                continue
            pos = position(S, k, N)
            later = any(c != w[0] for c in cn[k:k + N])
            pool.append({'key': key, 'k': k, 'later_change': later, **pos})
    return pool


def pool_arrays(pool):
    A = {'season': np.array([q['key'][0] for q in pool]), 'tkey': np.array(['%s|%s' % q['key'] for q in pool]),
         'k': np.array([q['k'] for q in pool]), 'std_pts': np.array([q['std_pts'] for q in pool]),
         'later_change': np.array([q['later_change'] for q in pool])}
    for o in OUTCOMES:
        A['pre_' + o] = np.array([q['pre'][o] for q in pool])
        A['post_' + o] = np.array([q['post'][o] for q in pool])
    return A


def match(ev, A, o, K, use_pre_outcome=False, same_season=False, exclude_tkeys=()):
    """K nearest team-seasons (one position each, the closest) for outcome o. Distance on z-scaled (pre points %,
    season-to-date points %) [+ pre value of outcome o for M2], candidates within +-GN_TOL games of the change point,
    outcome o available in both windows, never the event's own team-season."""
    ok = (np.abs(A['k'] - ev['k']) <= GN_TOL) & ~np.isnan(A['pre_' + o]) & ~np.isnan(A['post_' + o])
    for t in exclude_tkeys:
        ok &= A['tkey'] != t
    if same_season:
        ok &= A['season'] == ev['season']
    feats = [('pre_pts', ev['pre']['pts']), ('std_pts', ev['std_pts'])]
    if use_pre_outcome and o != 'pts':
        feats.append(('pre_' + o, ev['pre'][o]))
    d2 = np.zeros(ok.sum())
    for f, v in feats:
        d2 += ((A[f][ok] - v) / pool_sd(A, f)) ** 2
    idx = np.nonzero(ok)[0]
    order = np.argsort(d2, kind='stable')
    _, first = np.unique(A['tkey'][idx[order]], return_index=True)   # closest position of each team-season
    keep = np.sort(first)[:K]
    ids = idx[order][keep].tolist()
    chosen = [(d2[order][j], i) for j, i in zip(keep, ids)]
    if len(ids) < K:
        return None
    return {'ids': ids, 'ctrl_delta': float(np.mean(A['post_' + o][ids] - A['pre_' + o][ids])),
            'ctrl_pre': float(np.mean(A['pre_' + o][ids])), 'ctrl_post': float(np.mean(A['post_' + o][ids])),
            'ctrl_pre_pts': float(np.mean(A['pre_pts'][ids])), 'ctrl_std_pts': float(np.mean(A['std_pts'][ids])),
            'dist': float(np.sqrt(np.mean([c for c, _ in chosen]))),
            'n_later': int(A['later_change'][ids].sum())}


def pool_sd(A, f):
    """SD of a matching feature over the whole pool (cached per pool)."""
    c = A.setdefault('_sd', {})
    if f not in c:
        col = A[f]
        c[f] = float(np.std(col[~np.isnan(col)]))
    return c[f]


def boot_mean(x, b=B, seed=SEED):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    m = rng.choice(x, size=(b, len(x)), replace=True).mean(axis=1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), float(m.std())


# ----------------------------------------------------------------------------------------------- events
def make_events(seasons, changes, N):
    evs, dropped = [], defaultdict(int)
    for c in changes:
        if c['fill_in'] == 'True':
            continue
        key = (c['season'], c['teamId'])
        S = seasons[key]
        k = int(c['last_gn'])
        if not c['in_coach']:
            dropped['new coach missing in right-rail'] += 1
            continue
        if k < N:
            dropped[f'fewer than {N} games before'] += 1
            continue
        if int(c['out_first_gn']) > k - N + 1:
            dropped[f'outgoing coach coached fewer than {N} games before the change'] += 1
            continue
        if S['n'] < k + N:
            dropped[f'fewer than {N} games after (in season / played so far)'] += 1
            continue
        pos = position(S, k, N)
        evs.append({'season': c['season'], 'team': c['team'], 'tkey': '%s|%s' % key, 'k': k, 'n_games': S['n'],
                    'last_date': c['last_date'], 'out': c['out_raw'], 'in': c['in_raw'],
                    'out_cn': c['out_coach'], 'in_cn': c['in_coach'], **pos})
    return evs, dict(dropped)


def run_spec(evs, A, K, use_pre_outcome=False, same_season=False):
    res = {}
    for o in OUTCOMES:
        diffs, rows = [], []
        for e in evs:
            if np.isnan(e['pre'][o]) or np.isnan(e['post'][o]):
                continue
            m = match(e, A, o, K, use_pre_outcome, same_season, exclude_tkeys=(e['tkey'],))
            if m is None:
                continue
            d_ev = e['post'][o] - e['pre'][o]
            diffs.append(d_ev - m['ctrl_delta'])
            rows.append((e, d_ev, m))
        if not diffs:
            res[o] = None
            continue
        mean, lo, hi, se = boot_mean(diffs)
        res[o] = {'n': len(diffs), 'beyond': mean, 'lo': lo, 'hi': hi, 'se': se,
                  'ev_pre': float(np.mean([r[0]['pre'][o] for r in rows])),
                  'ev_post': float(np.mean([r[0]['post'][o] for r in rows])),
                  'ev_delta': float(np.mean([r[1] for r in rows])),
                  'ctrl_pre': float(np.mean([r[2]['ctrl_pre'] for r in rows])),
                  'ctrl_post': float(np.mean([r[2]['ctrl_post'] for r in rows])),
                  'ctrl_delta': float(np.mean([r[2]['ctrl_delta'] for r in rows])),
                  'ctrl_pre_pts': float(np.mean([r[2]['ctrl_pre_pts'] for r in rows])),
                  'ctrl_std_pts': float(np.mean([r[2]['ctrl_std_pts'] for r in rows])),
                  'ev_pre_pts': float(np.mean([r[0]['pre']['pts'] for r in rows])),
                  'ev_std_pts': float(np.mean([r[0]['std_pts'] for r in rows])),
                  'mean_dist': float(np.mean([r[2]['dist'] for r in rows])),
                  'ctrl_later_change_share': float(np.mean([r[2]['n_later'] / K for r in rows])),
                  'per_event': [(r[0]['tkey'], r[0]['k'], r[1], r[2]['ctrl_delta']) for r in rows]}
    return res


def regression_baseline(evs, A):
    """Sensitivity: predicted change from an OLS fit over every primary-pool position:
    delta_o ~ 1 + pre_o + pre_pts + std_pts + k (one fit per outcome; positions overlap, so the fit is a smoother, not a test)."""
    res = {}
    for o in OUTCOMES:
        ok = ~np.isnan(A['pre_' + o]) & ~np.isnan(A['post_' + o])
        X = np.column_stack([np.ones(ok.sum()), A['pre_' + o][ok], A['pre_pts'][ok], A['std_pts'][ok], A['k'][ok]])
        y = A['post_' + o][ok] - A['pre_' + o][ok]
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        diffs = []
        for e in evs:
            if np.isnan(e['pre'][o]) or np.isnan(e['post'][o]):
                continue
            x = np.array([1, e['pre'][o], e['pre']['pts'], e['std_pts'], e['k']])
            diffs.append((e['post'][o] - e['pre'][o]) - float(x @ beta))
        mean, lo, hi, se = boot_mean(diffs)
        res[o] = {'n': len(diffs), 'beyond': mean, 'lo': lo, 'hi': hi, 'se': se, 'beta': beta.tolist()}
    return res


def fmt(o, r):
    if r is None:
        return f'{LABEL[o]:26s} n/a'
    s = SCALE[o]
    return (f'{LABEL[o]:26s} n={r["n"]:3d}  beyond control {s * r["beyond"]:+6.2f} '
            f'[{s * r["lo"]:+6.2f}, {s * r["hi"]:+6.2f}]')


def fmt_full(o, r):
    s = SCALE[o]
    return (fmt(o, r) + f'\n    changes: before {s * r["ev_pre"]:.2f} -> after {s * r["ev_post"]:.2f} '
            f'(change {s * r["ev_delta"]:+.2f}) | matched controls: before {s * r["ctrl_pre"]:.2f} -> after '
            f'{s * r["ctrl_post"]:.2f} (change {s * r["ctrl_delta"]:+.2f})'
            f'\n    match quality: changes pre-window pts% {100 * r["ev_pre_pts"]:.1f}, season pts% '
            f'{100 * r["ev_std_pts"]:.1f} | controls {100 * r["ctrl_pre_pts"]:.1f}, {100 * r["ctrl_std_pts"]:.1f}'
            f' | mean z-distance {r["mean_dist"]:.2f} | controls that changed coach inside their after window '
            f'{100 * r["ctrl_later_change_share"]:.1f}%')


def strip(r):
    return {o: ({k: v for k, v in x.items() if k != 'per_event'} if x else None) for o, x in r.items()}


# ----------------------------------------------------------------------------------------------- main
def main():
    seasons, changes, hist = load()
    sha = os.path.join(HERE, 'PREREG.sha256')
    res = {'prereg_sha256': open(sha).read().split()[0] if os.path.exists(sha) else 'none (synthetic run)'}
    p('PREREG sha256', res['prereg_sha256'])
    real = [c for c in changes if c['fill_in'] != 'True']
    p(f'mid-season changes (fill-ins removed): {len(real)}, seasons {real[0]["season"]} .. {real[-1]["season"]}')

    # ---------------- primary
    N, K = N_PRIMARY, K_PRIMARY
    evs, dropped = make_events(seasons, changes, N)
    pool = build_pool(seasons, N, strict=False)
    A = pool_arrays(pool)
    p(f'\n=== PRIMARY: N={N}, K={K}, match on pre-window points % + season-to-date points %, +-{GN_TOL} games, '
      f'controls = same coach through the change point (later changes allowed)')
    p(f'events in the test: {len(evs)}; excluded: {dropped}')
    p(f'control pool: {len(pool)} team positions from {len(set(A["tkey"]))} team-seasons')
    prim = run_spec(evs, A, K)
    for o in OUTCOMES:
        p(fmt_full(o, prim[o]))
    r = prim['pts']
    verdict = 'PASS' if r['lo'] > 0 else 'FAIL'
    p(f'\nPASS RULE (points %, 95% CI lower bound > 0): {verdict}')
    for o in OUTCOMES:
        x = prim[o]
        p(f'  {LABEL[o]}: minimum detectable effect (2.8 x bootstrap SE) = {SCALE[o] * 2.8 * x["se"]:.2f}')
    res['primary'] = strip(prim)
    res['primary_n_events'] = len(evs)
    res['primary_excluded'] = dropped
    res['verdict'] = verdict

    # ---------------- sensitivities
    p('\n=== SENSITIVITIES (none replaces the primary)')
    sens = {}

    def show(name, rr):
        sens[name] = strip(rr)
        p(f'-- {name}')
        for o in OUTCOMES:
            p('   ' + fmt(o, rr[o]))

    show(f'K=10', run_spec(evs, A, 10))
    show('M2: also match on the pre-window value of the outcome', run_spec(evs, A, K, use_pre_outcome=True))
    show('same-season controls only', run_spec(evs, A, K, same_season=True))
    Ast = pool_arrays(build_pool(seasons, N, strict=True))
    show('strict controls (same coach through the whole after window)', run_spec(evs, Ast, K))
    reg = regression_baseline(evs, A)
    sens['regression baseline'] = reg
    p('-- regression baseline (OLS over the primary pool: delta ~ pre outcome + pre pts% + season pts% + game number)')
    for o in OUTCOMES:
        p('   ' + fmt(o, reg[o]))
    ev2526 = [e for e in evs if e['season'] != '20262027']
    show('without 2026-27 (season in progress)', run_spec(ev2526, A, K))
    for n2 in (10, 30):
        e2, d2 = make_events(seasons, changes, n2)
        A2 = pool_arrays(build_pool(seasons, n2, strict=False))
        p(f'   [N={n2}: {len(e2)} events; excluded {d2}]')
        show(f'N={n2}', run_spec(e2, A2, K))
    res['sensitivities'] = sens

    # ---------------- persistence: games 1-10 vs 11-20 after (descriptive, prereg'd)
    p('\n=== PERSISTENCE (descriptive): beyond-control change in after-window games 1-10 and 11-20 (pre window = 20 games)')
    pers = {}
    for lab, a, b in (('after games 1-10', 1, 10), ('after games 11-20', 11, 20)):
        sub_evs = []
        for e in evs:
            S = seasons[tuple(e['tkey'].split('|'))]
            e2 = dict(e)
            e2['post'] = window(S, e['k'] + a, e['k'] + b)
            sub_evs.append(e2)
        Ap = dict(A)
        for o in OUTCOMES:
            Ap['post_' + o] = np.array([window(seasons[q['key']], q['k'] + a, q['k'] + b)[o] for q in pool])
        rr = run_spec(sub_evs, Ap, K)
        pers[lab] = strip(rr)
        p(f'-- {lab}')
        for o in OUTCOMES:
            p('   ' + fmt(o, rr[o]))
    res['persistence'] = pers

    # ---------------- placebo
    p('\n=== PLACEBO (validity check): fake \"changes\" at no-change pool positions with a similar slump, same method')
    rng = np.random.default_rng(SEED)
    pl = []
    for rep in range(200):
        fake = []
        for e in evs:
            cand = np.nonzero((np.abs(A['k'] - e['k']) <= GN_TOL) & (np.abs(A['pre_pts'] - e['pre']['pts']) <= 0.05)
                              & (np.abs(A['std_pts'] - e['std_pts']) <= 0.05))[0]
            if len(cand) == 0:
                continue
            i = rng.choice(cand)
            key = tuple(A['tkey'][i].split('|'))
            S = seasons[key]
            fake.append({'season': key[0], 'tkey': A['tkey'][i], 'k': int(A['k'][i]), **position(S, int(A['k'][i]), N)})
        rr = {}
        for o in OUTCOMES:
            diffs = []
            for f in fake:
                if np.isnan(f['pre'][o]) or np.isnan(f['post'][o]):
                    continue
                m = match(f, A, o, K, exclude_tkeys=(f['tkey'],))
                if m:
                    diffs.append(f['post'][o] - f['pre'][o] - m['ctrl_delta'])
            rr[o] = float(np.mean(diffs))
        pl.append(rr)
    res['placebo'] = {}
    for o in OUTCOMES:
        v = np.array([x[o] for x in pl])
        res['placebo'][o] = {'mean': float(v.mean()), 'p2_5': float(np.percentile(v, 2.5)),
                             'p97_5': float(np.percentile(v, 97.5)),
                             'share_at_or_above_primary': float(np.mean(v >= prim[o]['beyond']))}
        p(f'   {LABEL[o]:26s} placebo mean {SCALE[o] * v.mean():+.2f}, 95% of placebo sets in '
          f'[{SCALE[o] * np.percentile(v, 2.5):+.2f}, {SCALE[o] * np.percentile(v, 97.5):+.2f}]; '
          f'share of placebo sets >= the real estimate: {np.mean(v >= prim[o]["beyond"]):.3f}')

    # ---------------- descriptive extras
    p('\n=== DESCRIPTIVE: all mid-season changes')
    desc = describe(seasons, real, hist, evs, prim)
    res['descriptive'] = desc

    with open(os.path.join(OUT, 'results.json'), 'w') as fh:
        json.dump(res, fh, indent=1, default=float)
    with open(os.path.join(OUT, 'analyze.txt'), 'w') as fh:
        fh.write('\n'.join(LOG) + '\n')


def league_rank(seasons, season, date, tkey):
    """Rank by points % among all teams of the season, using games played on or before `date` (1 = best)."""
    vals = []
    for key, S in seasons.items():
        if key[0] != season:
            continue
        m = np.array([d <= date for d in S['date']])
        if m.sum() == 0:
            continue
        vals.append((S['pts'][m].sum() / (2 * m.sum()), '%s|%s' % key))
    vals.sort(reverse=True)
    return [t for _, t in vals].index(tkey) + 1, len(vals)


def describe(seasons, real, hist, evs, prim):
    out = {}
    # prior head-coach seasons (1985-86 onward) per normalized name
    seasons_by_coach = defaultdict(set)
    for h in hist:
        seasons_by_coach[h['coach']].add(h['season'])
    # next-season opener per team abbreviation
    first_coach = {}
    for key, S in seasons.items():
        first_coach[(key[0], S['team'])] = S['cn'][0]
    rows = []
    for c in real:
        key = (c['season'], c['teamId'])
        S = seasons[key]
        k = int(c['last_gn'])
        y = int(c['season'][:4])
        nxt = f'{y + 1}{y + 2}'
        if c['season'] == '20262027':
            kept = 'unknown (season in progress)'
        elif (nxt, S['team']) in first_coach:
            kept = 'kept (coached next opener)' if first_coach[(nxt, S['team'])] == c['in_coach'] else 'not kept'
        else:
            kept = 'unknown (team abbreviation changed)'
        # replaced again in the same season?
        again = any(o['season'] == c['season'] and o['teamId'] == c['teamId'] and o['out_coach'] == c['in_coach']
                    for o in real)
        if again:
            kept = 'replaced again same season'
        prior = sorted(s for s in seasons_by_coach.get(c['in_coach'], ()) if s < c['season'])
        same_season_other = any(h['coach'] == c['in_coach'] and h['season'] == c['season'] and h['team'] != S['team']
                                for h in hist)
        exp = 'experienced' if prior or same_season_other else 'first-time'
        rank, nteams = league_rank(seasons, c['season'], c['last_date'], '%s|%s' % key)
        std = window(S, 1, k)
        l10 = window(S, max(1, k - 9), k)
        rows.append({'season': c['season'], 'team': c['team'], 'last_gn': k, 'n_games': S['n'],
                     'frac': k / S['n'] if c['season'] != '20262027' else k / 82, 'month': c['last_date'][5:7],
                     'out': c['out_raw'], 'in': c['in_raw'], 'last_date': c['last_date'], 'std_pts': std['pts'], 'std_gd': std['gd'],
                     'l10_pts': l10['pts'], 'rank': rank, 'nteams': nteams, 'kept': kept, 'exp': exp,
                     'prior_seasons': len(prior), 'tkey': '%s|%s' % key})
    out['n_changes'] = len(rows)
    per_season = defaultdict(int)
    for r in rows:
        per_season[r['season']] += 1
    out['per_season'] = dict(sorted(per_season.items()))
    p('changes per season:', ', '.join(f'{s[:4]}-{s[6:]} {n}' for s, n in sorted(per_season.items())))
    # when
    gns = np.array([r['last_gn'] for r in rows])
    buckets = {'games 1-20': ((gns >= 1) & (gns <= 20)).sum(), 'games 21-41': ((gns >= 21) & (gns <= 41)).sum(),
               'games 42-61': ((gns >= 42) & (gns <= 61)).sum(), 'games 62-82': (gns >= 62).sum()}
    out['when_games'] = {k: int(v) for k, v in buckets.items()}
    out['when_median_game'] = float(np.median(gns))
    months = defaultdict(int)
    for r in rows:
        months[r['month']] += 1
    order = ['10', '11', '12', '01', '02', '03', '04', '05']
    out['when_months'] = {m: months[m] for m in order if months[m]}
    p(f'outgoing coach\'s last game number: median {np.median(gns):.0f}, quartiles {np.percentile(gns, 25):.0f}-'
      f'{np.percentile(gns, 75):.0f}; buckets {out["when_games"]}')
    p('by month of the last game:', out['when_months'])
    # record at firing
    std = np.array([r['std_pts'] for r in rows])
    l10 = np.array([r['l10_pts'] for r in rows])
    rk = np.array([r['rank'] for r in rows])
    out['record'] = {'std_pts_median': float(np.median(std)), 'std_pts_mean': float(std.mean()),
                     'std_pts_q': [float(np.percentile(std, 25)), float(np.percentile(std, 75))],
                     'l10_pts_median': float(np.median(l10)),
                     'std_gd_median': float(np.median([r['std_gd'] for r in rows])),
                     'rank_median': float(np.median(rk)), 'rank_bottom5': int(sum(r['rank'] > r['nteams'] - 5 for r in rows)),
                     'rank_top_half': int(sum(r['rank'] <= r['nteams'] / 2 for r in rows)),
                     'std_pts_ge_500': int((std >= .5).sum())}
    p(f'record at the change: season points % median {100 * np.median(std):.1f} (IQR {100 * np.percentile(std, 25):.1f}-'
      f'{100 * np.percentile(std, 75):.1f}); last-10 points % median {100 * np.median(l10):.1f}; season goal diff / game '
      f'median {out["record"]["std_gd_median"]:+.2f}; league rank by points % median {np.median(rk):.0f}; in the bottom 5: '
      f'{out["record"]["rank_bottom5"]} of {len(rows)}; in the top half: {out["record"]["rank_top_half"]}; at .500 or better: '
      f'{out["record"]["std_pts_ge_500"]}')
    # labels
    kept = defaultdict(int)
    exp = defaultdict(int)
    for r in rows:
        kept[r['kept']] += 1
        exp[r['exp']] += 1
    out['kept'] = dict(kept)
    out['exp'] = dict(exp)
    p('new coach kept into next season (proxy for permanent vs interim):', dict(kept))
    p('new coach first-time vs experienced NHL head coach (games since 1985-86):', dict(exp))

    # subgroup beyond-control (descriptive, no pass rule)
    lab = {r['tkey'] + '|' + str(r['last_gn']): r for r in rows}
    sub = {}
    p('\nsubgroups of the primary test (descriptive only, small n; bootstrap 95%% CI by change, B=%d):' % B_SUB)
    groups = {
        'kept into next season': lambda r: r['kept'].startswith('kept'),
        'not kept / replaced again': lambda r: r['kept'] in ('not kept', 'replaced again same season'),
        'experienced new coach': lambda r: r['exp'] == 'experienced',
        'first-time new coach': lambda r: r['exp'] == 'first-time',
        'change in games 20-41': lambda r: r['last_gn'] <= 41,
        'change in games 42-62': lambda r: r['last_gn'] >= 42,
    }
    for gname, f in groups.items():
        sub[gname] = {}
        line = []
        for o in OUTCOMES:
            d = [ev - ct for tk, k, ev, ct in prim[o]['per_event'] if f(lab[tk + '|' + str(k)])]
            if len(d) < 5:
                sub[gname][o] = {'n': len(d)}
                line.append(f'{LABEL[o]} n={len(d)} (too few)')
                continue
            m, lo, hi, _ = boot_mean(d, B_SUB)
            sub[gname][o] = {'n': len(d), 'beyond': m, 'lo': lo, 'hi': hi}
            line.append(f'{LABEL[o]} n={len(d)} {SCALE[o] * m:+.2f} [{SCALE[o] * lo:+.2f}, {SCALE[o] * hi:+.2f}]')
        p(f'  {gname:28s} ' + ' | '.join(line))
    out['subgroups'] = sub

    # events table
    per = {o: {(tk, k): (ev, ct) for tk, k, ev, ct in prim[o]['per_event']} for o in OUTCOMES}
    with open(os.path.join(OUT, 'events.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['season', 'team', 'last_game', 'team_games', 'last_date', 'out_coach', 'in_coach', 'in_test',
                    'season_pts_pct', 'last10_pts_pct', 'league_rank', 'teams', 'kept_proxy', 'experience',
                    'pre_pts_pct', 'post_pts_pct', 'ctrl_change_pts_pct', 'pre_gd_pg', 'post_gd_pg', 'ctrl_change_gd_pg',
                    'pre_sat_pct', 'post_sat_pct', 'ctrl_change_sat_pct'])
        evmap = {(e['tkey'], e['k']): e for e in evs}
        for r in rows:
            e = evmap.get((r['tkey'], r['last_gn']))
            vals = []
            for o in OUTCOMES:
                if e is None or (r['tkey'], r['last_gn']) not in per[o]:
                    vals += ['', '', '']
                else:
                    s = SCALE[o]
                    vals += [round(s * e['pre'][o], 2), round(s * e['post'][o], 2),
                             round(s * per[o][(r['tkey'], r['last_gn'])][1], 2)]
            w.writerow([r['season'], r['team'], r['last_gn'], r['n_games'], r['last_date'], r['out'], r['in'], e is not None,
                        round(100 * r['std_pts'], 1), round(100 * r['l10_pts'], 1), r['rank'], r['nteams'], r['kept'],
                        r['exp']] + vals)
    return out


if __name__ == '__main__':
    sys.exit(main())
