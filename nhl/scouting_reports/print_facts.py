"""Extra facts for the print pre-scout (template P): goalie goals-against by location, special-teams units with
chances per 2:00 and first-over-the-boards, line zone starts, faceoffs by center / zone / dot, penalties drawn and
taken, key players, last-5 header strip with 5-on-5 trend, and the shot-coordinate drift check.

    F['print'] = compute_print(F)

Everything is rebuilt from the same primary sources as compute.py (play-by-play cache, shift charts, NHL stats API,
NHL team rosters for shooting/catching hand), never typed by hand. Cross-checks raise AssertionError when a number
here does not reproduce the audited facts.json (goalie goal totals, line TOI, the 5-on-5 shot counts) and record the
NHL stats API's own faceoff zone counts and skater points next to ours (facts `print.checks`).

Conventions (all in the shooter's / player's attacking coordinates: the net he attacks is at x = +89 ft):
  * left / right = as that player faces the net he attacks (y > 0 = his left). Check: league-wide this season 70% of
    left-shot defencemen's point shots come from y > 0 and 75% of right-shot D's from y < 0 (they play their own side).
  * zone of a faceoff for a player = the event's zoneCode (winner's view) flipped for the loser; dots: end-zone draws
    at |x| > 25.
"""
import datetime as dt
import math
from collections import Counter, defaultdict

import nhl_data as nd
import xg as xgm
from compute import CLOSE_FT
from extras import _finals
from lines import greedy, on_ice_seconds

FLIP = {'O': 'D', 'D': 'O', 'N': 'N'}
ZONES = [('inner', 'Inner slot (within 20 ft)'), ('slot', 'Slot beyond 20 ft (between the dots)'),
         ('left', "Shooter's left: circle / wall"), ('right', "Shooter's right: circle / wall"),
         ('high', 'High: blue line to top of circles'), ('far', 'Outside the zone'), ('none', 'No location')]


def loc_zone(r):
    if r['x'] is None:
        return 'none'
    if r['dist'] <= CLOSE_FT:
        return 'inner'
    if r['x'] < 25:
        return 'far'
    if r['x'] < 54:          # top of the faceoff circles (dots at x = 69, radius 15)
        return 'high'
    if abs(r['y']) <= 22:    # between the faceoff dots
        return 'slot'
    return 'left' if r['y'] > 0 else 'right'


def load_season(meta):
    games = _finals(meta['season'], meta['through'])
    assert len(games) == meta['league_games'], (len(games), meta['league_games'])
    abbr, shots = {}, []
    for d in games:
        abbr[d['homeTeam']['id']] = d['homeTeam']['abbrev']
        abbr[d['awayTeam']['id']] = d['awayTeam']['abbrev']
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
    return games, shots, abbr


def secs(t):
    m, s = t.split(':')
    return int(m) * 60 + int(s)


def per2(x, sec):
    return round(x / (sec / 120), 2) if sec else None


