#!/usr/bin/env python3
"""build.py -- player-season 5v5 table + within-team role tier + TOI-based quality of competition for the NHL aging
"role vs skill" study (R&D 2026-12-11). Pre-registration: PREREG.md (read it first).

    nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_role_20261211/build.py > nhl/rnd_nhl_aging_role_20261211/out/build.txt

No new game parser: every game goes through the 12/11 part-2 builder's game()
(nhl/rnd_nhl_aging_for_against_20261211/build.py, imported), which is the 12/9 aging study's construction (shift charts +
pbp via nhl/rnd_linemates_points_20261205/build_onice.py; 5v5 = 5 skaters + 1 goalie per side by shift chart, periods 1-3;
events need situationCode 1551 and the 5v5 mask at second T-1; games whose attempts do not line up 1:1 with shots.pkl or that
lack a shift chart are dropped). From its output this script keeps:
  * per skater-game: team, all-strength TOI (periods 1-4), 5v5 TOI, individual 5v5 goals / A1 / A2;
  * per opponent pair (i, k): shared 5v5 seconds (teammate pairs are not kept).
and derives per player-season:
  * the 12/9 Tier A columns (toi_all, toi5, gp, g5, a1, a2, pts5, teams, age, position, grp);
  * primary team = the team he played most games for that season (ties: more all-strength minutes, then lower team id);
  * role tier (all-strength): on each (season, team), skaters of his group with >= 20 GP FOR THAT TEAM are ranked by
    all-strength TOI per game with that team; forwards ranked 1-6 = 'top' (top-6), others 'bottom'; defencemen ranked 1-4 =
    'top' (top-4), others 'bottom'. His season tier = his tier on his primary team; no tier ('none') if he has < 20 GP for
    his primary team. Same with 5v5 TOI per game (sensitivity) -> tier5;
  * qoc_toi = 5v5-shared-seconds-weighted mean, over every opponent he faced at 5v5, of that opponent's season all-strength
    TOI per game relative to the league average of the opponent's position group (F / D) that season.
Writes cache/role.pkl (git-ignored by not being added). Reads nothing from 2026-27.
"""
import importlib.util
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
CACHE = os.path.join(HERE, 'cache')
SEASONS = list(range(2017, 2026))
GP_FLOOR = 20
TOP_N = {'F': 6, 'D': 4}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


FB = _load('fa_build', os.path.join(REPO, 'nhl', 'rnd_nhl_aging_for_against_20261211', 'build.py'))


def game(gid):
    g, st, out = FB.game(gid)
    if st != 'ok':
        return g, st, None
    pl, pr = out
    pl = pl[['gid', 'pid', 'team', 'pos', 'toi_all', 'toi5', 'g5', 'a1', 'a2']]
    opp = pr['same'] == 0
    return g, st, (pl, pr['i'][opp], pr['j'][opp], pr['sec'][opp])


