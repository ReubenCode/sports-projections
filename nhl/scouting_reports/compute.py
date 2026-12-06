"""All numbers on the scouting report, computed from public NHL data (see METHODS in build_report.py)."""
import datetime as dt
from collections import Counter, defaultdict

import nhl_data as nd
import xg as xgm
from lines import game_units, greedy

CLOSE_FT = 20.0          # "close range" = unblocked attempt from within 20 feet of the net


def season_for(date):
    y = date.year if date.month >= 8 else date.year - 1
    return f'{y}{y + 1}'


def mmss(sec):
    sec = int(round(sec))
    return f'{sec // 60}:{sec % 60:02d}'


def rank_of(values, team, higher_is_better=True):
    """1 = best. Ties share the better rank."""
    v = values[team]
    if higher_is_better:
        return 1 + sum(1 for t, x in values.items() if x > v + 1e-12)
    return 1 + sum(1 for t, x in values.items() if x < v - 1e-12)


def result_letter(g, team):
    us_home = g['homeTeam']['abbrev'] == team
    us = g['homeTeam' if us_home else 'awayTeam']['score']
    them = g['awayTeam' if us_home else 'homeTeam']['score']
    lpt = (g.get('gameOutcome') or {}).get('lastPeriodType', 'REG')
    if us > them:
        return 'W', us, them, lpt
    return ('L' if lpt == 'REG' else 'OTL'), us, them, lpt


