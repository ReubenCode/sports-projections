#!/usr/bin/env python3
"""part_b_season.py -- Part B: NHL Marcel at the season level (shots, goals, points per game).

    python nhl/rnd_marcel_vs_model_20261205/part_b_season.py

Steps (all from ~/sql_practice/nhl/nhl_skaters.csv, seasons 2010-11..2025-26; the 2026-27 partial season is never read):
  1. Derive Marcel's regression amount K (games of league average), per stat and per position group (F / D), on target
     seasons 2013-14..2022-23 only (DERIVE). Also decide on those seasons whether the age step (peak 27) and the era
     adjustment (past seasons rescaled to last season's league rate) help. `marcel_plain` = no age, no era.
  2. Test on 2023-24, 2024-25, 2025-26 (TEST; never used to pick anything): Marcel vs last season only vs the
     unweighted 3-year average, graded by MAE / RMSE weighted by games played, bias, weighted correlation.
  3. Goals split: goals/game = Marcel shots/game x shooting % (career, era-adjusted, + 300 shots of positional league
     average). Does it beat plain Marcel on goals?
Who is graded: skaters who played in the target season AND the season before (so every method has a number).
Writes out/part_b_*.csv and prints the tables used in RESULTS.md. Also writes out/marcel_K.json, which Part A reads.
"""
import json
import os

import numpy as np
import pandas as pd

import marcel as M

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
DERIVE = list(range(2013, 2023))
TEST = [2023, 2024, 2025]
STATS = ('shots', 'goals', 'points')
K_GRID = list(range(0, 161, 5))
SH_K = 300


def season_name(y):
    return f"{y}-{str(y + 1)[2:]}"


def wstats(proj, act, w):
    e = proj - act
    W = w.sum()
    mae = (w * e.abs()).sum() / W
    rmse = np.sqrt((w * e ** 2).sum() / W)
    bias = (w * e).sum() / W
    mp, ma = (w * proj).sum() / W, (w * act).sum() / W
    cov = (w * (proj - mp) * (act - ma)).sum() / W
    r = cov / np.sqrt((w * (proj - mp) ** 2).sum() / W * (w * (act - ma) ** 2).sum() / W)
    return mae, rmse, bias, r


def boot_diff(fr, a, b, reps=2000, seed=7):
    """GP-weighted MAE and RMSE of method a minus method b, with a 95% CI from resampling PLAYERS (all of a player's
    test seasons move together). Negative = a is better."""
    rng = np.random.default_rng(seed)
    fr = fr.dropna(subset=[a, b, 'act'])
    pid = fr['player_id'].values
    uniq, inv = np.unique(pid, return_inverse=True)
    w = fr['gp'].values
    ea, eb = fr[a].values - fr['act'].values, fr[b].values - fr['act'].values
    per = np.vstack([np.bincount(inv, w * np.abs(ea)), np.bincount(inv, w * np.abs(eb)),
                     np.bincount(inv, w * ea ** 2), np.bincount(inv, w * eb ** 2), np.bincount(inv, w)])

    def stat(c):
        s_ = per[:, c].sum(axis=1) if c is not None else per.sum(axis=1)
        return s_[0] / s_[4] - s_[1] / s_[4], np.sqrt(s_[2] / s_[4]) - np.sqrt(s_[3] / s_[4])
    pt = stat(None)
    bs = np.array([stat(rng.integers(0, len(uniq), len(uniq))) for _ in range(reps)])
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    return (f"MAE {pt[0]:+.4f} [{lo[0]:+.4f}, {hi[0]:+.4f}]  RMSE {pt[1]:+.4f} [{lo[1]:+.4f}, {hi[1]:+.4f}]"
            f"  (n {len(fr)} player-seasons, {len(uniq)} players)")


