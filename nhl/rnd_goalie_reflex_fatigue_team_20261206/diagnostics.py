#!/usr/bin/env python3
"""diagnostics.py -- EXPLORATORY checks chosen AFTER the single test read (not preregistered; no verdict changes).

    cd nhl/rnd_goalie_reflex_fatigue_team_20261206
    ~/MLB2026_venv311/bin/python diagnostics.py > out/diagnostics.txt

1. R1/R2 (reflex candidates passed): how much is level vs ranking? (a) goalie-bootstrap CI of the bias-removed RMSE change;
   (b) the R2 shift centred within each target season (pure ranking, no level); (c) a same-shift control (every goalie
   moved by one constant tuned on the same derive targets, no reflex information); (d) what the tuned b means.
2. F1/F4 (fatigue candidates passed): a constant-factor control (every shot x one factor fitted on the derive shots, no
   fatigue information), and F1's factor applied as a constant.
"""
import importlib.util
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('rs', os.path.join(HERE, 'run_study.py'))
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)
gp, hs = rs.gp, rs.hs
import json  # noqa: E402

P = json.load(open(os.path.join(HERE, 'out', 'params.json')))


def boot_rel(f, pa, pb, B=2000, seed=7):
    return gp.bootstrap(f, pa, pb, B, seed)