def compute(team, opp, date_str, through_str=None, recent_n=10, lines_games=5, log=print):
    date = dt.date.fromisoformat(date_str)
    through = dt.date.fromisoformat(through_str) if through_str else date - dt.timedelta(days=1)
    season = season_for(date)
    F = {'meta': {'team': team, 'opp': opp, 'date': date_str, 'through': through.isoformat(), 'season': season,
                  'recent_n': recent_n, 'lines_games': lines_games,
                  'built_utc': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')}}

    # ---- schedules (all teams), the target game, finished games through the cutoff
    stand = nd.cached_json(f'standings_{through}', f'https://api-web.nhle.com/v1/standings/{through}')
    teams = sorted(s['teamAbbrev']['default'] for s in stand['standings'])
    names = {s['teamAbbrev']['default']: s['teamCommonName']['default'] for s in stand['standings']}
    places = {s['teamAbbrev']['default']: s.get('placeName', {}).get('default', '') for s in stand['standings']}
    games = {}
    sched = {}
    for t in teams:
        sched[t] = [g for g in nd.schedule(t, season)['games'] if g['gameType'] == 2]
        for g in sched[t]:
            games[g['id']] = g
    tgt = [g for g in sched[team] if g['gameDate'] == date_str and opp in (g['homeTeam']['abbrev'],
                                                                           g['awayTeam']['abbrev'])]
    if len(tgt) != 1:
        raise SystemExit(f'no unique {opp} vs {team} game on {date_str} in the NHL schedule')
    tg = tgt[0]
    start_utc = dt.datetime.fromisoformat(tg['startTimeUTC'].replace('Z', '+00:00'))
    et = start_utc + dt.timedelta(hours=int(tg.get('easternUTCOffset', '-05:00').split(':')[0]))
    F['game'] = {'game_id': tg['id'], 'home': tg['homeTeam']['abbrev'], 'away': tg['awayTeam']['abbrev'],
                 'date': tg['gameDate'], 'start_utc': tg['startTimeUTC'], 'start_et': et.strftime('%-I:%M %p ET'),
                 'weekday': date.strftime('%A'), 'venue': (tg.get('venue') or {}).get('default', '')}
    finals = sorted([g for g in games.values() if g['gameDate'] <= through.isoformat() and
                     g['gameState'] in ('OFF', 'FINAL')], key=lambda g: (g['gameDate'], g['id']))
    F['meta']['league_games'] = len(finals)
    log(f'{len(finals)} finished regular-season games through {through}')

    # ---- play-by-play for every finished game (league ranks need all of them)
    shots = []
    rosters = {}
    abbr_of = {}
    for i, g in enumerate(finals):
        d = nd.pbp(g['id'])
        abbr_of[d['homeTeam']['id']] = d['homeTeam']['abbrev']
        abbr_of[d['awayTeam']['id']] = d['awayTeam']['abbrev']
        rosters[g['id']] = {r['playerId']: (r['positionCode'], r['lastName']['default'], r['firstName']['default'],
                                            r['teamId']) for r in d.get('rosterSpots', [])}
        shots += xgm.parse_game(d)
        if (i + 1) % 100 == 0:
            log(f'  parsed {i + 1}/{len(finals)}')
    xgm.add_xg(shots, xgm.load_model())
    for r in shots:
        r['team'], r['opp'] = abbr_of[r['team']], abbr_of[r['opp']]
    id_of = {v: k for k, v in abbr_of.items()}
    # The 2017-23 model runs high on recent seasons (feed shot-type drift, 12/5 RESULTS). Rescale every xG this season
    # so league xG = league goals on the same attempts; shares and ranks are unchanged, while absolute numbers
    # (per-2:00 rates, GSAx) become league-calibrated (an average goalie is ~0 GSAx).
    g_tot = sum(r['goal'] for r in shots if r['xg'] is not None)
    x_tot = sum(r['xg'] for r in shots if r['xg'] is not None)
    scale = g_tot / x_tot
    for r in shots:
        if r['xg'] is not None:
            r['xg'] *= scale
    F['meta']['xg_check_league'] = {'goals_unblocked_non_en': g_tot, 'xg_sum_raw': round(x_tot, 1),
                                    'scale_applied': round(scale, 5)}

    # ---- per team, per game aggregates
    def blank():
        return Counter()
    tg_stats = defaultdict(lambda: defaultdict(blank))     # team -> game_id -> Counter
    for r in shots:
        for side, tm in (('f', r['team']), ('a', r['opp'])):
            c = tg_stats[tm][r['game_id']]
            if r['strength'] == '5v5' and r['sc'] == '1551':
                c[f'c5{side}'] += 1
                if r['type'] in xgm.UNBLOCKED:
                    c[f'ff5{side}'] += 1
                    if r['dist'] is not None and r['dist'] <= CLOSE_FT:
                        c[f'close5{side}'] += 1
                if r['type'] in ('shot-on-goal', 'goal'):
                    c[f's5{side}'] += 1
                c[f'g5{side}'] += r['goal']
                if r['xg'] is not None:
                    c[f'xg5{side}'] += r['xg']
            if r['strength'] == 'PP':   # shooter on the PP: the team's power play (side f) or its PK (side a)
                key = 'pp' if side == 'f' else 'pk'
                c[f'{key}_att'] += 1
                if r['type'] in ('shot-on-goal', 'goal'):
                    c[f'{key}_sog'] += 1
                if r['type'] in xgm.UNBLOCKED:
                    c[f'{key}_unb'] += 1
                    if r['dist'] is not None and r['dist'] <= CLOSE_FT:
                        c[f'{key}_close'] += 1
                if r['xg'] is not None:
                    c[f'{key}_xg'] += r['xg']
                c[f'{key}_g'] += r['goal']
            if r['type'] in xgm.UNBLOCKED and r['rebound']:
                c[f'reb{side}'] += 1

    # ---- special teams from the NHL stats API (per game rows, all teams, cut at the through date)
    cay = f'seasonId={season} and gameTypeId=2 and gameDate<="{through} 23:59:59"'
    pp_rows = nd.stats_rest('powerplay', cay, f'pp_{through}')
    pk_rows = nd.stats_rest('penaltykill', cay, f'pk_{through}')
    final_ids = {g['id'] for g in finals}
    ppg = defaultdict(dict)
    for r in pp_rows:
        if r['gameId'] in final_ids:
            ppg[r['teamId']][r['gameId']] = r
    pkg = defaultdict(dict)
    for r in pk_rows:
        if r['gameId'] in final_ids:
            pkg[r['teamId']][r['gameId']] = r

    def team_games(t):
        return [g for g in finals if t in (g['homeTeam']['abbrev'], g['awayTeam']['abbrev'])]

    def agg(t, gids):
        c = Counter()
        for gid in gids:
            c.update(tg_stats[t][gid])
        tid = id_of[t]
        for gid in gids:
            p, k = ppg[tid].get(gid), pkg[tid].get(gid)
            if p:
                c['pp_opp'] += p['ppOpportunities']
                c['pp_goals_api'] += p['powerPlayGoalsFor']
                c['pp_toi'] += p['ppTimeOnIcePerGame']
                c['pp_rows'] += 1
            if k:
                c['times_sh'] += k['timesShorthanded']
                c['pp_ga_api'] += k['ppGoalsAgainst']
                c['pk_toi'] += k['pkTimeOnIcePerGame']
                c['pk_rows'] += 1
        return c

    def derived(c, n):
        def pct(a, b):
            return 100.0 * a / b if b else None
        return {
            'gp': n,
            'cf_pct': pct(c['c5f'], c['c5f'] + c['c5a']), 'cf': c['c5f'], 'ca': c['c5a'],
            'ff_pct': pct(c['ff5f'], c['ff5f'] + c['ff5a']),
            'xgf_pct': pct(c['xg5f'], c['xg5f'] + c['xg5a']), 'xgf': round(c['xg5f'], 2), 'xga': round(c['xg5a'], 2),
            'gf5': c['g5f'], 'ga5': c['g5a'], 'gf5_pct': pct(c['g5f'], c['g5f'] + c['g5a']),
            'sf5': c['s5f'], 'sa5': c['s5a'],
            'sh5_pct': pct(c['g5f'], c['s5f']), 'sv5_pct': pct(c['s5a'] - c['g5a'], c['s5a']),
            'pdo': (pct(c['g5f'], c['s5f']) or 0) + (pct(c['s5a'] - c['g5a'], c['s5a']) or 0),
            'close5_against_share': pct(c['close5a'], c['ff5a']), 'close5a': c['close5a'], 'ff5a': c['ff5a'],
            'close5_for_share': pct(c['close5f'], c['ff5f']), 'close5f': c['close5f'], 'ff5f': c['ff5f'],
            'xg_per_ff_against': c['xg5a'] / c['ff5a'] if c['ff5a'] else None,
            'xg_per_ff_for': c['xg5f'] / c['ff5f'] if c['ff5f'] else None,
            'pp_opp': c['pp_opp'], 'pp_goals': c['pp_goals_api'], 'pp_pct': pct(c['pp_goals_api'], c['pp_opp']),
            'pp_toi_sec': c['pp_toi'], 'pp_sog': c['pp_sog'], 'pp_unb': c['pp_unb'], 'pp_close': c['pp_close'],
            'pp_xg': round(c['pp_xg'], 2), 'pp_goals_pbp': c['pp_g'],
            'pp_sog_per2': c['pp_sog'] / (c['pp_toi'] / 120) if c['pp_toi'] else None,
            'pp_xg_per2': c['pp_xg'] / (c['pp_toi'] / 120) if c['pp_toi'] else None,
            'pp_close_share': pct(c['pp_close'], c['pp_unb']),
            'times_sh': c['times_sh'], 'pp_ga': c['pp_ga_api'],
            'pk_pct': (100.0 - pct(c['pp_ga_api'], c['times_sh'])) if c['times_sh'] else None,
            'pk_toi_sec': c['pk_toi'], 'pk_sog_against': c['pk_sog'], 'pk_xg_against': round(c['pk_xg'], 2),
            'pk_sog_per2': c['pk_sog'] / (c['pk_toi'] / 120) if c['pk_toi'] else None,
            'pk_xg_per2': c['pk_xg'] / (c['pk_toi'] / 120) if c['pk_toi'] else None,
            'pp_opp_per_gp': c['pp_opp'] / n if n else None, 'times_sh_per_gp': c['times_sh'] / n if n else None,
            'api_rows': {'pp': c['pp_rows'], 'pk': c['pk_rows']},
        }

    season_tbl = {}
    for t in teams:
        gl = team_games(t)
        season_tbl[t] = derived(agg(t, [g['id'] for g in gl]), len(gl))
    # league ranks (1 = best for the team; "against" stats: fewer is better)
    rank_spec = {'cf_pct': True, 'ff_pct': True, 'xgf_pct': True, 'gf5_pct': True, 'pp_pct': True, 'pk_pct': True,
                 'pp_sog_per2': True, 'pp_xg_per2': True, 'pk_xg_per2': False, 'pk_sog_per2': False,
                 'close5_against_share': False, 'close5_for_share': True, 'times_sh_per_gp': False,
                 'pp_opp_per_gp': True, 'pdo': True, 'sv5_pct': True, 'sh5_pct': True,
                 'xg_per_ff_against': False, 'xg_per_ff_for': True, 'pp_close_share': True}
    ranks = {t: {} for t in teams}
    for k, hib in rank_spec.items():
        vals = {t: season_tbl[t][k] for t in teams if season_tbl[t][k] is not None}
        for t in vals:
            ranks[t][k] = rank_of(vals, t, hib)
    league = {}
    for k in rank_spec:
        vals = [season_tbl[t][k] for t in teams if season_tbl[t][k] is not None]
        league[k] = sum(vals) / len(vals)
    tot = Counter()
    for t in teams:
        tot['ga5'] += season_tbl[t]['ga5']
        tot['sa5'] += season_tbl[t]['sa5']
        tot['ppg'] += season_tbl[t]['pp_goals']
        tot['ppo'] += season_tbl[t]['pp_opp']
        for k in ('close5f', 'ff5f', 'pp_close', 'pp_unb'):
            tot[k] += season_tbl[t][k]
    # shot-location league figures are pooled over all attempts (not a mean of team shares)
    league['close5_for_share'] = league['close5_against_share'] = 100.0 * tot['close5f'] / tot['ff5f']
    league['pp_close_share'] = 100.0 * tot['pp_close'] / tot['pp_unb']
    league['sv5_pct_pooled'] = 100.0 * (tot['sa5'] - tot['ga5']) / tot['sa5']
    league['pp_pct_pooled'] = 100.0 * tot['ppg'] / tot['ppo']
    F['league'] = {k: round(v, 3) for k, v in league.items()}

    # ---- the two teams: season, last N, form, goalies, lines
    F['teams'] = {}
    for t in (team, opp):
        gl = team_games(t)
        recent = gl[-recent_n:]
        rec = derived(agg(t, [g['id'] for g in recent]), len(recent))
        W = L = OTL = 0
        form = []
        for g in gl:
            res, us, them, lpt = result_letter(g, t)
            W += res == 'W'
            L += res == 'L'
            OTL += res == 'OTL'
        for g in recent:
            res, us, them, lpt = result_letter(g, t)
            home = g['homeTeam']['abbrev'] == t
            form.append({'game_id': g['id'], 'date': g['gameDate'], 'opp': g['awayTeam' if home else 'homeTeam']['abbrev'],
                         'home': home, 'res': res, 'gf': us, 'ga': them, 'end': lpt})
        gf = sum(result_letter(g, t)[1] for g in gl)
        ga = sum(result_letter(g, t)[2] for g in gl)
        rw = sum(1 for f in form if f['res'] == 'W')
        rl = sum(1 for f in form if f['res'] == 'L')
        ro = sum(1 for f in form if f['res'] == 'OTL')
        st = [s for s in stand['standings'] if s['teamAbbrev']['default'] == t][0]
        F['teams'][t] = {
            'name': names[t], 'place': places[t],
            'record': {'gp': len(gl), 'w': W, 'l': L, 'otl': OTL, 'pts': 2 * W + OTL, 'gf': gf, 'ga': ga,
                       'standings_api': {'gp': st['gamesPlayed'], 'w': st['wins'], 'l': st['losses'],
                                         'otl': st['otLosses'], 'pts': st['points'],
                                         'division': st.get('divisionName'), 'div_seq': st.get('divisionSequence'),
                                         'league_seq': st.get('leagueSequence')}},
            'recent': {'w': rw, 'l': rl, 'otl': ro, 'gf': sum(f['gf'] for f in form), 'ga': sum(f['ga'] for f in form),
                       'form': form, 'first': form[0]['date'], 'last': form[-1]['date']},
            'season': season_tbl[t], 'season_ranks': ranks[t], 'last_n': rec,
        }
        # rest / back-to-back (any scheduled game before the target date counts, finished or not)
        prev = [g for g in sched[t] if g['gameDate'] < date_str]
        last_g = prev[-1]
        days = (date - dt.date.fromisoformat(last_g['gameDate'])).days
        home = last_g['homeTeam']['abbrev'] == t
        F['teams'][t]['rest'] = {'last_game_date': last_g['gameDate'], 'last_game_id': last_g['id'],
                                 'last_game_state': last_g['gameState'],
                                 'last_opp': last_g['awayTeam' if home else 'homeTeam']['abbrev'],
                                 'last_home': home, 'days_since': days, 'back_to_back': days == 1}

    # ---- goalies (NHL stats API per-game rows) + goals saved above expected from our xG
    for t in (team, opp):
        rows = nd.stats_rest('summary', f'seasonId={season} and gameTypeId=2 and teamAbbrevs="{t}" and '
                                        f'gameDate<="{through} 23:59:59"', f'goalies_{t}_{through}', kind='goalie')
        rows = [r for r in rows if r['gameId'] in final_ids]
        gl = team_games(t)
        recent_ids = [g['id'] for g in gl[-recent_n:]]
        out = []
        for pid in sorted({r['playerId'] for r in rows}):
            gr = sorted([r for r in rows if r['playerId'] == pid], key=lambda r: r['gameId'])
            starts = [r for r in gr if r['gamesStarted']]
            last5 = starts[-5:]
            faced = [s for s in shots if s['goalie'] == pid and s['opp'] == t and s['xg'] is not None]
            xga = sum(s['xg'] for s in faced)
            gaa = sum(s['goal'] for s in faced)
            sa = sum(r['shotsAgainst'] for r in gr)
            sv = sum(r['saves'] for r in gr)
            out.append({
                'player_id': pid, 'name': gr[0]['goalieFullName'], 'gp': len(gr), 'starts': len(starts),
                'starts_last_n_team_games': sum(1 for r in starts if r['gameId'] in recent_ids),
                'sa': sa, 'sv': sv, 'sv_pct': sv / sa if sa else None,
                'last5_starts': [{'game_id': r['gameId'], 'date': r['gameDate'], 'opp': r['opponentTeamAbbrev'],
                                  'sa': r['shotsAgainst'], 'sv': r['saves']} for r in last5],
                'last5_sv_pct': (sum(r['saves'] for r in last5) / sum(r['shotsAgainst'] for r in last5))
                if last5 and sum(r['shotsAgainst'] for r in last5) else None,
                'last_start': starts[-1]['gameDate'] if starts else None,
                'gsax': xga - gaa, 'xga_unblocked_non_en': round(xga, 2), 'goals_unblocked_non_en': gaa,
                'unblocked_faced': len(faced)})
        out.sort(key=lambda g: (-g['starts_last_n_team_games'], -g['starts']))
        F['teams'][t]['goalies'] = out

    # ---- injuries (ESPN league injury list; status only, no return dates) -------------------------------------
    inj = nd.cached_json(f'injuries_espn_{dt.datetime.now(dt.timezone.utc):%Y%m%d%H}',
                         'https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/injuries')
    F['meta']['injuries_fetched_utc'] = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
    for t in (team, opp):
        full = f"{places[t]} {names[t]}".strip()
        lst = []
        for blk in inj.get('injuries', []):
            if blk.get('displayName') == full:
                for i in blk.get('injuries', []):
                    lst.append({'name': i['athlete']['displayName'], 'status': i.get('status'),
                                'updated': i.get('date'), 'type': (i.get('details') or {}).get('type')})
        F['teams'][t]['injuries'] = lst

    # ---- lines + PP units from shift charts -------------------------------------------------------------------
    # Even-strength lines and D pairs = the MOST RECENT game's deployment (greedy by 5v5 seconds together); the
    # last `lines_games` games give context (games together, 5v5 time together). PP units = the most-used units over
    # those games among players who dressed in the most recent game. Players on the injury list are flagged.
    for t, o in ((team, opp), (opp, team)):
        gl = team_games(t)
        used, missing = [], []
        per_game = []
        trio_games, pair_games, pp_games = Counter(), Counter(), Counter()
        trios5, pairs5, pp5 = Counter(), Counter(), Counter()
        for g in reversed(gl):
            if len(used) == lines_games:
                break
            rows = nd.shifts(g['id'])
            if not rows:
                missing.append(g['id'])
                continue
            oid = id_of[g['awayTeam']['abbrev'] if g['homeTeam']['abbrev'] == t else g['homeTeam']['abbrev']]
            pos = {pid: v[0] for pid, v in rosters[g['id']].items()}
            tr, pa, pu, s5, pps = game_units(rows, pos, id_of[t], oid)
            per_game.append((g['id'], tr, pa, pu, s5, pps))
            trios5.update(tr); pairs5.update(pa); pp5.update(pu)
            trio_games.update(tr.keys()); pair_games.update(pa.keys()); pp_games.update(pu.keys())
            used.append(g['id'])
        last_gid, tr_last, pa_last, _, s5_last, _ = per_game[0]
        dressed = {r['playerId'] for r in nd.shifts(last_gid) if r.get('typeCode') == 517 and r['teamId'] == id_of[t]}
        nm = {}
        for gid in used:
            for pid, v in rosters[gid].items():
                nm[pid] = (v[1], v[0], v[2])
        status_of = {i['name']: i['status'] for i in F['teams'][t]['injuries']}

        def fmt(combo, n, kind, nwin, games_ct):
            members = sorted(combo, key=lambda p: ({'L': 0, 'C': 1, 'R': 2, 'D': 3}.get(nm[p][1], 4), nm[p][0]))
            pl = []
            for p in members:
                full = f'{nm[p][2]} {nm[p][0]}'
                pl.append({'id': p, 'name': nm[p][0], 'pos': nm[p][1], 'full': full,
                           'injury_status': status_of.get(full)})
            return {'players': pl, 'sec': n, 'toi': mmss(n), 'kind': kind, 'sec_window': nwin,
                    'toi_window': mmss(nwin), 'games_together': games_ct[combo]}
        F['teams'][t]['lines'] = {
            'last_game': last_gid, 'last_game_s5_sec': s5_last,
            'games_used': used, 'games_missing_chart': missing,
            'shift_source': {str(g): nd.SHIFT_SOURCE.get(g) for g in used},
            'forwards': [fmt(c, n, 'F', trios5[c], trio_games) for c, n in greedy(tr_last, 4, dressed)],
            'defence': [fmt(c, n, 'D', pairs5[c], pair_games) for c, n in greedy(pa_last, 3, dressed)],
            'pp_units': [fmt(c, n, 'PP', n, pp_games) for c, n in greedy(pp5, 2, dressed)],
            'pp_sec_window': sum(x[5] for x in per_game),
        }
        # players who dressed in the window but not in the last game (with their injury status, if listed)
        absent = set()
        for gid in used[1:]:
            absent |= {pid for pid, v in rosters[gid].items() if v[3] == id_of[t] and v[0] != 'G'}
        absent -= dressed
        F['teams'][t]['lines']['missed_last_game'] = sorted(
            [{'name': nm[p][0], 'full': f'{nm[p][2]} {nm[p][0]}', 'injury_status': status_of.get(f'{nm[p][2]} {nm[p][0]}')}
             for p in absent], key=lambda x: x['name'])
        # PP shooters: all attempts (incl. blocked) on the PP with both goalies in net, season; ties at 3rd all shown
        ppsh = Counter(r['shooter'] for r in shots if r['team'] == t and r['strength'] == 'PP')
        allnames = {}
        for gid in [g['id'] for g in gl]:
            for pid, v in rosters[gid].items():
                allnames[pid] = (v[1], f'{v[2]} {v[1]}')
        ranked = ppsh.most_common()
        top = [x for x in ranked if len(ranked) < 3 or x[1] >= ranked[2][1]]
        F['teams'][t]['pp_top_shooters'] = [
            {'id': p, 'name': allnames.get(p, (str(p),))[0], 'attempts': n,
             'injury_status': status_of.get(allnames.get(p, ('', ''))[1])} for p, n in top]
        F['teams'][t]['pp_attempts_total'] = sum(ppsh.values())

    # ---- head to head this season
    h2h = []
    for g in finals:
        if {g['homeTeam']['abbrev'], g['awayTeam']['abbrev']} == {team, opp}:
            res, us, them, lpt = result_letter(g, team)
            h2h.append({'game_id': g['id'], 'date': g['gameDate'], 'home': g['homeTeam']['abbrev'],
                        'team_score': us, 'opp_score': them, 'res_for_team': res, 'end': lpt})
    F['h2h'] = h2h
    F['meta']['team_ids'] = {team: id_of[team], opp: id_of[opp]}
    return F