def main():
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    FB.G['shots'] = FB.load_shots()                 # inherited by the forked workers (as both earlier studies)
    gids_all = sorted(FB.G['shots'])
    sf = pd.read_csv(FB.SEASON_FILE)[['season_start', 'player_id', 'age', 'position', 'name']]
    os.makedirs(CACHE, exist_ok=True)
    pls, opp_seasons, status_all = [], {}, []
    for season in SEASONS:
        gids = [g for g in gids_all if int(g[:4]) == season]
        if lim:
            gids = gids[:: max(1, len(gids) // lim)][:lim]
        with Pool(4) as pool:
            res = pool.map(game, gids, chunksize=25)
        status_all += [(r[0], r[1]) for r in res]
        ok = [r[2] for r in res if r[1] == 'ok']
        pl = pd.concat([o[0] for o in ok], ignore_index=True)
        pl['season_start'] = season
        pls.append(pl)
        op = pd.DataFrame({'i': np.concatenate([o[1] for o in ok]), 'k': np.concatenate([o[2] for o in ok]),
                           'sec': np.concatenate([o[3] for o in ok])})
        opp_seasons[season] = op.groupby(['i', 'k'], as_index=False)['sec'].sum()
        print(f'season {season}: games ok {len(ok)} of {len(gids)}, opponent pair rows {len(opp_seasons[season])}', flush=True)
        del res, ok
    del FB.G['shots']
    st = pd.Series([s for _, s in status_all]).value_counts()
    print('status:', st.to_dict())
    bad = [(g, s) for g, s in status_all if s != 'ok']
    print('dropped by season:', pd.Series([g[:4] for g, _ in bad], dtype=object).value_counts().sort_index().to_dict())
    pg = pd.concat(pls, ignore_index=True)

    # player-season (12/9 Tier A columns)
    teams = pg.groupby(['season_start', 'pid'])['team'].agg(lambda s: ','.join(str(t) for t in sorted(set(s))))
    sums = ['toi_all', 'toi5', 'g5', 'a1', 'a2']
    ps = pg.groupby(['season_start', 'pid'])[sums].sum()
    ps['gp'] = pg.groupby(['season_start', 'pid']).size()
    ps['teams'] = teams
    ps['pbp_pos'] = pg.groupby(['season_start', 'pid'])['pos'].last()
    ps = ps.reset_index()
    ps['toi_all'] /= 60.0
    ps['toi5'] /= 60.0
    ps['pts5'] = ps['g5'] + ps['a1'] + ps['a2']
    m = ps.merge(sf.rename(columns={'player_id': 'pid'}), on=['season_start', 'pid'], how='left')
    print('player-seasons:', len(m), ' without age/position in the season file:', int(m['age'].isna().sum()),
          '(kept as opponents / for team ranks with the pbp position; dropped from the analysis table)')
    m['grp'] = np.where(m['position'].fillna(m['pbp_pos']) == 'D', 'D', 'F')

    # per (season, team, player): games and minutes for that team
    pt = pg.groupby(['season_start', 'team', 'pid']).agg(gp_t=('gid', 'size'), toi_all_t=('toi_all', 'sum'),
                                                          toi5_t=('toi5', 'sum')).reset_index()
    pt['toi_all_t'] /= 60.0
    pt['toi5_t'] /= 60.0
    grp_of_season = m.set_index(['season_start', 'pid'])['grp']
    pt['grp'] = grp_of_season.reindex(pd.MultiIndex.from_frame(pt[['season_start', 'pid']])).to_numpy()
    # primary team
    prim = pt.sort_values(['season_start', 'pid', 'gp_t', 'toi_all_t', 'team'], ascending=[True, True, False, False, True])
    prim = prim.drop_duplicates(['season_start', 'pid'])[['season_start', 'pid', 'team', 'gp_t']]
    prim = prim.rename(columns={'team': 'team_primary', 'gp_t': 'gp_primary'})
    m = m.merge(prim, on=['season_start', 'pid'], how='left')
    for col, name in (('toi_all_t', 'tier'), ('toi5_t', 'tier5')):
        d = pt.copy()
        d['rate'] = d[col] / d['gp_t']
        d['elig'] = d['gp_t'] >= GP_FLOOR
        d['rank'] = np.nan
        e = d[d['elig']]
        d.loc[e.index, 'rank'] = e.groupby(['season_start', 'team', 'grp'])['rate'].rank(ascending=False, method='first')
        topn = d['grp'].map(TOP_N)
        d[name] = np.where(~d['elig'], 'none', np.where(d['rank'] <= topn, 'top', 'bottom'))
        d = d.rename(columns={'team': 'team_primary', 'rank': f'{name}_rank'})
        m = m.merge(d[['season_start', 'team_primary', 'pid', name, f'{name}_rank']], on=['season_start', 'team_primary', 'pid'],
                    how='left')
        if name == 'tier':
            chk = d[d['elig']].groupby(['season_start', 'team_primary', 'grp'])[name].apply(lambda s: (s == 'top').sum())
            print(f'{name}: top-tier players per (season, team, group): ' +
                  str(chk.groupby(level=2).value_counts().sort_index().to_dict()))

    # TOI-based quality of competition
    lg = m.groupby(['season_start', 'grp'])[['toi_all', 'gp']].sum()
    lg = (lg['toi_all'] / lg['gp']).rename('lg_toi')
    m = m.join(lg, on=['season_start', 'grp'])
    m['toi_rel'] = (m['toi_all'] / m['gp']) / m['lg_toi']
    qs = []
    for season in SEASONS:
        op = opp_seasons[season]
        rel = m[m['season_start'] == season].set_index('pid')['toi_rel']
        op = op.assign(q=rel.reindex(op['k']).to_numpy())
        miss = op['q'].isna()
        if miss.any():
            print(f'  season {season}: opponent rows without a TOI value (dropped): {int(miss.sum())}')
        op = op[~miss]
        num = (op['sec'] * op['q']).groupby(op['i']).sum()
        den = op['sec'].groupby(op['i']).sum()
        qs.append(pd.DataFrame({'season_start': season, 'pid': num.index, 'qoc_toi': (num / den).to_numpy(),
                                'qoc_sec': den.to_numpy()}))
    m = m.merge(pd.concat(qs, ignore_index=True), on=['season_start', 'pid'], how='left')
    m = m[m['age'].notna()].copy()
    m['age'] = m['age'].astype(int)
    m.to_pickle(os.path.join(CACHE, 'role.pkl'))

    # build checks (counts only)
    print('games used by season:', pg.groupby('season_start')['gid'].nunique().to_dict())
    print('5v5 person-minutes by season:', m.groupby('season_start')['toi5'].sum().round(0).astype(int).to_dict())
    print('individual 5v5 goals (total, check vs 12/11 build 44029):', int(m['g5'].sum()))
    q_ = m[m['toi5'] >= 250]
    print('qualified (>= 250 5v5 min) player-seasons by group:', q_.groupby('grp').size().to_dict())
    print('qualified seasons by group x tier:', q_.groupby(['grp', 'tier']).size().to_dict())
    print('qualified seasons by group x tier5:', q_.groupby(['grp', 'tier5']).size().to_dict())
    print('tier vs tier5 agreement among qualified with both defined:',
          round(float((q_['tier'] == q_['tier5'])[(q_['tier'] != 'none') & (q_['tier5'] != 'none')].mean()), 3))
    print('qoc_toi qualified: n', int(q_['qoc_toi'].notna().sum()), 'mean', round(float(q_['qoc_toi'].mean()), 4),
          'sd', round(float(q_['qoc_toi'].std()), 4), 'min', round(float(q_['qoc_toi'].min()), 4),
          'max', round(float(q_['qoc_toi'].max()), 4))
    print('opponent share of 5v5 seconds (qoc_sec / (5 * toi5 * 60)), qualified, median:',
          round(float((q_['qoc_sec'] / (5 * q_['toi5'] * 60)).median()), 4))
    # cross-check against the 12/11 part-2 cache if it is on disk (same construction -> identical rows)
    for p in [os.path.join(REPO, 'nhl/rnd_nhl_aging_for_against_20261211/cache/tier.pkl')] + \
            [os.path.join(REPO, '..', d, 'nhl/rnd_nhl_aging_for_against_20261211/cache/tier.pkl')
             for d in sorted(os.listdir(os.path.join(REPO, '..')))]:
        if os.path.exists(p):
            T = pd.read_pickle(p).rename(columns={'player_id': 'pid'})
            j = m.merge(T[['season_start', 'pid', 'toi_all', 'toi5', 'gp', 'pts5']], on=['season_start', 'pid'], suffixes=('', '_p2'))
            print(f'cross-check vs {os.path.relpath(p, REPO)}: rows {len(m)} vs {len(T)}, joined {len(j)}; max |diff| toi_all '
                  f'{(j["toi_all"] - j["toi_all_p2"]).abs().max():.6f}, toi5 {(j["toi5"] - j["toi5_p2"]).abs().max():.6f}, '
                  f'gp {(j["gp"] - j["gp_p2"]).abs().max()}, pts5 {(j["pts5"] - j["pts5_p2"]).abs().max()}')
            break
    print('wrote cache/role.pkl')


if __name__ == '__main__':
    main()