def main():
    d, lgsv = hs.load_csv()
    sh, raw, sc = rs.load_shots()
    sh = rs.classify(sh)
    cs = rs.class_sums(sh)
    fd = rs.reflex_inputs(gp.frame(d, lgsv, rs.DERIVE), rs.class_sums(sh[sh.season_start <= 2022]))
    ft = rs.reflex_inputs(gp.frame(d, lgsv, rs.TEST), cs)
    pm = np.asarray(gp.proj_marcel(ft, rs.K0), float)
    b1, k1 = P['R1']
    b2, k2 = P['R2']
    print('== 1. Reflex candidates (exploratory) ==')
    for name, fn, b, k in (('R1 reflex split', rs.proj_r1, b1, k1), ('R2 reflex GSAx', rs.proj_r2, b2, k2)):
        p = np.asarray(fn(ft, b, k), float)
        w = ft['shots_against'].values
        bm, bc = np.sum(w * (pm - ft.sv)) / w.sum(), np.sum(w * (p - ft.sv)) / w.sum()
        lo, hi = boot_rel(ft, p - bc, pm - bm)
        ch = gp.wrmse(ft.sv, p - bc, w) / gp.wrmse(ft.sv, pm - bm, w) - 1
        print(f'  {name} (b {b}, K {k:g}): bias-removed RMSE change {ch:+.2%} [{lo:+.2%}, {hi:+.2%}]')
        s = p - pm
        sc_ = s.copy()
        for Y in rs.TEST:
            m = (ft.season_start == Y).values
            sc_[m] -= np.sum(w[m] * s[m]) / w[m].sum()
        pc = pm + sc_
        lo, hi = boot_rel(ft, pc, pm)
        print(f'    shift sd {np.sqrt(np.sum(w * (s - np.sum(w * s) / w.sum()) ** 2) / w.sum()):.5f}, mean shift {np.sum(w * s) / w.sum():+.5f}; '
              f'centred within season (ranking only): RMSE change {gp.wrmse(ft.sv, pc, w) / gp.wrmse(ft.sv, pm, w) - 1:+.2%} '
              f'[{lo:+.2%}, {hi:+.2%}]; by season ' + ' / '.join(
                  f"{gp.wrmse(ft.sv[(ft.season_start == Y).values], pc[(ft.season_start == Y).values], w[(ft.season_start == Y).values]) / gp.wrmse(ft.sv[(ft.season_start == Y).values], pm[(ft.season_start == Y).values], w[(ft.season_start == Y).values]) - 1:+.2%}"
                  for Y in rs.TEST))
    # same-shift control tuned on the same derive targets
    pmd = np.asarray(gp.proj_marcel(fd, rs.K0), float)
    grid = np.round(np.arange(-0.005, 0.00501, 0.0001), 4)
    e = [gp.wrmse(fd.sv, pmd + a, fd.shots_against) for a in grid]
    a = grid[int(np.argmin(e))]
    pa = pm + a
    v = gp.verdict(ft, pa, pm)
    print(f'  same-shift control (every goalie + {a:+.4f}, tuned on 2018-22 targets): test RMSE {gp.wrmse(ft.sv, pa, ft.shots_against):.5f}, '
          f'change {v[0]:+.2%} [{v[1]:+.2%}, {v[2]:+.2%}], by season ' + ' / '.join(f'{x:+.2%}' for x in v[3]))
    # what b means: reflex GSAx vs rest GSAx (regressed the same way), and vs Marcel's dev
    ok = (ft.wn_R > 0) & (ft.wn_O > 0)
    gR = ft.wg_R / ft.wn_R.where(ok)
    gO = ft.wg_O / ft.wn_O.where(ok)
    resid = ft.sv - pm
    w = ft.shots_against
    print(f'  test rows with reflex priors {int(ok.sum())}; weighted r(prior reflex GSAx/SOG, actual - Marcel) '
          f'{rs.wcorr(gR.values, resid.values, w.values):+.3f}; r(prior rest GSAx/SOG, actual - Marcel) '
          f'{rs.wcorr(gO.values, resid.values, w.values):+.3f}; r(prior reflex, prior rest) {rs.wcorr(gR.values, gO.values, w.values):+.3f}')
    okd = (fd.wn_R > 0) & (fd.wn_O > 0)
    rd = fd.sv - pmd
    print(f'  derive rows: r(prior reflex GSAx/SOG, actual - Marcel) {rs.wcorr((fd.wg_R / fd.wn_R.where(okd)).values, rd.values, fd.shots_against.values):+.3f}; '
          f'r(prior rest GSAx/SOG, actual - Marcel) {rs.wcorr((fd.wg_O / fd.wn_O.where(okd)).values, rd.values, fd.shots_against.values):+.3f}')

    print('\n== 3. Season drift of xG on reflex shots (exploratory) ==')
    t = sh.assign(cls=np.where(sh.reflex, 'REFLEX', 'REST')).groupby(['season_start', 'cls']).agg(g=('goal', 'sum'), x=('xs', 'sum'))
    t2 = sh.groupby('season_start').apply(lambda z: pd.Series({c: z.loc[z[c], 'goal'].sum() / z.loc[z[c], 'xs'].sum()
                                                                for c in ('tip', 'reb', 'lat', 'close_fast', 'fast')}), include_groups=False)
    print('  league goals / season-scaled xG by season (1.00 = xG right for that class that season):')
    print(pd.concat([(t['g'] / t['x']).unstack('cls'), t2], axis=1).round(3).to_string())
    # cell scaling: xG rescaled so every fine shot class has league goals = xG in every season
    cell = list(zip(sh.season_start, sh.tip, sh.reb, sh.lat, sh.close_fast, sh.ttq))
    sh['cell'] = pd.factorize(pd.Series(cell))[0]
    cg = sh.groupby('cell').agg(g=('goal', 'sum'), x=('xs', 'sum'))
    shc = sh.copy()
    shc['xs'] = sh['xs'] * sh['cell'].map(cg['g'] / cg['x']).values
    rs.N_PERM = 1000
    print('  Part 1B (primary method) with xG scaled per season AND shot class:')
    for seas, lab in ((rs.ALL, 'all seasons 2017-26'), (list(range(2017, 2023)), 'derive seasons 2017-22')):
        rs.part1b_ratio(shc, seas, f'season x class scaled, {lab}')
    # R1/R2 rebuilt on the season x class scaled priors (b, K re-tuned on the same derive targets)
    csc = rs.class_sums(shc)
    fdc = rs.reflex_inputs(gp.frame(d, lgsv, rs.DERIVE), rs.class_sums(shc[shc.season_start <= 2022]))
    ftc = rs.reflex_inputs(gp.frame(d, lgsv, rs.TEST), csc)
    for name, fn in (('R1 reflex split, class-scaled', rs.proj_r1), ('R2 reflex GSAx, class-scaled', rs.proj_r2)):
        e, b, k = rs.tune2(fdc, fn, rs.B_GRID, rs.KR1_GRID)
        p = np.asarray(fn(ftc, b, k), float)
        v = gp.verdict(ftc, p, pm)
        g = gp.grades(ftc, p)
        print(f'  {name}: tuned b {b}, K {k:g} (derive RMSE {e:.5f}); test RMSE {g["RMSE"]:.5f}, change {v[0]:+.2%} '
              f'[{v[1]:+.2%}, {v[2]:+.2%}], by season ' + ' / '.join(f'{x:+.2%}' for x in v[3]) +
              f', bias {g["bias"]:+.4f}, bias removed {g["RMSE_nobias"]:.5f} (Marcel .01264) -> {v[4]}')

    print('\n== 2. Fatigue passes (exploratory) ==')
    st = rs.starts_table(sh, raw)
    sh = rs.attach_start(sh, st)
    tot = sh.groupby(['season_start', 'goalie']).agg(ga=('goal', 'sum'), xs=('xs', 'sum')).reset_index()
    KR = P['K_R']
    zd = rs.shot_frame2(sh[sh.season_start <= 2022], sc, rs.DERIVE, tot[tot.season_start <= 2022])
    pbd = np.asarray(hs.p_base(zd, KR), float)
    c_all = float((zd.goal.sum() + 50) / (pbd.sum() + 50))
    zt = rs.shot_frame2(sh, sc, rs.TEST, tot)
    yt = zt.goal.values
    pb = np.asarray(hs.p_base(zt, KR), float)
    lb = hs.ll(yt, pb)
    gid, gi = np.unique(zt.goalie.values, return_inverse=True)
    cnt = hs.boot_counts(len(gid))
    Ng = np.bincount(gi, minlength=len(gid)).astype(float)
    print(f'  baseline B on test: summed p / goals {pb.sum() / yt.sum():.4f} (B over-predicts goals by this ratio); derive {pbd.sum() / zd.goal.sum():.4f}')
    F = P['F']
    for name, p in (('constant factor fitted on derive shots', np.clip(pb * c_all, 1e-4, 0.99)),
                    ('F1 "not b2b" factor applied to every shot', np.clip(pb * F['F1 goalie back-to-back']['not b2b'], 1e-4, 0.99)),
                    ('F1 goalie back-to-back (as tested)', rs.apply_factor(zt, pb, F, 'F1 goalie back-to-back')),
                    ('F4 days since last start (as tested)', rs.apply_factor(zt, pb, F, 'F4 days since last start'))):
        dl = hs.ll(yt, p) - lb
        bd = (cnt @ np.bincount(gi, weights=dl, minlength=len(gid))) / (cnt @ Ng)
        print(f'  {name}: log-loss change {dl.mean():+.2e} [{np.percentile(bd, 2.5):+.2e}, {np.percentile(bd, 97.5):+.2e}]; by season ' +
              ' / '.join(f'{dl[(zt.season_start == Y).values].mean():+.2e}' for Y in rs.TEST))
    print(f'  (constant factor = {c_all:.4f}; F1 not-b2b factor {F["F1 goalie back-to-back"]["not b2b"]:.4f}, b2b {F["F1 goalie back-to-back"]["goalie b2b"]:.4f})')
    # F1 relative effect: b2b starts vs others on test, goals / baseline (ratio of ratios) with goalie bootstrap
    s_ = zt['is_start'].values
    for col, a_, b_ in (('b_b2b', 'goalie b2b', 'not b2b'), ('b_rest', '1', '2')):
        ma, mb = (zt[col] == a_).values & s_, (zt[col] == b_).values & s_
        Ga, Ea = np.bincount(gi[ma], yt[ma], len(gid)), np.bincount(gi[ma], pb[ma], len(gid))
        Gb, Eb = np.bincount(gi[mb], yt[mb], len(gid)), np.bincount(gi[mb], pb[mb], len(gid))
        r = (cnt @ Ga) / (cnt @ Ea) / ((cnt @ Gb) / (cnt @ Eb))
        print(f'  test {col}: goals/B on "{a_}" vs "{b_}": ratio {Ga.sum() / Ea.sum() / (Gb.sum() / Eb.sum()):.3f} '
              f'[{np.percentile(r, 2.5):.3f}, {np.percentile(r, 97.5):.3f}]')


if __name__ == '__main__':
    main()