def frame(d, y, stat, K, age, era=False):
    """Graded rows for target season y: actual rate, gp weight, Marcel, last season, 3-year average."""
    tgt = d[(d['season_start'] == y) & (d['gp'] > 0)].set_index('player_id')
    last = M.last_season(d, y, stat)
    tgt = tgt[tgt.index.isin(last.dropna().index)]
    hist = d[d['season_start'] < y]
    mar = M.marcel(hist, y, stat, K=1.0, age=False, era=era)  # K applied below per group
    out = pd.DataFrame({'grp': tgt['grp'], 'gp': tgt['gp'], 'act': tgt[stat] / tgt['gp'],
                        'last': last.reindex(tgt.index), 'avg3': M.three_year_avg(hist, y, stat).reindex(tgt.index),
                        'w_stat': mar['w_stat'].reindex(tgt.index), 'w_gp': mar['w_gp'].reindex(tgt.index),
                        'lg': mar['lg'].reindex(tgt.index), 'age_t': mar['age_t'].reindex(tgt.index)})
    kk = out['grp'].map(K) if isinstance(K, dict) else K
    out['marcel'] = (out['w_stat'] + kk * out['lg']) / (out['w_gp'] + kk)
    if age:
        out['marcel'] = out['marcel'] * M.age_mult(out['age_t'])
    out['season'] = y
    return out


def derive_K(d, seasons=DERIVE):
    """Per stat x group x variant (age step on/off, era adjustment on/off): K minimising games-weighted squared error
    over the DERIVE seasons."""
    res, curves = {}, []
    for stat in STATS:
        for era in (False, True):
            base = pd.concat([frame(d, y, stat, 0.0, False, era) for y in seasons])
            for grp in ('F', 'D'):
                b = base[base['grp'] == grp]
                for age in (False, True):
                    best = None
                    for K in K_GRID:
                        p = (b['w_stat'] + K * b['lg']) / (b['w_gp'] + K)
                        if age:
                            p = p * M.age_mult(b['age_t'])
                        sse = (b['gp'] * (p - b['act']) ** 2).sum()
                        curves.append({'stat': stat, 'grp': grp, 'age': age, 'era': era, 'K': K,
                                       'rmse': np.sqrt(sse / b['gp'].sum())})
                        if best is None or sse < best[1]:
                            best = (K, sse, b['gp'].sum())
                    res[(stat, grp, age, era)] = best
    return res, pd.DataFrame(curves)