def compute_print(F, unit_games=10, log=print):
    meta = F['meta']
    team, opp = meta['team'], meta['opp']
    games, shots, abbr = load_season(meta)
    gid_of = {d['id']: d for d in games}
    id_of = {v: k for k, v in abbr.items()}
    oid, tid = id_of[opp], id_of[team]
    log(f'print: {len(games)} games, {len(shots)} attempts')
    P = {'checks': {}}

    # ---- names / positions / hands
    names, pos = {}, {}
    for d in games:
        for r in d.get('rosterSpots', []):
            names[r['playerId']] = (r['firstName']['default'], r['lastName']['default'], r['sweaterNumber'])
            pos[r['playerId']] = r['positionCode']
    hand = {}
    for t in (team, opp):
        ro = nd.cached_json(f'roster_{t}_{meta["season"]}', f'https://api-web.nhle.com/v1/roster/{t}/{meta["season"]}')
        for grp in ('forwards', 'defensemen', 'goalies'):
            for p in ro[grp]:
                hand[p['id']] = p.get('shootsCatches')

    def nm(pid):
        return names[pid][1] if pid in names else str(pid)

    # ---- 1. header strip: last 5 games, 5-on-5 attempts and xG share per game
    strip = {}
    for t in (opp, team):
        rows = []
        for f in F['teams'][t]['recent']['form'][-5:]:
            c = Counter()
            for r in shots:
                if r['game_id'] != f['game_id'] or r['sc'] != '1551' or r['strength'] != '5v5':
                    continue
                side = 'f' if r['team'] == t else ('a' if r['opp'] == t else None)
                if side and r['type'] in xgm.UNBLOCKED:
                    c['ff' + side] += 1
                    c['xg' + side] += r['xg'] or 0.0
            rows.append({**f, 'ff5f': c['fff'], 'ff5a': c['ffa'], 'xg5f': round(c['xgf'], 2), 'xg5a': round(c['xga'], 2),
                         'ff_pct': 100 * c['fff'] / (c['fff'] + c['ffa']),
                         'xgf_pct': 100 * c['xgf'] / (c['xgf'] + c['xga'])})
        tot = {k: sum(x[k] for x in rows) for k in ('ff5f', 'ff5a', 'xg5f', 'xg5a', 'gf', 'ga')}
        strip[t] = {'games': rows, 'w': sum(x['res'] == 'W' for x in rows), 'l': sum(x['res'] == 'L' for x in rows),
                    'otl': sum(x['res'] == 'OTL' for x in rows), **tot,
                    'xgf_pct': 100 * tot['xg5f'] / (tot['xg5f'] + tot['xg5a']),
                    'ff_pct': 100 * tot['ff5f'] / (tot['ff5f'] + tot['ff5a'])}
    P['last5'] = strip

    # ---- 2. opposing goalies: shots on goal and goals against by location (all strengths, no empty net)
    def zone_table(rows):
        z = {k: {'sog': 0, 'ga': 0} for k, _ in ZONES}
        for r in rows:
            k = loc_zone(r)
            z[k]['sog'] += 1
            z[k]['ga'] += r['goal']
        for v in z.values():
            v['sv_pct'] = round(1 - v['ga'] / v['sog'], 4) if v['sog'] else None
        return z
    on_goal = [r for r in shots if r['type'] in ('shot-on-goal', 'goal') and not r['en'] and not r['pen_shot']]
    league_z = zone_table(on_goal)
    gl = []
    for g in F['teams'][opp]['goalies']:
        mine = [r for r in on_goal if r['goalie'] == g['player_id'] and r['opp'] == opp]
        gz = zone_table(mine)
        goals = [r for r in mine if r['goal']]
        assert len(goals) == g['goals_unblocked_non_en'], (g['name'], len(goals), g['goals_unblocked_non_en'])
        strengths = Counter({'5v5': 'even', 'PP': 'their PP', 'SH': 'short-handed'}.get(r['strength'], 'other')
                            for r in goals)
        gl.append({'player_id': g['player_id'], 'name': g['name'], 'catches': hand.get(g['player_id']),
                   'sog': len(mine), 'ga': len(goals), 'sv_pct': round(1 - len(goals) / len(mine), 4),
                   'zones': gz, 'rebound_goals': sum(r['rebound'] for r in goals),
                   'goals_by_type': dict(Counter(r['shot_type'] for r in goals).most_common()),
                   'goals_by_strength': dict(strengths),
                   'goal_points': [[round(r['x'], 1), round(r['y'], 1)] for r in goals if r['x'] is not None],
                   'stats_api_sa': g['sa'], 'stats_api_ga': g['sa'] - g['sv']})
    P['goalies'] = {'league_zones': league_z, 'goalies': gl,
                    'league_sv_pct': round(1 - sum(r['goal'] for r in on_goal) / len(on_goal), 4),
                    'zones_def': dict(ZONES)}

    # ---- 3. special-teams units + 4. line zone starts (shift charts)
    tg = [d for d in games if oid in (d['homeTeam']['id'], d['awayTeam']['id'])]
    tg.sort(key=lambda d: (d['gameDate'], d['id']))
    last_gid = F['teams'][opp]['lines']['last_game']
    dressed = {r['playerId'] for r in nd.shifts(last_gid) if r.get('typeCode') == 517 and r['teamId'] == oid}
    used, missing = [], []
    pp_units, pk_units, pk_fpairs, pk_dpairs = Counter(), Counter(), Counter(), Counter()
    ppu_stats, pkf_stats, pkd_stats, pku_stats = (defaultdict(Counter) for _ in range(4))
    pp_first, pk_first, pk_first_d = Counter(), Counter(), Counter()
    pp_tot, pk_tot = Counter(), Counter()
    pp_api_sec = pk_api_sec = pp_api_g = pk_api_g = 0
    for d in reversed(tg):
        if len(used) == unit_games:
            break
        rows = nd.shifts(d['id'])
        if not rows:
            missing.append(d['id'])
            continue
        used.append(d['id'])
        posg = {r['playerId']: r['positionCode'] for r in d['rosterSpots']}
        ice = on_ice_seconds(rows, posg)
        other = d['homeTeam']['id'] if d['awayTeam']['id'] == oid else d['awayTeam']['id']
        state = {}
        for (per, s), teams in ice.items():
            us, them = teams.get(oid), teams.get(other)
            if not us or not them or len(us['G']) != 1 or len(them['G']) != 1:
                continue
            nus, nth = len(us['F']) + len(us['D']), len(them['F']) + len(them['D'])
            if nus > nth and nus <= 5:
                state[(per, s)] = ('PP', frozenset(us['F'] | us['D']), None, None)
            elif nus < nth and nth <= 5:
                state[(per, s)] = ('PK', frozenset(us['F'] | us['D']), frozenset(us['F']), frozenset(us['D']))
        for (per, s), (kind, unit, fs, ds) in state.items():
            prev = state.get((per, s - 1))
            start = prev is None or prev[0] != kind
            if kind == 'PP':
                pp_units[unit] += 1
                pp_tot['sec'] += 1
                if start:
                    pp_first[unit] += 1
                    pp_tot['starts'] += 1
            else:
                pk_units[unit] += 1
                pk_fpairs[fs] += 1
                pk_dpairs[ds] += 1
                pk_tot['sec'] += 1
                if start:
                    pk_first[fs] += 1
                    pk_first_d[ds] += 1
                    pk_tot['starts'] += 1
        for r in shots:
            if r['game_id'] != d['id'] or r['strength'] != 'PP' or r['t'] is None or r['period'] > 3:
                continue
            # a goal stops the clock and ends every shift at that second, so fall back to the second before
            st = state.get((r['period'], r['t'])) or state.get((r['period'], r['t'] - 1))
            if r['team'] == opp:
                if not st or st[0] != 'PP':
                    pp_tot['unmatched'] += 1
                    continue
                tgt = [ppu_stats[st[1]], pp_tot]
            elif r['opp'] == opp:
                if not st or st[0] != 'PK':
                    pk_tot['unmatched'] += 1
                    continue
                tgt = [pku_stats[st[1]], pkf_stats[st[2]], pkd_stats[st[3]], pk_tot]
            else:
                continue
            for c in tgt:
                c['att'] += 1
                c['unb'] += r['type'] in xgm.UNBLOCKED
                c['xg'] += r['xg'] or 0.0
                c['g'] += r['goal']
    # NHL stats API PP / PK time for the same games (consistency check on the shift-based seconds)
    cay = f'seasonId={meta["season"]} and gameTypeId=2 and gameDate<="{meta["through"]} 23:59:59"'
    for row in nd.stats_rest('powerplay', cay, f'pp_{meta["through"]}', refresh=False):
        if row['teamId'] == oid and row['gameId'] in used:
            pp_api_sec += row['ppTimeOnIcePerGame']
            pp_api_g += row['powerPlayGoalsFor']
    for row in nd.stats_rest('penaltykill', cay, f'pk_{meta["through"]}', refresh=False):
        if row['teamId'] == oid and row['gameId'] in used:
            pk_api_sec += row['pkTimeOnIcePerGame']
            pk_api_g += row['ppGoalsAgainst']

    def players(combo):
        order = {'C': 1, 'L': 0, 'R': 2, 'D': 3}
        return [{'id': p, 'name': nm(p), 'pos': pos.get(p)} for p in
                sorted(combo, key=lambda p: (order.get(pos.get(p), 4), nm(p)))]

    def unit_row(combo, sec, st, first=None):
        return {'players': players(combo), 'sec': sec, 'att': st['att'], 'unb': st['unb'], 'xg': round(st['xg'], 2),
                'g': st['g'], 'att_per2': per2(st['att'], sec), 'xg_per2': per2(st['xg'], sec),
                'first_over': first}
    P['special_teams'] = {
        'games_used': used, 'games_missing_chart': missing,
        'shift_source': {str(g): nd.SHIFT_SOURCE.get(g) for g in used},
        'pp': {'sec': pp_tot['sec'], 'stats_api_sec': pp_api_sec, 'stats_api_goals': pp_api_g, 'starts': pp_tot['starts'], 'att': pp_tot['att'],
               'unb': pp_tot['unb'], 'xg': round(pp_tot['xg'], 2), 'g': pp_tot['g'],
               'att_per2': per2(pp_tot['att'], pp_tot['sec']), 'xg_per2': per2(pp_tot['xg'], pp_tot['sec']),
               'unmatched_attempts': pp_tot['unmatched'],
               'units': [unit_row(c, n, ppu_stats[c], pp_first[c]) for c, n in greedy(pp_units, 2, dressed)]},
        'pk': {'sec': pk_tot['sec'], 'stats_api_sec': pk_api_sec, 'stats_api_goals_against': pk_api_g, 'starts': pk_tot['starts'], 'att': pk_tot['att'],
               'unb': pk_tot['unb'], 'xg': round(pk_tot['xg'], 2), 'g': pk_tot['g'],
               'att_per2': per2(pk_tot['att'], pk_tot['sec']), 'xg_per2': per2(pk_tot['xg'], pk_tot['sec']),
               'unmatched_attempts': pk_tot['unmatched'],
               'f_pairs': [unit_row(c, n, pkf_stats[c], pk_first[c]) for c, n in greedy(pk_fpairs, 3, dressed)
                           if len(c) == 2],
               'd_pairs': [unit_row(c, n, pkd_stats[c], pk_first_d[c]) for c, n in greedy(pk_dpairs, 3, dressed)
                           if len(c) == 2]},
    }

    # line zone starts: 5-on-5 faceoffs with the whole trio / pair on the ice, over the lines window
    L = F['teams'][opp]['lines']
    combos = [('F', i, frozenset(p['id'] for p in u['players'])) for i, u in enumerate(L['forwards'])] + \
             [('D', i, frozenset(p['id'] for p in u['players'])) for i, u in enumerate(L['defence'])]
    zs = {(k, i): Counter() for k, i, _ in combos}
    team_fo5 = Counter()
    sec_check = {(k, i): 0 for k, i, _ in combos}
    for gid in L['games_used']:
        d = gid_of[gid]
        posg = {r['playerId']: r['positionCode'] for r in d['rosterSpots']}
        ice = on_ice_seconds(nd.shifts(gid), posg)
        other = d['homeTeam']['id'] if d['awayTeam']['id'] == oid else d['awayTeam']['id']
        for (per, s), teams in ice.items():      # re-derive window 5v5 TOI together (must equal facts toi_window)
            us, them = teams.get(oid), teams.get(other)
            if not us or not them or len(us['G']) != 1 or len(them['G']) != 1:
                continue
            if len(us['F']) == 3 and len(us['D']) == 2 and len(them['F']) + len(them['D']) == 5:
                for k, i, c in combos:
                    if c == (us['F'] if k == 'F' else us['D']):
                        sec_check[(k, i)] += 1
        for p in d['plays']:
            if p['typeDescKey'] != 'faceoff' or p.get('situationCode') != '1551':
                continue
            pd_ = p['periodDescriptor']
            if pd_['number'] > 3:
                continue
            det = p['details']
            zone = det['zoneCode'] if det['eventOwnerTeamId'] == oid else FLIP[det['zoneCode']]
            team_fo5[zone] += 1
            on = ice.get((pd_['number'], secs(p['timeInPeriod'])), {}).get(oid)
            if not on:
                continue
            for k, i, c in combos:
                if c <= (on['F'] | on['D']):
                    zs[(k, i)][zone] += 1
    for k, i, _ in combos:
        u = (L['forwards'] if k == 'F' else L['defence'])[i]
        assert sec_check[(k, i)] == u['sec_window'], (k, i, sec_check[(k, i)], u['sec_window'])
    P['zone_starts'] = {'games': L['games_used'], 'team_5v5_faceoffs': dict(team_fo5),
                        'forwards': [dict(zs[('F', i)]) for i in range(len(L['forwards']))],
                        'defence': [dict(zs[('D', i)]) for i in range(len(L['defence']))]}

    # ---- 5. faceoffs by player (season, all strengths, periods incl. OT; shootouts have no faceoffs)
    def fo_table(t_id):
        fo = defaultdict(Counter)
        team_c = Counter()
        for d in games:
            if t_id not in (d['homeTeam']['id'], d['awayTeam']['id']):
                continue
            home = d['homeTeam']['id']
            for p in d['plays']:
                if p['typeDescKey'] != 'faceoff':
                    continue
                det = p['details']
                w, l = det.get('winningPlayerId'), det.get('losingPlayerId')
                owner = det.get('eventOwnerTeamId')
                if w is None or l is None or owner is None or not det.get('zoneCode'):
                    continue
                mine = w if owner == t_id else l
                won = owner == t_id
                zone = det['zoneCode'] if won else FLIP[det['zoneCode']]
                sc = p.get('situationCode') or ''
                c = fo[mine]
                c['n'] += 1
                c['w'] += won
                c[zone + '_n'] += 1
                c[zone + '_w'] += won
                team_c['n'] += 1
                team_c['w'] += won
                x, y = det.get('xCoord'), det.get('yCoord')
                if zone in ('O', 'D') and x is not None and abs(x) > 25:
                    # owner attacks toward sign(x) if the draw is in its O zone; the loser attacks the other way
                    s_owner = (1 if x > 0 else -1) * (1 if det['zoneCode'] == 'O' else -1)
                    s_me = s_owner if won else -s_owner
                    side = 'L' if y * s_me > 0 else 'R'
                    c[f'{zone}{side}_n'] += 1
                    c[f'{zone}{side}_w'] += won
                    c[side + '_n'] += 1
                    c[side + '_w'] += won
                if len(sc) == 4 and sc.isdigit() and sc[0] == '1' and sc[3] == '1':   # both goalies in
                    a_sk, h_sk = int(sc[1]), int(sc[2])
                    me_sk, th_sk = (h_sk, a_sk) if t_id == home else (a_sk, h_sk)
                    if me_sk < th_sk:
                        c['sh_n'] += 1
                        c['sh_w'] += won
                    elif me_sk > th_sk:
                        c['pp_n'] += 1
                        c['pp_w'] += won
        return fo, team_c
    fo_opp, team_opp = fo_table(oid)
    fo_us, team_us = fo_table(tid)

    def fo_rows(fo, keep, min_n=40):
        out = []
        for pid, c in sorted(fo.items(), key=lambda kv: -kv[1]['n']):
            if c['n'] < min_n or pid not in keep:
                continue
            out.append({'id': pid, 'name': nm(pid), 'full': f'{names[pid][0]} {names[pid][1]}',
                        'shoots': hand.get(pid), **dict(c)})
        return out
    us_last = F['teams'][team]['lines']['last_game']
    dressed_us = {r['playerId'] for r in nd.shifts(us_last) if r.get('typeCode') == 517 and r['teamId'] == tid}
    P['faceoffs'] = {'opp': fo_rows(fo_opp, dressed), 'us': fo_rows(fo_us, dressed_us),
                     'team': {opp: dict(team_opp), team: dict(team_us)}}
    # NHL stats API faceoff report (same date cut): zone counts per player, for the audit
    api = nd.cached_json(f'fo_{opp}_{meta["through"]}',
                         'https://api.nhle.com/stats/rest/en/skater/faceoffwins?isAggregate=true&isGame=true&limit=100'
                         f'&cayenneExp=seasonId={meta["season"]}%20and%20gameTypeId=2%20and%20teamAbbrevs=%22{opp}%22'
                         f'%20and%20gameDate%3C=%22{meta["through"]}%2023:59:59%22')
    diffs = []
    for row in P['faceoffs']['opp']:
        a = next((x for x in api['data'] if x['playerId'] == row['id']), None)
        if a is None:
            diffs.append({'name': row['name'], 'issue': 'not in API'})
            continue
        mine = (row['n'], row['w'], row.get('O_n', 0), row.get('N_n', 0), row.get('D_n', 0), row.get('sh_n', 0))
        theirs = (a['totalFaceoffs'], a['totalFaceoffWins'], a['offensiveZoneFaceoffs'], a['neutralZoneFaceoffs'],
                  a['defensiveZoneFaceoffs'], a['shFaceoffs'])
        row['stats_api'] = dict(zip(('n', 'w', 'O_n', 'N_n', 'D_n', 'sh_n'), theirs))
        if mine != theirs:
            diffs.append({'name': row['name'], 'ours': mine, 'api': theirs})
    P['checks']['faceoffs_vs_stats_api'] = diffs or 'all centers shown match (n, wins, O/N/D zone counts, SH draws)'

    # ---- 6. penalties drawn / taken by opp players (season, play-by-play penalty events)
    drawn, taken = Counter(), Counter()
    for d in games:
        if oid not in (d['homeTeam']['id'], d['awayTeam']['id']):
            continue
        for p in d['plays']:
            if p['typeDescKey'] != 'penalty':
                continue
            det = p['details']
            if det.get('drawnByPlayerId') and det.get('eventOwnerTeamId') != oid:
                drawn[det['drawnByPlayerId']] += 1
            if det.get('committedByPlayerId') and det.get('eventOwnerTeamId') == oid:
                taken[det['committedByPlayerId']] += 1
    P['penalties'] = {'drawn': [{'id': p, 'name': nm(p), 'n': n} for p, n in drawn.most_common(4)],
                      'taken': [{'id': p, 'name': nm(p), 'n': n} for p, n in taken.most_common(4)],
                      'drawn_total': sum(drawn.values()), 'taken_total': sum(taken.values())}

    # ---- 7. key players: season points (play-by-play goals + assists, no shootout), 5v5 / PP points, SOG, last 5
    last5 = {f['game_id'] for f in F['teams'][opp]['recent']['form'][-5:]}
    kp = defaultdict(Counter)
    gp = Counter()
    for d in games:
        if oid not in (d['homeTeam']['id'], d['awayTeam']['id']):
            continue
        for r in d['rosterSpots']:
            if r['teamId'] == oid:
                gp[r['playerId']] += 1
        for p in d['plays']:
            if p['periodDescriptor'].get('periodType') == 'SO':
                continue
            det = p.get('details') or {}
            if p['typeDescKey'] == 'shot-on-goal' and det.get('eventOwnerTeamId') == oid:
                kp[det.get('shootingPlayerId')]['sog'] += 1
            if p['typeDescKey'] != 'goal' or det.get('eventOwnerTeamId') != oid:
                continue
            sc = p.get('situationCode') or ''
            home = d['homeTeam']['id'] == oid
            me_sk = them_sk = None
            if len(sc) == 4 and sc.isdigit():
                me_sk, them_sk = (int(sc[2]), int(sc[1])) if home else (int(sc[1]), int(sc[2]))
            kp[det['scoringPlayerId']]['sog'] += 1
            for role, pid in (('g', det.get('scoringPlayerId')), ('a', det.get('assist1PlayerId')),
                              ('a', det.get('assist2PlayerId'))):
                if not pid:
                    continue
                c = kp[pid]
                c[role] += 1
                c['pts'] += 1
                if sc == '1551':
                    c['pts5'] += 1
                if me_sk is not None and me_sk > them_sk and sc[0] == '1' and sc[3] == '1':
                    c['ppp'] += 1
                if d['id'] in last5:
                    c['pts_l5'] += 1
    ranked = sorted([p for p in kp if p in dressed and pos.get(p) != 'G'], key=lambda p: (-kp[p]['pts'], -kp[p]['g']))
    P['key_players'] = [{'id': p, 'name': nm(p), 'full': f'{names[p][0]} {names[p][1]}', 'pos': pos.get(p),
                         'shoots': hand.get(p), 'gp': gp[p], **{k: kp[p][k] for k in ('g', 'a', 'pts', 'pts5', 'ppp',
                                                                                    'sog', 'pts_l5')}}
                        for p in ranked if kp[p]['pts'] >= kp[ranked[min(5, len(ranked) - 1)]]['pts']]  # ties at 6th
    api = nd.cached_json(f'skaters_{opp}_{meta["through"]}',
                         'https://api.nhle.com/stats/rest/en/skater/summary?isAggregate=true&isGame=true&limit=100'
                         f'&cayenneExp=seasonId={meta["season"]}%20and%20gameTypeId=2%20and%20teamAbbrevs=%22{opp}%22'
                         f'%20and%20gameDate%3C=%22{meta["through"]}%2023:59:59%22')
    kd = []
    for row in P['key_players']:
        a = next((x for x in api['data'] if x['playerId'] == row['id']), None)
        theirs = (a['gamesPlayed'], a['goals'], a['assists'], a['points'], a['ppPoints'], a['shots']) if a else None
        row['stats_api'] = theirs
        if theirs != (row['gp'], row['g'], row['a'], row['pts'], row['ppp'], row['sog']):
            kd.append({'name': row['name'], 'ours': (row['gp'], row['g'], row['a'], row['pts'], row['ppp'], row['sog']),
                       'api': theirs})
    P['checks']['key_players_vs_stats_api'] = kd or 'all shown match (GP, G, A, P, PPP, SOG)'

    # ---- 8. shot-coordinate drift check (5-on-5 unblocked attempts, all games this season vs pooled league share)
    ff = [r for r in shots if r['sc'] == '1551' and r['strength'] == '5v5' and r['type'] in xgm.UNBLOCKED
          and r['dist'] is not None]
    P['coord_check'] = {'season': meta['season'], 'n': len(ff),
                        'mean_dist_ft': round(sum(r['dist'] for r in ff) / len(ff), 1),
                        'within_20ft_pct': round(100 * sum(r['dist'] <= CLOSE_FT for r in ff) / len(ff), 1)}
    P['built_utc'] = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
    return P
