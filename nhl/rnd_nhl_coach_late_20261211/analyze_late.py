#!/usr/bin/env python3
"""Out-of-sample test of the "late coaching change" lead (R&D 2026-12-11): the one run of the preregistered analysis.

    nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_coach_late_20261211/analyze_late.py
    nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_coach_late_20261211/analyze_late.py --reproduce
        (discovery data 2005-26 only, 12/10 primary spec: must reproduce the 12/10 split +11.83 [+7.40, +15.91] (n 21)
         vs +1.06 [-2.76, +4.91] (n 42); reads no 1985-2004 result)

Everything that defines a change, a window, the control pool, the matching and the bootstrap of a group mean is the 12/10
study's own code (`nhl/rnd_nhl_coach_change_20261210/analyze.py`: load, make_events, build_pool, pool_arrays, run_spec,
match, boot_mean), imported, not rewritten. New here: the early/late split, the late-minus-early bootstrap, the pass rule,
the mechanism split and the combined 1985-2026 pooling (PREREG.md).

Inputs: cache/team_games.csv.gz + out/changes.csv + out/coach_history.csv (build_late.py, 1985-86 .. 2003-04);
cache/discovery/team_games.csv.gz (the 12/10 team-game table, 2005-06 .. 2026-27, copied from the 12/10 cache) +
the committed 12/10 out/changes.csv and out/coach_history.csv.
Outputs: out/analyze.txt, out/results.json, out/events.csv.
"""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PRIOR = os.path.join(os.path.dirname(HERE), 'rnd_nhl_coach_change_20261210')
sys.path.insert(0, PRIOR)
import analyze as A12  # noqa: E402  the 12/10 analysis code, reused

OUT = os.path.join(HERE, 'out')
CACHE = os.path.join(HERE, 'cache')
SMOKE = os.environ.get('LATE_SMOKE') == '1'     # code check only: discovery data stand in for 1985-2004, output elsewhere
OLD_OUT, OLD_CACHE = (os.path.join(PRIOR, 'out'), os.path.join(CACHE, 'discovery')) if SMOKE else (OUT, CACHE)
RES_OUT = os.environ.get('LATE_SMOKE_OUT', '/tmp') if SMOKE else OUT
N, K = A12.N_PRIMARY, A12.K_PRIMARY          # 20, 5 (unchanged)
B_TEST = 2000
SEED = 1
LATE_FROM = 42                               # the 12/10 subgroup rule: last game <= 41 early, >= 42 late
TESTED = ('pts', 'gd')                       # no shot attempts before 2010-11
LOG = []


