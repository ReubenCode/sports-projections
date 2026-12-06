#!/usr/bin/env python3
"""build_projections.py -- rest-of-season NHL skater projections 2026-27 for the research site (NHL player projections page).

Refresh (one command; fetches only finished games that are not cached yet, politely):
    python nhl/research/build_projections.py --fetch
Options: --through YYYY-MM-DD (default: yesterday, US Eastern); --derive (re-derive the in-season weights for goals and
points on 2025-26 game logs and write out/blend_weights.json; run once, committed).
Writes mlb-app/src/data/research/nhl/skater_projections.json (committed; the page reads it at build time, so a refresh
ships with the next site deploy) and prints its checks to stdout (keep the printout as out/build_projections.txt).

What it computes (nothing here is new modelling; every setting is frozen from an audited 12/5 study):
 1. PRESEASON 2026-27, per game, from season data through 2025-26 only (~/sql_practice/nhl/nhl_skaters.csv as CSV, the
    season study's ixG per player-season, stats-API PP time, 5v5 on-ice tables from shift charts):
    - shots  = the season study's combined model (nhl/rnd_season_improvements_20261205): projected ice time/game
               (3/1/0 weights, K 15 F / 20 D games) x Marcel shots per minute (K 800 F / 900 D minutes) x hockey aging
               (delta-method curve, strength 0.75).                                           test: -6.1% RMSE vs Marcel
    - goals  = combined goals: those shots x xG per shot (K 200 F / 25 D shots) x league goals per xG x finishing
               (K 80 xG).                                                                     test: -4.0% RMSE vs Marcel
    - points = L3 of the linemates study (nhl/rnd_linemates_points_20261205): 5v5 TOI x on-ice goals for per minute pulled
               toward a linemate-quality prior x IPP + PP TOI x PP points per PP minute + other TOI x other points per
               minute, x hockey aging.                                                         test: -3.75% RMSE vs Marcel
    The functions are the studies' own (season_lib, run_study, run_points, run_linemates), imported, not copied.
    SELF-CHECK: the same code for target 2025-26 must reproduce both studies' committed Lightning 2025-26 tables.
 2. ROOKIES (no NHL games in 2023-24..2025-26): no projection exists, so the start is the 2025-26 league average per game
    for his position group (forwards / defensemen), flagged in the JSON and on the page.
 3. IN-SEASON: (stat so far + m x preseason) / (games so far + m), the "blend" of nhl/rnd_marcel_vs_model_20261205.
    m (games of weight on the preseason number): shots 15 F / 14 D (that study, derived on 2025-26); goals and points
    derived here the same way (--derive): every 2025-26 skater-game predicted from the games before it, m on a 0..300
    grid minimising squared error, per F/D, with the 2025-26 preseason numbers from step 1 as the prior.
 4. REST OF SEASON = blended per-game rate x the team's remaining games (82 - games played), i.e. IF he plays every one.
    Games played is not projected (injuries, scratches, trades are not modelled).
2026-27 games come from cached play-by-play (inseason.py; checked against the official season lines: games, goals and
assists match exactly, shots within 1 for 1% of players).
"""
import argparse
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
NHL = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(NHL, '..'))
SS = os.path.join(NHL, 'rnd_season_improvements_20261205')
PS = os.path.join(NHL, 'rnd_points_role_20261205')
LS = os.path.join(NHL, 'rnd_linemates_points_20261205')
PA = os.path.join(NHL, 'rnd_marcel_vs_model_20261205')
for p in (SS, PS, LS, HERE):
    sys.path.insert(0, p)
import season_lib as L  # noqa: E402
import run_study as RS  # noqa: E402
import run_points as RP  # noqa: E402
import run_linemates as RL  # noqa: E402
import inseason as I  # noqa: E402

