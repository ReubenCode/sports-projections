"""Extra facts for the alternative templates (B rink view, C tale of the tape, D coach's card).

    F['extras'] = compute_extras(F)

Rebuilt from the same primary sources as compute.py, never typed by hand, and cross-checked against the audited
facts before anything is returned (an AssertionError stops the build if a single number drifts):
  * shot_map[team]: every 5-on-5 (situationCode 1551) unblocked attempt FOR and AGAINST the two teams, in attacking
    coordinates (shooter attacks the net at x = +89, feet), with a goal flag. Reproduces ff5f / ff5a / close5f /
    close5a in facts.json exactly.
  * league_table[team]: the season values of the metrics the mini-charts plot, for all 32 teams (5-on-5 shot shares
    and close-range shares from play-by-play; PP / PK from the NHL stats API per-game rows, cut at the same date).
    Reproduces the two teams' values and league ranks in facts.json.
Inputs: the play-by-play cache (all finished regular-season games through meta.through, count must equal
meta.league_games) and the stats-API pp/pk reports (cached under cache/). Pure Python, ~1 min CPU.
"""
import glob
import gzip
import json
import os
from collections import Counter, defaultdict

import nhl_data as nd
import xg as xgm
from compute import CLOSE_FT, rank_of

# metric -> higher is better (same convention as compute.rank_spec)
TABLE_METRICS = {'ff_pct': True, 'xgf_pct': True, 'gf5_pct': True, 'close5_for_share': True,
                 'close5_against_share': False, 'pp_pct': True, 'pk_pct': True, 'pp_xg_per2': True,
                 'pk_xg_per2': False, 'pp_opp_per_gp': True, 'times_sh_per_gp': False, 'sh5_pct': True,
                 'sv5_pct': True}


def _finals(season, through):
    out = []
    for p in sorted(glob.glob(os.path.join(nd.PBP_DIR, season, '*.json.gz'))):
        with gzip.open(p) as f:
            d = json.loads(f.read().decode())
        if d.get('gameType') == 2 and d.get('gameState') in ('OFF', 'FINAL') and d['gameDate'] <= through:
            out.append(d)
    return out