def p(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


def load_era(out_dir, cache_dir):
    A12.OUT, A12.CACHE = out_dir, cache_dir
    return A12.load()


def era_setup(out_dir, cache_dir):
    seasons, changes, hist = load_era(out_dir, cache_dir)
    evs, dropped = A12.make_events(seasons, changes, N)
    pool = A12.build_pool(seasons, N, strict=False)
    return {'seasons': seasons, 'changes': changes, 'evs': evs, 'dropped': dropped, 'pool': pool,
            'A': A12.pool_arrays(pool)}


def gaps_of(r):
    """per-event beyond-control gaps from a run_spec outcome result: {(tkey, k): gap}"""
    return {(tk, k): ev - ct for tk, k, ev, ct in r['per_event']}


def diff_boot(late, early, b=B_TEST, seed=SEED):
    """late-minus-early difference of mean gaps; each group resampled with replacement on its own (changes are the unit)."""
    late, early = np.asarray(late, float), np.asarray(early, float)
    rng = np.random.default_rng(seed)
    ml = rng.choice(late, size=(b, len(late)), replace=True).mean(axis=1)
    me = rng.choice(early, size=(b, len(early)), replace=True).mean(axis=1)
    d = ml - me
    return {'diff': float(late.mean() - early.mean()), 'lo': float(np.percentile(d, 2.5)),
            'hi': float(np.percentile(d, 97.5)), 'se': float(d.std()), 'n_late': len(late), 'n_early': len(early)}


def group_stat(x):
    if len(x) < 2:
        return {'n': len(x), 'gap': float(np.mean(x)) if len(x) else None}
    m, lo, hi, se = A12.boot_mean(x, B_TEST)
    return {'n': len(x), 'gap': m, 'lo': lo, 'hi': hi, 'se': se}


def split_test(evs, A, k=K, same_season=True, label=''):
    """Early vs late split of one specification. Returns per outcome: early, late (gap + CI), difference (+ CI),
    plus match quality per group, and the per-event gaps."""
    early = [e for e in evs if e['k'] < LATE_FROM]
    late = [e for e in evs if e['k'] >= LATE_FROM]
    re_ = A12.run_spec(early, A, k, same_season=same_season)
    rl = A12.run_spec(late, A, k, same_season=same_season)
    out = {}
    for o in TESTED:
        ge, gl = list(gaps_of(re_[o]).values()), list(gaps_of(rl[o]).values())
        d = diff_boot(gl, ge)
        out[o] = {'early': group_stat(ge), 'late': group_stat(gl), 'diff': d,
                  'match': {g: {kk: r[o][kk] for kk in ('ev_pre_pts', 'ev_std_pts', 'ctrl_pre_pts', 'ctrl_std_pts',
                                                         'ev_delta', 'ctrl_delta', 'mean_dist', 'ctrl_later_change_share')}
                            for g, r in (('early', re_), ('late', rl))},
                  'per_event': {**gaps_of(re_[o]), **gaps_of(rl[o])}}
    if label:
        show_split(label, out)
    return out


def fmt_g(o, g):
    s = A12.SCALE[o]
    if g.get('lo') is None:
        return f'n={g["n"]}'
    return f'n={g["n"]:3d} {s * g["gap"]:+6.2f} [{s * g["lo"]:+6.2f}, {s * g["hi"]:+6.2f}]'


def show_split(label, out):
    p(f'-- {label}')
    for o in TESTED:
        s = A12.SCALE[o]
        r = out[o]
        d = r['diff']
        p(f'   {A12.LABEL[o]:18s} early (games 20-41) {fmt_g(o, r["early"])} | late (games 42+) {fmt_g(o, r["late"])} | '
          f'late - early {s * d["diff"]:+6.2f} [{s * d["lo"]:+6.2f}, {s * d["hi"]:+6.2f}]')
    m = out['pts'].get('match')
    for g in (('early', 'late') if m else ()):
        x = m[g]
        p(f'      match quality {g:5s}: changes before-window pts% {100 * x["ev_pre_pts"]:.1f}, season pts% '
          f'{100 * x["ev_std_pts"]:.1f} | controls {100 * x["ctrl_pre_pts"]:.1f}, {100 * x["ctrl_std_pts"]:.1f} | '
          f'raw change: changes {100 * x["ev_delta"]:+.2f}, controls {100 * x["ctrl_delta"]:+.2f} | mean z-distance '
          f'{x["mean_dist"]:.2f} | controls that changed coach in their after window {100 * x["ctrl_later_change_share"]:.1f}%')


def verdict(r):
    d, late = r['diff'], r['late']
    if d['diff'] > 0 and late['gap'] > 0:
        return 'PASS' if (d['lo'] > 0 and late['lo'] > 0) else 'PARTIAL'
    return 'FAIL'


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k != 'per_event'}
    return x


def reproduce():
    d = era_setup(os.path.join(PRIOR, 'out'), os.path.join(CACHE, 'discovery'))
    p(f'discovery 2005-26: {len(d["evs"])} changes in the N = 20 test (12/10: 63)')
    split_test(d['evs'], d['A'], same_season=False,
               label='12/10 primary spec (cross-season pool, +-5 games), 2005-26 (must reproduce +11.83 / +1.06)')
    with open(os.path.join(OUT, 'reproduce.txt'), 'w') as fh:
        fh.write('\n'.join(LOG) + '\n')


