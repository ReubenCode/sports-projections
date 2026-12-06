#!/usr/bin/env python3
"""build_onice.py -- 5-on-5 on-ice context per skater-season from NHL shift charts + play-by-play, 2017-18..2025-26.

    python nhl/rnd_linemates_points_20261205/build_onice.py > nhl/rnd_linemates_points_20261205/out/build_onice.txt

Inputs (read-only, main checkout caches):
  shift charts  nhl/cache_shiftcharts/<season>/<gameId>.json.gz (fetch_shiftcharts.py); for games the API has no chart
                for, the HTML time-on-ice fallback cached by nhl/scouting_reports/nhl_data.py (cache/shifts_html/)
  play-by-play  nhl/rnd_season_improvements_20261205/cache_pbp (2017-20), nhl/rnd_shots_goalies_st_20261119/cache_pbp (2020-26)
Method:
  * Shifts (typeCode 517, periods 1-4; the shootout is ignored) become a per-second on-ice matrix; a shift [start, end)
    occupies the seconds start..end-1 of its period. Goalies = rosterSpots positionCode G.
  * 5v5 seconds = both teams have exactly 5 skaters and a goalie on the ice (shift counts).
  * Events: a play at game second T is credited to the skaters on the ice in second T-1 (on ice if start < T <= end:
    a player whose shift ends at the goal is on, one who comes on at that second is not). 5v5 events = pbp
    situationCode 1551 (official strength).
  * xG: the season study's xG model (build_ixg.py design, logistic regression fit on 2017-18..2022-23 unblocked
    non-empty-net non-penalty-shot attempts), refit here from the same rows; per-season totals are checked against
    ../rnd_season_improvements_20261205/xg_fit.json.
Outputs (out/, git-ignored except the printout):
  onice_player_season.csv  season_start, player_id, toi5 (min), toi_all (min, shifts), gp_sh (games with a shift),
                           gf5, ga5, xgf5, xga5, g5, a1_5, a2_5 (individual 5v5 scoring), pts_pbp (all strengths, pbp),
                           last_team, teams
  pairs_season.csv         season_start, team, p1, p2, sec (shared 5v5 seconds, same team)
  onice_player_team_season.csv  season_start, player_id, team, toi5, gp_sh (per team stint)
  team_season.csv          season_start, team, toi5 (team 5v5 minutes), g5
"""
import glob
import gzip
import json
import math
import os
import sys
from collections import defaultdict
from multiprocessing import Pool

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
SHIFT_DIR = os.path.join(MAIN, 'nhl/cache_shiftcharts')
HTML_DIRS = [os.path.join(HERE, '..', 'scouting_reports', 'cache', 'shifts_html'),
             os.path.join(MAIN, 'nhl/scouting_reports/cache/shifts_html')]
PBP_DIRS = [os.path.join(MAIN, 'nhl/rnd_season_improvements_20261205/cache_pbp'),
            os.path.join(MAIN, 'nhl/rnd_shots_goalies_st_20261119/cache_pbp')]
SEASONS = [20172018, 20182019, 20192020, 20202021, 20212022, 20222023, 20232024, 20242025, 20252026]
OUT = os.path.join(HERE, 'out')
SS = os.path.join(HERE, '..', 'rnd_season_improvements_20261205')
sys.path.insert(0, SS)
import build_ixg as BI  # noqa: E402  (design(), SHOT_TYPES, UNBLOCKED, ATTEMPTS: the season study's xG design)

FIT = BI.FIT
NSEC = 3 * 1200 + 300


def secs(t):
    m, s = t.split(':')
    return int(m) * 60 + int(s)


def pbp_path(gid, season):
    for d in PBP_DIRS:
        p = os.path.join(d, str(season), f'{gid}.json.gz')
        if os.path.exists(p):
            return p
    return None


def shift_rows(gid, season):
    p = os.path.join(SHIFT_DIR, str(season), f'{gid}.json.gz')
    if os.path.exists(p):
        return json.loads(gzip.open(p).read().decode()), 'api'
    for d in HTML_DIRS:
        p = os.path.join(d, f'{gid}.json.gz')
        if os.path.exists(p):
            return json.loads(gzip.open(p).read().decode()), 'html'
    return None, None