def main():
    os.makedirs(OUT, exist_ok=True)
    d = M.load_seasons(before_start=2026)                 # never the 2026-27 partial season
    print(f"season lines: {len(d)} player-seasons, {d['season_start'].min()}..{d['season_start'].max()}")

    # 1. derive K and the age decision on DERIVE seasons only
    res, curves = derive_K(d)
    curves.to_csv(os.path.join(OUT, 'part_b_K_curves.csv'), index=False)
    print("\n== Regression amount K (weighted games of league average), derived on target seasons "
          f"{season_name(DERIVE[0])}..{season_name(DERIVE[-1])} ==")
    VAR = [(False, False), (True, False), (False, True), (True, True)]      # (age, era)
    print(f"{'stat':7s} {'grp':3s} " + ' '.join(f"{('K age' if a else 'K') + ('+era' if e else ''):>10s} {'RMSE':>7s}"
                                                for a, e in VAR))
    choice = {}
    for stat in STATS:
        for grp in ('F', 'D'):
            print(f"{stat:7s} {grp:3s} " + ' '.join(
                f"{res[(stat, grp, a, e)][0]:10d} {np.sqrt(res[(stat, grp, a, e)][1] / res[(stat, grp, a, e)][2]):7.4f}"
                for a, e in VAR))
        # variant chosen per stat on the DERIVE seasons: lowest pooled (F + D) squared error
        pooled = {v: sum(res[(stat, g) + v][1] for g in ('F', 'D')) for v in VAR}
        choice[stat] = min(pooled, key=pooled.get)
    print("variant chosen on derive seasons (age, era):", choice)
    use_age = {s_: choice[s_][0] for s_ in STATS}
    use_era = {s_: choice[s_][1] for s_ in STATS}
    Ks = {stat: {g: res[(stat, g) + choice[stat]][0] for g in ('F', 'D')} for stat in STATS}
    Ks_noage = {stat: {g: res[(stat, g, False, False)][0] for g in ('F', 'D')} for stat in STATS}
    Ks_era = {stat: {g: res[(stat, g, use_age[stat], True)][0] for g in ('F', 'D')} for stat in STATS}

    # Part A's Marcel (2026-27 games) may use every season before 2026-27: re-derive on 2013-14..2025-26
    resA, _ = derive_K(d, DERIVE + TEST)
    partA = {}
    for stat in STATS:
        pooled = {v: sum(resA[(stat, g) + v][1] for g in ('F', 'D')) for v in VAR}
        v = min(pooled, key=pooled.get)
        partA[stat] = {'age': v[0], 'era': v[1], 'K': {g: resA[(stat, g) + v][0] for g in ('F', 'D')},
                       'rmse_by_variant': {f"age={a},era={e}": float(np.sqrt(pooled[(a, e)] / sum(
                           resA[(stat, g, a, e)][2] for g in ('F', 'D')))) for a, e in VAR}}
    print("Part A Marcel (derived on 2013-14..2025-26):", {k: (v['age'], v['era'], v['K']) for k, v in partA.items()})
    with open(os.path.join(OUT, 'marcel_K.json'), 'w') as f:
        json.dump({'derived_on': [season_name(y) for y in DERIVE], 'K': Ks, 'K_plain': Ks_noage,
                   'use_age': use_age, 'use_era': use_era, 'peak_age': M.PEAK_AGE,
                   'part_a': {'derived_on': [season_name(y) for y in DERIVE + TEST], **partA}}, f, indent=1)

    # 2. TEST seasons: Marcel vs last season vs 3-year average
    rows = []
    for stat in STATS:
        for y in TEST:
            fr = frame(d, y, stat, Ks[stat], use_age[stat], use_era[stat])
            fr0 = frame(d, y, stat, Ks_noage[stat], False, False)
            fr['marcel_plain'] = fr0['marcel']
            fr['marcel_era'] = frame(d, y, stat, Ks_era[stat], use_age[stat], True)['marcel']
            fr.to_csv(os.path.join(OUT, f'part_b_{stat}_{y}.csv'))
            for grp in ('All', 'F', 'D'):
                g = fr if grp == 'All' else fr[fr['grp'] == grp]
                for meth in ('marcel', 'marcel_plain', 'marcel_era', 'avg3', 'last'):
                    mae, rmse, bias, r = wstats(g[meth], g['act'], g['gp'])
                    rows.append({'stat': stat, 'season': season_name(y), 'grp': grp, 'method': meth, 'n': len(g),
                                 'gp': int(g['gp'].sum()), 'MAE': mae, 'RMSE': rmse, 'bias': bias, 'r': r})
    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(OUT, 'part_b_test.csv'), index=False)
    pd.set_option('display.width', 200)
    for stat in STATS:
        print(f"\n== {stat}/game, test seasons (All skaters; MAE/RMSE/bias per game, weighted by GP) ==")
        t = T[(T['stat'] == stat) & (T['grp'] == 'All')]
        print(t.pivot_table(index=['season', 'n'], columns='method', values=['MAE', 'RMSE'], sort=False)
              .round(4).to_string())
        print(t.pivot_table(index='season', columns='method', values=['bias', 'r']).round(4).to_string())
        fr = pd.concat([pd.read_csv(os.path.join(OUT, f'part_b_{stat}_{y}.csv')) for y in TEST])
        for a, b in (('marcel', 'last'), ('marcel', 'avg3')):
            print(f"  {a} - {b}, test seasons pooled, player-bootstrap 95% CI: " + boot_diff(fr, a, b))
        # improvement over baselines (skill vs last season: 1 - RMSE_marcel / RMSE_last)
        for grp in ('F', 'D'):
            tg = T[(T['stat'] == stat) & (T['grp'] == grp)].pivot_table(index='season', columns='method',
                                                                         values='RMSE')
            print(f"  {grp}: RMSE skill of Marcel vs last season: " +
                  ', '.join(f"{s} {100 * (1 - r['marcel'] / r['last']):+.1f}%" for s, r in tg.iterrows()))

    # pooled over the three test seasons (one table per stat, the headline in RESULTS.md)
    pooled = []
    for stat in STATS:
        fr = pd.concat([pd.read_csv(os.path.join(OUT, f'part_b_{stat}_{y}.csv')) for y in TEST])
        for grp in ('All', 'F', 'D'):
            g = fr if grp == 'All' else fr[fr['grp'] == grp]
            for meth in ('marcel', 'marcel_plain', 'avg3', 'last'):
                mae, rmse, bias, r = wstats(g[meth], g['act'], g['gp'])
                pooled.append({'stat': stat, 'grp': grp, 'method': meth, 'n': len(g), 'MAE': mae, 'RMSE': rmse,
                               'bias': bias, 'r': r})
    P = pd.DataFrame(pooled)
    P.to_csv(os.path.join(OUT, 'part_b_test_pooled.csv'), index=False)
    print("\n== Test seasons 2023-24..2025-26 pooled (GP-weighted) ==")
    print(P.set_index(['stat', 'grp', 'method']).round(4).to_string())

    # 3. goals split: Marcel shots/game x regressed shooting %
    print(f"\n== Goals/game: plain Marcel vs Marcel shots x regressed sh% (K {SH_K} shots, era-adjusted) ==")
    g_rows = []
    for y in DERIVE + TEST:
        fr = frame(d, y, 'goals', Ks['goals'], use_age['goals'], use_era['goals'])
        sh = frame(d, y, 'shots', Ks['shots'], use_age['shots'], use_era['shots'])
        hist = d[d['season_start'] < y]
        for shk in (150, SH_K, 600):
            shp, _ = M.shooting_pct(hist, y, shk)
            fr[f'split_{shk}'] = sh['marcel'] * shp.reindex(fr.index)
        fr['split_nosh_reg'] = sh['marcel'] * M.shooting_pct(hist, y, 0)[0].reindex(fr.index)
        fr.to_csv(os.path.join(OUT, f'part_b_goals_split_{y}.csv'))
        for grp in ('All', 'F', 'D'):
            g = fr if grp == 'All' else fr[fr['grp'] == grp]
            for meth in ('marcel', 'last', 'avg3', 'split_150', f'split_{SH_K}', 'split_600', 'split_nosh_reg'):
                ok = g[meth].notna()
                mae, rmse, bias, r = wstats(g.loc[ok, meth], g.loc[ok, 'act'], g.loc[ok, 'gp'])
                g_rows.append({'season': season_name(y), 'block': 'test' if y in TEST else 'derive', 'grp': grp,
                               'method': meth, 'n': int(ok.sum()), 'MAE': mae, 'RMSE': rmse, 'bias': bias, 'r': r})
    G = pd.DataFrame(g_rows)
    G.to_csv(os.path.join(OUT, 'part_b_goals_split.csv'), index=False)
    frs = pd.concat([pd.read_csv(os.path.join(OUT, f'part_b_goals_split_{y}.csv')) for y in TEST])
    for grp in ('All', 'F', 'D'):
        g = frs if grp == 'All' else frs[frs['grp'] == grp]
        res_ = {m: wstats(g[m], g['act'], g['gp']) for m in ('marcel', f'split_{SH_K}', 'last', 'avg3')}
        print(f"  {grp} pooled test: " + '; '.join(f"{m} MAE {v[0]:.4f} RMSE {v[1]:.4f} bias {v[2]:+.4f} r {v[3]:.3f}"
                                                 for m, v in res_.items()))
        print(f"  {grp}: split_{SH_K} - marcel, test seasons pooled, player-bootstrap 95% CI: "
              + boot_diff(g, f'split_{SH_K}', 'marcel'))
    for blk in ('derive', 'test'):
        gb = G[G['block'] == blk]
        print(f"\n-- {blk} seasons, mean over seasons of per-season metrics --")
        print(gb.groupby(['grp', 'method'])[['MAE', 'RMSE', 'bias', 'r']].mean().round(5).to_string())
    print("\n-- test seasons, per season (All) --")
    print(G[(G['block'] == 'test') & (G['grp'] == 'All')]
          .pivot_table(index='season', columns='method', values='RMSE').round(5).to_string())
    print(G[(G['block'] == 'test')].pivot_table(index=['season', 'grp'], columns='method', values='RMSE')
          .round(5).to_string())


if __name__ == '__main__':
    main()