def main():
    sha = os.path.join(HERE, 'PREREG.sha256')
    res = {'prereg_sha256': open(sha).read().split()[0] if not SMOKE else 'smoke run'}
    p('PREREG sha256', res['prereg_sha256'])

    # ------------------------------------------------------------ out-of-sample data 1985-86 .. 2003-04
    old = era_setup(OLD_OUT, OLD_CACHE)
    evs, A = old['evs'], old['A']
    real = [c for c in old['changes'] if c['fill_in'] != 'True']
    p(f'1985-86 .. 2003-04: mid-season changes (fill-ins removed) {len(real)}; in the N = 20 test {len(evs)}; '
      f'excluded {old["dropped"]}')
    p(f'control pool: {len(old["pool"])} team positions from {len(set(A["tkey"]))} team-seasons (1985-86 .. 2003-04)')

    p('\n=== PRIMARY (prereg): same-season controls, K = 5, N = 20, 1985-86 .. 2003-04')
    prim = split_test(evs, A, same_season=True, label='primary')
    v = verdict(prim['pts'])
    s = A12.SCALE['pts']
    r = prim['pts']
    p(f'\nPASS RULE: late - early (points %) CI lower bound > 0 AND late gap CI lower bound > 0 -> {v}')
    p(f'   late - early {s * r["diff"]["diff"]:+.2f} [{s * r["diff"]["lo"]:+.2f}, {s * r["diff"]["hi"]:+.2f}]; '
      f'late {s * r["late"]["gap"]:+.2f} [{s * r["late"]["lo"]:+.2f}, {s * r["late"]["hi"]:+.2f}] (n {r["late"]["n"]}); '
      f'early {s * r["early"]["gap"]:+.2f} [{s * r["early"]["lo"]:+.2f}, {s * r["early"]["hi"]:+.2f}] (n {r["early"]["n"]})')
    p(f'   minimum detectable difference (2.8 x bootstrap SE of the difference): points % {s * 2.8 * r["diff"]["se"]:.2f}, '
      f'goal diff / game {2.8 * prim["gd"]["diff"]["se"]:.2f}')
    res['primary'] = strip(prim)
    res['verdict'] = v
    res['n_in_test'] = len(evs)
    res['excluded'] = old['dropped']

    # ------------------------------------------------------------ sensitivities (prereg, descriptive)
    p('\n=== SENSITIVITIES (prereg; none changes the verdict)')
    sens = {}
    sens['12/10 primary spec: cross-season pool 1985-2004, +-5 games'] = split_test(
        evs, A, same_season=False, label='12/10 primary spec: cross-season pool 1985-2004, +-5 games')
    sens['same-season, K = 10'] = split_test(evs, A, k=10, same_season=True, label='same-season, K = 10')
    Ast = A12.pool_arrays(A12.build_pool(old['seasons'], N, strict=True))
    sens['same-season, strict pool'] = split_test(evs, Ast, same_season=True,
                                                  label='same-season, strict pool (same coach through the after window)')
    res['sensitivities'] = strip(sens)

    # ------------------------------------------------------------ mechanism caveat (descriptive)
    p('\n=== MECHANISM (descriptive): late changes whose after window ends by game 74 vs at game 75 or later')
    pe = prim['pts']['per_event']
    ge = prim['gd']['per_event']
    mech = {}
    for lab, f in (('after window ends by game 74 (k + 20 <= 74)', lambda e: e['k'] + N <= 74),
                   ('after window ends at game 75+ (k + 20 >= 75)', lambda e: e['k'] + N >= 75)):
        sel = [e for e in evs if e['k'] >= LATE_FROM and f(e) and (e['tkey'], e['k']) in pe]
        xp = [pe[(e['tkey'], e['k'])] for e in sel]
        xg = [ge[(e['tkey'], e['k'])] for e in sel if (e['tkey'], e['k']) in ge]
        mech[lab] = {'pts': group_stat(xp) if len(xp) >= 5 else {'n': len(xp), 'gap': float(np.mean(xp)) if xp else None},
                     'gd': group_stat(xg) if len(xg) >= 5 else {'n': len(xg), 'gap': float(np.mean(xg)) if xg else None},
                     'games': sorted(e['k'] for e in sel)}
        gp = mech[lab]['pts']
        if gp.get('lo') is not None:
            p(f'   {lab}: points % {fmt_g("pts", gp)} | goal diff / game {fmt_g("gd", mech[lab]["gd"])}')
        else:
            p(f'   {lab}: n={gp["n"]} (fewer than 5: mean only) points % '
              f'{(100 * gp["gap"]) if gp["gap"] is not None else float("nan"):+.2f}')
    res['mechanism'] = mech

    # ------------------------------------------------------------ era split inside 1985-2004 (descriptive)
    p('\n=== ERA SPLIT inside 1985-2004 (descriptive; points scale differs between the two eras, controls are same-season)')
    era = {}
    for lab, f in (('1985-86..1998-99 (no OT-loss point)', lambda e: e['season'] < '19992000'),
                   ('1999-00..2003-04 (OT-loss point)', lambda e: e['season'] >= '19992000')):
        sub = [e for e in evs if f(e)]
        el = [pe[(e['tkey'], e['k'])] for e in sub if e['k'] >= LATE_FROM and (e['tkey'], e['k']) in pe]
        ee = [pe[(e['tkey'], e['k'])] for e in sub if e['k'] < LATE_FROM and (e['tkey'], e['k']) in pe]
        era[lab] = {'early': group_stat(ee) if len(ee) >= 5 else {'n': len(ee)},
                    'late': group_stat(el) if len(el) >= 5 else {'n': len(el)}}
        p(f'   {lab}: early {fmt_g("pts", era[lab]["early"])} | late {fmt_g("pts", era[lab]["late"])}')
    res['era_split'] = era

    # ------------------------------------------------------------ secondary: overall bounce 1985-2004
    p('\n=== SECONDARY: overall bounce beyond control, 1985-86 .. 2003-04 (all in-test changes; B = 10,000 as in 12/10)')
    overall = {}
    for lab, ss in (('same-season controls (primary spec)', True), ('12/10 primary spec (cross-season)', False)):
        rr = A12.run_spec(evs, A, K, same_season=ss)
        overall[lab] = A12.strip(rr)
        p(f'-- {lab}')
        for o in TESTED:
            p('   ' + A12.fmt_full(o, rr[o]).replace('\n', '\n   '))
    p('   (12/10, 2005-26, cross-season spec: points % +4.65 [+1.46, +7.81], goal diff +0.29 [+0.12, +0.46], n 63)')
    res['overall_1985_2004'] = overall

    # ------------------------------------------------------------ discovery data + combined (labelled)
    p('\n=== DISCOVERY DATA 2005-26 (already used to find the lead; descriptive)')
    new = era_setup(os.path.join(PRIOR, 'out'), os.path.join(CACHE, 'discovery'))
    disc = {'same-season': split_test(new['evs'], new['A'], same_season=True,
                                      label='2005-26, same-season controls (this test\'s primary spec)'),
            'cross-season': split_test(new['evs'], new['A'], same_season=False,
                                       label='2005-26, 12/10 primary spec (reproduces +11.83 / +1.06)')}
    res['discovery_2005_2026'] = strip(disc)

    p('\n=== COMBINED 1985-2026 (INCLUDES THE DISCOVERY DATA; each era matched within itself; descriptive)')
    comb = {}
    for lab, a, b in (('same-season controls', prim, disc['same-season']),
                      ('12/10 primary spec (cross-season within each era)', sens['12/10 primary spec: cross-season pool 1985-2004, +-5 games'],
                       disc['cross-season'])):
        comb[lab] = {}
        for o in TESTED:
            evk = {(e['tkey'], e['k']): e for e in evs + new['evs']}
            allg = {**a[o]['per_event'], **b[o]['per_event']}
            gl = [g for key, g in allg.items() if evk[key]['k'] >= LATE_FROM]
            ge_ = [g for key, g in allg.items() if evk[key]['k'] < LATE_FROM]
            comb[lab][o] = {'early': group_stat(ge_), 'late': group_stat(gl), 'diff': diff_boot(gl, ge_)}
        show_split(f'combined, {lab}', comb[lab])
    res['combined_1985_2026_incl_discovery'] = comb

    # ------------------------------------------------------------ placebo for the difference (validity check)
    p('\n=== PLACEBO (validity): 200 sets of fake "changes" at no-change positions with the same slump and game number '
      '(1985-2004 pool), same-season matching; late - early difference of points %')
    rng = np.random.default_rng(SEED)
    pl = []
    for rep in range(200):
        fl, fe = [], []
        for e in evs:
            cand = np.nonzero((np.abs(A['k'] - e['k']) <= A12.GN_TOL) & (np.abs(A['pre_pts'] - e['pre']['pts']) <= 0.05)
                              & (np.abs(A['std_pts'] - e['std_pts']) <= 0.05))[0]
            if len(cand) == 0:
                continue
            i = rng.choice(cand)
            key = tuple(A['tkey'][i].split('|'))
            kk = int(A['k'][i])
            f = {'season': key[0], 'tkey': A['tkey'][i], 'k': kk, **A12.position(old['seasons'][key], kk, N)}
            m = A12.match(f, A, 'pts', K, same_season=True, exclude_tkeys=(f['tkey'],))
            if m is None:
                continue
            g = f['post']['pts'] - f['pre']['pts'] - m['ctrl_delta']
            (fl if e['k'] >= LATE_FROM else fe).append(g)
        pl.append({'late': float(np.mean(fl)), 'early': float(np.mean(fe)), 'diff': float(np.mean(fl) - np.mean(fe))})
    pdiff = np.array([x['diff'] for x in pl])
    plate = np.array([x['late'] for x in pl])
    res['placebo'] = {'diff_mean': float(pdiff.mean()), 'diff_p2_5': float(np.percentile(pdiff, 2.5)),
                      'diff_p97_5': float(np.percentile(pdiff, 97.5)),
                      'share_diff_at_or_above_real': float(np.mean(pdiff >= prim['pts']['diff']['diff'])),
                      'late_mean': float(plate.mean()), 'late_p2_5': float(np.percentile(plate, 2.5)),
                      'late_p97_5': float(np.percentile(plate, 97.5))}
    q = res['placebo']
    p(f'   placebo late - early: mean {100 * q["diff_mean"]:+.2f}, 95% of sets in [{100 * q["diff_p2_5"]:+.2f}, '
      f'{100 * q["diff_p97_5"]:+.2f}]; share of sets >= the real difference: {q["share_diff_at_or_above_real"]:.3f}')
    p(f'   placebo late-group gap: mean {100 * q["late_mean"]:+.2f}, 95% of sets in [{100 * q["late_p2_5"]:+.2f}, '
      f'{100 * q["late_p97_5"]:+.2f}]')

    # ------------------------------------------------------------ events table
    with open(os.path.join(RES_OUT, 'events.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['season', 'team', 'last_game', 'team_games', 'last_date', 'out_coach', 'in_coach', 'group',
                    'after_window_end_game', 'pre_pts_pct', 'post_pts_pct', 'gap_pts_pct_same_season',
                    'gap_pts_pct_cross_season', 'pre_gd_pg', 'post_gd_pg', 'gap_gd_pg_same_season'])
        xs = sens['12/10 primary spec: cross-season pool 1985-2004, +-5 games']['pts']['per_event']
        for e in evs:
            key = (e['tkey'], e['k'])
            w.writerow([e['season'], e['team'], e['k'], e['n_games'], e['last_date'], e['out'], e['in'],
                        'late' if e['k'] >= LATE_FROM else 'early', e['k'] + N,
                        round(100 * e['pre']['pts'], 2), round(100 * e['post']['pts'], 2),
                        round(100 * pe[key], 2) if key in pe else '', round(100 * xs[key], 2) if key in xs else '',
                        round(e['pre']['gd'], 3), round(e['post']['gd'], 3), round(ge[key], 3) if key in ge else ''])

    with open(os.path.join(RES_OUT, 'results.json'), 'w') as fh:
        json.dump(res, fh, indent=1, default=float)
    with open(os.path.join(RES_OUT, 'analyze.txt'), 'w') as fh:
        fh.write('\n'.join(LOG) + '\n')


if __name__ == '__main__':
    if '--reproduce' in sys.argv:
        reproduce()
    else:
        main()