def attempts(d, cnt):
    """Copy of build_ixg.parse_file's attempt loop (same features), plus the period and time of each attempt."""
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    ros = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    plays = sorted(d['plays'], key=lambda p: p.get('sortOrder', 0))
    xs = defaultdict(list)
    for p in plays:
        det = p.get('details', {}) or {}
        if p.get('typeDescKey') in BI.UNBLOCKED and det.get('xCoord') is not None:
            pid = det.get('scoringPlayerId') if p['typeDescKey'] == 'goal' else det.get('shootingPlayerId')
            tm = ros.get(pid, det.get('eventOwnerTeamId'))
            xs[(p.get('periodDescriptor', {}).get('number'), tm)].append(det['xCoord'])
    maj = {k: (1 if np.median(v) >= 0 else -1) for k, v in xs.items()}
    rows = []
    last_coord, last_att = None, {}
    for p in plays:
        pdsc = p.get('periodDescriptor', {})
        per, ptype = pdsc.get('number'), pdsc.get('periodType')
        det = p.get('details', {}) or {}
        tip = p.get('timeInPeriod')
        t = secs(tip) if tip else None
        typ = p.get('typeDescKey')
        if ptype == 'SO':
            continue
        if typ in BI.ATTEMPTS:
            pid = det.get('scoringPlayerId') if typ == 'goal' else det.get('shootingPlayerId')
            team = ros.get(pid)
            if team is None:
                if typ != 'blocked-shot':
                    team = det.get('eventOwnerTeamId')
            if team not in (home, away):
                continue
            is_home = team == home
            sc = p.get('situationCode')
            if sc and len(sc) == 4 and sc.isdigit():
                ag, ask, hsk, hg = (int(c) for c in sc)
                own_sk, opp_sk = (hsk, ask) if is_home else (ask, hsk)
                own_g, opp_g = (hg, ag) if is_home else (ag, hg)
            else:
                own_sk = opp_sk = own_g = opp_g = None
            pen_shot = own_sk is not None and own_sk <= 1 and opp_sk <= 1
            en = opp_g == 0
            if own_sk is None:
                strength = 'other'
            elif sc == '1551':
                strength = '5v5'
            elif own_g == 1 and opp_g == 1 and own_sk > opp_sk:
                strength = 'PP'
            elif own_g == 1 and opp_g == 1 and own_sk < opp_sk:
                strength = 'SH'
            else:
                strength = 'other'
            x, y = det.get('xCoord'), det.get('yCoord')
            side = p.get('homeTeamDefendingSide')
            msign = maj.get((per, team))
            if side in ('left', 'right'):
                sign = 1 if (side == 'left') == is_home else -1
            elif msign is not None:
                sign = msign
            else:
                sign = (1 if x >= 0 else -1) if x is not None else 1
            if x is not None and y is not None:
                xo = x * sign
                dist = max(math.hypot(89 - xo, y), 1.0)
                ang = math.degrees(math.atan2(abs(y), 89 - xo))
            else:
                dist = ang = None
            reb = 0
            la = last_att.get(team)
            if la and t is not None and la[0] == per and 0 <= t - la[1] <= 3:
                reb = 1
            rush = 0
            if last_coord and t is not None and last_coord[0] == per and 0 <= t - last_coord[1] <= 4:
                if last_coord[2] * sign < 25:
                    rush = 1
            st = det.get('shotType')
            st = st if st in BI.SHOT_TYPES else 'other'
            rows.append([pid, team, typ, dist, ang, st, reb, rush, strength, int(en), int(pen_shot), int(typ == 'goal'),
                         per, t, det.get('assist1PlayerId'), det.get('assist2PlayerId')])
            if t is not None:
                last_att[team] = (per, t)
        if det.get('xCoord') is not None and t is not None:
            last_coord = (per, t, det['xCoord'], det.get('yCoord'))
    return rows


