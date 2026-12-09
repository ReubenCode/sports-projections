#!/usr/bin/env python3
"""build.py -- cells for the NHL "game minutes" study (R&D 2026-12-09). Pre-registration: PREREG.md.

    python3 nhl/rnd_nhl_game_minutes_20261209/build.py [--limit N] > out/build.txt

Adapted from nhl/rnd_nhl_shift_wall_20261209/build.py (part 1, same on-ice/exposure rules, same xG): reads shift charts +
pbp via nhl/rnd_linemates_points_20261205/build_onice.py and the walk-forward xG in
data/nhl_shots_xg.pkl.  Writes cache/cellsM.pkl, cellsH.pkl, ot.pkl, games.pkl.

Per 5v5 person-second (periods 1-3, both sides 5 skaters + goalie by shift chart, official strength 1551 for events; the last 5 s
of every merged shift dropped): cumulative on-ice game time before the shift start (all strengths, periods 1-3), seconds into the
shift, start type x zone, score, period, second night of a back-to-back.
Key M : cum(6) age(7) startz(8) score(5) per(3) b2b(2)
Key H : heavy(2) per(3) score(5) startz(8) age(7) b2b(2) otgame(2)   (heavy = game TOI incl OT >= 25 min D / 20 min F)
"""
import gzip
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
sys.path.insert(0, os.path.join(REPO, 'nhl', 'rnd_linemates_points_20261205'))
import build_onice as BO  # noqa: E402

SHOTS = os.path.join(MAIN, 'data/nhl_shots_xg.pkl')
CACHE = os.path.join(HERE, 'cache')
UNBLOCKED = {'goal', 'shot-on-goal', 'missed-shot'}
NSEC = 3600
NSEC4 = 3900
EDGES = np.array([15, 30, 45, 60, 75, 90])
ZMAP = {'O': 0, 'N': 1, 'D': 2}
FLIP = {0: 2, 1: 1, 2: 0}
G = {}
good_ids = set()


def load_shots():
    sh = pd.read_pickle(SHOTS)
    sh['gid'] = sh['gid'].astype(str)
    sh['unb'] = sh['type'].isin(UNBLOCKED)
    m = sh['unb'] & (sh['en'] == 0)
    scale = sh[m].groupby('season_start')['goal'].sum() / sh[m].groupby('season_start')['xg'].sum()
    print('xG scale per season:', {int(k): round(v, 3) for k, v in scale.items()}, flush=True)
    sh['xgs'] = np.where(m, sh['xg'].fillna(0.0) * sh['season_start'].map(scale), 0.0)
    out = {}
    for gid, g in sh.groupby('gid', sort=False):
        out[gid] = (g['xgs'].to_numpy(np.float32), g['is_home'].to_numpy(np.int8), g['type'].to_numpy())
    return out


def meta(gid):
    season = int(gid[:4]) * 10000 + int(gid[:4]) + 1
    pp = BO.pbp_path(gid, season)
    if pp is None:
        return gid, None
    d = json.loads(gzip.open(pp).read().decode())
    return gid, (d.get('gameDate'), d['homeTeam']['id'], d['awayTeam']['id'])