def compute_extras(F, log=print):
    meta = F['meta']
    team, opp = meta['team'], meta['opp']
    games = _finals(meta['season'], meta['through'])
    assert len(games) == meta['league_games'], (len(games), meta['league_games'])
    abbr = {}
    shots = []
    gp = Counter()
    for d in games:
        abbr[d['homeTeam']['id']] = d['homeTeam']['abbrev']
        abbr[d['awayTeam']['id']] = d['awayTeam']['abbrev']
        gp[d['homeTeam']['abbrev']] += 1
        gp[d['awayTeam']['abbrev']] += 1
        shots += xgm.parse_game(d)
    xgm.add_xg(shots, xgm.load_model())
    g_tot = sum(r['goal'] for r in shots if r['xg'] is not None)
    x_tot = sum(r['xg'] for r in shots if r['xg'] is not None)
    scale = g_tot / x_tot
    assert round(scale, 5) == meta['xg_check_league']['scale_applied']
    for r in shots:
        r['team'], r['opp'] = abbr[r['team']], abbr[r['opp']]
        if r['xg'] is not None:
            r['xg'] *= scale
    log(f'extras: {len(games)} games, {len(shots)} attempts parsed')

    # ---- per-team 5v5 + PP/PK play-by-play counters (all 32 teams)
    c = defaultdict(Counter)
    for r in shots:
        for side, tm in (('f', r['team']), ('a', r['opp'])):
            k = c[tm]
            if r['sc'] == '1551' and r['strength'] == '5v5':
                k[f'g5{side}'] += r['goal']
                if r['type'] in ('shot-on-goal', 'goal'):
                    k[f's5{side}'] += 1
                if r['type'] in xgm.UNBLOCKED:
                    k[f'ff5{side}'] += 1
                    if r['dist'] is not None and r['dist'] <= CLOSE_FT:
                        k[f'close5{side}'] += 1
                if r['xg'] is not None:
                    k[f'xg5{side}'] += r['xg']
            if r['strength'] == 'PP':
                k[('pp' if side == 'f' else 'pk') + '_xg'] += r['xg'] or 0.0

    # ---- PP / PK from the stats API per-game rows (the same reports compute.py uses, cut at the same date)
    through, season = meta['through'], meta['season']
    cay = f'seasonId={season} and gameTypeId=2 and gameDate<="{through} 23:59:59"'
    ids = {d['id'] for d in games}
    for rows, kind in ((nd.stats_rest('powerplay', cay, f'pp_{through}', refresh=False), 'pp'),
                       (nd.stats_rest('penaltykill', cay, f'pk_{through}', refresh=False), 'pk')):
        for r in rows:
            if r['gameId'] not in ids:
                continue
            k = c[abbr[r['teamId']]]
            if kind == 'pp':
                k['pp_opp'] += r['ppOpportunities']
                k['pp_goals'] += r['powerPlayGoalsFor']
                k['pp_toi'] += r['ppTimeOnIcePerGame']
            else:
                k['times_sh'] += r['timesShorthanded']
                k['pp_ga'] += r['ppGoalsAgainst']
                k['pk_toi'] += r['pkTimeOnIcePerGame']

    def pct(a, b):
        return 100.0 * a / b if b else None

    table = {}
    for t, k in c.items():
        n = gp[t]
        table[t] = {
            'gp': n,
            'ff_pct': pct(k['ff5f'], k['ff5f'] + k['ff5a']),
            'xgf_pct': pct(k['xg5f'], k['xg5f'] + k['xg5a']),
            'gf5_pct': pct(k['g5f'], k['g5f'] + k['g5a']),
            'close5_for_share': pct(k['close5f'], k['ff5f']),
            'close5_against_share': pct(k['close5a'], k['ff5a']),
            'pp_pct': pct(k['pp_goals'], k['pp_opp']),
            'pk_pct': 100.0 - pct(k['pp_ga'], k['times_sh']) if k['times_sh'] else None,
            'pp_xg_per2': k['pp_xg'] / (k['pp_toi'] / 120) if k['pp_toi'] else None,
            'pk_xg_per2': k['pk_xg'] / (k['pk_toi'] / 120) if k['pk_toi'] else None,
            'pp_opp_per_gp': k['pp_opp'] / n if n else None,
            'times_sh_per_gp': k['times_sh'] / n if n else None,
            'sh5_pct': pct(k['g5f'], k['s5f']),
            'sv5_pct': pct(k['s5a'] - k['g5a'], k['s5a']),
        }
    assert len(table) == 32, len(table)
    ranks = {t: {} for t in table}
    for m, hib in TABLE_METRICS.items():
        vals = {t: table[t][m] for t in table if table[t][m] is not None}
        for t in vals:
            ranks[t][m] = rank_of(vals, t, hib)

    # ---- cross-check against the audited facts (both teams: every value and rank the templates use)
    for t in (team, opp):
        s, rk = F['teams'][t]['season'], F['teams'][t]['season_ranks']
        assert table[t]['gp'] == s['gp'], t
        for m in TABLE_METRICS:
            assert abs(table[t][m] - s[m]) < 1e-9, (t, m, table[t][m], s[m])
            assert ranks[t][m] == rk[m], (t, m, ranks[t][m], rk[m])

    # ---- shot maps for the two teams (5-on-5 unblocked attempts, attacking coordinates, feet)
    shot_map = {}
    for t in (team, opp):
        sm = {}
        for side, key in (('for', 'team'), ('against', 'opp')):
            pts, nocoord = [], 0
            for r in shots:
                if r[key] != t or r['sc'] != '1551' or r['strength'] != '5v5' or r['type'] not in xgm.UNBLOCKED:
                    continue
                if r['x'] is None:
                    nocoord += 1
                    continue
                pts.append([round(r['x'], 1), round(r['y'], 1), r['goal']])
            close = sum(1 for r in shots if r[key] == t and r['sc'] == '1551' and r['strength'] == '5v5'
                        and r['type'] in xgm.UNBLOCKED and r['dist'] is not None and r['dist'] <= CLOSE_FT)
            n_all = len(pts) + nocoord
            sm[side] = {'n_unblocked': n_all, 'n_no_coords': nocoord, 'n_close': close,
                        'close_share': pct(close, n_all), 'goals': sum(p[2] for p in pts),
                        'n_outside_zone': sum(1 for p in pts if p[0] < 25), 'points': pts}
        s = F['teams'][t]['season']
        assert sm['for']['n_unblocked'] == s['ff5f'] and sm['for']['n_close'] == s['close5f'], t
        assert sm['against']['n_unblocked'] == s['ff5a'] and sm['against']['n_close'] == s['close5a'], t
        shot_map[t] = sm

    league = {m: sum(v[m] for v in table.values()) / 32 for m in TABLE_METRICS}
    log('extras: cross-checks passed (shot maps + league table reproduce facts.json)')
    return {'shot_map': shot_map, 'league_table': table, 'league_table_ranks': ranks,
            'league_table_mean': league,
            'notes': 'shot_map points = [x, y, goal] in feet, shooter attacking the net at x=+89 (goal line), '
                     'y across the ice; 5-on-5 = situationCode 1551; league_table = season values for all 32 '
                     'teams, cross-checked against facts.json for both teams.'}