def game(args):
    gid, season = args
    cnt = defaultdict(int)
    pp = pbp_path(gid, season)
    if pp is None:
        return None
    d = json.loads(gzip.open(pp).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return None
    sh, src = shift_rows(gid, season)
    if sh is None:
        return {'gid': gid, 'season': season, 'missing': True}
    cnt['src_' + src] += 1
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    abbr = {home: d['homeTeam']['abbrev'], away: d['awayTeam']['abbrev']}
    pos = {r['playerId']: r['positionCode'] for r in d.get('rosterSpots', [])}
    rteam = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    players, idx = [], {}
    ivals = []
    for r in sh:
        if r.get('typeCode') != 517 or r.get('period') is None or r['period'] > 4:
            continue
        if not r.get('startTime') or not r.get('endTime'):
            cnt['shift_no_time'] += 1
            continue
        pid, tm = r['playerId'], r['teamId']
        if tm not in (home, away):
            cnt['shift_bad_team'] += 1
            continue
        per = r['period']
        off = (per - 1) * 1200
        plen = 1200 if per <= 3 else 300
        a, b = secs(r['startTime']), secs(r['endTime'])
        a, b = max(0, min(a, plen)), max(0, min(b, plen))
        if b <= a:
            continue
        if pid not in idx:
            idx[pid] = len(players)
            players.append(pid)
        ivals.append((idx[pid], off + a, off + b))
    n = len(players)
    if n == 0:
        return {'gid': gid, 'season': season, 'missing': True}
    on = np.zeros((n, NSEC), dtype=bool)
    for i, a, b in ivals:
        on[i, a:b] = True
    team = np.array([rteam.get(p, -1) for p in players])
    unknown = [p for p in players if p not in rteam]
    cnt['players_not_on_roster'] += len(unknown)
    is_g = np.array([pos.get(p) == 'G' for p in players])
    sk = {t: on[(team == t) & ~is_g].sum(axis=0) for t in (home, away)}
    gl = {t: on[(team == t) & is_g].sum(axis=0) for t in (home, away)}
    fv = (sk[home] == 5) & (sk[away] == 5) & (gl[home] == 1) & (gl[away] == 1)
    toi5 = on[:, fv].sum(axis=1)
    toi_all = on.sum(axis=1)
    # pairs (same team skaters, shared 5v5 seconds)
    pairs = []
    for t in (home, away):
        sel = np.where((team == t) & ~is_g)[0]
        M = on[sel][:, fv].astype(np.int32)
        S = M @ M.T
        for a_ in range(len(sel)):
            for b_ in range(a_ + 1, len(sel)):
                if S[a_, b_] > 0:
                    pairs.append((abbr[t], players[sel[a_]], players[sel[b_]], int(S[a_, b_])))
    # events
    att = attempts(d, cnt)
    stats = defaultdict(lambda: defaultdict(float))
    ev = []    # 5v5 attempt rows with on-ice ids (for xG later)
    for (pid, tm, typ, dist, ang, st, reb, rush, strength, en, pen, goal, per, t, a1, a2) in att:
        if per is None or t is None or per > 4:
            continue
        T = (per - 1) * 1200 + t
        col = max(T - 1, (per - 1) * 1200)
        opp = away if tm == home else home
        if goal:
            for q in (pid, a1, a2):
                if q is not None:
                    stats[q]['pts_pbp'] += 1
        if strength != '5v5':
            continue
        onf = [players[i] for i in np.where(on[:, col] & (team == tm) & ~is_g)[0]]
        ona = [players[i] for i in np.where(on[:, col] & (team == opp) & ~is_g)[0]]
        if goal:
            cnt['g5'] += 1
            cnt['g5_for_5on'] += int(len(onf) == 5)
            cnt['g5_against_5on'] += int(len(ona) == 5)
            cnt['g5_scorer_on'] += int(pid in onf)
            cnt['g5_a1_on'] += int(a1 is None or a1 in onf)
            cnt['g5_a1_n'] += int(a1 is not None)
            for q in onf:
                stats[q]['gf5'] += 1
            for q in ona:
                stats[q]['ga5'] += 1
            stats[pid]['g5'] += 1
            if a1 is not None:
                stats[a1]['a1_5'] += 1
            if a2 is not None:
                stats[a2]['a2_5'] += 1
        if typ in BI.UNBLOCKED:
            ev.append((pid, tm, typ, dist, ang, st, reb, rush, strength, en, pen, goal, onf, ona))
    prow = []
    tmabbr = {home: abbr[home], away: abbr[away]}
    for i, p in enumerate(players):
        if is_g[i]:
            continue
        s = stats.get(p, {})
        prow.append((p, tmabbr.get(team[i], '?'), pos.get(p, '?'), toi5[i] / 60, toi_all[i] / 60,
                     s.get('gf5', 0), s.get('ga5', 0), s.get('g5', 0), s.get('a1_5', 0), s.get('a2_5', 0),
                     s.get('pts_pbp', 0)))
    # scorers with no shift row (should not happen): keep their individual points
    for p, s in stats.items():
        if p is not None and p not in idx and (s.get('pts_pbp', 0) or s.get('g5', 0) or s.get('a1_5', 0) or s.get('a2_5', 0)):
            cnt['scorer_without_shifts'] += 1
            prow.append((p, tmabbr.get(rteam.get(p), '?'), pos.get(p, '?'), 0.0, 0.0, 0, 0, s.get('g5', 0),
                         s.get('a1_5', 0), s.get('a2_5', 0), s.get('pts_pbp', 0)))
    tm5 = {abbr[t]: float(fv.sum()) / 60 for t in (home, away)}
    return {'gid': gid, 'season': season, 'missing': False, 'players': prow, 'pairs': pairs, 'ev': ev,
            'cnt': dict(cnt), 'team5': tm5, 'fv_sec': int(fv.sum())}


def main():
    jobs = []
    for s in SEASONS:
        for d in PBP_DIRS:
            for f in sorted(glob.glob(os.path.join(d, str(s), '*.json.gz'))):
                gid = os.path.basename(f).split('.')[0]
                if gid[4:6] == '02':
                    jobs.append((gid, s))
    jobs = sorted(set(jobs))
    print('regular-season pbp games:', pd.Series([s for _, s in jobs]).value_counts().sort_index().to_dict(), flush=True)
    with Pool(4) as pool:
        res = pool.map(game, jobs, chunksize=20)
    res = [r for r in res if r is not None]
    miss = [r['gid'] for r in res if r['missing']]
    print('games without a shift chart (excluded):', len(miss), pd.Series([g[:4] for g in miss]).value_counts().to_dict())
    res = [r for r in res if not r['missing']]
    cnt = defaultdict(lambda: defaultdict(int))
    prow, pair, evs, tms = [], [], [], []
    for r in res:
        s = r['season'] // 10000
        for k, v in r['cnt'].items():
            cnt[s][k] += v
        cnt[s]['games'] += 1
        cnt[s]['fv_min'] += r['fv_sec'] / 60
        prow += [(s, r['gid']) + x for x in r['players']]
        pair += [(s,) + x for x in r['pairs']]
        evs += [(s,) + x for x in r['ev']]
        tms += [(s, t, v) for t, v in r['team5'].items()]
    C = pd.DataFrame(cnt).T.fillna(0)
    print('\ncounters by season (g5 = 5v5 goals; *_on = share checks):')
    C['for_5on%'] = C['g5_for_5on'] / C['g5']
    C['against_5on%'] = C['g5_against_5on'] / C['g5']
    C['scorer_on%'] = C['g5_scorer_on'] / C['g5']
    C['a1_on%'] = (C['g5_a1_on'] - (C['g5'] - C['g5_a1_n'])) / C['g5_a1_n']
    C['fv_min_per_game'] = C['fv_min'] / C['games']
    print(C.to_string(float_format=lambda x: f'{x:.4f}'))

    P = pd.DataFrame(prow, columns=['season_start', 'gid', 'player_id', 'team', 'pos', 'toi5', 'toi_all', 'gf5', 'ga5',
                                    'g5', 'a1_5', 'a2_5', 'pts_pbp'])
    # xG: refit the season study's model on the same rows it used (all strengths) -- needs every unblocked attempt,
    # so re-collect with BI.parse_file (the season study's own parser) and check the per-season totals.
    files = []
    for s in SEASONS:
        for d in PBP_DIRS:
            files += [(s, f) for f in sorted(glob.glob(os.path.join(d, str(s), '*.json.gz')))]
    with Pool(4) as pool:
        r2 = pool.map(BI.parse_file, [f for _, f in files], chunksize=50)
    rows = []
    for (s, _), (r, _c) in zip(files, r2):
        rows += [(s // 10000,) + x for x in r]
    sh = pd.DataFrame(rows, columns=['season_start', 'game_id', 'shooter', 'team', 'type', 'dist', 'ang', 'shot_type',
                                     'rebound', 'rush', 'strength', 'en', 'pen_shot', 'goal'])
    unb = sh['type'].isin(BI.UNBLOCKED) & (sh['en'] == 0) & (sh['pen_shot'] == 0)
    ok = unb & sh['dist'].notna()
    fit = ok & sh['season_start'].isin(FIT)
    X = BI.design(sh[fit])
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(penalty=None, max_iter=5000).fit(sc.transform(X), sh.loc[fit, 'goal'])
    base = float(sh.loc[fit, 'goal'].mean())
    sh['xg'] = np.nan
    sh.loc[ok, 'xg'] = lr.predict_proba(sc.transform(BI.design(sh[ok])))[:, 1]
    sh.loc[unb & ~ok, 'xg'] = base
    ref = json.load(open(os.path.join(SS, 'xg_fit.json')))['by_season']
    print('\nxG refit vs season study xg_fit.json (xG total on located attempts by season):')
    for s in sorted(sh['season_start'].unique()):
        mm = ok & (sh['season_start'] == s)
        print(f"  {s}: here {sh.loc[mm, 'xg'].sum():.2f}  season study {ref[str(s)]['xg']:.2f}  n {mm.sum()} vs {ref[str(s)]['n']}")
    E = pd.DataFrame(evs, columns=['season_start', 'shooter', 'team', 'type', 'dist', 'ang', 'shot_type', 'rebound', 'rush',
                                   'strength', 'en', 'pen_shot', 'goal', 'onf', 'ona'])
    okE = E['dist'].notna() & (E['pen_shot'] == 0) & (E['en'] == 0)
    E['xg'] = base
    E.loc[okE, 'xg'] = lr.predict_proba(sc.transform(BI.design(E[okE])))[:, 1]
    xf = E[['season_start', 'onf', 'xg']].explode('onf').dropna().groupby(['season_start', 'onf'])['xg'].sum()
    xa = E[['season_start', 'ona', 'xg']].explode('ona').dropna().groupby(['season_start', 'ona'])['xg'].sum()
    print(f"\n5v5 unblocked attempts: {len(E)}, goals {E['goal'].sum()}, xG {E['xg'].sum():.1f} "
          f"(goals/xG {E['goal'].sum() / E['xg'].sum():.3f})")

    # per player-season
    P = P.sort_values(['season_start', 'gid'])
    agg = P.groupby(['season_start', 'player_id']).agg(
        toi5=('toi5', 'sum'), toi_all=('toi_all', 'sum'), gp_sh=('toi_all', lambda x: int((x > 0).sum())),
        gf5=('gf5', 'sum'), ga5=('ga5', 'sum'), g5=('g5', 'sum'), a1_5=('a1_5', 'sum'), a2_5=('a2_5', 'sum'),
        pts_pbp=('pts_pbp', 'sum'), pos=('pos', 'last'), last_team=('team', 'last'),
        teams=('team', lambda x: ','.join(dict.fromkeys(x)))).reset_index()
    agg['xgf5'] = xf.reindex(list(zip(agg['season_start'], agg['player_id']))).fillna(0).values
    agg['xga5'] = xa.reindex(list(zip(agg['season_start'], agg['player_id']))).fillna(0).values
    agg.to_csv(os.path.join(OUT, 'onice_player_season.csv'), index=False)
    pr = pd.DataFrame(pair, columns=['season_start', 'team', 'p1', 'p2', 'sec'])
    pr = pr.groupby(['season_start', 'team', 'p1', 'p2'], as_index=False)['sec'].sum()
    pr.to_csv(os.path.join(OUT, 'pairs_season.csv.gz'), index=False)
    pt = P.groupby(['season_start', 'player_id', 'team'], as_index=False).agg(toi5=('toi5', 'sum'), gp_sh=('toi_all', lambda x: int((x > 0).sum())), pos=('pos', 'last'))
    pt.to_csv(os.path.join(OUT, 'onice_player_team_season.csv'), index=False)
    tm = pd.DataFrame(tms, columns=['season_start', 'team', 'toi5']).groupby(['season_start', 'team'], as_index=False).sum()
    gf_t = P.groupby(['season_start', 'team'])['g5'].sum()
    tm['g5'] = gf_t.reindex(list(zip(tm['season_start'], tm['team']))).values
    tm.to_csv(os.path.join(OUT, 'team_season.csv'), index=False)
    print('\nper season: skater-seasons, 5v5 min/skater-game, league 5v5 GF/60 (per skater on ice / 5), IPP F, IPP D')
    for s, g in agg.groupby('season_start'):
        f, dd = g[g['pos'] != 'D'], g[g['pos'] == 'D']
        print(f"  {s}: n {len(g)}, toi5 total {g['toi5'].sum():.0f}, GF/60 on-ice {60 * g['gf5'].sum() / g['toi5'].sum():.3f}, "
              f"xGF/60 {60 * g['xgf5'].sum() / g['toi5'].sum():.3f}, "
              f"IPP F {(f['g5'] + f['a1_5'] + f['a2_5']).sum() / f['gf5'].sum():.3f}, "
              f"IPP D {(dd['g5'] + dd['a1_5'] + dd['a2_5']).sum() / dd['gf5'].sum():.3f}")


if __name__ == '__main__':
    main()