def game(gid):
    cnt = {}
    season = int(gid[:4]) * 10000 + int(gid[:4]) + 1
    pp = BO.pbp_path(gid, season)
    if pp is None:
        return gid, 'no_pbp', None
    d = json.loads(gzip.open(pp).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return gid, 'not_final', None
    sh, _src = BO.shift_rows(gid, season)
    if sh is None:
        return gid, 'no_shifts', None
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    pos = {r['playerId']: r['positionCode'] for r in d.get('rosterSpots', [])}
    rteam = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    xg_arr, ih_arr, ty_arr = G['shots'][gid]
    att = BO.attempts(d, cnt)
    if len(att) != len(xg_arr):
        return gid, 'attempt_mismatch', None
    for i, a in enumerate(att):
        if a[2] != ty_arr[i] or (a[1] == home) != bool(ih_arr[i]):
            return gid, 'attempt_mismatch', None
    b2b = {home: G['b2b'].get((gid, home), 0), away: G['b2b'].get((gid, away), 0)}

    # ---- all shift rows, periods 1-4, on-ice matrix incl. goalies (5v5 mask) and OT
    allp, aidx, aiv = [], {}, []
    skraw = {}
    for r in sh:
        if r.get('typeCode') != 517 or r.get('period') is None or r['period'] > 4 or not r.get('startTime') or not r.get('endTime'):
            continue
        pid, tm = r['playerId'], r['teamId']
        if tm not in (home, away):
            continue
        off = (r['period'] - 1) * 1200
        a, b = BO.secs(r['startTime']), BO.secs(r['endTime'])
        lim = 1200 if r['period'] <= 3 else 300
        a, b = max(0, min(a, lim)), max(0, min(b, lim))
        if b <= a:
            continue
        if pid not in aidx:
            aidx[pid] = len(allp)
            allp.append(pid)
        aiv.append((aidx[pid], off + a, off + b))
        if pos.get(pid, '?') != 'G':
            skraw.setdefault(pid, []).append((r['period'], off + a, off + b))
    if not allp:
        return gid, 'no_shifts', None
    on = np.zeros((len(allp), NSEC4), dtype=bool)
    for i, a, b in aiv:
        on[i, a:b] = True
    ateam = np.array([rteam.get(p, -1) for p in allp])
    ag = np.array([pos.get(p) == 'G' for p in allp])
    on3 = on[:, :NSEC]
    nsk = {t: on3[(ateam == t) & ~ag].sum(axis=0) for t in (home, away)}
    ngl = {t: on3[(ateam == t) & ag].sum(axis=0) for t in (home, away)}
    fv = (nsk[home] == 5) & (nsk[away] == 5) & (ngl[home] == 1) & (ngl[away] == 1)
    if not fv.any():
        return gid, 'no_5v5', None
    has_ot = bool(on[:, NSEC:].any())

    # ---- merged intervals per skater (periods 1-3 for outcomes; OT merged separately for the OT table)
    ivals, otrows = [], []
    for pid, lst in skraw.items():
        lst.sort()
        cur = None
        merged = []
        for per, A, B in lst:
            if cur is not None and cur[0] == per and A <= cur[2]:
                cur[2] = max(cur[2], B)
            else:
                if cur is not None:
                    merged.append(tuple(cur))
                cur = [per, A, B]
        merged.append(tuple(cur))
        for per, A, B in merged:
            if per <= 3:
                ivals.append((pid, A, B))
        if has_ot:
            nshot = sum(1 for m in merged if m[0] == 4)
            pi = aidx[pid]
            otrows.append((gid, pid, rteam.get(pid, -1), 'D' if pos.get(pid) == 'D' else 'F',
                           int(on3[pi].sum()), int(on[pi, NSEC:].sum()), nshot))
    tot_game = {pid: int(on[aidx[pid]].sum()) for pid in skraw}   # all-strength game seconds incl OT

    # ---- faceoffs, zone events, score
    fo, zev = {}, []
    delta = np.zeros(NSEC + 1, dtype=np.int16)
    for p in d['plays']:
        pdsc = p.get('periodDescriptor', {})
        per = pdsc.get('number')
        tip = p.get('timeInPeriod')
        if per is None or per > 3 or not tip or pdsc.get('periodType') == 'SO':
            continue
        T = (per - 1) * 1200 + BO.secs(tip)
        det = p.get('details', {}) or {}
        typ = p.get('typeDescKey')
        z = ZMAP.get(det.get('zoneCode'))
        own = det.get('eventOwnerTeamId')
        if typ == 'faceoff':
            fo[T] = (z, own)
        if typ == 'goal' and T < NSEC:
            delta[T] += 1 if own == home else -1
        if z is not None and own in (home, away) and typ not in ('stoppage', 'period-start', 'period-end', 'game-end'):
            zev.append((T, z, own))
    zev.sort(key=lambda x: x[0])
    zT = np.array([e[0] for e in zev], dtype=np.int32) if zev else np.zeros(0, np.int32)
    diff_home = np.cumsum(delta)[:NSEC]

    cumon = np.cumsum(on3, axis=1)
    n = len(ivals)
    iv_pid = np.array([v[0] for v in ivals])
    iv_s = np.array([v[1] for v in ivals], dtype=np.int32)
    iv_e = np.array([v[2] for v in ivals], dtype=np.int32)
    iv_team = np.array([rteam.get(v[0], -1) for v in ivals])
    iv_fo = np.zeros(n, np.int8)
    iv_zone = np.full(n, 3, np.int8)
    iv_cum = np.zeros(n, np.int16)
    for k in range(n):
        S = int(iv_s[k])
        tm = iv_team[k]
        pi = aidx.get(iv_pid[k])
        iv_cum[k] = cumon[pi, S - 1] if (S > 0 and pi is not None) else 0
        if S in fo or S % 1200 == 0:
            iv_fo[k] = 1
            z, own = fo.get(S, (1, tm))
            iv_zone[k] = 3 if z is None else (z if own == tm else FLIP[z])
        else:
            j = np.searchsorted(zT, S, side='right') - 1
            if j >= 0 and S - zT[j] <= 10 and zT[j] // 1200 == S // 1200:
                _, z, own = zev[j]
                iv_zone[k] = z if own == tm else FLIP[z]
    fv_s = np.where(fv)[0]
    rows_s, rows_iv = [], []
    for k in range(n):
        ss = fv_s[(fv_s >= iv_s[k]) & (fv_s < iv_e[k])]
        if ss.size:
            rows_s.append(ss)
            rows_iv.append(np.full(ss.size, k, np.int32))
    if not rows_s:
        return gid, 'no_5v5', None
    ps_s = np.concatenate(rows_s)
    ps_iv = np.concatenate(rows_iv)
    ps_age = ps_s - iv_s[ps_iv]
    dur = (iv_e - iv_s)[ps_iv]
    keep = ps_age < dur - 5                      # last 5 s of every shift dropped
    ps_s, ps_iv, ps_age = ps_s[keep], ps_iv[keep], ps_age[keep]
    if ps_s.size == 0:
        return gid, 'no_5v5', None
    ps_team = iv_team[ps_iv]
    ps_home = ps_team == home
    sd = np.where(ps_home, diff_home[ps_s], -diff_home[ps_s])
    score = (np.clip(sd, -2, 2) + 2).astype(np.int8)
    cf = {home: np.zeros(NSEC, np.float32), away: np.zeros(NSEC, np.float32)}
    xg = {home: np.zeros(NSEC, np.float32), away: np.zeros(NSEC, np.float32)}
    for i, a in enumerate(att):
        tm, strength, per, t = a[1], a[8], a[12], a[13]
        if per is None or t is None or per > 3 or strength != '5v5' or tm not in cf:
            continue
        T = (per - 1) * 1200 + t
        col = max(T - 1, (per - 1) * 1200)
        if not fv[col]:
            continue
        cf[tm][col] += 1
        xg[tm][col] += xg_arr[i]
    own_t = np.where(ps_home, home, away)
    opp_t = np.where(ps_home, away, home)

    def pick(arr, t):
        return np.where(t == home, arr[home][ps_s], arr[away][ps_s])
    y_cf, y_ca = pick(cf, own_t), pick(cf, opp_t)
    y_xf, y_xa = pick(xg, own_t), pick(xg, opp_t)
    b = np.digitize(ps_age, EDGES).astype(np.int64)
    startz = (iv_fo[ps_iv].astype(np.int64) * 4 + iv_zone[ps_iv])
    per = (ps_s // 1200).astype(np.int64)
    cum = np.digitize(iv_cum[ps_iv] / 60.0, [5, 10, 15, 20, 25]).astype(np.int64)
    pid = iv_pid[ps_iv]
    bb = np.where(ps_home, b2b[home], b2b[away]).astype(np.int64)
    pos_of = {p: ('D' if pos.get(p) == 'D' else 'F') for p in skraw}
    heavy = np.array([1 if tot_game[p] >= (25 if pos_of[p] == 'D' else 20) * 60 else 0 for p in pid], dtype=np.int64)
    kM = ((((cum * 7 + b) * 8 + startz) * 5 + score) * 3 + per) * 2 + bb
    kH = (((((heavy * 3 + per) * 5 + score) * 8 + startz) * 7 + b) * 2 + bb) * 2 + int(has_ot)
    df = pd.DataFrame({'pid': pid, 'tm': ps_team, 'kM': kM, 'kH': kH, 'E': 1.0, 'cf': y_cf, 'ca': y_ca, 'xf': y_xf, 'xa': y_xa})
    out = []
    for key in ('kM', 'kH'):
        T = df.groupby(['pid', 'tm', key], sort=False)[['E', 'cf', 'ca', 'xf', 'xa']].sum().reset_index()
        T['pos'] = T['pid'].map(pos_of)
        out.append(T)
    return gid, 'ok', (out[0], out[1], otrows)


def main():
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    G['shots'] = load_shots()
    gids = sorted(G['shots'])
    if lim:
        gids = gids[:: max(1, len(gids) // lim)][:lim]
    print('games with shot rows:', len(gids), flush=True)
    with Pool(2) as pool:
        mt = dict(pool.map(meta, sorted(G['shots']), chunksize=50))
    rows = []
    for gid, m in mt.items():
        if m and m[0]:
            rows.append((gid, m[0], m[1], m[2]))
    gm = pd.DataFrame(rows, columns=['gid', 'date', 'home', 'away'])
    gm['date'] = pd.to_datetime(gm['date'])
    long = pd.concat([gm.rename(columns={'home': 'tm'})[['gid', 'date', 'tm']], gm.rename(columns={'away': 'tm'})[['gid', 'date', 'tm']]])
    long = long.sort_values(['tm', 'date', 'gid'])
    long['prev'] = long.groupby('tm')['date'].shift(1)
    long['b2b'] = ((long['date'] - long['prev']).dt.days == 1).astype(int)
    G['b2b'] = {(g, t): int(v) for g, t, v in zip(long['gid'], long['tm'], long['b2b'])}
    print('team-games with date:', len(long), ' second night of b2b:', int(long['b2b'].sum()), flush=True)
    GC = ['season', 'pid', 'tm', 'pos']
    VC = ['E', 'cf', 'ca', 'xf', 'xa']
    acc = {'kM': None, 'kH': None}
    bufM, bufH, Os, stat, bad = [], [], [], {}, []

    def flush():
        for key, buf in (('kM', bufM), ('kH', bufH)):
            if not buf:
                continue
            parts = ([acc[key]] if acc[key] is not None else []) + buf
            acc[key] = pd.concat(parts, ignore_index=True).groupby(GC + [key], sort=False)[VC].sum().reset_index()
            buf.clear()
    with Pool(2) as pool:
        for i, (gid, st, out) in enumerate(pool.imap(game, gids, chunksize=25)):
            stat[st] = stat.get(st, 0) + 1
            if st != 'ok':
                bad.append(gid)
                continue
            M, H, O = out
            M['season'] = int(gid[:4])
            H['season'] = int(gid[:4])
            bufM.append(M)
            bufH.append(H)
            Os += O
            good_ids.add(gid)
            if len(bufM) >= 400:
                flush()
    flush()
    print('status:', stat)
    print('dropped by season:', pd.Series([g[:4] for g in bad]).value_counts().sort_index().to_dict())
    os.makedirs(CACHE, exist_ok=True)
    for name, key in (('M', 'kM'), ('H', 'kH')):
        T = acc[key]
        T.to_pickle(os.path.join(CACHE, f'cells{name}.pkl'))
        print(f'cells{name}:', len(T), 'cells', int(T['E'].sum()), 'person-seconds')
    pd.DataFrame(Os, columns=['gid', 'pid', 'tm', 'pos', 'reg', 'ot', 'ot_shifts']).to_pickle(os.path.join(CACHE, 'ot.pkl'))
    print('OT skater-games:', len(Os))
    good = good_ids
    gg = long[long.gid.isin(good)][['gid', 'tm', 'b2b']]
    gg['season'] = gg['gid'].str[:4].astype(int)
    gg.to_pickle(os.path.join(CACHE, 'games.pkl'))
    print('team-games used:', len(gg), ' b2b second night:', int(gg['b2b'].sum()), ' games without a date:', len(good) - gg.gid.nunique())


if __name__ == '__main__':
    main()