OUT = os.path.join(HERE, 'out')
JSON_OUT = os.path.join(REPO, 'mlb-app', 'src', 'data', 'research', 'nhl', 'skater_projections.json')
BOX_2025 = os.path.join(os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections')), 'nhl/data/nhl_boxscores_2025-2026.json')
SEASON_GAMES = 82
GRID = np.arange(0, 301, 1)

SSP = json.load(open(os.path.join(SS, 'out', 'params.json')))
COMB = {k.split('|')[1]: v['params'] for k, v in SSP['cands'].items() if k.startswith('COMB|')}
TOI_W = tuple(int(c) for c in SSP['toi']['weights'])                       # (3, 1, 0)
TOI_K = {g: SSP['toi']['K'][g]['Kt'] for g in L.GROUPS}                    # F 15 / D 20 games
LAM = SSP['c4_lambda']['shots']['F']                                       # 0.75 (all stats, both groups)
LMP = json.load(open(os.path.join(LS, 'out', 'params.json')))              # L3, toi5
PRC = json.load(open(os.path.join(PS, 'out', 'params_age543.json')))['C']['params']
M_SHOTS = json.load(open(os.path.join(PA, 'out', 'part_a_params.json')))['m_by_grp']   # F 15 / D 14


def by_grp(fr, fn):
    out = np.full(len(fr), np.nan)
    for g in L.GROUPS:
        sel = (fr['grp'] == g).values
        if sel.any():
            out[sel] = fn(fr[sel], g)
    return out


# ------------------------------------------------------------------------------------------------- data (studies' loaders)
def load_data():
    d, _rel, _ts = RP.load_all()                    # CSV <= 2025-26 + ixG + stats-API PP/on-ice columns
    O = pd.read_csv(os.path.join(LS, 'out', 'onice_player_season.csv'))
    O['pts5'] = O['g5'] + O['a1_5'] + O['a2_5']
    d = d.merge(O[['season_start', 'player_id', 'toi5', 'toi_all', 'gp_sh', 'gf5', 'ga5', 'xgf5', 'xga5', 'pts5', 'g5',
                   'pts_pbp', 'last_team']].rename(columns={'last_team': 'sh_last_team'}),
                on=['season_start', 'player_id'], how='left')
    # season study C5 columns (run_study.main, verbatim logic)
    lgr = d.groupby(['season_start', 'grp']).apply(lambda g: g['goals'].sum() / g['ixg'].sum())
    d['ixgn'] = d['ixg'] * pd.Series([lgr.get((s, g), np.nan) for s, g in zip(d['season_start'], d['grp'])], index=d.index)
    d['ixgn'] = d['ixgn'].where(d['season_start'] >= 2017)
    d['shots_x'] = d['shots'].where(d['ixg'].notna(), 0)
    # linemates study shift-era frame (run_linemates.main, verbatim logic)
    ds = d[d['season_start'] >= RL.SH0].copy()
    for c in ('toi5', 'gp_sh', 'gf5', 'xgf5', 'pts5'):
        ds[c] = ds[c].fillna(0.0)
    ds['nf_pts'] = ds['points'] - ds['pts5']
    ds['nf_toi'] = (ds['toi'] - ds['toi5']).clip(lower=0)
    ds['oth_pts'] = ds['points'] - ds['pts5'] - ds['pp_points']
    ds['oth_toi'] = (ds['toi'] - ds['toi5'] - ds['pp_toi'].fillna(0)).clip(lower=0)
    lg5 = ds.groupby('season_start').apply(lambda g: g['gf5'].sum() / g['xgf5'].sum())
    for w in RL.OMEGA:
        ds[f'gfx{int(w * 100)}'] = (1 - w) * ds['gf5'] + w * ds['xgf5'] * ds['season_start'].map(lg5)
    pairs = pd.read_csv(os.path.join(LS, 'out', 'pairs_season.csv.gz'))
    curves = {(st, g): RS.age_curve(d, st, g) for st in ('shots', 'points') for g in L.GROUPS}
    return d, ds, lgr, pairs, curves


# ------------------------------------------------------------------------------------------------- preseason projection
def preseason(d, ds, lgr, pairs, curves, T, players):
    """players: DataFrame player_id, grp. Returns it with shots/goals/points per game for target season T (data <= T-1),
    hist (has any 2-3 prior-season row), and the pieces. Rows without history are NaN (caller applies the rookie rule)."""
    F = players[['player_id', 'grp']].copy().reset_index(drop=True)
    F['y'] = T
    tgt = d.set_index(['season_start', 'player_id'])
    # age_t / age_b from the first attach (5/4/3), as both studies
    RS.attach(F, d, 'rp', 'points', exp='toi', era=True)
    RS.attach(F, d, 'r_shots', 'shots', exp='toi', era=False)
    RS.attach(F, d, f"toi_{''.join(map(str, TOI_W))}", 'toi', exp='gp', weights=TOI_W)
    F['toi_proj'] = by_grp(F, lambda fr, g: RS.m(fr, 'toi_310', TOI_K[g]))
    F['hist'] = F['rp_we'].fillna(0) > 0
    # shots (combined): TOI x rate x hockey aging
    F['shots'] = by_grp(F, lambda fr, g: fr['toi_proj'].values * RS.m(fr, 'r_shots', COMB['shots'][g]['K'])
                        * RS.curve_mult(fr, curves[('shots', g)], LAM))
    # goals (combined): shots x xG/shot x league goals per xG x finishing
    RS.attach(F, d, 'q', 'ixg', exp='shots_x', era=True)
    RS.attach(F, d, 'f', 'goals', exp='ixgn', era=False)
    F['s_lg'] = [lgr[(T - 1, g)] for g in F['grp']]
    F['goals'] = by_grp(F, lambda fr, g: fr['shots'].values * RS.m(fr, 'q', COMB['goals'][g]['Kq']) * fr['s_lg'].values
                        * RS.m(fr, 'f', COMB['goals'][g]['Kf']))
    # points (L3)
    F['agem'] = by_grp(F, lambda fr, g: RS.curve_mult(fr, curves[('points', g)], RL.LAM))
    W = tuple(int(c) for c in PRC['pptoi']['W'])
    RS.attach(F, d, 'ptC', 'pp_toi', exp='gp', weights=W, era=True)
    RS.attach(F, d, 'ppr', 'pp_points', exp='pp_toi', era=True)
    F['pptoi_proj'] = by_grp(F, lambda fr, g: RS.m(fr, 'ptC', PRC['pptoi']['K'][g]['Kpt']))
    F['pprate'] = by_grp(F, lambda fr, g: RS.m(fr, 'ppr', PRC['rates'][g]['K2']))
    rel = RL.rel_table(d, curves, [T])
    team = {pid: tgt['sh_last_team'].get((T - 1, pid), np.nan) for pid in F['player_id']}
    qn, _ = RL.lq(pairs[pairs['season_start'] == T - 1], rel[T], team=team)
    F['q_new'] = qn.reindex(F['player_id']).values
    F['qn1'] = F['q_new'].fillna(1.0)
    p3 = LMP['L3']
    for w in sorted({p3[g]['omega'] for g in L.GROUPS}):
        RL.attach_sh(F, ds, f'gfx{int(w * 100)}', f'gfx{int(w * 100)}', 'toi5', era=True)
    RL.attach_sh(F, ds, 't5', 'toi5', 'gp_sh', weights=(3, 1, 0), era=False)
    RL.attach_sh(F, ds, 'ipp', 'pts5', 'gf5', era=False)
    RL.attach_sh(F, ds, 'oth', 'oth_pts', 'oth_toi', era=True)
    F['toi5_proj'] = by_grp(F, lambda fr, g: RS.m(fr, 't5', LMP['toi5'][g]['Kt']))

    def l3(fr, g):
        p = p3[g]
        tag = f"gfx{int(p['omega'] * 100)}"
        gf = (fr[f'{tag}_wx'].values + p['Kg'] * fr[f'{tag}_lg'].values * fr['qn1'].values ** p['rho']) \
            / (fr[f'{tag}_we'].values + p['Kg'])
        t5, pp = fr['toi5_proj'].values, fr['pptoi_proj'].values
        return (t5 * gf * RS.m(fr, 'ipp', p['Ki']) + pp * fr['pprate'].values
                + (fr['toi_proj'].values - t5 - pp).clip(min=0) * RS.m(fr, 'oth', p['Ko'])) * fr['agem'].values
    F['points'] = by_grp(F, l3)
    for c in ('shots', 'goals', 'points'):
        F.loc[~F['hist'], c] = np.nan
    return F


def league_avg(d, T):
    """Positional league average per game in season T-1 (the rookie start)."""
    s = d[d['season_start'] == T - 1]
    g = s.groupby('grp')[['shots', 'goals', 'points', 'gp']].sum()
    return {grp: {st: float(g.loc[grp, st] / g.loc[grp, 'gp']) for st in ('shots', 'goals', 'points')} for grp in L.GROUPS}


def self_check(F25):
    """Reproduce the two studies' committed Lightning 2025-26 tables (target 2025-26, data <= 2024-25)."""
    ok = True
    a = pd.read_csv(os.path.join(SS, 'out', 'lightning_2025_26.csv'))
    x = F25.merge(a, on='name')
    for st in ('shots', 'goals'):
        diff = np.abs(x[st] - x[f'{st}_comb']).max()
        print(f"  self-check {st}: {len(x)} Lightning 2025-26 rows vs the season study's committed table, max |diff| {diff:.2e}")
        ok &= diff < 1e-9 and len(x) == len(a)
    b = pd.read_csv(os.path.join(LS, 'out', 'lightning_2025_26.csv'))
    y = F25.merge(b[['player', 'L3']].rename(columns={'player': 'name'}), on='name')
    diff = np.abs(y['points'] - y['L3']).max()
    print(f"  self-check points: {len(y)} Lightning 2025-26 rows vs the linemates study's committed L3, max |diff| {diff:.2e}")
    ok &= diff < 1e-9 and len(y) == len(b)
    assert ok, 'self-check failed: the projection code no longer reproduces the audited studies'


# ------------------------------------------------------------------------------------------------- in-season weights
def derive_weights(d, ds, lgr, pairs, curves):
    """m (games) for goals and points on 2025-26 skater-games, prior = 2025-26 preseason (step 1), Part A's method."""
    b = pd.DataFrame(json.load(open(BOX_2025)))
    b = b[b['saves'].isna()].copy()                       # skaters only
    b['grp'] = np.where(b['position'] == 'D', 'D', 'F')
    b['player_id'] = b['player_id'].astype(int)
    pl = b.sort_values('date').groupby('player_id')['grp'].last().reset_index()
    F = preseason(d, ds, lgr, pairs, curves, 2025, pl)
    lg = league_avg(d, 2025)
    for st in ('shots', 'goals', 'points'):
        F[st] = F[st].fillna(F['grp'].map({g: lg[g][st] for g in L.GROUPS}))
    b = b.merge(F[['player_id', 'shots', 'goals', 'points']].rename(columns={'shots': 'pre_shots', 'goals': 'pre_goals',
                                                                             'points': 'pre_points'}), on='player_id')
    b = b.sort_values(['player_id', 'date', 'game_id'])
    b['shots'] = b['sog']
    out, curves_out = {}, []
    for st in ('shots', 'goals', 'points'):
        b[f'cum_{st}'] = b.groupby('player_id')[st].cumsum() - b[st]
        out[st] = {}
    b['n_before'] = b.groupby('player_id').cumcount()
    for st in ('shots', 'goals', 'points'):
        for g in L.GROUPS:
            x = b[b['grp'] == g]
            sse = np.array([(((x[f'cum_{st}'] + m * x[f'pre_{st}']) / (x['n_before'] + m) - x[st]) ** 2).sum() for m in GRID])
            out[st][g] = int(GRID[int(np.argmin(sse))])
            curves_out += [{'stat': st, 'grp': g, 'm': int(m), 'rmse': float(np.sqrt(s / len(x)))} for m, s in zip(GRID, sse)]
            print(f"  derive {st} {g}: {len(x)} skater-games 2025-26, best m {out[st][g]} games "
                  f"(RMSE {np.sqrt(sse.min() / len(x)):.4f}; m 0 {np.sqrt(sse[0] / len(x)):.4f}; "
                  f"m 15 {np.sqrt(sse[15] / len(x)):.4f}; m 300 {np.sqrt(sse[-1] / len(x)):.4f})")
    os.makedirs(OUT, exist_ok=True)
    pd.DataFrame(curves_out).to_csv(os.path.join(OUT, 'blend_weight_curves.csv'), index=False)
    res = {'derived_on': '2025-26 skater-games (nhl/data boxscores), prior = 2025-26 preseason projection (data <= 2024-25)',
           'grid': '0..300 games', 'derived': out,
           'used': {'shots': M_SHOTS, 'goals': out['goals'], 'points': out['points']},
           'note': 'shots use the 15 F / 14 D of nhl/rnd_marcel_vs_model_20261205 (Marcel prior); the shots row here, '
                   'with the combined-model prior, is a check only'}
    json.dump(res, open(os.path.join(OUT, 'blend_weights.json'), 'w'), indent=1)
    return res


# ------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--through', default=I.yesterday_et())
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--derive', action='store_true')
    a = ap.parse_args()
    pd.set_option('display.width', 220)
    d, ds, lgr, pairs, curves = load_data()

    print('== 1. Self-check: target 2025-26 reproduces the audited studies ==')
    tb = d[(d['season_start'] == 2025) & d['teams'].astype(str).str.contains('TBL')]
    prev = set(d.loc[(d['season_start'] == 2024) & (d['gp'] > 0), 'player_id'])
    tb = tb[tb['player_id'].isin(prev) & (tb['gp'] > 0)]
    F25 = preseason(d, ds, lgr, pairs, curves, 2025, tb[['player_id', 'grp']])
    F25['name'] = F25['player_id'].map(dict(zip(tb['player_id'], tb['name'])))
    self_check(F25)

    wpath = os.path.join(OUT, 'blend_weights.json')
    if a.derive or not os.path.exists(wpath):
        print('\n== 2. In-season weights (derived on 2025-26) ==')
        W = derive_weights(d, ds, lgr, pairs, curves)
    else:
        W = json.load(open(wpath))
    used = W['used']
    print(f"  in-season weight m (games): {used}")

    print(f'\n== 3. 2026-27 games through {a.through} (play-by-play) ==')
    sk, gk, gm = I.game_logs(a.through, fetch=a.fetch)
    through = gm['date'].max()
    team_gp = pd.concat([gm['home'], gm['away']]).value_counts()
    print(f"  {len(gm)} games {gm['date'].min()}..{through}; teams {len(team_gp)}, team games {team_gp.min()}-{team_gp.max()}")
    sk = sk.sort_values(['date', 'game_id'])
    agg = sk.groupby('player_id').agg(name=('name', 'last'), team=('team', 'last'), pos=('pos', 'last'),
                                      gp=('game_id', 'nunique'), shots=('sog', 'sum'), goals=('goals', 'sum'),
                                      assists=('assists', 'sum')).reset_index()
    agg['points'] = agg['goals'] + agg['assists']
    agg['grp'] = np.where(agg['pos'] == 'D', 'D', 'F')
    csv = pd.read_csv(L.M.CSV)
    c26 = csv[csv['season_start'] == 2026].groupby('player_id')[['gp', 'goals', 'assists', 'shots']].sum()
    j = agg.set_index('player_id').join(c26, rsuffix='_csv', how='inner')
    print(f"  check vs the practice CSV's 2026-27 lines ({len(j)} players in both; the CSV is a snapshot, so a later "
          f"cut-off differs): gp equal {(j['gp'] == j['gp_csv']).mean():.4f}, goals {(j['goals'] == j['goals_csv']).mean():.4f}, "
          f"assists {(j['assists'] == j['assists_csv']).mean():.4f}, shots {(j['shots'] == j['shots_csv']).mean():.4f}")

    print('\n== 4. Preseason 2026-27 (data <= 2025-26) and the in-season blend ==')
    F = preseason(d, ds, lgr, pairs, curves, 2026, agg[['player_id', 'grp']])
    lg = league_avg(d, 2026)
    F = agg.merge(F.drop(columns=['grp']), on='player_id', suffixes=('', '_pre'))
    for st in ('shots', 'goals', 'points'):
        F[f'pre_{st}'] = F[f'{st}_pre'].fillna(F['grp'].map({g: lg[g][st] for g in L.GROUPS}))
        m = F['grp'].map(used[st]).astype(float)
        F[f'now_{st}'] = (F[st] + m * F[f'pre_{st}']) / (F['gp'] + m)
    F['team_gp'] = F['team'].map(team_gp).astype(int)
    F['left'] = SEASON_GAMES - F['team_gp']
    print(f"  players {len(F)} (rookie rule: {int((~F['hist']).sum())}); league start F {lg['F']}, D {lg['D']}")
    for st in ('shots', 'goals', 'points'):
        print(f"  {st}: preseason mean {F[f'pre_{st}'].mean():.3f}, now mean {F[f'now_{st}'].mean():.3f}, "
              f"so far per game {F[st].sum() / F['gp'].sum():.3f}")
    top = F.sort_values('now_points', ascending=False).head(12)
    print(top[['name', 'team', 'pos', 'gp', 'points', 'pre_points', 'now_points', 'left']].round(3).to_string(index=False))

    rows = []
    for r in F.sort_values(['now_points', 'name'], ascending=[False, True]).itertuples():
        rows.append({
            'id': int(r.player_id), 'n': r.name, 't': r.team, 'pos': r.pos, 'r': 0 if r.hist else 1,
            'gp': int(r.gp), 'sf': [int(r.shots), int(r.goals), int(r.points)],
            'pre': [round(float(getattr(r, f'pre_{s}')), 3) for s in ('shots', 'goals', 'points')],
            'now': [round(float(getattr(r, f'now_{s}')), 3) for s in ('shots', 'goals', 'points')],
            'left': int(r.left),
        })
    meta = {
        'season': '2026-27', 'data_through': through, 'games': int(len(gm)),
        'built': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
        'weights': used, 'rookie_start': {g: {k: round(v, 3) for k, v in lg[g].items()} for g in L.GROUPS},
        'season_games': SEASON_GAMES,
        'refresh': 'python nhl/research/build_projections.py --fetch',
        'fields': 'sf/pre/now = [shots, goals, points]: so far (totals), preseason per game, blended per game now; '
                  'left = team games remaining; r = 1 for the league-average start (no NHL games 2023-24..2025-26)',
    }
    os.makedirs(os.path.dirname(JSON_OUT), exist_ok=True)
    with open(JSON_OUT, 'w') as f:
        json.dump({'meta': meta, 'players': rows}, f, separators=(',', ':'))
    print(f"\nwrote {os.path.relpath(JSON_OUT, REPO)}: {len(rows)} players, {os.path.getsize(JSON_OUT) / 1024:.0f} KB")


if __name__ == '__main__':
    main()
